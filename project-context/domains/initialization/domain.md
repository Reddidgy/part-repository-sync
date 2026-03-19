# Initialization Domain

Core responsibility: Initial workspace setup from list.txt and daemon startup sequence.

## Behavioral Rules

### Phase 1: Configuration Loading
- Environment variables are loaded from `.env` file located alongside `rps_v2.py`
- Required variables: RPS_PARENT_REPO, RPS_CHILD_REPO, RPS_LIST_FILE
- Optional variables: RPS_STATE_FILE, RPS_DEBOUNCE_SECONDS, RPS_LOOP_SUPPRESS_SECONDS, RPS_LOG_LEVEL, RPS_MAX_CONCURRENT_OPS
- Default state file location: CHILD_REPO/.rps-v2-state.json

### Phase 2: Workspace Initialization
- list.txt must contain absolute file paths from PARENT_REPO
- Non-absolute paths are skipped with warning
- Non-existent paths are skipped with warning
- Non-file paths (directories) are skipped with warning
- Paths outside PARENT_REPO are skipped with warning
- Ignored metadata paths (.git, .idea, etc.) are skipped
- Valid files are hard-linked from parent to child using os.link (same inode, no data duplication)
- Parent and child repos must be on the same filesystem (validated at startup)
- Directory structure is created in child as needed
- Initial tracked relative paths are written to state file
- If no valid files found, initialization completes with warning but daemon still starts

### Phase 3: Daemon Startup
- If Phase 2 succeeds, daemon starts automatically in the same process
- Watchdog observers are registered for both parent and child repos (recursive=True)
- Existing state file is loaded to restore tracked_relpaths
- Daemon runs until KeyboardInterrupt (Ctrl+C)

### Error Handling
- If parent repo doesn't exist or isn't a directory: initialization fails, daemon doesn't start
- If list.txt doesn't exist: initialization fails, daemon doesn't start
- If state file cannot be written: initialization fails, daemon doesn't start
- Permission errors during copy are logged but don't fail the entire initialization

## Required Elements

- AppConfig: Data class holding all configuration values
- parse_list_file(): Validates and extracts relative paths from list.txt
- phase2_initialize(): Executes the file copying and state file creation
- phase3_run_daemon(): Starts the watchdog observers and runs the sync loop

## State File Location

Default: CHILD_REPO/.rps-v2-state.json
Override: RPS_STATE_FILE environment variable