---
name: context-router-initializer
description: Use this skill to initialize project context documentation by adapting the generic context-router.md template in the ROOT and generating domain README documentation inside project-context/ for the user's specific project.
---

# CONTEXT ROUTER INITIALIZATION SKILL

You have been triggered to adapt the generic `context-router.md` template located in the project ROOT into a fully functional, project-specific behavioral rulebook.

Follow these steps strictly in order:

## Step 1: Analyze the Project Context
Before modifying the file, you must understand what this project is.
1. Read `README.md`, `package.json` (or equivalent dependency file), and scan the root directory.
2. Identify the core product vision, target audience, and main technology stack.
3. Identify 2 to 4 primary Business Entities/Domains (e.g., Users, Products, Tasks, Auth, Cart).

## Step 2: Update Project Info & Rules
Open `context-router.md` in the ROOT and replace the placeholders:
1. "Project Description": Replace `[Insert brief description...]` with a concise summary of the app's purpose and tech stack.
2. "Project Specific Rule": Replace `[PROJECT SPECIFIC RULE]` with 1-2 critical, non-negotiable constraints based on your project analysis (e.g., "All state mutations must use Redux", "Never use local storage for sensitive data"). If unsure, write a generic best-practice rule for the detected stack and ask the user to refine it later.
3. "PRD Path": Locate the project's PRD (e.g., `PRD.md`). Replace `[Insert path to your PRD...]` with the actual path.

## Step 3: Define Core Business Domains
Transform the generic `[Domain X Name]` sections into actual routes:
1. Replace the placeholders with the core domains you identified in Step 1.
2. Write a brief 1-sentence description of the business logic each domain governs.
3. Assign a valid directory path for each (e.g., `project-context/domains/users/`).
4. If these directories do not exist in the file system, CREATE them now.

## Step 4: Populate Domain Documentation
For each domain directory created in Step 3, generate a `README.md` using the template at `templates/domain-readme-template.md` (relative to this skill directory).
1. Copy the template structure for each domain.
2. Replace all `[...]` placeholders with project-specific content derived from your Step 1 analysis:
   - Domain Name: the actual domain name (e.g., "Tasks", "Users", "Auth").
   - Purpose: a concise explanation of what the domain owns and why it exists.
   - Core Concepts: list the key entities, states, or workflows the domain manages based on your codebase scan.
   - Invariants: write 1-3 real non-negotiable rules you observed or inferred for this domain.
   - Domain-Specific Constraints: add any data format, API boundary, or validation rules relevant to this domain.
3. Keep each README short and factual. Avoid speculative content; only document what you can confirm from the codebase.
4. If a `README.md` already exists in a domain directory, do NOT overwrite it.

Also ensure the `project-context/config/` directory exists. If `project-context/config/files_tree.md` does not exist, create it with a placeholder heading `# Project File Tree` so the path referenced by the router is valid.

## Step 5: Final Cleanup & Validation
1. Remove any remaining `[...]` placeholders from `context-router.md`.
2. Ensure there is absolutely NO "bold formatting" anywhere in `context-router.md`.
3. Verify every `Directory Path` in `context-router.md` has a matching directory with a `README.md` on disk.
4. Save all files.

## Step 6: Completion
Report back to the user with a brief summary of:
- The domains identified and initialized.
- The domain READMEs created (list file paths).
- Ask if they want to add any specific `Mandatory Execution Rules` or refine domain documentation.