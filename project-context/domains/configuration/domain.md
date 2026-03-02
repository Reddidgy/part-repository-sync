# Configuration Domain

Core responsibility: Environment-based application configuration and runtime parameters.

## Behavioral Rules

### Configuration Source
- Configuration is loaded from `.env` file located in the same directory as `rps_v2.py`
- The `.env` file uses standard KEY=VALUE format
- Comments (lines starting with #) are ignored
- Empty lines are ignored
- Values can be quoted with single or double quotes (stripped during parsing)

### Required Environment Variables
- RPS_PARENT_REPO: Absolute path to the parent repository (source of truth)
- RPS_CHILD_REPO: Absolute path to the child repository (focused workspace)
- RPS_LIST_FILE: Absolute path to the list.txt file containing initial files to sync

### Optional Environment Variables
- RPS_STATE_FILE: Override default state file location (default: CHILD_REPO/.rps-v2-state.json)
- RPS_DEBOUNCE_SECONDS: Debounce interval for duplicate events (default: 0.00)
- RPS_LOOP_SUPPRESS_SECONDS: Loop suppression duration after sync operations (default: 0.20)
- RPS_LOG_LEVEL: Logging verbosity - DEBUG, INFO, WARNING, ERROR (default: INFO)
- RPS_MAX_CONCURRENT_OPS: Maximum concurrent I/O operations (default: 16)

### Path Normalization
- All paths are resolved to absolute, normalized paths
- Symlinks are resolved to their real targets
- Path comparison always uses normalized forms

### Error Handling
- Missing .env file raises FileNotFoundError
- Missing required variable raises ValueError with clear message
- Invalid numeric values raise ValueError

## Required Elements

- load_env_file(): Parses .env file into dictionary
- require_env(): Extracts required variable or raises ValueError
- load_config(): Assembles AppConfig from environment variables
- AppConfig: Data class containing all configuration values

## Security Considerations

- .env file should be excluded from version control (listed in .gitignore)
- No secrets should be committed to the repository
- .env.example should document required and optional variables without actual values