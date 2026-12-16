# Migration cutover
> Framework mapping: Workflow stage: `cutover`. Maker: `orchestrator-agent`. Checker: none. Human approval: yes. Same path conventions as `migration/assessment.md`.
**Role.** Announce the stage and its owner (`Stage: cutover, owner: orchestrator-agent`). Cutover here is a record and a tag. It does not merge into the base branch: the merge stays with the human and with the final pass (owner decision, FLOW3-DESIGN-A).
## Prerequisites
- `pull-request` is `done`, so the branch is pushed and the pull request text is approved.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. Check that `git rev-parse <workflow-id>-base` exists and that the branch HEAD equals `git ls-remote origin <branch>`.
2. Write `<workflow-folder>/migration-record.md`: source and target, the branch and the commit hashes (from `state.json` `delivery`), the base tag, the parity verdict from `regression-evidence.md` with its numbers, known differences and risks, and how to roll back (a pointer to `rollback.md`).
3. After the human approves the stage, follow the gate order: `state approve`, then the audit entry, then the metrics entry, then `stage-done`. The metrics warning no longer fires at `approve`; it fires at `stage-done` of an ungated stage, at the next `stage-start` for the stage before it, and at `state check` once the workflow is `done` (the last stage has no next `stage-start`, so run `state check <workflow-id>` and fix any warning). Then run `python ai-sdlc/scripts/pipeline.py usage-log` by hand and `python ai-sdlc/scripts/aisdlc.py state credits <workflow-id> --root .`: it appends a final credits block to `metrics.md` from the fresh log (it warns when the log is older than the last stage completion; a run again appends block 2, nothing is replaced). Turns after the last stage completion are in no stage row, so the last stage can be lower than a by-hand total. Stage by name `migration-record.md`, `audit.md`, `metrics.md`, `state.json`, `state.md`, `gates/ledger.json`, `gates/cutover-1.card.md` and `gates/cutover-1.snapshot/` of the workflow, and make the record commit R3 (the human confirms the commit prompt). The human pushes it. `git status --porcelain` is then empty.
4. Give the human this command to run: `git tag <workflow-id>-done <R3 hash>` (the pushed R3 commit, so the tag includes the record). The human runs it. The next migration is cut from this tag.
5. Say plainly that nothing is merged into the base branch.
## Output
`migration-record.md`, record commit R3, the tag `<workflow-id>-done`.
## Ends
The human approves the stage. The workflow is done.