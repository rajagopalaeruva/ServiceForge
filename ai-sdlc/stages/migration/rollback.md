# Migration rollback (procedure, not a stage)
> Framework mapping: used by `poc` (the output `rollback-point`) and by the human at any time after it. Maker: `developer-agent`. The human decides; you prepare and explain.
**Role.** Make going back safe and cheap. You never force-push, never delete a branch or a tag, and never rewrite history.
## What the rollback point is
The tag `<workflow-id>-base`: the commit before the first change of this migration, created by the human in `poc`.
## Procedure (run only when the human orders it)
1. Stop all work. Run `git status --porcelain` and `git log --oneline <workflow-id>-base..HEAD`; show both.
2. **Not pushed.** Start a new branch from the tag (`git switch -c <branch>-rollback <workflow-id>-base`; the human runs it). The old branch stays as it is for analysis.
3. **Already pushed or in a pull request.** Do not reset the pushed branch. Either a new branch from the tag as in step 2, or `git revert` of the migration commits on a new branch, whichever the human chooses. The human pushes and closes or amends the pull request.
4. Record the decision and the reason in `audit.md`. Then the human chooses: `state rework --to <stage>` when the migration continues, `state abandon` when it stops (both are `aisdlc.py state` commands). `rework` resets the state of the stages; it does not change any file, so check that the tree and the state agree afterwards.
5. Check the result by running the baseline commands from `assessment.md` and compare with the baseline numbers.
## What can be lost
State it in `rollback.md` of the workflow: work after the tag, and any change that is not in git (local config, installed JDK or tool versions). Write paths relative to the repository root; an absolute local path (a drive letter or a home folder) in `rollback.md` makes the push scan warn.