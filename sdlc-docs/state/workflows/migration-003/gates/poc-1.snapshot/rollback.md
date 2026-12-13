# migration-003 rollback point

Tag: `migration-003-base` = `1f6c48805f7b55fd13f18d30541539e5c4451c4e` (verified with `git rev-parse migration-003-base`). The tag was created by the human.

## Return commands (run only when the human orders it; procedure in `ai-sdlc/stages/migration/rollback.md`)
1. Show the state first:
   ```
   git status --porcelain
   git log --oneline migration-003-base..HEAD
   ```
2. Not pushed: start a new branch from the tag. The old branch stays for analysis.
   ```
   git switch -c <current-branch>-rollback migration-003-base
   ```
3. Already pushed or in a pull request: do not reset the pushed branch. Either use the command in step 2, or `git revert` the migration commits on a new branch (the human chooses). The human pushes and closes or amends the pull request.
4. Record the decision and reason in `audit.md`. Then `aisdlc.py state rework --to <stage>` (migration continues) or `aisdlc.py state abandon` (it stops). `rework` changes no file; check that tree and state agree.
5. Run the baseline commands from `assessment.md` section 9 and compare: backend 289 tests, 0 failures; Angular build exit 0.

No force-push, no deleting a branch or tag, no history rewrite.

## What would be lost
- Uncommitted or untracked work. At the time of writing, untracked and not in the tag: `frontend-react/` (source files; `node_modules` and `dist` are git-ignored and can be recreated with `npm install` and `npm run build`), `e2e/` (untracked files), and `sdlc-docs/state/workflows/migration-003/` (the workflow records, including this file).
- Any commits made after the tag (listed by step 1).
- Changes outside git: local tool versions (JDK 21.0.2, node v26.13.1, npm 11.20.0), and the installed `node_modules`.

A new branch from the tag does not delete untracked files; they stay in the working tree unless the human removes them. Copy the workflow records elsewhere first if they should survive a checkout that conflicts with them.
- The tag is local only. It was not pushed and is lost with this clone.
- Also lost or left behind outside the tag: the temporary worktree below, logs in `$env:TEMP`, `e2e/node_modules`, the Playwright browser cache, and a `java` process that may still hold port 18080.
## Discard the PoC files
The PoC files are untracked, so `git restore` does nothing here. Dry run first (lists only; ignored `node_modules`, `dist`, `test-results` are not touched without `-x`):
```
git clean -nd -- frontend-react e2e
```
Run the real command `git clean -fd -- frontend-react e2e` only on the owner's word, after the list was read. Never clean the workflow folder `sdlc-docs/state/workflows/migration-003/`.
## Temporary worktree `$env:TEMP\sf-base-angular`
A registered worktree of this repo, used for the Angular run at the base tag. It has an edited `environment.ts`, which is discarded with it. Its `frontend\node_modules` is a junction; the junction target was not recorded. Remove in this order so the target is not deleted:
```
cmd /c rmdir "$env:TEMP\sf-base-angular\frontend\node_modules"
git worktree remove --force "$env:TEMP\sf-base-angular"
git worktree prune
git worktree list
```
