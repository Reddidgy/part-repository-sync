# Synchronization Domain

Core responsibility: Bidirectional file synchronization between PARENT_REPO and CHILD_REPO using hard links, with state tracking and loop prevention.

## Behavioral Rules

### Child-to-Parent Sync
- File creations in CHILD_REPO are immediately synced to PARENT_REPO
- File modifications in CHILD_REPO are immediately synced to PARENT_REPO
- The relative path is added to state tracking (tracked_relpaths) when a new file is created in child
- Moved files in child trigger: delete at source location, copy to destination location
- Files matching patterns in `.rpsignore` are excluded from child-to-parent sync
- When a file matches an ignore pattern, it is also removed from tracking if previously tracked

### Parent-to-Child Sync
- Modifications in PARENT_REPO only sync to CHILD_REPO if the path exists in tracked_relpaths
- New files created in PARENT_REPO are NOT automatically synced to CHILD_REPO (intentional behavior)
- Deleted files in parent trigger deletion in child AND removal from tracked_relpaths
- This asymmetric behavior ensures child workspace remains focused on selected files

### State Tracking
- State is persisted in `.rps-v2-state.json` file
- State contains: parent_repo, child_repo, list_file, tracked_relpaths (set of relative paths)
- State file is updated whenever tracked_relpaths changes (new file from child, deletion)

### Loop Suppression and Debouncing
- Debounce: Prevents rapid duplicate events for the same path/operation (configurable via RPS_DEBOUNCE_SECONDS)
- Loop suppression: Prevents sync feedback loops when a sync operation triggers filesystem events (configurable via RPS_LOOP_SUPPRESS_SECONDS)
- Both mechanisms use monotonic time for reliable timing

### Hard Link Architecture
- Synchronization uses hard links (os.link) instead of file copying
- Parent and child repos must reside on the same filesystem
- When a hard link is intact (same inode), modifications are instant on both sides with no sync action needed
- When an editor breaks a hard link (write-to-temp + rename pattern), the daemon detects the inode mismatch and re-creates the hard link
- Delete propagation is delayed (DELETE_PROPAGATION_DELAY = 0.5s) to handle editor atomic saves
- Before executing a delete, the daemon checks if the source file was re-created; if so, the delete is skipped
- Uses AsyncWorkerPool for non-blocking hard link and delete operations
- Configurable concurrency limit (RPS_MAX_CONCURRENT_OPS, default: 16)
- Path-level locking prevents concurrent operations on the same file

## Ignored Paths

### Directories (always excluded)
- `.git`
- `.idea`
- `.aiban`
- `.agents`
- `project-context`
- `.playground`

### File Patterns (always excluded)
- `.rps-tmp` (temp files from atomic writes)
- `.gitignore`
- `context-router.md`
- `PRD.md`

## .rpsignore File

### Purpose
The `.rpsignore` file allows excluding specific files in the child repository from being synced back to the parent repository. This is useful for:
- Build artifacts and compiled files
- IDE-specific configuration
- Temporary files
- Generated content that shouldn't pollute the parent

### Location
- Place `.rpsignore` in the root of CHILD_REPO
- If no `.rpsignore` exists, all child files sync to parent (default behavior)

### Pattern Syntax
- One pattern per line
- Empty lines and lines starting with `#` are ignored
- Patterns are compared against the relative path from child repo root
- Patterns are case-sensitive
- Patterns match against the full relative path, not just filename
- Glob-style wildcards:
  - `*` matches any sequence of characters (except `/`)
  - `**` matches any sequence of characters including `/`
  - `?` matches any single character

### Example `.rpsignore`
```
# Build outputs
build/
dist/
*.pyc
__pycache__/

# IDE files
.vscode/
*.swp

# Generated files
*.generated.ts
output-*.json
```

### Behavioral Notes
- `.rpsignore` only affects child-to-parent sync direction
- Parent-to-child sync remains governed by the tracked list file
- If a file becomes ignored after being tracked, it will be removed from tracking

## Required Elements

- SyncState: Data class holding parent_repo, child_repo, list_file, state_file, tracked_relpaths
- SyncManager: Coordinates sync operations, debouncing, suppression, and async worker pool
- RepositoryEventHandler: Watchdog event handler that routes filesystem events to SyncManager
- AsyncWorkerPool: Manages async file I/O with semaphore-based concurrency control
- RpsIgnoreMatcher: Pattern matcher for `.rpsignore` file exclusions
