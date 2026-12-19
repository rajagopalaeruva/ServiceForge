# Rollback point: migration-001
Procedure: `ai-sdlc/stages/migration/rollback.md`. The human runs every command below; the agent never force-pushes, deletes a branch or tag, or rewrites history.

## The point
- Tag: `migration-001-base`
- Commit: `f7fac320a2e8213cdbefdb0c0f100e133aa5063b` (the commit before the first change of this migration)
- Created by the human; checked with `git rev-parse migration-001-base`, which equals `git rev-parse HEAD` at PoC start.

## Commands to return (only when the human orders it)
1. Stop all work, then show:
   ```
   git status --porcelain
   git log --oneline migration-001-base..HEAD
   ```
2. Work not pushed: start a new branch from the tag. The old branch stays for analysis. First decide what happens to the uncommitted edit to `backend/pom.xml` (17 to 21). `git switch -c <branch>-rollback migration-001-base` does not discard it: the file is identical at the tag and at the current commit, so git has nothing to merge and carries the uncommitted edit into the new branch. The new branch would still say Java 21 and step 5 would not give the 17 baseline. Choose one option before the switch:
   - A. Discard the edit, then switch (the PoC change is not kept anywhere):
     ```
     git restore backend/pom.xml
     git switch -c <branch>-rollback migration-001-base
     ```
   - B. Keep the edit on the old branch via a stash, then switch:
     ```
     git stash push -m "migration-001 poc pom edit" -- backend/pom.xml
     git switch -c <branch>-rollback migration-001-base
     ```
     Restore later on the old branch with `git stash pop` (or `git stash drop` to discard it).
   - C. Commit the edit on the current branch, then branch from the tag (nothing is lost; the human decides the commit message):
     ```
     git add backend/pom.xml
     git commit -m "<message chosen by the human>"
     git switch -c <branch>-rollback migration-001-base
     ```
   - D. Leave the current working tree alone and make a second working folder at the tag (the edit stays where it is; JDK 17 checks run in the new folder):
     ```
     git worktree add <folder> migration-001-base
     ```
     This checks out the tag detached; add `-b <branch>-rollback` to put it on a branch.
   After the switch, check `git diff --stat` prints nothing for `backend/pom.xml` and that `backend/pom.xml` line 21 reads `<java.version>17</java.version>`.
3. Work already pushed or in a pull request: do not reset the pushed branch. Either use the new branch from step 2, or `git revert` the migration commits on a new branch. The human chooses, pushes, and closes or amends the pull request.
4. Record the decision and reason in `audit.md`. Then the human chooses `python ai-sdlc/scripts/aisdlc.py state rework --to <stage> --root .` (migration continues) or `... state abandon ...` (migration stops). `rework` changes the stage state, not files: check that the tree and the state agree afterwards.
5. Check the result with JDK 17 (`JAVA_HOME` set to `~/.jdks/openjdk-17.0.2` in that shell only, `mvn -v` shown first): `mvn -B test` in `backend`. This is the same command as the fresh-run row in `assessment.md` ("same tests, fresh run `mvn -B test` in `backend` on JDK 17.0.2 (Maven totals line)"). Expect that row's baseline: 286 tests, 0 failures, 0 errors, 0 skipped (24 test classes, exit 0, 45.1 s). Remove `backend/target/classes` and `backend/target/test-classes` first (or `mvn clean` with no dev server running), because the compiler plugin did not recompile after the version change (see `poc-result.md`).

## What would be lost
- At this moment: the one-line change in `backend/pom.xml:21` (17 to 21) is uncommitted. Branching from the tag does not lose it by itself (it is carried into the new branch, see step 2). It is lost only if the human discards it with `git restore backend/pom.xml` (option A) or drops the stash (option B). Options C and D keep it. The untracked `sdlc-docs/state/workflows/migration-001/` files are not in git and are not touched by `git switch`, `git restore` or `git stash push -- backend/pom.xml`.
- After the PoC: every commit made after the tag on the migration branch (transformation, documentation updates), unless the old branch is kept, which the procedure does.
- Not in git and not restored by a rollback: the installed JDK 21 under `~/.jdks`, the `JAVA_HOME` and `PATH` of the shell, the compiled `backend/target` output (Java 21 bytecode, major version 65, until removed), and Maven's local repository content.
