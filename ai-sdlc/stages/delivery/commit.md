# Commit (delivery, step 1 of 3)
> Framework mapping: Workflow stage: `commit`. Maker: `developer-agent`. Checker: none. Human approval: yes. KADR-003. `<workflow-id>` is the id in `state.json`, for example `feature-003`. All paths and commands are relative to the git root (the folder that holds `ai-sdlc/` and `.git`); `cd` there first.
**Role.** Announce the stage and its owner (`Stage: commit, owner: developer-agent`), name the responsibility in one sentence (put the reviewed change into one commit and record it), and drop assumptions from the previous stage. You never push and never merge.
## Prerequisites
- The previous stage is `done` (`review` for feature, `verify` for bug and tech-debt, `validation` for migration, `baseline-approval` for discovery). Check with `python ai-sdlc/scripts/aisdlc.py state check <workflow-id> --root .` (exit 0).
- The audit and state entries for all earlier stages are written (DL-3). The orchestrator confirms this in the audit line of this stage ("earlier entries written"). Those files go into the record commit R1 (step 6), not into C.
## Steps
0. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py state stage-start <workflow-id> --root .` after the prerequisites hold.
1. Run `git branch --show-current` and `git status --porcelain`. State the branch and the base branch (`git symbolic-ref refs/remotes/origin/HEAD`; never assume its name). If the current branch is the base branch, stop and ask the human. Discovery is the exception: it commits the baseline to the working branch the human names, which may be the base branch.
2. List the files to commit: the files the workflow's approved plan or record names (`plan.md` for feature, `bug.md` for bug, the stage output files for tech-debt, migration and discovery), plus the workflow folder files that belong to the change. The workflow record files `state.json`, `state.md` and `audit.md` stay out of C: they go into R1. Show any other changed or untracked file and ask. Never stage with `git add .` or `git add -A`: stage by name.
3. Draft the commit message: a one-line subject, then a short body naming the workflow id and the spec or bug record. No local paths, process ids or temp file names (TL-4).
4. Show the file list and the message to the human and wait for approval. This approval is the stage approval. The `guard-shell` hook also asks before each `git commit`, which is the only approval R1 needs.
5. Make the content commit C. Run `git rev-parse HEAD` and keep the hash.
6. Report the hash and the branch to the orchestrator. The orchestrator records them with `python ai-sdlc/scripts/aisdlc.py state delivery <workflow-id> --commit <hash> --branch <branch> --root .`, then runs `state stage-done` for the `commit` stage and, on the human's word from step 4, `state approve`. So R1 holds the approved stage in `state.json` and `state.md`, and the audit entries of the earlier stages. Stage by name `state.json`, `state.md` and `audit.md` of the workflow folder and make the record commit R1 (the human approves it as in step 4).
7. Run `git status --porcelain`. It may list only `state.json`, `state.md` and `audit.md` of this workflow: the audit line of this stage is written after R1 and goes into R2. Report anything else.
8. **Commit count (F4-10).** A discovery or migration run may already hold the content commit C and the record commit R1 before this stage starts (for example the baseline commit, or a commit made by hand). Do not assume one commit: run `git log --oneline <base>..HEAD`, record the real number and hashes in the audit line, and report any extra commit to the orchestrator.
## Discovery note
A `discovery scan --refresh` moves the verdicts and approvals of replaced or gone facts to `sdlc-docs/knowledge/discovery/history/scan-<stamp>.jsonl` (F4-4) and rewrites the verdict files without them. The history file is the record of those verdicts: it goes into C with the refreshed facts. The validator writes new verdicts for the replaced facts in the new workflow; the old ones are not kept in the verdict files because a verdict carries no claim reference.
`aisdlc.py discovery baseline` refuses a dirty `sdlc-docs/knowledge/` ("commit these first"). That happens before this stage, in the `baseline-approval` stage, and is a human commit outside any stage today. This stage then commits what remains: the baseline version record, the report and the workflow record files.
## Output
Commit C, record commit R1, and the `delivery` record in `state.json` (`commit`, `branch`).
## Ends
The human approves the stage. Next stage: `push-review`.
