# context-router.md Purpose

- context-router.md is the Behavioral Rulebook and Architectural Compass for all AI agents (Developers, PMs, QA, Designers) working on this project.
- IMPLEMENTATION IS THE MAP, ROUTER IS THE COMPASS: Use the files_tree.md to find WHERE files are. Use this context-router exclusively to understand WHY the architecture exists, HOW logical domains interact, and the strict rules you must follow.
- TRIGGER RULE: Whenever you work on a specific feature or entity, you MUST consult its corresponding domain directory in this router to understand its business logic and constraints BEFORE making decisions, and completing the task.
- We don't need any other context, history, memory. We're starting from scratch!
- DO NOT add routes for individual UI components or minor workflows. ONLY add new routes when introducing a distinct new Business Entity or Domain.

# Mandatory Execution Rules

- Synchronization uses hard links (os.link) for zero-copy file sharing between repos.
- Parent and child repos must be on the same filesystem.
- v2 in `src/v2` is the current implementation.
- `.git` and `.idea` directories are excluded from synchronization.
- Defensive loop suppression and debouncing must be applied in sync operations.
- Load Selectively: Open ONLY the specific documentation directories strictly required for your task/role. Do not load the entire project context.
- UPDATE TRIGGER (CRITICAL): If your task changes the fundamental business logic, data structure, or rules of a domain, you MUST update the corresponding domain documentation in project-context/ to reflect this new reality.
- Avoid files more than 500 strings in size for better performance and reliability.

# Project context map (Routes)

## Product Requirements Document (PRD) & Vision
The absolute source of truth for the product vision. It explains WHAT we are building, WHO we are working for, and the core problems we solve.
ALWAYS read this if your task involves planning new features, writing documentation, or understanding the product's core value proposition.
File Path: PRD.md

## Project description
Part Repository Sync creates a synchronized, isolated CHILD_REPO for selected files from a PARENT_REPO. This keeps a focused workspace while preserving near-real-time synchronization across macOS and Windows. Built with Python + watchdog for file system monitoring.

# Core Business Domains (Behavioral Rules)
ALWAYS read the corresponding domain directory before proceeding with the task related to it. Use these to understand the required elements and business logic.

## Synchronization Domain
Rules for bidirectional file synchronization between PARENT_REPO and CHILD_REPO.
- Child-to-Parent: Creates and modifications in CHILD_REPO immediately sync to PARENT_REPO and add paths to state tracking.
- Parent-to-Child: Modifications in PARENT_REPO only sync to CHILD_REPO if the path is tracked in state.json.
- New files in PARENT_REPO are NOT automatically synced to CHILD_REPO.
- list.txt is init-only and is not modified during daemon runtime.
Directory Path: project-context/domains/synchronization/

## Initialization Domain
Rules for initial workspace setup and daemon startup.
- Phase 1: list.txt contains absolute file paths from PARENT_REPO.
- Phase 2: Files from list.txt are hard-linked from parent to child; initial tracked relative paths are written to state file.
- Phase 3: If init succeeds, daemon starts automatically in the same run.
Directory Path: project-context/domains/initialization/

## Configuration Domain
Rules for environment-based application configuration.
- Configuration loaded from .env file alongside rps_v2.py.
- Required: RPS_PARENT_REPO, RPS_CHILD_REPO, RPS_LIST_FILE.
- Optional: RPS_STATE_FILE, RPS_DEBOUNCE_SECONDS, RPS_LOOP_SUPPRESS_SECONDS, RPS_LOG_LEVEL, RPS_MAX_CONCURRENT_OPS.
Directory Path: project-context/domains/configuration/

## AI Skills and Agents
Available tools and automated skills for the AI agent (e.g., setup scripts, actualizers).
Directory Path: .agents/skills/

# Rules for this file (context-router.md)

- Never use bold formatting in this file.
- Keep this file clear and concise.
- Never add granular feature-level routes to this file. Rely on files_tree.md for detailed routing.
- For proper update of this file you MUST ALWAYS use .agents/skills/context-router-actualizer/SKILL.md