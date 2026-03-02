
name: context-router-actualizer
description: Use this skill to actualize context-router.md routes and project-context/ documentation by diving into the project changes and updating behavioral rules, business logic, and architectural constraints.
---

# CONTEXT ROUTER ACTUALIZATION SKILL

You have been triggered to update the project's documentation because a recent task modified the fundamental business logic, data structures, or architectural rules of the application.

Your goal is to ensure the `project-context/` documentation and `context-router.md` accurately reflect the *current* behavioral rules of the system.

Follow these steps strictly:

## Step 1: Identify the Domain Shift
Analyze the changes you or the user just made to the codebase:
1. Did you modify an existing Business Domain (e.g., added a new required field to Tasks, changed how Auth works)? -> Proceed to Step 2.
2. Did you introduce a completely NEW Business Entity/Domain (e.g., a new "Comments" or "Billing" system)? -> Proceed to Step 2, then Step 3.
3. Did you only refactor code, change UI styles, or fix a minor bug without changing business rules? -> STOP. No actualization is needed.

## Step 2: Actualize Domain Documentation
Go to the specific directory in `project-context/domains/[domain-name]/` (create it if it's a new domain).
1. Update or create `.md` files detailing the NEW business rules, required elements, and constraints for this entity.
2. FOCUS ON THE "WHY" AND "WHAT MUST BE DONE": Explain the structural rules and architectural decisions.
3. DO NOT DUPLICATE CODE: Do not paste function signatures, interface definitions, or line-by-line implementations. Code is the map; documentation is the compass.

## Step 3: Evaluate Context Router Impact (Only for NEW Domains)
Open `context-router.md` in the ROOT directory.
1. Rule Check: ONLY modify this file if you introduced a completely NEW distinct Business Entity or Domain.
2. Action: If a new domain was created, add a new route under the `## Core Business Domains (Behavioral Rules)` section.
3. Format: Use the standard format:
   ```markdown
   ### [Domain Name] Domain
   [1-2 sentences explaining the rules governed by this domain]
   Directory Path: project-context/domains/[domain-name]/
Strict Prohibition: NEVER add routes for individual UI components, helper functions, or specific code files to context-router.md.

## Step 4: Format & Constraints Check
Before finalizing your updates to `context-router.md`, verify:
- [ ] There is absolutely NO bold formatting anywhere in the context-router.md file.
- [ ] The file remains clear, concise, and top-level.
- [ ] You did not add files_tree.md paths as explicit routes.

## Step 5: Completion
Provide a brief summary to the user outlining which domain rules were updated and if any new routes were added to the context router.