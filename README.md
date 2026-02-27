# Part Repository Sync (v2)

A bidirectional file synchronization tool for keeping a subset of files in sync between a parent and child repository.

## Overview

This tool provides isolated repository synchronization with two phases:

- **Phase 2 (Initialization)**: Copies files from the parent repository to the child repository based on an absolute path list in `list.txt`.
- **Phase 3 (Daemon)**: Runs a bidirectional watchdog daemon that mirrors file changes in both directions.

## Key Features

- **Async I/O**: Non-blocking file operations using `aiofiles` with configurable concurrency
- **Atomic Writes**: Uses temp file + replace pattern for safe file updates
- **Automatic Tracking**: Child-origin files are automatically tracked and synced to parent
- **Loop Prevention**: Built-in suppression mechanism prevents infinite sync loops
- **Event Debouncing**: Configurable debounce to handle rapid successive events
- **Retry Logic**: Automatic retry with exponential backoff for failed operations (up to 6 attempts)

## Architecture

```
src/v2/
├── rps_v2.py        # Main entry point, CLI, config loading
├── sync_engine.py   # Core sync logic with async worker pool
├── requirements.txt # Python dependencies
├── .env             # Environment configuration
└── list.txt         # Absolute paths to sync from parent
```

## Installation

```bash
python3 -m pip install -r src/v2/requirements.txt
```

Dependencies:
- `watchdog` - File system event monitoring
- `aiofiles>=23.0.0` - Async file I/O

## Configuration

Create `src/v2/.env` with the following variables:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `RPS_PARENT_REPO` | Yes | - | Absolute path to parent repository |
| `RPS_CHILD_REPO` | Yes | - | Absolute path to child repository |
| `RPS_LIST_FILE` | Yes | - | Absolute path to the list file |
| `RPS_STATE_FILE` | No | `<child_repo>/.rps-v2-state.json` | Path to state file |
| `RPS_DEBOUNCE_SECONDS` | No | `0.00` | Debounce interval for duplicate events |
| `RPS_LOOP_SUPPRESS_SECONDS` | No | `0.20` | Suppression window to prevent sync loops |
| `RPS_LOG_LEVEL` | No | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `RPS_MAX_CONCURRENT_OPS` | No | `16` | Max concurrent I/O operations |

### Example `.env`

```
RPS_PARENT_REPO=/path/to/parent/repo
RPS_CHILD_REPO=/path/to/child/repo
RPS_LIST_FILE=/path/to/list.txt
RPS_DEBOUNCE_SECONDS=0.05
RPS_LOOP_SUPPRESS_SECONDS=0.25
RPS_LOG_LEVEL=INFO
RPS_MAX_CONCURRENT_OPS=16
```

### List File Format

The `list.txt` file contains absolute paths to files in the parent repository (one per line):

```
/path/to/parent/repo/file1.txt
/path/to/parent/repo/subdir/file2.txt
```

- Paths must be absolute
- Paths must exist and be regular files
- Paths must be within the parent repository
- Lines starting with `#` are ignored
- Empty lines are ignored

## Usage

```bash
cd src/v2
python3 rps_v2.py
```

The tool will:
1. Load configuration from `.env`
2. Run Phase 2 initialization (copy files from parent to child)
3. Start Phase 3 daemon (bidirectional sync)

Press `Ctrl+C` to stop the daemon gracefully.

## Sync Behavior

### Initialization (Phase 2)

- Reads `list.txt` for files to sync
- Copies each file from parent to child (preserving directory structure)
- Creates the state file (`.rps-v2-state.json`) with tracked files
- Skips ignored paths (`.git`, `.idea`)

### Daemon Runtime (Phase 3)

| Event | Source | Action |
|-------|--------|--------|
| File created | Child | Auto-track and sync to parent |
| File created | Parent | **Ignored** |
| File modified | Parent/Child | Sync to counterpart |
| File deleted | Parent/Child | Delete counterpart, untrack |
| File moved | Parent/Child | Delete source, copy to destination |

### Ignored Paths

The following are always ignored:
- `.git/` directory
- `.idea/` directory
- `.rps-tmp` temporary files (created during atomic writes)
- `.rps-v2-state.json` state file

## State File

The state file (`.rps-v2-state.json`) tracks:
- Parent and child repository paths
- List file path
- All tracked relative paths (from `list.txt` + child-origin files)

Example:
```json
{
  "parent_repo": "/path/to/parent",
  "child_repo": "/path/to/child",
  "list_file": "/path/to/list.txt",
  "tracked_relpaths": [
    "file1.txt",
    "subdir/file2.txt",
    "child-created-file.txt"
  ]
}
```

## Safety Features

- **Path-level locking**: Prevents concurrent operations on the same file
- **Atomic writes**: Temp file + atomic replace prevents corruption
- **fsync**: Parent directory synced after file operations for durability
- **Retry with backoff**: Failed operations retry with exponential delay
- **Graceful shutdown**: Proper cleanup on Ctrl+C

## Development

### Running Tests

```bash
python3 -m pytest tests/
```

### Debug Mode

Set `RPS_LOG_LEVEL=DEBUG` for verbose output:
```
RPS_LOG_LEVEL=DEBUG python3 rps_v2.py
```

## License

MIT