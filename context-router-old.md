# ISOLATED WORKSPACE SYSTEM (v2 Architecture - Implemented)

## PURPOSE
Creates a synchronized, isolated CHILD_REPO for selected files from a PARENT_REPO. This keeps a focused workspace while preserving near-real-time synchronization across macOS and Windows.

## CURRENT STATUS
- v1 hardlink approach is deprecated.
- v2 is implemented in `src/v2` using Python + watchdog.
- Synchronization uses real file copying only (no hard links, no symlinks).

## IMPLEMENTATION LOCATION
- Entrypoint: `src/v2/rps_v2.py`
- Sync engine: `src/v2/sync_engine.py`
- Runtime config: `src/v2/.env`
- Runtime tracking: `src/v2/state.json` (or configured `RPS_STATE_FILE`)
- Init input: `src/v2/list.txt`

## PHASES
### Phase 1: Target List
- `list.txt` contains absolute file paths from PARENT_REPO.

### Phase 2: Initialization
- `python3 rps_v2.py` starts by running init.
- Files from `list.txt` are physically copied from parent to child.
- Initial tracked relative paths are written to state file.

### Phase 3: Continuous Sync (Daemon)
- If init succeeds, daemon starts automatically in the same run.
- Watchdog monitors both repositories.
- `.git` and `.idea` are excluded.
- Defensive loop suppression and debouncing are applied.

## RUNTIME SYNC RULES
- If a user creates a file in CHILD_REPO:
  - create same file in PARENT_REPO immediately
  - add the path to `state.json` immediately
- If a user creates a file in PARENT_REPO:
  - do nothing
- If a user modifies a file in CHILD_REPO:
  - update same file in PARENT_REPO immediately
- If a user modifies a file in PARENT_REPO and path is tracked in `state.json`:
  - update same file in CHILD_REPO immediately
- `list.txt` is init-only and is not modified during daemon runtime.

## RUN
- `cd src/v2`
- `python3 rps_v2.py`

## RULES FOR THIS FILE
- Never use bold formatting in this file.
- Keep this file clear and concise.
- Never add granular feature-level routes to this file. Rely on `files_tree.md` for detailed routing.
