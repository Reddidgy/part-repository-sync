---
name: prd-actualizer
description: Update an existing PRD.md to reflect the current codebase state by analyzing implemented features and synchronizing documentation with reality. Use when the user asks to actualize, update, sync, or refresh the Product Requirements Document.
---

# Goal
Synchronize an existing PRD.md file with the current codebase implementation, ensuring product documentation accurately reflects what is actually built without hallucinating features or inventing missing information.

# Instructions

1. Generate and Follow an Implementation Plan:
   - Before any execution, create a step-by-step plan for how you will actualize the PRD.
   - State the plan explicitly and follow it sequentially.

2. Verify PRD.md Exists:
   - Check that PRD.md exists in the project root.
   - If PRD.md does not exist, inform the user to run prd-initializer first.
   - Do NOT create a new PRD.md - that is the responsibility of prd-initializer.

3. Read Existing PRD.md:
   - Read the current PRD.md in its entirety.
   - Document which sections have content versus which are empty or contain placeholder markers.
   - Preserve all existing valid content that accurately reflects the codebase.

4. Use context-router.md as Primary Source of Truth:
   - Read `context-router.md` first to understand the project context map.
   - Follow the routes defined in `context-router.md` to gather relevant information.
   - Use `project-context/config/files_tree.md` as the primary map to locate specific features and components.
   - Use `project-context/product/` directory for product-level context.

5. Analyze Current Codebase State:
   - Explore the actual source code to understand currently implemented features.
   - Read relevant files from `src/` directory to identify user-facing capabilities.
   - Check `project-context/product/` documentation for feature specifications.
   - Compare implemented features against what is documented in PRD.md.

6. Identify Discrepancies:
   - Document features implemented in code but missing from PRD.md.
   - Document features described in PRD.md but not found in codebase.
   - Identify sections with outdated or inaccurate information.

7. Update PRD.md Sections with Verified Content:
   - Product Overview: Update problem statement, objectives, and value proposition based on current implementation.
   - Target Audience: Verify and update user types from product documentation.
   - Behaviours: Update product behaviors that support user stories.
   - Design & UX: Update design assets and responsive requirements found in codebase.
   - Technical Details: Reference context-router.md for technical architecture.
   - Non-Functional Requirements: Update browser support, performance metrics from codebase configuration.
   - Analytics & Tracking: Update any analytics events found in codebase.
   - Out of Scope: Update features explicitly not implemented.
   - Milestones & Timeline: Update development phases if available.

8. Handle Missing Information Strictly:
   - If any required information is not available in the codebase or documentation, leave the field empty.
   - Alternatively, insert the exact marker: `[REQUIRES PRODUCT FILLING: no data in the code]`
   - NEVER invent, assume, or hallucinate any business logic or requirements.
   - If a section was empty before and still has no data, keep it empty - do not add placeholder text.

9. Maintain Skeleton Structure:
   - Preserve all section headings from the original skeleton.
   - Do NOT add, remove, or modify any structural sections.
   - Keep the exact format and ordering of sections.

10. Verify Before Finalizing:
    - Ensure all sections from the skeleton are present and unmodified.
    - Confirm no invented information exists in the document.
    - Check that technical details are translated to product language.
    - Verify all updates are derived from actual codebase analysis.

# Examples

User request: "Actualize PRD for this project."
Agent action:
1. Create implementation plan: (a) Verify PRD.md exists, (b) Read existing PRD.md, (c) Read context-router.md, (d) Analyze codebase, (e) Identify discrepancies, (f) Update sections.
2. Verify PRD.md exists in project root.
3. Read existing PRD.md content.
4. Gather context from context-router.md and product documentation.
5. Analyze source code for implemented features.
6. Compare documented vs implemented features.
7. Update PRD.md sections with verified, codebase-derived content.
8. Use `[REQUIRES PRODUCT FILLING: no data in the code]` for missing data.

User request: "Sync PRD after sprint completion."
Agent action:
1. Read existing PRD.md.
2. Analyze new features implemented during sprint.
3. Update relevant sections with new product capabilities.
4. Mark completed milestones.
5. Update Out of Scope section if any features were explicitly deferred.
6. Maintain exact skeleton structure.
7. Do not invent any missing details.

User request: "Refresh PRD to match current state."
Agent action:
1. Read existing PRD.md.
2. Scan codebase for current feature set.
3. Identify discrepancies between documentation and implementation.
4. Update inaccurate sections with correct information.
5. Remove references to features that were never implemented.
6. Add documentation for features that exist but were undocumented.
7. Preserve skeleton structure throughout.

# Constraints
- MUST generate and follow an implementation plan before execution.
- MUST verify PRD.md exists before proceeding; if missing, direct user to run prd-initializer first.
- MUST use `context-router.md` as the primary source of truth for context gathering.
- MUST preserve the exact skeleton structure from the original PRD.md.
- MUST translate all technical details into product-level user scenarios.
- MUST NOT invent, assume, or hallucinate any business logic or requirements.
- MUST leave empty or use `[REQUIRES PRODUCT FILLING: no data in the project]` for missing information.
- MUST NOT add, remove, or modify any structural sections from the skeleton.
- MUST NOT create a new PRD.md - only update existing ones.
- Do not use bold formatting in the PRD.md file.
- Do not use table formatting in the PRD.md file.
- Keep the PRD.md file clear and concise.
- All skill documentation and output must be written in English.