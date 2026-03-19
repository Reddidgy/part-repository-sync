# RPS-12: Developer Experience (DX) Framework and Service Transformation

## Executive Summary

**Strategic Imperative:** Transform the Part Repository Sync (RPS) tool from a configuration-heavy script into a professional, developer-centric service that provides zero-config onboarding, intelligent defaults, and seamless integration into modern development workflows.

**Vision Statement:** Every developer should be able to start using RPS within 30 seconds of installation, with zero manual configuration for standard use cases, clear actionable feedback for any issues, and full support for both interactive and headless/CI environments.

**Current State:** RPS is a functional synchronization engine requiring manual `.env` configuration, absolute paths in `list.txt`, and implicit knowledge of the three-phase startup sequence. Error messages are developer-centric but not actionable for end users.

**Target State:** A polished CLI tool with auto-detection capabilities, cross-platform installation, graceful failure handling, preview mode, and comprehensive CI integration support.

---

## Part I: Current State Analysis

### 1.1 Existing Architecture Assessment

#### Strengths (Preserve These)
| Aspect | Implementation | Value |
|--------|----------------|-------|
| Async I/O Engine | `AsyncWorkerPool` with semaphore-based concurrency | Non-blocking, high-performance file operations |
| Atomic Writes | Temp file pattern with `os.replace()` | Data integrity, crash safety |
| Loop Prevention | Debounce + suppression with monotonic time | Prevents sync feedback loops |
| State Tracking | JSON-based `tracked_relpaths` set | Clear sync boundaries |
| Pattern Matching | `.rpsignore` with gitignore-style syntax | Flexible exclusion rules |

#### Current DX Pain Points
| Pain Point | Current Behavior | Impact on Developer |
|------------|------------------|---------------------|
| **Manual Configuration** | Requires `.env` file with 3+ required variables | High friction for first-time users |
| **Absolute Paths Only** | `list.txt` requires absolute paths | Non-portable, team collaboration issues |
| **No CLI Interface** | Single entry point with `--help` only | No control over operations |
| **Opaque Initialization** | Phases run implicitly | Hard to debug startup failures |
| **Generic Errors** | `ValueError: Missing required environment key: RPS_PARENT_REPO` | Not actionable, requires documentation lookup |
| **No Preview Mode** | Changes happen immediately | Risk of unintended modifications |
| **No Status Command** | No visibility into current state | Must check `.rps-v2-state.json` manually |
| **CI Unfriendly** | Requires `.env` file on disk | Extra setup for CI pipelines |

### 1.2 Gap Analysis Against Acceptance Criteria

| Acceptance Criteria | Current State | Gap Severity |
|---------------------|---------------|--------------|
| Zero-config onboarding | ❌ Requires manual `.env` and `list.txt` | **Critical** |
| Cross-platform installation | ❌ Manual script execution | **High** |
| Graceful partial failure handling | ⚠️ Basic retry logic exists | **Medium** |
| Actionable error messages | ❌ Generic exceptions | **High** |
| Preview/dry-run mode | ❌ Not implemented | **High** |
| Configuration validation | ⚠️ Late validation during sync | **Medium** |
| CI/headless support | ❌ Requires `.env` file | **High** |

---

## Part II: Target Architecture

### 2.1 Service Layer Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Developer Interface                         │
├─────────────────────────────────────────────────────────────────────┤
│  CLI (rps)          │  Python API        │  CI Integration          │
│  - rps init         │  - RpsClient       │  - GitHub Actions        │
│  - rps start        │  - programmatic    │  - GitLab CI             │
│  - rps status       │    control         │  - Jenkins               │
│  - rps preview      │                    │                          │
│  - rps validate     │                    │                          │
├─────────────────────────────────────────────────────────────────────┤
│                        Service Layer (NEW)                          │
├─────────────────────────────────────────────────────────────────────┤
│  ConfigManager      │  ValidationEngine  │  StatusReporter          │
│  - auto-detect      │  - pre-flight      │  - health checks         │
│  - merge layers     │  - schema check    │  - sync metrics          │
│  - normalize        │  - path validate   │  - conflict detect       │
├─────────────────────────────────────────────────────────────────────┤
│                     Core Engine (EXISTING)                          │
├─────────────────────────────────────────────────────────────────────┤
│  SyncManager        │  AsyncWorkerPool   │  RpsIgnoreMatcher        │
│  SyncState          │  RepositoryHandler │  FileSystemMonitor       │
└─────────────────────────────────────────────────────────────────────┘
```

### 2.2 Configuration Hierarchy

The new configuration system uses a layered approach with clear precedence:

```
Layer 1 (Lowest):  Built-in Defaults
Layer 2:           Project Config (.rps/config.yml)
Layer 3:           Environment Variables (RPS_*)
Layer 4:           CLI Flags (--parent, --child, etc.)
Layer 5 (Highest): Runtime Overrides (API calls)
```

**Resolution Rule:** Higher layers override lower layers. Missing values cascade down.

### 2.3 Directory Structure for `.rps/`

```
.rps/
├── config.yml           # Project-level configuration (version-controlled)
├── state.json           # Runtime state (gitignored)
├── list.txt             # Relative paths to sync (version-controlled)
├── ignore               # Patterns to exclude from child-to-parent (optional)
└── logs/
    └── sync.log         # Rotating log file (gitignored)
```

---

## Part III: Implementation Specifications

### 3.1 CLI Interface Design

#### Command Structure

```
rps <command> [options]

Commands:
  init        Initialize RPS in the current repository
  start       Start the sync daemon
  stop        Stop the sync daemon (if running as background process)
  status      Show current sync status and tracked files
  preview     Show what changes would occur without executing
  validate    Validate configuration and list file
  add         Add files to the tracked list
  remove      Remove files from the tracked list
  version     Show version information
  help        Show help for a command
```

#### `rps init` - Zero-Config Onboarding

**Purpose:** Automatically detect project boundaries and create initial configuration.

**Behavior:**
1. Detect git repository root (search upward for `.git/`)
2. Prompt for child workspace location (default: `./workspace` or `./.rps/workspace`)
3. Scan for common file patterns to suggest initial `list.txt`:
   - Source files: `src/**/*.py`, `src/**/*.js`, `src/**/*.ts`
   - Configuration: `*.json`, `*.yaml`, `*.toml` (excluding lock files)
   - Documentation: `README.md`, `docs/**/*.md`
4. Create `.rps/` directory with:
   - `config.yml` (with detected paths normalized to relative)
   - `list.txt` (with suggested files, relative paths)
   - `.gitignore` entries (auto-add `.rps/state.json`, `.rps/logs/`)
5. Validate the configuration
6. Offer to start the daemon immediately

**Options:**
```
rps init [options]

Options:
  --parent <path>       Parent repository path (default: auto-detect git root)
  --child <path>        Child workspace path (default: .rps/workspace)
  --no-scan             Skip automatic file scanning
  --ci                  Non-interactive mode for CI (use defaults)
  --force               Overwrite existing configuration
```

**Example Output:**
```
$ rps init

🔍 Detecting project structure...
   Found git repository: /Users/dev/my-project
   Detected source files: 47 Python files

📝 Configuration Summary:
   Parent: /Users/dev/my-project (detected)
   Child:  /Users/dev/my-project/.rps/workspace

📋 Suggested files to sync (47 files):
   src/
   ├── __init__.py
   ├── main.py
   ├── config.py
   └── utils/
       ├── __init__.py
       └── helpers.py
   tests/
   ├── test_main.py
   └── test_config.py

   Configuration saved to .rps/config.yml
   Tracked files list saved to .rps/list.txt

✅ RPS initialized successfully!
   Run 'rps start' to begin synchronization.
```

#### `rps start` - Daemon Launch

**Purpose:** Start synchronization with full validation and status feedback.

**Behavior:**
1. Load configuration from all layers
2. Validate all paths and settings
3. Perform Phase 2 initialization (copy files, create state)
4. Start watchdog observers
5. Display status summary

**Options:**
```
rps start [options]

Options:
  --parent <path>       Override parent repository path
  --child <path>        Override child workspace path
  --list <path>         Override list file path
  --foreground          Run in foreground (default: background)
  --dry-run             Preview mode - show what would happen
  --log-level <level>   Set logging verbosity (DEBUG, INFO, WARNING, ERROR)
  --env-file <path>     Load environment from specific file
```

**Example Output:**
```
$ rps start

✓ Configuration validated
✓ 47 files ready for synchronization
✓ Child workspace initialized

🚀 RPS daemon started (PID: 12345)
   Parent: /Users/dev/my-project
   Child:  /Users/dev/my-project/.rps/workspace
   Mode:   Background
   
   Logs: .rps/logs/sync.log
   
   Run 'rps status' to check synchronization state.
   Run 'rps stop' to stop the daemon.
```

#### `rps status` - State Visibility

**Purpose:** Provide clear visibility into sync state and potential issues.

**Output Fields:**
```
$ rps status

RPS Status: ● Running (PID: 12345)

Configuration:
   Parent:      /Users/dev/my-project
   Child:       /Users/dev/my-project/.rps/workspace
   Config file: .rps/config.yml
   State file:  .rps/state.json

Synchronization:
   Tracked files:    47
   Synced today:     23 operations
   Last sync:        2 minutes ago
   Pending ops:      0
   
   Ignored patterns: 5 (from .rps/ignore)
   
Health:
   ✓ Parent repository accessible
   ✓ Child workspace accessible
   ✓ No pending retries
   ✓ No conflicts detected
```

#### `rps preview` - Dry-Run Mode

**Purpose:** Show exactly what changes would occur without executing them.

**Behavior:**
1. Load configuration
2. Simulate initialization (list files that would be copied)
3. For running daemon: show pending operations
4. For init preview: show file tree that would be created

**Options:**
```
rps preview [options]

Options:
  --init                Preview initialization (files to be copied)
  --sync                Preview pending sync operations
  --format <format>     Output format: tree, json, summary (default: tree)
```

**Example Output:**
```
$ rps preview --init

📋 Preview: Initialization

Files to be copied (47 total):
   
   src/
   ├── __init__.py          [CREATE]
   ├── main.py              [CREATE]
   ├── config.py            [CREATE]
   └── utils/
       ├── __init__.py      [CREATE]
       └── helpers.py       [CREATE]

Target: /Users/dev/my-project/.rps/workspace/

⚠️  Warning: 3 files already exist in child workspace:
   - src/__init__.py (will be overwritten)
   - src/config.py (will be overwritten)
   - src/utils/__init__.py (will be overwritten)

💡 Run 'rps start' to apply these changes.
```

#### `rps validate` - Configuration Validation

**Purpose:** Catch configuration errors before they cause silent failures.

**Checks:**
1. Configuration file syntax (YAML valid)
2. All required fields present
3. Path existence and accessibility
4. `list.txt` file validity
5. `.rpsignore` pattern validity
6. Permission checks (read/write access)

**Example Output:**
```
$ rps validate

✓ Configuration syntax valid
✓ All required fields present
✓ Parent repository exists and is accessible
✓ Child workspace exists and is writable
✓ List file contains 47 valid paths
✓ Ignore patterns are valid (5 patterns)

✅ Configuration is valid and ready for use.
```

**Error Example:**
```
$ rps validate

✗ Configuration has errors:

   [ERROR] parent path does not exist
           Config: .rps/config.yml
           Value:  /nonexistent/path
           Fix:    Update 'parent' in config.yml or use --parent flag
   
   [ERROR] invalid pattern in .rps/ignore at line 12
           Pattern: **/[*.py
           Reason:  Unclosed character class
           Fix:     Escape the bracket: **/\[*.py
   
   [WARNING] 3 paths in list.txt don't exist in parent
           - src/deprecated.py
           - config/old-settings.json
           - tests/test_removed.py
           These will be skipped during initialization.

❌ Validation failed with 2 errors. Fix the issues above before starting.
```

### 3.2 Zero-Config Onboarding Strategy

#### Detection Algorithm

```python
def detect_project_root(start_path: Path) -> Optional[Path]:
    """
    Search upward from start_path for project root indicators.
    
    Priority order:
    1. .git/ directory (git repository)
    2. .hg/ directory (mercurial repository)
    3. pyproject.toml (Python project)
    4. package.json (Node.js project)
    5. Cargo.toml (Rust project)
    6. go.mod (Go module)
    """
    indicators = ['.git', '.hg', 'pyproject.toml', 'package.json', 'Cargo.toml', 'go.mod']
    
    current = start_path.resolve()
    while current != current.parent:
        for indicator in indicators:
            if (current / indicator).exists():
                return current
        current = current.parent
    
    return None
```

#### Intelligent File Suggestions

```python
DEFAULT_SUGGESTION_PATTERNS = {
    'python': [
        'src/**/*.py',
        'tests/**/*.py',
        'pyproject.toml',
        'setup.py',
        'setup.cfg',
        'requirements*.txt',
        '*.ini',
    ],
    'node': [
        'src/**/*.js',
        'src/**/*.ts',
        'package.json',
        'tsconfig.json',
        '.eslintrc.*',
        '.prettierrc.*',
    ],
    'rust': [
        'src/**/*.rs',
        'Cargo.toml',
        'Cargo.lock',
    ],
    'go': [
        '**/*.go',
        'go.mod',
        'go.sum',
    ],
}

def detect_project_type(root: Path) -> str:
    """Detect project type from root indicators."""
    if (root / 'pyproject.toml').exists() or (root / 'setup.py').exists():
        return 'python'
    if (root / 'package.json').exists():
        return 'node'
    if (root / 'Cargo.toml').exists():
        return 'rust'
    if (root / 'go.mod').exists():
        return 'go'
    return 'generic'
```

### 3.3 Error Handling and Messaging Standards

#### Error Message Template

All error messages MUST follow this format:

```
[SEVERITY] <brief description>
          Context: <where this occurred>
          Value:   <what value caused the issue>
          Reason:  <why this is a problem>
          Fix:     <actionable steps to resolve>
```

#### Error Categories and Examples

**Category 1: Configuration Errors**

```
[ERROR] Required configuration missing
        Context: .rps/config.yml
        Field:   parent
        Reason:  The 'parent' field is required for synchronization
        Fix:     Add 'parent: /path/to/repo' to .rps/config.yml
                 Or use: rps init --parent /path/to/repo
```

**Category 2: Path Errors**

```
[ERROR] Path not found
        Context: list.txt line 15
        Value:   /Users/dev/old-project/src/main.py
        Reason:  This path does not exist in the parent repository
        Fix:     Remove this line from list.txt
                 Or create the file in the parent repository
                 Or update the path to the correct location
```

**Category 3: Permission Errors**

```
[ERROR] Permission denied
        Context: Writing to child workspace
        Path:    /Users/dev/project/.rps/workspace/src/
        Reason:  Current user lacks write permission
        Fix:     Run: chmod u+w /Users/dev/project/.rps/workspace/
                 Or choose a different child location: rps start --child /tmp/workspace
```

**Category 4: Pattern Errors**

```
[ERROR] Invalid ignore pattern
        Context: .rps/ignore line 8
        Pattern: **/[*.py
        Reason:  Unclosed character class in glob pattern
        Fix:     Escape the bracket: **/\[*.py
                 Or use a simpler pattern: **/_*.py
```

**Category 5: Sync Conflicts**

```
[WARNING] File modified in both repositories
          Path:     src/config.py
          Parent:   Modified 2 minutes ago
          Child:    Modified 30 seconds ago
          Action:   Child version will sync to parent (child wins policy)
          Override: Use --prefer-parent to keep parent version
```

### 3.4 Graceful Failure Handling

#### Retry Strategy

The existing retry mechanism in `sync_engine.py` should be enhanced with:

```python
@dataclass
class RetryConfig:
    """Configuration for operation retry behavior."""
    max_retries: int = 6
    base_delay: float = 0.05  # 50ms
    max_delay: float = 1.0    # 1 second
    exponential_base: float = 2.0
    
    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay with exponential backoff and cap."""
        delay = self.base_delay * (self.exponential_base ** (attempt - 1))
        return min(delay, self.max_delay)
```

#### Failure Classification

| Failure Type | Behavior | User Message |
|--------------|----------|--------------|
| Transient (network, lock) | Retry with backoff | Warning with retry count |
| Permission denied | No retry | Error with permission fix |
| File not found | No retry | Warning (file may have been deleted) |
| Disk full | No retry | Error with disk space info |
| Path too long | No retry | Error with path length info |

#### Status Indicators

```python
class SyncHealth(Enum):
    """Health status for sync operations."""
    HEALTHY = "healthy"           # All operations successful
    DEGRADED = "degraded"         # Some retries in progress
    UNHEALTHY = "unhealthy"       # Persistent failures
    RECOVERING = "recovering"     # Previously unhealthy, now recovering
```

### 3.5 CI/Headless Support

#### Environment Variable Only Mode

All CLI options have corresponding environment variables:

| CLI Flag | Environment Variable |
|----------|---------------------|
| `--parent` | `RPS_PARENT_REPO` |
| `--child` | `RPS_CHILD_REPO` |
| `--list` | `RPS_LIST_FILE` |
| `--log-level` | `RPS_LOG_LEVEL` |
| `--ci` | `RPS_CI_MODE=true` |
| `--dry-run` | `RPS_DRY_RUN=true` |

#### CI Detection

```python
def is_ci_environment() -> bool:
    """Detect if running in a CI environment."""
    ci_indicators = [
        'CI',
        'CONTINUOUS_INTEGRATION',
        'GITHUB_ACTIONS',
        'GITLAB_CI',
        'TRAVIS',
        'CIRCLECI',
        'JENKINS_URL',
        'BUILD_URL',
    ]
    return any(os.getenv(ind) for ind in ci_indicators)
```

#### CI-Friendly Output

When `--ci` is set or CI environment detected:

1. All output is machine-parseable (JSON or structured text)
2. No interactive prompts
3. Exit codes follow standard conventions:
   - 0: Success
   - 1: Configuration error
   - 2: Runtime error
   - 3: Sync conflict
   - 4: Permission denied

**Example CI Output:**
```json
{
  "status": "success",
  "version": "2.0.0",
  "operation": "start",
  "files_synced": 47,
  "daemon_pid": 12345,
  "config": {
    "parent": "/repo/parent",
    "child": "/repo/child"
  }
}
```

#### GitHub Actions Integration

```yaml
# .github/workflows/sync.yml
name: RPS Sync Check

on: [push, pull_request]

jobs:
  sync-preview:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install RPS
        run: pip install rps
        
      - name: Validate Configuration
        run: rps validate --format json
        
      - name: Preview Sync
        run: rps preview --init --format json
        env:
          RPS_PARENT_REPO: ${{ github.workspace }}
          RPS_CHILD_REPO: /tmp/workspace
```

### 3.6 Configuration File Schema

#### YAML Configuration (`.rps/config.yml`)

```yaml
# RPS Configuration File
# Generated by: rps init
# Version: 2.0.0

# Parent repository (source of truth)
parent: ..

# Child workspace (focused workspace)
child: .rps/workspace

# Files to synchronize (relative paths from parent)
list_file: .rps/list.txt

# State file location (default: .rps/state.json)
state_file: .rps/state.json

# Sync behavior
sync:
  # Debounce interval for duplicate events (seconds)
  debounce: 0.0
  
  # Loop suppression duration (seconds)
  loop_suppress: 0.2
  
  # Maximum concurrent I/O operations
  max_concurrent_ops: 16

# Logging configuration
logging:
  level: INFO
  file: .rps/logs/sync.log
  max_size: 10MB
  retain: 5

# Ignore file location
ignore_file: .rps/ignore
```

---

## Part IV: Implementation Roadmap

### Phase 1: CLI Foundation (Week 1-2)

**Objectives:**
- Implement CLI framework with argument parsing
- Create `rps init` command with auto-detection
- Create `rps validate` command
- Create `rps version` command

**Deliverables:**
- [ ] `cli.py` module with command routing
- [ ] `config_manager.py` with layered configuration
- [ ] `validator.py` with pre-flight checks
- [ ] Updated `rps` entry point script

**Dependencies:**
- `click` or `argparse` for CLI framework
- `pyyaml` for configuration parsing

### Phase 2: Enhanced Operations (Week 3-4)

**Objectives:**
- Implement `rps start` with validation integration
- Implement `rps status` command
- Implement `rps preview` command
- Add structured error messages

**Deliverables:**
- [ ] `status_reporter.py` module
- [ ] `preview_engine.py` module
- [ ] Error message templates
- [ ] Integration with existing `sync_engine.py`

### Phase 3: CI Integration (Week 5-6)

**Objectives:**
- Add CI detection and output formatting
- Implement JSON output mode
- Create GitHub Actions example
- Add exit code standardization

**Deliverables:**
- [ ] `ci_output.py` module
- [ ] GitHub Actions workflow example
- [ ] GitLab CI example
- [ ] Jenkinsfile example

### Phase 4: Polish and Documentation (Week 7-8)

**Objectives:**
- Performance optimization
- Documentation completion
- User testing and feedback
- Release preparation

**Deliverables:**
- [ ] Performance benchmarks
- [ ] User guide documentation
- [ ] API reference
- [ ] Migration guide from v1

---

## Part V: Risk Assessment

### Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking existing configurations | High | Backward compatibility layer for `.env` files |
| Performance regression | Medium | Benchmark suite, lazy loading |
| Cross-platform path issues | Medium | Comprehensive path normalization, CI testing on Windows/macOS/Linux |
| Dependency conflicts | Low | Vendor critical dependencies, use standard library where possible |

### Adoption Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Learning curve for new CLI | Medium | Intuitive commands, comprehensive help text |
| Resistance to `.rps/` directory | Low | Allow configuration via `.env` as fallback |
| CI integration complexity | Low | Provide ready-to-use templates |

---

## Part VI: Success Metrics

### Quantitative Metrics

| Metric | Current | Target | Measurement |
|--------|---------|--------|-------------|
| Time to first sync | ~5 min (manual config) | <30 sec | User testing |
| Configuration errors | High (no validation) | <5% at init | Error telemetry |
| Support requests | N/A | Track after release | Issue tracker |
| CI adoption | 0% | 30% of users within 3 months | Usage analytics |

### Qualitative Metrics

- Developer satisfaction survey (target: 4.5/5)
- Time-to-resolution for support issues
- Net Promoter Score (NPS) from user feedback

---

## Next Strategic Imperative

**Immediate Action:** Begin Phase 1 implementation by creating the CLI foundation module. Focus on `rps init` as the primary onboarding experience, ensuring zero-config detection works reliably across Python, Node.js, Rust, and Go project types. Establish backward compatibility with existing `.env` configurations to prevent disruption for current users.

**Key Decision Point:** Choose CLI framework (`click` vs `argparse`) based on:
- `click`: Richer features, better help text, widely adopted
- `argparse`: Standard library, no dependencies, sufficient for our needs

**Recommendation:** Use `argparse` to minimize dependencies, with custom help formatting for the polished CLI experience.