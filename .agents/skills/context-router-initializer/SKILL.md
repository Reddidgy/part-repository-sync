---
name: context-router-initializer
description: Use this skill to initialize project context documentation by creating context-router.md and the project-context/ source-of-truth document set for any repository type.
---

# Goal
Create and initialize a consistent documentation foundation centered on context-router.md for any project type (full-stack app, backend-only, frontend-only, pipeline/data repo, infra/ansible repo).

# When to use
Use this skill when a repository does not yet have standardized project-context docs, or when older docs must be migrated to the context-router structure.

# Instructions
1. You MUST dive into the project, codebase and documentation (if exists)
2. Copy ./examples/context-router-example/context-router.md to the root of the repo with the name context-router.md
3. Detect repository shape and type
- Inspect top-level directories and key files to identify applicable areas:
  - Product/app docs
  - Architecture/docs
  - API/docs
  - Infra/deployment docs
- Inspect proper documentation files if they exist and gather the information from files (such as README.md, etc.)
- Keep one unified structure regardless of project type. If an area is not applicable, keep the section and mark as N/A.

4. Ensure canonical folder structure exists
- Create (if missing):
  - project-context/product/
  - project-context/architecture/
  - project-context/api/
  - project-context/security/
- Create base files if missing:
  - project-context/product/application-overview.md
  - project-context/product/implemented-features.md
  - project-context/architecture/technology-stack.md
  - project-context/architecture/project-structure.md
  - project-context/architecture/ui-objects.md
  - project-context/api/api-specification.md

5. Update and adapt context-router.md in the root of the repository to the project context
- Make context-router.md the entry point and source of truth pointer document of the project context.
- Enforce this exact high-level section order:
  1) context-router Purpose
  2) How to use this router
  3) Role and mission
  4) Mandatory constraints
  5) Project context map
  6) Response output format
  7) Current goal
  8) Assignee role - leave without any changes
- Keep wording concise and instruction-first.

6. Populate the project context map (routes)
- Always include these entries and paths:
  - Product overview and goals -> project-context/product/application-overview.md
  - Feature status -> project-context/product/implemented-features.md
  - Technology stack -> project-context/architecture/technology-stack.md
  - Repository layout -> project-context/architecture/project-structure.md
  - Frontend UI objects -> project-context/architecture/ui-objects.md
  - Backend API contract -> project-context/api/api-specification.md
- If a section does not apply to the repo type, keep the map entry and mark target file content as N/A with short reason.
- YOU MUST Use the same format as inside the example context-router.md

7. Migrate from legacy docs when present
- Preserve useful constraints and architecture rules.
- Delete only explicitly deprecated bootstrap files after migration is complete.

8. Fill base files with minimal useful content
- application-overview.md: mission, target users, value, MVP scope.
- implemented-features.md: shipped features and current status.
- technology-stack.md: runtime, framework, storage, tooling.
- project-structure.md: top-level tree and ownership boundaries.
- ui-objects.md: screens/components, or N/A if no UI.
- api-specification.md: endpoints/contracts, or N/A if no API.
- security.md: security approach, or N/A if no security considerations.
- If any specific point or information is missing to fill out the documentation, you MUST leave the marker: [REQUIRES FILLING: no data in the project]

9. Verify
- Confirm context-router.md exists and references only valid paths.
- Confirm all mapped files exist.
- Confirm content has no tables and no bold formatting in context-router.md.
- Confirm instructions are clear for future routing.

# Required context-router.md baseline template
Use this baseline and adapt only the Current goal section to the active task:

You can use .agents/skills/context-router-initializer/examples/context-router.md for refference, but ensure the final context-router.md is related to the actual project!

# Constraints
- Do not fail if some source docs are missing; initialize with TBD, N/A, or the [REQUIRES FILLING: no data in the project] marker.
- If any point lacks the data necessary to be filled, leave the marker [REQUIRES FILLING: no data in the project].
- Keep context-router.md concise and deterministic.
- Do not introduce project-specific assumptions unless verified from repository files.

If user doesn't have any code we must just provide proper structure and instructions in context-router.md to fill it later.

`context-router.md` must be in root of the repository!