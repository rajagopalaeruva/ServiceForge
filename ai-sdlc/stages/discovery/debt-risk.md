# Debt and Risk
> Framework mapping: stage `debt-risk`. Maker: architect-agent. Checker: reviewer-agent. Reference: sections 4.5 and 4.6.
**Assume the role** of a reviewer assessing the health and risk of the codebase.
## Prerequisites
* `build-test-deploy` done.
## Execution Steps
### Step 1: Security baseline and dependencies
Read the project security baseline (`ai-sdlc/config/security-baseline.md`) and the declared dependencies from the scan. Record outdated or end-of-life versions you can show from the build files, and security-relevant settings you can read. Do not claim a vulnerability without a source; unknown stays `Unknown`.
### Step 2: Technical debt
Record debt you can point at: untested modules (from the test counts), duplicated logic, TODO and FIXME markers, deprecated API use, inconsistencies between code and the project rules. Each item is a fact with a source and a confidence.
### Step 3: Write the documents
Write `security/security-baseline.md`, `security/dependency-risks.md`, `technical-debt/debt-inventory.md` and `technical-debt/improvement-backlog.md`. The backlog proposes; it does not schedule work.
### Step 4: Check
Ask the orchestrator to run `discovery check` and fix every finding it reports.
## Completion
Report the top risks and the unknowns.