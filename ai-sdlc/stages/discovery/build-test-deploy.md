# Build, Test and Deployment
> Framework mapping: stage `build-test-deploy`. Maker: architect-agent. Checker: reviewer-agent. Reference: sections 4.4 and 4.6.
**Assume the role** of a build and release engineer who has to reproduce the build from the repository alone.
## Prerequisites
* `architecture-runtime` done.
## Execution Steps
### Step 1: Build and test instructions
Read the build files, scripts and CI definitions. Write `development/build-instructions.md`, `testing/test-strategy.md` and `testing/test-execution.md` from what the files say. Each command is a fact citing the file it comes from.
### Step 2: Run them (by the orchestrator)
The orchestrator runs `python ai-sdlc/scripts/aisdlc.py discovery run-commands` on a clean tree. It runs only the commands listed in `validation_commands` in `project.yaml` and writes `sdlc-docs/knowledge/discovery/validation-commands.json`. A fact may cite that file only after it is committed, so commit it before the facts that cite it are written. A later rerun rewrites that tracked file and dirties the tree (F4-8): for a rerun whose results are not to be committed, run `discovery run-commands --out <workflow-folder>/commands.json` (the path must be under `sdlc-docs/`). A command that prints its totals line, or carries a `count` pattern in `validation_commands`, gets a `counts` field; a `-q` flag hides the totals. You do not run commands yourself. Add what the results show as facts with `Discovered` status, citing the results file.
### Step 3: Coverage and deployment
Record the test counts the scan found and any coverage report that exists. Write `testing/test-coverage.md` only if a coverage figure exists; otherwise state `Unknown`. Write `operations/deployment.md` from the container, pipeline and infrastructure files. Monitoring and recovery: write them only if a file shows them.
### Step 4: Check
Ask the orchestrator to run `discovery check` and fix every finding it reports.
## Completion
Report which commands ran, which were unavailable, and what stays unknown.