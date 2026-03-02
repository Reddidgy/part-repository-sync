---
name: context-router-initializer
description: Use this skill to initialize project context documentation by adapting the generic context-router.md template in the ROOT to the user's specific project.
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
4. "Action": If these directories do not exist in the file system, CREATE them now. They can be empty for now, but the folders must exist so the router links are valid.

## Step 4: Final Cleanup & Validation
1. Remove any remaining `[...]` placeholders.
2. Ensure there is absolutely NO "bold formatting" anywhere in `context-router.md`.
3. Save the file.

## Step 5: Completion
Report back to the user with a brief summary of the domains you identified and initialized. Ask them if they want to add any specific `Mandatory Execution Rules` right now.