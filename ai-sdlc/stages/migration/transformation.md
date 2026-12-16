# Migration transformation
> Framework mapping: Workflow stage: `transformation`. Maker: `developer-agent`. Checker: `reviewer-agent`. Human approval: no (the review and the next stage's approval cover it). Same path conventions as `migration/assessment.md`.
**Role.** Announce the stage and its owner (`Stage: transformation, owner: developer-agent`). You carry out the migration in small steps. You change the stack and nothing else: no new feature, no behaviour change, no change of the REST contract (`sdlc-docs/knowledge/development/api-error-contract.md`).
## Prerequisites
- `poc` is `done` and approved, and the tag `<workflow-id>-base` exists (`git rev-parse <workflow-id>-base`).
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. Read the approved `assessment.md`, `compatibility-report.md`, `poc-result.md` and the target guide. Plan the steps in the order the target guide gives; one reason to change per step.
2. After each step run the build and the tests (detached, output to a file, no port 8080) and write the result next to the step in a note file `<workflow-folder>/transformation-notes.md` (step, files changed, command, exit code, counts). A step that makes the counts worse than the baseline is fixed or undone before the next step.
3. Stop and report if a step fails twice for the same cause: write the cause and the options, and ask the human. Do not widen the scope to make a test pass; do not edit or delete a test to pass.
4. When all steps pass, list every changed file by category (build, source, test, config, docs) at the end of `transformation-notes.md`. This is the output `build-change`; the changed product files are the output `code`. If the migration changed a build command, a path or a test folder, say so there: the owner updates `validation_commands` in `project.yaml` before the `commit` stage (a stale command makes later evidence wrong); `python ai-sdlc/scripts/aisdlc.py migration check-config` finds a stale `cwd` (F5-23). Paths in the notes, the gate snapshot and every diff are relative to the repository root; never write an absolute local path.
5. Do not commit. Commits happen in the `commit` stage.
6. Ask the orchestrator to dispatch the reviewer-agent in migration mode (with the approved assessment and the REST contract). The reviewer records `RV-n` rows in a `## Review` section at the end of `transformation-notes.md`; fix every Blocker and Major (rework cycles are capped, KADR-007).
## Output
The changed product files, `transformation-notes.md` with its review rows.
## Ends
The review has no open Blocker or Major. Next stage: `validation`.