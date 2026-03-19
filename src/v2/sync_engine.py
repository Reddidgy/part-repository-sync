#!/usr/bin/env python3

from __future__ import annotations

import asyncio
import json
import heapq
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import aiofiles.os
from watchdog.events import FileSystemEvent, FileSystemEventHandler, FileSystemMovedEvent

from ignore_patterns import RpsIgnoreMatcher


LOG = logging.getLogger("rps.v2")
IGNORED_DIRS = {".git", ".idea", ".aiban", ".agents", "project-context", ".playground"}
IGNORED_PATTERNS = {".rps-tmp", ".gitignore", "context-router.md", "PRD.md"}  # Temp files created during atomic writes
STATE_FILENAME = ".rps-v2-state.json"

# Default max concurrent I/O operations
DEFAULT_MAX_CONCURRENT_OPS = 16
# Delay before propagating delete operations (seconds).
# Gives editors time to complete atomic saves (write-tmp + rename)
# so we don't delete the counterpart for a transient intermediate state.
DELETE_PROPAGATION_DELAY = 0.5


def is_ignored_path(path: Path) -> bool:
    return bool(IGNORED_DIRS.intersection(path.parts))


def is_ignored_file(path: Path) -> bool:
    """Check if file should be ignored based on name patterns."""
    name = path.name
    # Check for temp files created during atomic writes
    for pattern in IGNORED_PATTERNS:
        if pattern in name:
            return True
    return False


def normalize(path: Path) -> Path:
    return path.resolve()


@dataclass
class SyncState:
    parent_repo: Path
    child_repo: Path
    list_file: Path
    state_file: Path
    tracked_relpaths: Set[Path] = field(default_factory=set)

    @classmethod
    def load(cls, state_file: Path) -> "SyncState":
        with state_file.open("r", encoding="utf-8") as fp:
            raw = json.load(fp)
        tracked = {Path(p) for p in raw.get("tracked_relpaths", [])}
        return cls(
            parent_repo=normalize(Path(raw["parent_repo"])),
            child_repo=normalize(Path(raw["child_repo"])),
            list_file=normalize(Path(raw["list_file"])),
            state_file=normalize(state_file),
            tracked_relpaths=tracked,
        )

    def save(self) -> None:
        payload = {
            "parent_repo": str(self.parent_repo),
            "child_repo": str(self.child_repo),
            "list_file": str(self.list_file),
            "tracked_relpaths": sorted(str(p) for p in self.tracked_relpaths),
        }
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


@dataclass
class SyncOperation:
    kind: str
    source: Optional[Path]
    destination: Path
    op: str
    is_directory: bool = False
    attempts: int = 0
    max_retries: int = 6


class AsyncWorkerPool:
    """
    Manages an asynchronous worker pool for non-blocking file I/O operations.
    
    This class bridges synchronous watchdog event handlers with an asyncio-based
    worker that performs file operations concurrently using aiofiles.
    """
    
    def __init__(
        self,
        max_concurrent_ops: int = DEFAULT_MAX_CONCURRENT_OPS,
    ) -> None:
        self._max_concurrent_ops = max_concurrent_ops
        
        # Thread-safe queue for bridging sync -> async
        self._sync_queue: List[tuple[float, int, SyncOperation]] = []
        self._queue_lock = threading.Lock()
        self._queue_condition = threading.Condition(self._queue_lock)
        self._next_job_id = 0
        self._stopping = False
        
        # Path-level locks for concurrent access safety (managed in async context)
        self._path_locks: Dict[str, asyncio.Lock] = {}
        self._path_locks_lock = threading.Lock()
        
        # Async event loop and worker thread
        self._event_loop: Optional[asyncio.AbstractEventLoop] = None
        self._worker_thread: Optional[threading.Thread] = None
        
        # Callbacks for operation execution (set by SyncManager)
        self._execute_copy_callback = None
        self._execute_delete_callback = None
        self._handle_failure_callback = None

    def set_callbacks(self, execute_copy, execute_delete, handle_failure) -> None:
        """Set async callbacks for operation execution."""
        self._execute_copy_callback = execute_copy
        self._execute_delete_callback = execute_delete
        self._handle_failure_callback = handle_failure

    def start(self) -> None:
        """Start the async worker thread."""
        self._stopping = False
        self._worker_thread = threading.Thread(
            target=self._run_async_worker,
            name="rps-async-worker",
            daemon=True,
        )
        self._worker_thread.start()

    def stop(self) -> None:
        """Signal the worker to stop and wait for completion."""
        with self._queue_condition:
            self._stopping = True
            self._queue_condition.notify_all()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=5.0)

    def enqueue(self, operation: SyncOperation, delay_seconds: float = 0.0) -> None:
        """Thread-safe enqueue of an operation from synchronous context."""
        due = time.monotonic() + max(0.0, delay_seconds)
        with self._queue_condition:
            self._next_job_id += 1
            heapq.heappush(self._sync_queue, (due, self._next_job_id, operation))
            self._queue_condition.notify()

    def _get_path_lock(self, path: Path) -> asyncio.Lock:
        """Get or create an asyncio.Lock for the given path (must be called from async context)."""
        key = str(normalize(path))
        if key not in self._path_locks:
            self._path_locks[key] = asyncio.Lock()
        return self._path_locks[key]

    def _run_async_worker(self) -> None:
        """Entry point for the worker thread - runs the async event loop."""
        # Create a new event loop for this thread
        self._event_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._event_loop)
        
        try:
            self._event_loop.run_until_complete(self._async_worker_loop())
        finally:
            self._event_loop.close()
            self._event_loop = None

    async def _async_worker_loop(self) -> None:
        """Main async worker loop that processes operations from the queue."""
        semaphore = asyncio.Semaphore(self._max_concurrent_ops)
        pending_tasks: Set[asyncio.Task] = set()
        
        while True:
            # Check if we should stop (non-blocking check)
            with self._queue_lock:
                should_stop = self._stopping
                queue_empty = not self._sync_queue
            
            if should_stop and queue_empty and not pending_tasks:
                return
            
            # Get operations that are due (non-blocking)
            operations_to_process: List[SyncOperation] = []
            with self._queue_lock:
                now = time.monotonic()
                while self._sync_queue:
                    due, _, operation = self._sync_queue[0]
                    if due > now:
                        break
                    heapq.heappop(self._sync_queue)
                    operations_to_process.append(operation)
            
            # Start async tasks for operations
            for operation in operations_to_process:
                task = asyncio.create_task(
                    self._process_operation_with_semaphore(operation, semaphore)
                )
                pending_tasks.add(task)
                task.add_done_callback(pending_tasks.discard)
            
            # Clean up completed tasks and yield control
            if pending_tasks:
                done, _ = await asyncio.wait(
                    pending_tasks,
                    timeout=0.05,
                    return_when=asyncio.FIRST_COMPLETED
                )
                for task in done:
                    pending_tasks.discard(task)
            
            # Small sleep to prevent busy-waiting and allow other operations
            # This also gives time for new items to be added to the queue
            if not operations_to_process:
                await asyncio.sleep(0.02)

    async def _process_operation_with_semaphore(
        self, 
        operation: SyncOperation, 
        semaphore: asyncio.Semaphore
    ) -> None:
        """Process a single operation with semaphore limiting and path-level locking."""
        async with semaphore:
            # Acquire path-level lock for the destination
            path_lock = self._get_path_lock(operation.destination)
            async with path_lock:
                try:
                    if operation.kind == "copy":
                        if self._execute_copy_callback:
                            await self._execute_copy_callback(operation)
                    else:
                        if self._execute_delete_callback:
                            await self._execute_delete_callback(operation)
                except (FileNotFoundError, PermissionError, OSError) as exc:
                    if self._handle_failure_callback:
                        await self._handle_failure_callback(operation, exc)
                except Exception:
                    LOG.exception(
                        "Unexpected async worker failure for %s", 
                        operation.destination
                    )



class SyncManager:
    def __init__(
        self,
        state: SyncState,
        debounce_seconds: float = 0.0,
        loop_suppress_seconds: float = 0.20,
        max_concurrent_ops: int = DEFAULT_MAX_CONCURRENT_OPS,
        ignore_matcher: Optional[RpsIgnoreMatcher] = None,
    ) -> None:
        self.state = state
        self.debounce_seconds = debounce_seconds
        self.loop_suppress_seconds = loop_suppress_seconds
        self._lock = threading.RLock()
        self._debounce: Dict[str, float] = {}
        self._suppressed_until: Dict[str, float] = {}
        
        # .rpsignore matcher for child-to-parent exclusions
        self._ignore_matcher = ignore_matcher
        
        # Initialize async worker pool
        self._worker_pool = AsyncWorkerPool(max_concurrent_ops=max_concurrent_ops)
        self._worker_pool.set_callbacks(
            execute_copy=self._async_execute_copy,
            execute_delete=self._async_execute_delete,
            handle_failure=self._async_handle_operation_failure,
        )
        self._worker_pool.start()

    def is_child_path(self, path: Path) -> bool:
        try:
            normalize(path).relative_to(self.state.child_repo)
            return True
        except ValueError:
            return False

    def is_parent_path(self, path: Path) -> bool:
        try:
            normalize(path).relative_to(self.state.parent_repo)
            return True
        except ValueError:
            return False

    def to_relpath(self, path: Path, source_repo: Path) -> Optional[Path]:
        path = normalize(path)
        source_repo = normalize(source_repo)
        try:
            relpath = path.relative_to(source_repo)
        except ValueError:
            return None
        if is_ignored_path(relpath):
            return None
        return relpath

    def to_counterpart(self, relpath: Path, target_repo: Path) -> Path:
        return normalize(target_repo / relpath)

    def should_skip(self, path: Path, op: str) -> bool:
        now = time.monotonic()
        key = f"{normalize(path)}::{op}"
        with self._lock:
            if now < self._suppressed_until.get(key, 0):
                return True
            last_seen = self._debounce.get(key, 0)
            if now - last_seen < self.debounce_seconds:
                return True
            self._debounce[key] = now
        return False

    def suppress(self, path: Path, op: str) -> None:
        key = f"{normalize(path)}::{op}"
        with self._lock:
            self._suppressed_until[key] = time.monotonic() + self.loop_suppress_seconds

    def close(self) -> None:
        self._worker_pool.stop()

    def _enqueue_operation(self, operation: SyncOperation, delay_seconds: float = 0.0) -> None:
        self._worker_pool.enqueue(operation, delay_seconds)

    async def _async_handle_operation_failure(
        self, 
        operation: SyncOperation, 
        exc: Exception
    ) -> None:
        """Handle operation failure with retry logic in async context."""
        if operation.attempts >= operation.max_retries:
            LOG.error(
                "Sync %s failed after %s attempts for %s: %s",
                operation.kind,
                operation.attempts + 1,
                operation.destination,
                exc,
            )
            return
        operation.attempts += 1
        delay = min(1.0, 0.05 * (2 ** (operation.attempts - 1)))
        LOG.warning(
            "Sync %s retry %s/%s for %s after %ss: %s",
            operation.kind,
            operation.attempts,
            operation.max_retries,
            operation.destination,
            f"{delay:.2f}",
            exc,
        )
        self._enqueue_operation(operation, delay_seconds=delay)

    async def _async_execute_copy(self, operation: SyncOperation) -> None:
        """Execute hard link creation asynchronously."""
        if operation.source is None:
            return
        await self._async_hardlink_file(operation.source, operation.destination, operation.op)

    async def _async_execute_delete(self, operation: SyncOperation) -> None:
        """Execute file/directory delete asynchronously.

        Before deleting, checks if the source file was re-created (e.g. by an
        editor doing atomic save: write-tmp + rename). If the source exists
        again, the delete was just a transient event and we skip it.
        """
        if operation.source is not None and not operation.is_directory:
            if operation.source.exists():
                LOG.info(
                    "Skipping delete of %s — source %s was re-created (atomic save)",
                    operation.destination,
                    operation.source,
                )
                return
        await self._async_delete_path(
            operation.destination,
            is_directory=operation.is_directory
        )

    def _track_from_child_if_needed(self, relpath: Path) -> None:
        with self._lock:
            if relpath in self.state.tracked_relpaths:
                return
            self.state.tracked_relpaths.add(relpath)
            self.state.save()
            LOG.info("Now tracking new child-origin file: %s", relpath)

    def _untrack_relpath_if_needed(self, relpath: Path, reason: str) -> None:
        with self._lock:
            if relpath not in self.state.tracked_relpaths:
                return
            self.state.tracked_relpaths.remove(relpath)
            self.state.save()
            LOG.info("Removed tracked file (%s): %s", reason, relpath)

    def _untrack_directory_from_child_if_needed(self, relpath: Path) -> None:
        with self._lock:
            to_remove = [p for p in self.state.tracked_relpaths if p == relpath or relpath in p.parents]
            if not to_remove:
                return
            for path in to_remove:
                self.state.tracked_relpaths.remove(path)
            self.state.save()
            LOG.info(
                "Removed %s child-origin tracked files under deleted directory: %s",
                len(to_remove),
                relpath,
            )

    def should_process_for_side(self, relpath: Path, side: str, op: str) -> bool:
        if side == "parent":
            # Parent-created files are intentionally ignored.
            if op in {"created", "moved_to"}:
                return False
            return relpath in self.state.tracked_relpaths
        if side == "child" and op in {"created", "modified", "moved_to"}:
            self._track_from_child_if_needed(relpath)
            return True
        return relpath in self.state.tracked_relpaths

    def should_ignore_for_child_sync(self, relpath: Path, is_directory: bool = False) -> Tuple[bool, Optional[str]]:
        """
        Check if a relative path should be ignored for child-to-parent sync.
        
        This method checks the .rpsignore patterns to determine if the path
        should be excluded from synchronization to the parent repository.
        
        Args:
            relpath: Relative path from the child repository root
            is_directory: Whether the path is a directory
            
        Returns:
            Tuple of (should_ignore, matched_pattern)
        """
        if self._ignore_matcher is None:
            return False, None
        return self._ignore_matcher.should_ignore(relpath, is_directory=is_directory)

    async def _async_hardlink_file(
        self,
        source: Path,
        destination: Path,
        op: str
    ) -> None:
        """
        Create or re-create a hard link from source to destination.
        If both files already share the same inode, skip (already linked).
        Handles editor save patterns that break hard links (write-to-temp + rename).
        """
        # Check if already hard-linked (same inode)
        try:
            src_stat = source.stat()
            try:
                dst_stat = destination.stat()
                if src_stat.st_ino == dst_stat.st_ino and src_stat.st_dev == dst_stat.st_dev:
                    return  # Already hard-linked, nothing to do
            except FileNotFoundError:
                pass  # Destination doesn't exist yet, proceed to create link
        except FileNotFoundError:
            return  # Source doesn't exist, nothing to link

        # Ensure destination directory exists
        dest_parent = destination.parent
        await aiofiles.os.makedirs(str(dest_parent), exist_ok=True)

        # Remove existing destination if present (broken link or different file)
        try:
            await aiofiles.os.unlink(str(destination))
        except FileNotFoundError:
            pass

        # Create hard link
        os.link(source, destination)

        # Suppress all common event types for the destination path
        self.suppress(destination, "created")
        self.suppress(destination, "modified")
        self.suppress(destination, "deleted")
        self.suppress(destination, op)

        LOG.info("Hard-linked %s -> %s", source, destination)

    async def _async_delete_path(
        self, 
        destination: Path, 
        is_directory: bool = False
    ) -> None:
        """Asynchronously delete a file or directory."""
        dest_str = str(destination)
        
        if is_directory:
            # Check if it's a directory
            try:
                if not await aiofiles.os.path.isdir(dest_str):
                    return
            except OSError:
                return
            
            # Remove directory tree
            # Note: shutil.rmtree is sync but for async we iterate
            await self._async_rmtree(destination)
        else:
            # Check if it's a file
            try:
                if not await aiofiles.os.path.isfile(dest_str):
                    return
            except OSError:
                return
            
            await aiofiles.os.unlink(dest_str)
        
        self.suppress(destination, "created")
        self.suppress(destination, "modified")
        self.suppress(destination, "deleted")
        
        LOG.info("Async deleted counterpart: %s", destination)

    async def _async_rmtree(self, path: Path) -> None:
        """Asynchronously remove a directory tree."""
        path_str = str(path)
        
        # Walk the directory and remove contents first
        # Note: aiofiles.os doesn't have walk, so we use scandir
        try:
            entries = await aiofiles.os.scandir(path_str)
            for entry in entries:
                entry_path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    await self._async_rmtree(entry_path)
                else:
                    try:
                        await aiofiles.os.unlink(entry.path)
                    except FileNotFoundError:
                        pass
            
            # Remove the now-empty directory
            await aiofiles.os.rmdir(path_str)
        except FileNotFoundError:
            pass
        except OSError as e:
            LOG.warning("Error removing directory %s: %s", path, e)

    def handle_created_or_modified(self, src_path: Path, side: str, op: str) -> None:
        source_repo = self.state.parent_repo if side == "parent" else self.state.child_repo
        target_repo = self.state.child_repo if side == "parent" else self.state.parent_repo
        relpath = self.to_relpath(src_path, source_repo)
        if relpath is None:
            return
        if not self.should_process_for_side(relpath, side, op):
            return
        if self.should_skip(src_path, op):
            return
        
        # Check .rpsignore for child-to-parent sync
        if side == "child":
            should_ignore, matched_pattern = self.should_ignore_for_child_sync(relpath)
            if should_ignore:
                LOG.info(
                    "Skipping child-to-parent sync for '%s' (matched .rpsignore pattern: '%s')",
                    relpath,
                    matched_pattern,
                )
                # Also untrack if it was previously tracked
                self._untrack_relpath_if_needed(relpath, reason="matched .rpsignore pattern")
                return
        
        source = normalize(src_path)
        if source.is_dir():
            return
        destination = self.to_counterpart(relpath, target_repo)
        self._enqueue_operation(
            SyncOperation(
                kind="copy",
                source=source,
                destination=destination,
                op=op,
            )
        )

    def handle_deleted(self, src_path: Path, side: str, is_directory: bool = False) -> None:
        source_repo = self.state.parent_repo if side == "parent" else self.state.child_repo
        target_repo = self.state.child_repo if side == "parent" else self.state.parent_repo
        relpath = self.to_relpath(src_path, source_repo)
        if relpath is None:
            return
        if is_directory and side == "parent":
            return
        if not is_directory:
            if not self.should_process_for_side(relpath, side, "deleted"):
                return
        if self.should_skip(src_path, "deleted"):
            return
        if side == "child":
            if is_directory:
                self._untrack_directory_from_child_if_needed(relpath)
            else:
                self._untrack_relpath_if_needed(relpath, reason="deleted in child")
        elif side == "parent" and not is_directory:
            self._untrack_relpath_if_needed(relpath, reason="deleted in parent")
        destination = self.to_counterpart(relpath, target_repo)
        # Store the original source path so we can check if the file was
        # re-created (editor atomic save) before actually deleting the counterpart.
        # Delay delete propagation to let atomic saves finish.
        self._enqueue_operation(
            SyncOperation(
                kind="delete",
                source=normalize(src_path),
                destination=destination,
                op="deleted",
                is_directory=is_directory,
            ),
            delay_seconds=DELETE_PROPAGATION_DELAY,
        )

    def handle_moved(self, event: FileSystemMovedEvent, side: str, is_directory: bool = False) -> None:
        source_repo = self.state.parent_repo if side == "parent" else self.state.child_repo
        target_repo = self.state.child_repo if side == "parent" else self.state.parent_repo
        src_rel = self.to_relpath(Path(event.src_path), source_repo)
        dest_rel = self.to_relpath(Path(event.dest_path), source_repo)

        if is_directory:
            # Some backends/file managers report directory delete as move-out.
            # For child-origin directories, treat the source side as removed.
            if side == "child" and src_rel:
                if self.should_skip(Path(event.src_path), "deleted"):
                    return
                self._untrack_directory_from_child_if_needed(src_rel)
                src_counterpart = self.to_counterpart(src_rel, target_repo)
                self._enqueue_operation(
                    SyncOperation(
                        kind="delete",
                        source=normalize(Path(event.src_path)),
                        destination=src_counterpart,
                        op="deleted",
                        is_directory=True,
                    ),
                    delay_seconds=DELETE_PROPAGATION_DELAY,
                )
            return

        if src_rel and self.should_process_for_side(src_rel, side, "moved_from"):
            src_counterpart = self.to_counterpart(src_rel, target_repo)
            self._enqueue_operation(
                SyncOperation(
                    kind="delete",
                    source=normalize(Path(event.src_path)),
                    destination=src_counterpart,
                    op="deleted",
                ),
                delay_seconds=DELETE_PROPAGATION_DELAY,
            )

        if dest_rel and self.should_process_for_side(dest_rel, side, "moved_to"):
            # Check .rpsignore for child-to-parent sync
            if side == "child":
                should_ignore, matched_pattern = self.should_ignore_for_child_sync(dest_rel)
                if should_ignore:
                    LOG.info(
                        "Skipping child-to-parent moved_to sync for '%s' (matched .rpsignore pattern: '%s')",
                        dest_rel,
                        matched_pattern,
                    )
                    self._untrack_relpath_if_needed(dest_rel, reason="matched .rpsignore pattern")
                    return
            
            source = normalize(Path(event.dest_path))
            if not source.exists() or source.is_dir():
                return
            dest_counterpart = self.to_counterpart(dest_rel, target_repo)
            self._enqueue_operation(
                SyncOperation(
                    kind="copy",
                    source=source,
                    destination=dest_counterpart,
                    op="modified",
                )
            )


class RepositoryEventHandler(FileSystemEventHandler):
    def __init__(self, manager: SyncManager, side: str) -> None:
        super().__init__()
        self.manager = manager
        self.side = side

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if is_ignored_file(path):
            return
        self.manager.handle_created_or_modified(path, self.side, "created")

    def on_modified(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if is_ignored_file(path):
            return
        self.manager.handle_created_or_modified(path, self.side, "modified")

    def on_deleted(self, event: FileSystemEvent) -> None:
        path = Path(event.src_path)
        if not event.is_directory and is_ignored_file(path):
            return
        self.manager.handle_deleted(path, self.side, is_directory=event.is_directory)

    def on_moved(self, event: FileSystemMovedEvent) -> None:
        src_path = Path(event.src_path)
        dest_path = Path(event.dest_path)
        # Skip if destination is an ignored file
        if not event.is_directory and is_ignored_file(dest_path):
            return
        self.manager.handle_moved(event, self.side, is_directory=event.is_directory)