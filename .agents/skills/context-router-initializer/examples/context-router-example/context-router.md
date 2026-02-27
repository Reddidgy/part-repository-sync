# context-router.md Purpose

- context-router.md is the top-level index for project documentation(project-context/).
- CODE IS THE SOURCE OF TRUTH. Do not rely on documentation for component logic, function signatures, or line-by-line implementations. Always read the code in codebase to understand how things work.
- Documentation exists solely to answer "Where is it?" and "Why was this architecture chosen?".
- You MUST use project-context/config/files_tree.md as your primary map to find specific features, components, or any other files
- We don't need any other context, history, memory. We're starting from scratch!
- DO NOT add new routes to this file for individual features, UI components, or minor workflows. Only update this file if a massive, top-level architectural domain changes.

# Mandatory constraints
- You must remember that userdirectory is the directory using by user via File System Access API. App directory is AIBAN root directory of the application

# Assignee role

{{the_most_relevant_role_for_current_task}}

# How to use this router

1. name means a file or directory path relative to the project root.
2. Open only the document(s) needed for the task to conserve context window tokens.
3. Always check actual source code first. Use docs only for high-level context.

# Project context map (routes)

## Project description
{{YOUR PROJECT DESCRIPTION}}

## Dynamic File Tree (Primary Navigation)
Always actualized list of all repository files. Use this FIRST to find specific features, components, or UI objects instead of looking for explicit routes. You never don't need to update this file manually it's updating automatically!
Path: project-context/config/files_tree.md

## Product Vision and Scope
Core product mission, target users, value proposition, competitive advantages, and overall feature status. Look in the product folder for specific business rules.
Directory Path: project-context/product/
Core File: project-context/product/application-overview.md

## Core Architecture and Guidelines
High-level system design, technology stack, directory structure, data models, and the "why" behind the code. (Note: Detailed implementation lives in the source code).
Directory Path: project-context/architecture/

## 6. AI Skills and Agents
Available tools and automated skills for the AI agent (e.g., obfuscation, setup scripts).
Directory Path: .agents/skills/

# Current goal

Current task: {{ your_current_task_to_ai_agent }}

# Rules for this file (context-router.md)

- Never use bold formatting in this file.
- Keep this file clear and concise.
- Never add granular feature-level routes to this file. Rely on files_tree.md for detailed routing.
- For proper update of this file you MUST ALWAYS use .agents/skills/context-router-actualizer/SKILL.md