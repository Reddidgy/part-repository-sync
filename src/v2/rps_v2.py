#!/usr/bin/env python3

from __future__ import annotations

import logging
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set

from watchdog.observers import Observer

from ignore_patterns import RpsIgnoreMatcher
from sync_engine import (
    DEFAULT_MAX_CONCURRENT_OPS,
    STATE_FILENAME,
    RepositoryEventHandler,
    SyncManager,
    SyncState,
    is_ignored_path,
    normalize,
)


LOG = logging.getLogger("rps.v2")
DEFAULT_ENV_FILE = Path(__file__).resolve().parent / ".env"


@dataclass
class AppConfig:
    list_file: Path
    parent_repo: Path
    child_repo: Path
    state_file: Path
    debounce_seconds: float
    loop_suppress_seconds: float
    log_level: str
    max_concurrent_ops: int


def load_env_file(env_file: Path) -> Dict[str, str]:
    if not env_file.exists():
        raise FileNotFoundError(f"Environment file not found: {env_file}.")

    values: Dict[str, str] = {}
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        values[key] = value
    return values


def require_env(values: Dict[str, str], key: str) -> str:
    value = values.get(key, "").strip()
    if not value:
        raise ValueError(f"Missing required environment key: {key}")
    return value


def configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_list_file(list_file: Path, parent_repo: Path) -> Set[Path]:
    if not list_file.exists():
        raise FileNotFoundError(f"List file not found: {list_file}")

    tracked: Set[Path] = set()
    lines = list_file.read_text(encoding="utf-8").splitlines()
    for line_no, line in enumerate(lines, 1):
        raw = line.strip()
        if not raw:
            continue
        candidate = normalize(Path(raw))
        if not candidate.is_absolute():
            LOG.warning("Skipping non-absolute path (line %s): %s", line_no, raw)
            continue
        if not candidate.exists():
            LOG.warning("Skipping missing path (line %s): %s", line_no, candidate)
            continue
        if not candidate.is_file():
            LOG.warning("Skipping non-file path (line %s): %s", line_no, candidate)
            continue
        try:
            relpath = candidate.relative_to(parent_repo)
        except ValueError:
            LOG.warning(
                "Skipping path outside parent repo (line %s): %s (parent: %s)",
                line_no,
                candidate,
                parent_repo,
            )
            continue
        if is_ignored_path(relpath):
            LOG.info("Skipping ignored metadata path: %s", relpath)
            continue
        tracked.add(relpath)
    return tracked


def phase2_initialize(list_file: Path, parent_repo: Path, child_repo: Path, state_file: Path) -> int:
    parent_repo = normalize(parent_repo)
    child_repo = normalize(child_repo)
    list_file = normalize(list_file)
    state_file = normalize(state_file)

    if not parent_repo.exists() or not parent_repo.is_dir():
        LOG.error("Parent repo does not exist or is not a directory: %s", parent_repo)
        return 1

    child_repo.mkdir(parents=True, exist_ok=True)

    # Verify parent and child are on the same filesystem (required for hard links)
    parent_dev = parent_repo.stat().st_dev
    child_dev = child_repo.stat().st_dev
    if parent_dev != child_dev:
        LOG.error(
            "Parent and child repos are on different filesystems (dev %s vs %s). "
            "Hard links require the same filesystem.",
            parent_dev,
            child_dev,
        )
        return 1

    try:
        tracked = parse_list_file(list_file, parent_repo)
    except FileNotFoundError as exc:
        LOG.error(str(exc))
        return 1
    except OSError as exc:
        LOG.error("Failed reading list file %s: %s", list_file, exc)
        return 1

    if not tracked:
        LOG.warning("No valid files to initialize from %s", list_file)

    linked = 0
    for relpath in sorted(tracked):
        source = parent_repo / relpath
        target = child_repo / relpath
        if is_ignored_path(relpath):
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Remove existing file before creating hard link
            if target.exists() or target.is_symlink():
                target.unlink()
            os.link(source, target)
            linked += 1
        except PermissionError as exc:
            LOG.error("Permission denied linking %s -> %s: %s", source, target, exc)
        except OSError as exc:
            LOG.error("Hard link failed %s -> %s: %s", source, target, exc)

    state = SyncState(
        parent_repo=parent_repo,
        child_repo=child_repo,
        list_file=list_file,
        state_file=state_file,
        tracked_relpaths=tracked,
    )
    try:
        state.save()
    except OSError as exc:
        LOG.error("Failed writing state file %s: %s", state_file, exc)
        return 1

    LOG.info("Phase 2 complete. Hard-linked %s files into child repo.", linked)
    LOG.info("State file: %s", state_file)
    return 0


def phase3_run_daemon(
    state_file: Path,
    rps_dir: Path,
    debounce: float,
    suppress: float,
    max_concurrent_ops: int = DEFAULT_MAX_CONCURRENT_OPS,
) -> int:
    state_file = normalize(state_file)
    if not state_file.exists():
        LOG.error("State file not found: %s", state_file)
        return 1

    try:
        state = SyncState.load(state_file)
    except (KeyError, OSError, ValueError) as exc:
        LOG.error("Failed to load state from %s: %s", state_file, exc)
        return 1

    # Load .rpsignore from the RPS directory (same dir as rps_v2.py and .env)
    ignore_matcher = RpsIgnoreMatcher.from_child_repo(rps_dir)
    if ignore_matcher.ignore_file_path:
        LOG.info("Loaded .rpsignore from: %s", ignore_matcher.ignore_file_path)
    else:
        LOG.info("No .rpsignore file found, all child files will sync to parent")

    manager = SyncManager(
        state=state,
        debounce_seconds=debounce,
        loop_suppress_seconds=suppress,
        max_concurrent_ops=max_concurrent_ops,
        ignore_matcher=ignore_matcher,
    )

    parent_handler = RepositoryEventHandler(manager=manager, side="parent")
    child_handler = RepositoryEventHandler(manager=manager, side="child")
    observer = Observer()
    observer.schedule(parent_handler, str(state.parent_repo), recursive=True)
    observer.schedule(child_handler, str(state.child_repo), recursive=True)

    LOG.info("Starting v2 bidirectional sync daemon")
    LOG.info("Parent repo: %s", state.parent_repo)
    LOG.info("Child repo:  %s", state.child_repo)
    LOG.info("Tracked files at startup: %s", len(state.tracked_relpaths))
    LOG.info("Ignoring metadata directories: %s", ", ".join(sorted([".git", ".idea"])))

    observer.start()
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        LOG.info("Stopping daemon...")
    finally:
        observer.stop()
        observer.join()
        manager.close()
    return 0


def load_config(env_file: Path) -> AppConfig:
    raw = load_env_file(env_file)

    parent_repo = normalize(Path(require_env(raw, "RPS_PARENT_REPO")))
    child_repo = normalize(Path(require_env(raw, "RPS_CHILD_REPO")))
    list_file = normalize(Path(require_env(raw, "RPS_LIST_FILE")))
    default_state_file = child_repo / STATE_FILENAME
    state_file = normalize(Path(raw.get("RPS_STATE_FILE", str(default_state_file))))

    debounce = float(raw.get("RPS_DEBOUNCE_SECONDS", "0.00"))
    suppress = float(raw.get("RPS_LOOP_SUPPRESS_SECONDS", "0.20"))
    log_level = raw.get("RPS_LOG_LEVEL", "INFO").upper()
    max_concurrent_ops = int(raw.get("RPS_MAX_CONCURRENT_OPS", str(DEFAULT_MAX_CONCURRENT_OPS)))

    return AppConfig(
        list_file=list_file,
        parent_repo=parent_repo,
        child_repo=child_repo,
        state_file=state_file,
        debounce_seconds=debounce,
        loop_suppress_seconds=suppress,
        log_level=log_level,
        max_concurrent_ops=max_concurrent_ops,
    )


def print_usage() -> None:
    print("Usage: rps")
    print("Run from the directory that contains your .env configuration file.")
    print("Configuration is loaded from .env in the current working directory.")


def main(argv: List[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if any(arg in {"-h", "--help"} for arg in argv):
        print_usage()
        return 0

    if argv:
        print_usage()
        return 1

    try:
        config = load_config(DEFAULT_ENV_FILE)
    except (FileNotFoundError, ValueError, OSError) as exc:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
        LOG.error(str(exc))
        return 1

    configure_logging(config.log_level)
    LOG.info("Loaded configuration from: %s", DEFAULT_ENV_FILE)
    LOG.info("Starting Phase 2 initialization before daemon startup")

    init_rc = phase2_initialize(
        list_file=config.list_file,
        parent_repo=config.parent_repo,
        child_repo=config.child_repo,
        state_file=config.state_file,
    )
    if init_rc != 0:
        LOG.error("Initialization failed; daemon will not start.")
        return init_rc

    LOG.info("Initialization complete. Starting daemon...")
    LOG.info("Max concurrent I/O operations: %s", config.max_concurrent_ops)
    return phase3_run_daemon(
        state_file=config.state_file,
        rps_dir=DEFAULT_ENV_FILE.parent,
        debounce=config.debounce_seconds,
        suppress=config.loop_suppress_seconds,
        max_concurrent_ops=config.max_concurrent_ops,
    )


if __name__ == "__main__":
    sys.exit(main())
