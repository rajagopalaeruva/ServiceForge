# Migration validation
> Framework mapping: Workflow stage: `validation`. Maker: `tester-agent`. Checker: none. Human approval: yes. Same path conventions as `migration/assessment.md`.
**Role.** Announce the stage and its owner (`Stage: validation, owner: tester-agent`). You show with measured numbers that the migrated code behaves like the code at the base tag. You do not fix product code; you report.
## Prerequisites
- `transformation` is `done`.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. **Baseline.** Take the baseline numbers from `assessment.md` (measured at the base commit). If a number is missing, or the old app must run (the Angular flows of `migration-003`), use the tag `<workflow-id>-base` in a separate worktree outside the repo folder (`git worktree add <temp folder> <workflow-id>-base`, `npm ci` there if needed, removed after); never switch the working branch.
2. **Now.** Run the commands listed in `validation_commands` of `sdlc-docs/knowledge/development/project.yaml` yourself, with the same argument lists and working folders. Do not use `discovery run-commands` here: it refuses a tree with uncommitted changes outside `sdlc-docs/` (`discovery.py:731-734`), and the migration is committed only in the `commit` stage after this one. Record exit code, duration and test counts. Each command must print its totals line (do not use `-q` for a test run) or carry a `count` pattern in `validation_commands` that matches it. Take the counts from the totals line of a fresh run (force a recompile first, see the target guide) or from the `counts` field of `run-commands`, never from an old report folder such as `surefire-reports`. When the commands are run with `discovery run-commands` (for example in a clean-tree check), use `--out <workflow-folder>/commands.json` so no tracked file changes. Long runs are detached with output to a file. The backend must never run on port 8080: end-to-end runs start it on port 18080 (`--server.port=18080`) and point the client at it.
3. **Parity table.** Write `<workflow-folder>/regression-evidence.md`: one row per check (backend tests, frontend build, frontend tests, end-to-end flows when the target guide requires them): baseline, now, verdict. Pass means the test count is equal or higher, no test was added to the skip list, and the REST contract checks of the target guide pass. A row that fails or could not run is stated as such, with the first error line.
4. List every difference in behaviour you found, even a small one, with how you found it.
5. Report the verdict (`parity shown`, `parity shown with differences`, `not shown`) to the orchestrator. The human approves the stage on that evidence.
## Output
`regression-evidence.md`.
## Ends
The human approves the stage. Next stage: `commit`.