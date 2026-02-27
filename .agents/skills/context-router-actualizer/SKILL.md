---
name: context-router-actualizer
description: Use this skill to actualize context-router.md routes and project-context/ documentation by diving into the codebase, identifying missing routes, updating existing docs, and ensuring documentation accurately reflects implementation.
---

# Goal
Maintain accurate and compact project documentation by auditing architecture docs against source code, removing duplicate logic descriptions, merging similar files, and ensuring context-router.md serves as a strict index map - all following the "Code is the Source of Truth" principle.

# When to use
Use this skill when:
- Documentation may have drifted from current implementation
- Architecture docs need audit for redundancy or duplication
- context-router.md needs cleanup to serve as pure index
- User requests documentation refactoring or actualization
- After significant code changes that may affect documentation accuracy

# Phase 1: Codebase Audit
Before making any documentation changes:

1. Scan source code structure
- Read directory tree under codebase to understand current implementation
- Identify all components, services, hooks, etc.
- Note file naming patterns and module organization
- Check for any new features or modules not reflected in docs

2. Read existing architecture documentation of the directory for whom we need to apply the skill
- List all files in the directory
- Read each file completely to understand current documented content
- Identify files that may contain duplicate or redundant information
- Note files that describe implementation details obvious from code

3. Compare docs to code
- For each architecture doc, verify it answers "Where is it?" or "Why this architecture?"
- Flag content that duplicates what is obvious from code (function signatures, variable names, line-by-line logic)
- Identify files that could be merged (similar concepts, overlapping scope)
- Extract any important architectural decisions ("why") that must be preserved

# Phase 2: Identify Redundancy and Merge Candidates

1. Criteria for removal
A documentation file or section should be removed if:
- It only describes what is obvious from reading the code
- It duplicates information in other documentation files
- It provides line-by-line implementation details
- The code itself is self-explanatory with clear naming

2. Criteria for merging
Files should be merged if:
- They cover similar conceptual domains
- They have significant overlap in content
- Separation adds unnecessary navigation overhead
- Merged content would remain concise

3. Content to preserve
Always preserve and transfer:
- Architectural decision reasoning ("why this approach was chosen")
- Design rationale and trade-off explanations
- Constraints and their justifications
- Integration patterns between modules
- Performance optimization reasoning

# Phase 3: Execute Cleanup

1. Remove redundant files
- Delete files that only duplicate code-obvious information
- Before deletion, extract any "why" reasoning to preserve
- Transfer preserved reasoning to remaining relevant docs

2. Merge similar files
- Combine conceptually related files into single concise guides
- Use clear section headers to organize merged content
- Preserve all architectural reasoning during merge
- Keep merged files concise - aim for compact format

3. Update remaining files
- Remove implementation details obvious from code
- Keep only "Where to find" and "Why this architecture" content
- Ensure each file has clear purpose and scope
- Verify all file references and paths remain valid

# Phase 4: Update context-router.md using it's rules!

1. Verify route accuracy
- Remove routes to deleted files
- Update paths for merged files
- Ensure every route points to an existing file

2. Enforce flat index structure
- context-router.md must be a strict table of contents
- Remove any content that acts as knowledge repository
- Keep only route entries pointing to documentation locations
- Ensure routes use consistent naming and structure

3. Validate format compliance
- No bold formatting anywhere in file
- No table formatting in file
- Keep file clear and concise
- Routes must follow proper format (name and path)

# Phase 5: Validate and Fix Broken Links

1. Scan for broken references
- Search all `.md` files in `project-context/` for file references
- Check for links pointing to deleted or moved files
- Verify all relative paths resolve correctly

2. Fix broken links
- Update references to merged files
- Remove references to deleted files if no longer relevant
- Redirect references to appropriate remaining documentation
- Ensure no 404 references remain in any `.md` file

# Examples
User request: "Actualize documentation after refactoring."
Expected action:
1. Read all architecture docs and compare to source code.
2. Identify that `services.md` duplicates code-obvious function signatures.
3. Extract "why" reasoning about service architecture decisions.
4. Delete `services.md` after transferring key reasoning to `module-architecture.md`.
5. Update context-router.md to remove the services route.
6. Scan for and fix any broken links to services.md.

User request: "Clean up architecture docs for token efficiency."
Expected action:
1. Audit all architecture files against current code.
2. Identify `data-model.md` and `ui-objects.md` as small overlapping files.
3. Merge both into `project-overview.md` with clear sections.
4. Update context-router.md routes.
5. Verify no broken links in product documentation.

# Constraints
- Do not modify source code files in `src/`, `scripts/`, or project configuration files
- Do not add routes for documentation files themselves (only for features, concepts, workflows)
- Do not use bold formatting or tables in context-router.md
- Documentation must answer "Where to find this?" and "Why this architecture?" - not "How does this work line by line?"
- Always preserve architectural decision reasoning when deleting or merging files
- Verify no broken links remain after cleanup - this is a mandatory validation step
- Keep remaining documentation concise and optimized for AI context consumption
- Do not remove routes or files that still serve their index or reasoning purpose