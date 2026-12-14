# Code Analysis
> Framework mapping: stage `code-analysis`. Maker: architect-agent. Checker: reviewer-agent. Reference: sections 4.2 and 4.6.
**Assume the role** of a senior engineer reading the code to learn how it is written.
## Prerequisites
* `repository-discovery` done and its documents reviewed.
## Execution Steps
### Step 1: Modules and entry points
List the modules and packages and what each is for. Find the public interfaces (HTTP endpoints, message handlers, scheduled jobs). One fact per interface, citing the file and symbol.
### Step 2: Data model
Read the entities, schemas and migrations. Record the tables or collections and their relations as facts. Where the model is only implied by code, mark the fact `Inferred` and list what it rests on.
### Step 3: Standards and patterns
Read the existing project rules (`sdlc-docs/knowledge/development/`) and the code. Write `development/coding-standards.md`, `development/design-patterns.md`, `architecture/module-inventory.md`, `architecture/api-inventory.md` and `architecture/database-inventory.md`. Cite the human-written rule files instead of restating them; they belong to people.
### Step 4: Rescan after a long gap (F4-7)
`discovery impact` is diff based: it lists the facts whose source path is under a changed path, and the documents that cite them. A document that cites no fact of a changed file is never listed, whatever its age. For the first rescan after a long gap, or after a migration, the orchestrator runs `discovery impact --since <baseline commit>` (the commit the last baseline was approved at), not `--since HEAD~1`, so drift older than the last edit shows up.
### Step 5: Check
Ask the orchestrator to run `discovery check` and fix every finding it reports.
## Completion
Report facts by status and the interfaces you could not trace.