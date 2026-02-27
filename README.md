# v2 Architecture (Copy + Watchdog)

This folder contains the v2 implementation for isolated repository synchronization.

## What it does

- Phase 2 (`init`): copies files from the parent repository into the child repository based on an absolute `list.txt`.
- Phase 3 (`daemon`): runs a bidirectional watchdog daemon that mirrors file changes in both directions.
- Dynamically tracks newly created files from the child repository in `state.json` and syncs them to parent.

## Safety and behavior

- Uses `pathlib` for all path operations.
- Ignores `.git` and `.idea` for initialization and active sync.
- Handles `created`, `modified`, `deleted`, and `moved` events.
- Includes loop prevention (`RPS_LOOP_SUPPRESS_SECONDS`) and event debouncing (`RPS_DEBOUNCE_SECONDS`).
- Persists sync metadata to `.rps-v2-state.json` in the child repo by default.
- Uses real file-copy synchronization only (no hard links / no symbolic links).

## Install dependency

```bash
python3 -m pip install -r src/v2/requirements.txt
```

## Configure environment

1. Create `src/v2/.env`.
2. Set real absolute paths for `RPS_PARENT_REPO`, `RPS_CHILD_REPO`, and `RPS_LIST_FILE`.
3. Keep `src/v2/.env` in the same directory as `rps_v2.py`.

## Run

```bash
cd src/v2
python3 rps_v2.py
```

Execution flow:
- Validates required variables from `src/v2/.env`.
- Runs Phase 2 initialization once.
- If initialization succeeds, automatically starts the Phase 3 daemon.

Runtime sync rules:
- `list.txt` is used only during initialization.
- During daemon runtime, only `state.json` is updated for newly tracked child-origin files.
- File creation in parent is ignored.
