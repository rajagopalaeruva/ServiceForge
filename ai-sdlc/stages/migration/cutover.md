# Migration cutover
> Framework mapping: Workflow stage: `cutover`. Maker: `orchestrator-agent`. Checker: none. Human approval: yes. Same path conventions as `migration/assessment.md`.
**Role.** Announce the stage and its owner (`Stage: cutover, owner: orchestrator-agent`). Cutover here is a record and a tag. It does not merge into the base branch: the merge stays with the human and with the final pass (owner decision, FLOW3-DESIGN-A).
## Prerequisites
- `pull-request` is `done`, so the branch is pushed and the pull request text is approved.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. Check that `git rev-parse <workflow-id>-base` exists and that the branch HEAD equals `git ls-remote origin <branch>`.
2. Write `<workflow-folder>/migration-record.md`: source and target, the branch and the commit hashes (from `state.json` `delivery`), the base tag, the parity verdict from `regression-evidence.md` with its numbers, known differences and risks, and how to roll back (a pointer to `rollback.md`).
3. Give the human this command to run: `git tag <workflow-id>-done <hash>` (the commit that is pushed). The human runs it. The next migration is cut from this branch.
4. Say plainly that nothing is merged into the base branch.
## Output
`migration-record.md`, the tag `<workflow-id>-done`.
## Ends
The human approves the stage. The workflow is done.