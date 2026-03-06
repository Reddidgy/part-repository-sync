# context-router.md Purpose

- context-router.md is the Behavioral Rulebook and Architectural Compass for all AI agents (Developers, PMs, QA, Designers) working on this project.
- IMPLEMENTATION IS THE MAP, ROUTER IS THE COMPASS: Use the files_tree.md to find WHERE files are. Use this context-router exclusively to understand WHY the architecture exists, HOW logical domains interact, and the strict rules you must follow.
- TRIGGER RULE: Whenever you work on a specific feature or entity, you MUST consult its corresponding domain directory in this router to understand its business logic and constraints BEFORE making decisions, and completing the task.
- We don't need any other context, history, memory. We're starting from scratch!
- DO NOT add routes for individual UI components or minor workflows. ONLY add new routes when introducing a distinct new Business Entity or Domain.

# Mandatory Execution Rules

- [PROJECT SPECIFIC RULE]: Add your absolute, non-negotiable project constraints here (e.g., "Always use UTC for dates", "Never mutate global state directly", "Data must be stored locally").
- Load Selectively: Open ONLY the specific documentation directories strictly required for your task/role. Do not load the entire project context.
- UPDATE TRIGGER (CRITICAL): If your task changes the fundamental business logic, data structure, or rules of a domain (e.g., adding a new mandatory field to a core entity), you MUST update the corresponding domain documentation in project-context/ to reflect this new reality.
- Avoid files more than 500 strings in size for better performance and reliability.

# Project context map (Routes)

## Product Requirements Document (PRD) & Vision
The absolute source of truth for the product vision. It explains WHAT we are building, WHO we are working for, and the core problems we solve .
ALWAYS read this if your task involves planning new features, writing documentation, or understanding the product's core value proposition.
File Path: PRD.md

## Project description
[Insert brief description of the project, target audience, core tech stack, and main value proposition here].

# Core Business Domains (Behavioral Rules)
ALWAYS read the corresponding domain directory before proceeding with the task related to it. Use these to understand the required elements and business logic.

## [Domain 1 Name] Domain
[Description of the domain: e.g., Rules for user authentication, session management, and role-based access].
Directory Path: project-context/domains/[domain-1-name]/

## [Domain 2 Name] Domain
[Description of the domain: e.g., Rules for core entity structures, states, and validation logic].
Directory Path: project-context/domains/[domain-2-name]/

## AI Skills and Agents
Available tools and automated skills for the AI agent (e.g., setup scripts, actualizers).
Directory Path: .agents/skills/

# Rules for this file (context-router.md)

- Never use bold formatting in this file.
- Keep this file clear and concise.
- Never add granular feature-level routes to this file. Rely on files_tree.md for detailed routing.
- For proper update of this file you MUST ALWAYS use .agents/skills/context-router-actualizer/SKILL.md