# Migration proof of concept and rollback point
> Framework mapping: Workflow stage: `poc`. Maker: `developer-agent`. Checker: `reviewer-agent`. Human approval: yes. Same path conventions as `migration/assessment.md`.
**Role.** Announce the stage and its owner (`Stage: poc, owner: developer-agent`). You prove on the smallest change that the migration can build and pass the baseline tests, and you make sure there is a way back. You never push and never merge.
## Prerequisites
- `assessment` is `done` and approved.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. **Rollback point first.** Run `git rev-parse HEAD` and `git status --porcelain` (the tree must be clean). Give the human this command to run: `git tag <workflow-id>-base <hash>`. The human runs it (you do not). Check it with `git rev-parse <workflow-id>-base`; it must equal the hash. Do not continue without the tag.
2. **The smallest change.** Make the smallest change that moves the build to the target (usually the version setting in the build file). Run the build and the tests with the commands from `validation_commands` (long runs detached with output to a file; no port 8080). Do not fix anything beyond what the build needs.
3. Write `<workflow-folder>/poc-result.md`: what changed (file and line), the build and test results with the numbers from the baseline next to them, every failure with its first error line and its cause if known, and what the PoC did not cover.
4. Write `<workflow-folder>/rollback.md` (the output `rollback-point`): the tag, the exact commands to return to it (see `migration/rollback.md`), and what would be lost.
5. If the PoC cannot build, do not continue to fix it here: report to the orchestrator; the human decides (rework to `assessment`, or stop).
6. Ask the orchestrator to dispatch the reviewer-agent in design mode (there is no migration mode yet; this guide is the checklist). The reviewer records `RV-n` rows in a `## Review` section at the end of `poc-result.md`.
## Output
`poc-result.md` with its review rows, `rollback.md`, the tag `<workflow-id>-base`. The PoC edits stay in the working tree and `transformation` starts from them (it does not start from a clean tree); the human may instead order them discarded with `git restore`.
## Ends
The human approves the stage. Next stage: `transformation`.