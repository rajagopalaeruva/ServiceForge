# Pull request (delivery, step 3 of 3)
> Framework mapping: Workflow stage: `pull-request`. Maker: `developer-agent`. Human approval: yes. KADR-003. Not used by discovery. `<workflow-id>` is the id in `state.json`. All paths and commands are relative to the git root (the folder that holds `ai-sdlc/` and `.git`); `cd` there first.
**Role.** Announce the stage and its owner (`Stage: pull-request, owner: developer-agent`). You prepare the pull request. You never push, never merge, and never run `gh pr create` or `gh pr merge` yourself: the human does. What the human approves here is the review result and the pull request text, not a merge (DL-5).
## Prerequisites
- The `push-review` stage is `done` and the human has pushed the branch.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .`.
1. **Gate checks.** Run and show each result:
   - `git ls-remote origin <branch>`. If the branch is not on the remote, stop the stage with "not pushed".
   - `git rev-parse HEAD` equals the hash from `ls-remote`.
   - `git status --porcelain` lists no tracked file that belongs to the change itself. Tracked changes may be only `state.json`, `state.md`, `audit.md` and `metrics.md` of this workflow (the last commit R2 takes them); untracked run files (findings, run plan, logs) are listed in the report and do not stop the stage (F11-22).
2. **Base branch (DL-4).** Read it from the repo (`git symbolic-ref refs/remotes/origin/HEAD`) and show it. Never assume `master` or `main`. For a stacked branch (a migration cut from the previous migration's branch) the base is the branch the run plan names (the previous migration branch), not `origin/HEAD`.
3. **Prepare the text.** Write the pull request title and body from the workflow's records (`spec.md` and `plan.md` for feature, `bug.md` for bug, the stage output files for tech-debt and migration): what changed, how it was verified (the test evidence section), the review result, known limits. No local paths, process ids or temp file names.
4. **GitHub access (DL-2).** Run `gh auth status`. If it fails, record `not_configured`, and give the human the text to paste into the browser. Also run `git remote get-url origin`: if it is not a GitHub URL (for example a local path or a bare repository), record `not_configured` even when `gh auth status` works, and do not give a `gh` command (F11-21). If both work, give the human the exact `gh pr create --base <base> --head <branch> --title ... --body-file ...` command. Do not run it.
5. **Approval.** Show the review result, the title and the body. The human approves them, then opens the pull request.
6. **Record.** Report the base, the status and the URL to the orchestrator, which runs `python ai-sdlc/scripts/aisdlc.py state delivery <workflow-id> --base <base> --pr-status <opened|not_configured|prepared> [--pr-url <url>] --root .`. `opened` needs a URL. `base` is set here, before `stage-done`. The orchestrator then runs `state stage-done` and `state approve`, and the workflow becomes `done` when no later stage exists (migration has `cutover` after this stage).
7. **Record commit R2.** Stage by name `state.json`, `state.md` and `audit.md` of the workflow and commit them (the human approves). The orchestrator has `git-push-review-agent` run `python ai-sdlc/scripts/pipeline.py push --strict` on `origin/<branch>..HEAD`, then the human pushes it. Push R2 before any merge. If the scan reports WARN or BLOCK on R2 (for example an email address in the push-review report, F2-19): do not amend (guard IR-1 blocks `git commit --amend`) and do not add a commit to hide it, because the scan reads history. Stop and tell the human. He either amends R2 in his own terminal while it is unpushed and you re-scan, or accepts a reviewed WARN and records the acceptance in the push-review report.
8. **Before a local merge (DL-6).** Run `git fetch` and show the ahead and behind counts of the base against `origin/<base>`. The pull request may have been merged on GitHub already.
## Output
The pull request text, the `delivery` record (`base`, `pr`), and record commit R2.
## Ends
The stage is `done` and R2 is pushed. For feature, bug and tech-debt the workflow is `done` and the human merges. For migration the next stage is `cutover`.
