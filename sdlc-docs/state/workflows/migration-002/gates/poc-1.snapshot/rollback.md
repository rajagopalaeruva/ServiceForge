# migration-002 rollback point

## The rollback point
Tag `migration-002-base` = `4bb82436720bc296e5222184dfc22e42355800ba` (the commit before the first change of this migration; created by the owner, checked by `git rev-parse migration-002-base`).

## State now
The PoC edit is in the working tree and not committed: `backend/pom.xml` is modified (parent 3.2.5 -> 3.5.16, line 10). Transformation starts from it. The owner may instead order it discarded.

## Commands (the owner runs them, only when ordered)
1. Show the state: `git status --porcelain` and `git log --oneline migration-002-base..HEAD`.
2. Discard only the PoC edit (nothing committed yet): `git restore backend/pom.xml`. Then `git rev-parse HEAD` must equal the tag, and `git status --porcelain` must not list `backend/pom.xml` (check it after the restore).
3. After migration commits exist, not pushed. First, the working tree must be clean: `git status --porcelain` must print nothing for tracked files. If `backend/pom.xml` or other tracked files are modified, the human decides between `git stash` and `git restore <file>`; do not switch with uncommitted edits (git may carry them over, so the rollback branch could keep `pom.xml` at 3.5.16). Then `git switch -c <branch>-rollback migration-002-base`. The old branch stays for analysis. After the switch: `git rev-parse HEAD` must equal the tag, and `backend/pom.xml` line 10 must read `3.2.5`.
4. After a push or a pull request: do not reset the pushed branch. Either step 3 on a new branch, or `git revert <migration commits>` on a new branch. The owner pushes and handles the pull request.
5. Record the decision and reason in `audit.md`. The human chooses between `aisdlc.py state rework --to <stage>` (the migration continues from that stage) and `state abandon` (the migration stops). The product session runs the chosen command; it changes state and no file, so check that tree and state agree.
6. Check: run `mvn -B test "-Dserver.port=0"` in `backend` on JDK 21 and compare with the baseline 286 / 0 / 0 / 0.

## Rules for every step
- Never force-push, never delete a branch or a tag, never rewrite history.
- The tag is local to this clone unless the owner pushes it (see Question Q-1 in `poc-result.md`).

## What would be lost
- With step 2: only the one-line `pom.xml` edit.
- With steps 3 and 4: all work after the tag on the old branch is not on the new branch (it stays on the old branch, or is undone by revert commits).
- Not in git and not restored by any step: the JDK and Maven installs, the local `~/.m2` cache (now holds Boot 3.5.16 artifacts), and git-ignored build output in `backend/target`.
- The tag itself, if the clone is lost and the owner has not pushed it (the hash stays in this file).
- Untracked workflow files under `sdlc-docs/state/workflows/migration-002/` are not touched by `git restore` or a branch switch.
