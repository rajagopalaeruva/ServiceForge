---
status: proposed
date: 2026-12-09
decision-makers:
feature: all
drivers: []
supersedes:
---

# ADR-013: Retire the PowerShell pipeline scripts before the layer move

Related: ADR-006 (Q-1 governs retirement), ADR-007, ADR-008, ADR-011, ADR-012, ADR-014 (launcher, precondition), `pipeline/orchestration.md`, `ai-sdlc-kit/PLAN.md`

Front matter: process ADR, so `drivers` is empty and `feature` is `all`. `decision-makers` stays empty until a human accepts it. ADR-006 is not edited and keeps the status `accepted`; it says retirement is a separate later decision of the owner, and this ADR records that decision.

Owner approval under ADR-006 Q-1 ("switching a hook or a document needs his approval"): the owner, Rajagopal Aeruva, chose on 2026-12-09, in chat (accepted form of evidence, as for ADR-006 Q-1), to retire the `.ps1` scripts before the layer move (option 1 of three). This was recorded by the assistant on his instruction. It approves the retirement as a decision; it is not the acceptance of this ADR, and each protected-file edit still goes through an owner-run script (ADR-008 IR-8).

## Context and Problem Statement

`scripts/` holds seven PowerShell scripts (`pipeline-status.ps1`, `check-gates.ps1`, `check-plan.ps1`, `check-traceability.ps1`, `check-push.ps1`, `guard-accepted-adr.ps1`, `_adr.ps1`) next to the Python commands that replace them (ADR-006). The `.ps1` scripts hard-code `pipeline/` paths. The layer move of ADR-012 relies on one resolver that Python code reads; the `.ps1` scripts cannot read it. After the layout flip they would stop working, and the parity tests that run them and the `pre-push` fallback to `check-push.ps1` would fail without a clear cause (ADR-012 review item DR-16).

ADR-006 Q-1 (answered 2026-11-21) says the `.ps1` files go "two weeks after this ADR is accepted, or after the next two features have gone through the pipeline using only the Python commands, whichever comes first, with the parity tests passing and no open discrepancy", and that the owner approves each switch of a hook or a document.

Evidence on 2026-12-09:

| Condition in Q-1 | Evidence |
|---|---|
| Two weeks after ADR-006 was accepted | ADR-006 was accepted on 2026-11-21; two weeks ended on 2026-12-05. Met by date. The alternative limb (two Python-only features) is not claimed. |
| Parity tests passing | `scripts/tests/test_cli_and_parity.py` has 24 tests; the `ParityTests` class (8 tests) compares each `.ps1` with its Python command. All 24 ran and passed on 2026-12-09, none skipped (PowerShell is present on this machine). The full suite of 173 tests passes. This pre-S0 run is the evidence for D4. |
| No open discrepancy | ADR-006's own review table lists every discrepancy found, each marked Resolved. `git grep` finds no discrepancy or parity mention in `pipeline/bugs/`. The owner answered Q-O on 2026-12-09: no unrecorded discrepancy (see More Information). |
| Owner approval | Given in chat on 2026-12-09, see above. |

Scope of the retirement, measured with `git grep`:

* the 7 `.ps1` files in `scripts/`;
* 37 files other than the seven scripts name a `.ps1` script. Count: `git grep -l -E "<Confirmation regex>"` on tracked files finds 43 files on 2026-12-09, 6 of them scripts (`.ps1` files that name each other), and the seventh script has no match. The files: the three protected files `.githooks/pre-push`, `AGENTS.md`, `CLAUDE.md`; accepted ADR-006 (stays as written) and `_index.md`; `pipeline/orchestration.md`, `pipeline/phases.md`, `pipeline/plans/_template.md`, `pipeline/rules/security-baseline.md` (draft rule: changed by the rule process), `pipeline/memory/adr-memory-store.md`; Feature 2's spec and plan (left as written, see step 4); seven files under `.claude/agents/`; five under `.claude/skills/` (`build-code-skill`, `code-review-skill`, `review-skill` twice, `test-verification-skill`); `.github/agents/` (two), `.github/copilot-instructions.md`, `.github/prompts/orchestrator-agent.prompt.md`; `.pushscan-allow`; `scripts/pipeline_tools/` (six `.py` files with comments or messages); `scripts/tests/test_cli_and_parity.py` and `test_guard_shell.py`. Untracked or ignored files (the proposed ADR-011 to ADR-014, `pipeline/ARCHITECTURE.md`, and others) are found by `git grep --untracked` (45 files) and are listed in the S0 log by the same command. The S0 log records the exact set. Also in scope:
* the `ParityTests` class in `scripts/tests/test_cli_and_parity.py` and mentions in `test_guard_shell.py`;
* one git-ignored file that `git grep` does not see: `.kiro/steering/working-agreement.md` (two lines).

The Kiro hook `guard-accepted-adr.json` already calls the Python command in the working tree.

## Decision Drivers

* D1: After the layout flip of ADR-012, no script that can run is left that reads the old paths.
* D2: ADR-006 Q-1 conditions hold and the owner approves each protected-file change.
* D3: No accepted ADR is edited (ADR-006 and others keep naming the `.ps1` files).
* D4: The Python commands keep every behaviour the gates, hooks and guards need. The baseline commands give the same result before and after.
* D5: Nothing is deleted irreversibly: the files remain in git history and under a tag.

## Considered Options

* Option A: Retire the `.ps1` scripts as stage S0, before the layer move.
* Option B: Keep them and update the six path-reading scripts to read the resolver.
* Option C: Keep them working only for the old layout and mark them deprecated.

## Decision Outcome

Chosen option: "Option A", because it removes the only code the resolver cannot reach (D1), the Q-1 conditions are met (D2), and options B and C leave two implementations to maintain or let scripts break by design. The owner chose this option on 2026-12-09.

Precondition: ADR-014 (launcher `python`) is accepted, so S0 writes `python` into the protected files with an accepted ADR behind it. ADR-013 stands alone: it does not wait for ADR-012. Minimum protocol, restated here: clean working tree, tag `pre-S0` on the starting commit and push it to origin, branch `stage/S0`, an owner-run dry-run script that lists every change, a Reviewer code-mode review, then the owner runs it. ADR-012 uses the same protocol for later stages.

What S0 does:

1. Push the `pre-S0` tag to origin, then delete the seven `.ps1` files with `git rm`. They remain in history and under the tag.
2. Remove the `ParityTests` class and the `.ps1` mentions from the tests; keep `Sandbox`, the JSON shape tests and the regression tests.
3. Change `.githooks/pre-push` to run only the Python scanner and to stop with a clear message when no Python is found (protected file, owner-run).
4. Replace `.ps1` command names with the Python commands (`python scripts/pipeline.py ...`, per ADR-014; the same script also changes the launcher at the sites ADR-014 lists) in the files listed in the S0 log, in the git-ignored steering file and in the comments of `pipeline_tools`. Exceptions, left as written and covered by the path map: accepted ADRs, and the recorded evidence commands in the baselined Feature 2 spec and plan (they record what was run). In `scripts/tests/test_guard_shell.py` only line 295 (IR-9, `pipeline-status.ps1`) changes, to the Python command, so that the IR-9 check is kept; the `x.ps1` payloads of IR-4 (lines 133 to 142) are not touched. Protected files (`AGENTS.md`, `CLAUDE.md`) go through the owner-run script.
5. Leave accepted ADRs (ADR-006 and the others that name the scripts) as written. In `_index.md` two lines change: line 33 (the Developer gate command `scripts/check-gates.ps1`, Features-without-ADRs note) and line 62 (the `powershell -NoProfile -File scripts/check-gates.ps1 ...` command), both to the Python command; the ADR-006 row text and status are left alone (ADR-014 adds its own pointer there). S0 writes `pipeline/runs/s0-retirement-log.md` (new): each retired script, its Python replacement, the file list from the Confirmation command and the test counts. ADR-012 S2 later folds it into `ai-sdlc/docs/path-map.md`, so ADR-013 does not depend on the path map.
6. Update `pipeline/ARCHITECTURE.md` and `ai-sdlc-kit/PLAN.md` to show S0 before S1 and S2.

S0 runs before S2 (the first stage that changes folder names). It can run before or after S1; the plan puts it first so the resolver in S1 only has to serve Python.

### Consequences

* Good: One implementation of each check, and the resolver covers every script (D1).
* Good: ADR-012's stage gates no longer depend on a PowerShell run.
* Bad: Windows PowerShell is no longer a fallback for the pre-push scan. A machine with no Python cannot push through the hook until Python is installed. ADR-014 records `python` as the launcher.
* Bad: About 40 files change, 3 of them protected, so S0 needs the owner at the keyboard.
* Bad: The accepted ADRs and Feature 2 records still name scripts that no longer exist. This is history, handled by the path map and the index note.
* Neutral / follow-up: The git history and the `pre-S0` tag restore the scripts if a discrepancy is found later.

### Confirmation

* Baseline commands (`status`, `gate`, `plan`, `traceability` for Features 1 and 2; `guard-selftest`; unit tests) give the same exit codes and FAIL lines before and after S0. The unit-test count drops by the removed parity tests, and the new count is recorded in the stage commit.
* `git grep -l -E "(check-(gates|plan|traceability|push)|pipeline-status|guard-accepted-adr|_adr)\.ps1"` lists only files in the allowlist: accepted ADRs, the proposed ADR-011 to ADR-014 (history), the baselined Feature 2 spec and plan, and `pipeline/runs/s0-retirement-log.md`. A script compares the list with the allowlist and exits non-zero on any other file.
* `git ls-files -- "scripts/*.ps1"` prints nothing, `git ls-tree pre-S0 scripts/` still lists them, and `git ls-remote --tags origin pre-S0` shows the tag.
* `.githooks/pre-push` run with no Python available stops with the stated message and a non-zero exit; with Python it scans (test in `scripts/tests/test_pre_push_hook.py` (new), which runs the hook with `sh` from Git for Windows, an empty PATH for the launcher lookup, feeds one ref line on stdin as git does (with empty stdin the hook exits 0 without scanning), and asserts a non-zero exit and the message text).
* `.kiro/steering/working-agreement.md` no longer names a `.ps1` file.

## Pros and Cons of the Options

| Driver | A | B | C |
|---|---|---|---|
| D1 no script reads old paths after the flip | met | met | not met |
| D2 Q-1 conditions and owner approval | met | n/a (no retirement) | n/a |
| D3 accepted ADRs unedited | met | met | met |
| D4 same results from the Python commands | met | met | met |
| D5 reversible | met (git history, tag) | met | met |
| Effort | about 40 files, 3 protected | six scripts rewritten, two implementations kept | lowest now, silent breakage later |

### Option A: Retire before the move

* Good, because there is one implementation and the resolver covers everything.
* Bad, because it needs an owner-run change to protected files and drops the PowerShell fallback.

### Option B: Update the scripts to read the resolver

* Good, because PowerShell users keep a fallback.
* Bad, because two implementations must be kept in step, and the parity tests then need the resolver in both languages.

### Option C: Keep them working on the old layout only

* Good, because it costs nothing now.
* Bad, because they break after the flip (D1) and the parity tests start failing without a clear cause.

## More Information

* Why S0 first and why not wait for two Python-only features: the date limb of Q-1 is met, waiting adds nothing, and S0 before S1 means the resolver serves only Python. Running S0 after S1 would work too but adds a second round of path edits.
* Revisit when: a discrepancy between the Python commands and the retired scripts is reported (restore from the `pre-S0` tag).
* Open questions:
  * Q-O: Does the owner know of an unrecorded discrepancy between a `.ps1` script and its Python command? **Answered 2026-12-09 (owner): no.** Any later one is recorded as a bug under `pipeline/bugs/` and restored from the `pre-S0` tag.
  * Q-P: May the `pre-push` fallback to PowerShell be dropped? **Answered 2026-12-09 (owner): yes** (recommendation accepted). The hook then stops with a clear message when `python` is missing.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open. Not yet reviewed.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Decision Outcome steps 3 and 4 (lines 64-65); Consequences line 75 ("The owner confirmed `python` is the launcher") | Blocker | S0 rewrites about 38 files and the pre-push hook to Python commands, but never says which launcher form. Accepted ADR-006 D6 says `py` on Windows and `python3` elsewhere (the hook today tries py, python3, python). Changing to `python` departs from accepted ADR-006 D6. ADR-011 Q-G and ADR-012 (line 16) say that needs its own superseding ADR "supersedes D6 of ADR-006"; no such ADR is in `_index.md`. ADR-013 neither writes it nor depends on it explicitly, so S0 would put a launcher in protected files that no accepted ADR allows. Resolve: state the launcher form S0 writes. Either use ADR-006 D6 as written, or name the superseding launcher ADR as a precondition that must be accepted before S0 runs. **Re-review: closed.** ADR-014 exists (proposed, in `_index.md` row 30), replaces only the launcher sentence of ADR-006 D6 by pointer, and ADR-013 lists it as a precondition (Related, Decision Outcome). | reviewer-agent (design) | ADR-014 records the launcher `python` (supersedes D6 of ADR-006 by pointer) and is a stated precondition of S0 (Related, Decision Outcome). | Closed |
| DR-2 | More Information Q-P (line 119) against Decision Outcome step 3 (line 64), Consequences line 75, Confirmation line 85 | Major | Q-P asks whether the pre-push PowerShell fallback may be dropped and leaves it open ("Owner answers when running S0"). The Decision Outcome, the Consequences and the Confirmation already treat the drop as decided, and the owner approval paragraph (line 16) covers the retirement, not this hook change. Today the hook runs `scripts/check-push.ps1` when no Python is found (`.githooks/pre-push`, last branch before the error). A decision cannot be accepted with a question open that it already assumes. Resolve: record the owner answer to Q-P before acceptance, or move the hook change out of this decision. **Re-review: closed.** Q-P now carries the owner answer (yes); the hook still has the PowerShell fallback today, which S0 removes. | reviewer-agent (design) | Owner answered Q-P yes on 2026-12-09; recorded in More Information. Hook change stays in S0. | Closed |
| DR-3 | Context evidence table, row "No open discrepancy" (line 30); More Information Q-O (line 118) | Question | ADR-006 Q-1 makes "no open discrepancy" a condition of retirement. The ADR says it is not verifiable from the repo and leaves Q-O open. I checked: no Open row in ADR-006's review table, and `pipeline/bugs/` holds only bug-001 to bug-004 (none about parity). Decision for the owner (Rajagopal Aeruva): answer Q-O before acceptance. Also the owner approval is recorded only as a chat statement (line 16), as in ADR-006 Q-1; confirm that is the accepted form of evidence. Proposed default: no discrepancy, as written. **Re-review: closed.** Q-O is answered and the chat form of evidence is stated. I cannot verify a chat answer from the repo; the accepting human should confirm it (see report). | reviewer-agent (design) | Owner answered Q-O no on 2026-12-09; chat approval stated as the accepted form of evidence (as for ADR-006 Q-1). | Closed |
| DR-4 | Context scope (line 36) and Decision Outcome step 4 (line 65): "Feature 2's spec and plan" | Major | `pipeline/features/feature-2-parts-reservation.md` is Verified and baselined at v2.0 (Status row, line 5). Lines 264 and 268 are recorded evidence of commands that were run (`pipeline-status.ps1 -Feature 2`, `check-traceability.ps1 -Feature 2 ...`). Replacing them with Python commands rewrites a historical record of what was executed, and `_index.md` (Traceability note) says approved specs are baselined and not edited. D3 protects only accepted ADRs, not baselined specs or plans. Resolve: leave Feature 2's spec and plan as written (like ADR-006) and cover them in the path map, or state the change-control route and why the evidence may be rewritten. **Re-review: closed.** Step 4 and the allowlist leave Feature 2's spec and plan as written. (The path-map reference is raised under DR-6.) | reviewer-agent (design) | Feature 2 spec and plan left as written; covered by the path map. Step 4 and the allowlist say so. | Closed |
| DR-5 | Context scope (lines 33-38) and Confirmation allowlist (line 83) | Major | The scope list is not complete and the count does not reproduce. With the Confirmation regex, `git grep -l` in the working tree finds 43 files, 6 of them scripts, so 37 others (the ADR says 38; the list is not enumerated, so the Developer cannot check it). Files that match today and are not named: `pipeline/ARCHITECTURE.md` (lines 64, 74; untracked), `pipeline/rules/security-baseline.md` (line 23, a draft rule, so the rule process applies), `pipeline/memory/adr-memory-store.md` (line 3) and `pipeline/memory/memory_store.extracted.json`, `pipeline/runs/next-session-brief.md` (line 50), `.kiro/steering/working-agreement.md` (named). The allowlist (line 83) permits "accepted ADRs", but ADR-011, ADR-012 and ADR-013 itself are proposed and also match, so the grep cannot return only allowlisted files. Resolve: enumerate the files (a table or the output of the command), say what happens to the memory store and the rule file, and widen or reword the allowlist. **Re-review: reopened (wording, not design).** The allowlist and the "S0 log lists the exact set" route are fine. The scope text does not match the repo. (1) Context says 37 files "tracked or untracked"; plain `git grep -l` searches tracked files only: 43 files, 6 of them scripts, so 37 others. With `--untracked` it is 45 (ADR-012 and ADR-013 are untracked). (2) It names `pipeline/ARCHITECTURE.md`, `pipeline/runs/next-session-brief.md` and `memory_store.extracted.json` as files that name a script; none matches the regex now (0 hits each), so they are not in the grep list. (3) `pipeline/plans/_template.md` (tracked, 1 hit) is not named. (4) "four skill files" is five (four SKILL.md plus `references/plan-mode.md`). Resolve: correct the count basis and the file names, or say the list is illustrative and only the command output counts. | reviewer-agent (design) | Scope now names the missing files and says the exact list is produced by the Confirmation command and recorded in the S0 log; allowlist widened to proposed ADRs and the baselined records. Count stated as about 38 (37 measured). Revised 2026-12-09: Scope rewritten: 37 files counted with the Confirmation regex on tracked files (43 minus 6 scripts), named in the ADR; untracked files come from `git grep --untracked` into the S0 log; files with 0 hits removed from the list; `plans/_template.md` added; five skill files. | Resolved, to verify |
| DR-6 | Decision Outcome stage protocol (line 60); Related (line 12); ADR-012 stage table (line 150) | Question | The S0 protocol (tag, branch, dry-run script, code-mode review) and the placement before S1 and S2 are defined in ADR-012, which is `proposed` and has open Blockers (for example its DR-2). The Considered Options and Confirmation do not say whether ADR-013 can be accepted and S0 run if ADR-012 is rejected or changed. Decision for the owner: accept ADR-013 independently with its own stage protocol stated here, or state that acceptance follows ADR-012. Proposed default: restate the minimum protocol (tag name, branch, owner-run script) in ADR-013 so it stands alone. **Re-review: reopened.** The protocol is restated, but step 5 and the Confirmation allowlist still depend on `ai-sdlc/docs/path-map.md`. That file does not exist (there is no `ai-sdlc/` directory) and is defined by ADR-012 (line 103; ADR-012 is proposed with open Blockers). Step 6 also assumes ADR-012's stages S1 and S2. So S0 cannot be completed or verified if ADR-012 changes. Resolve: S0 records the retirement in a file it owns (for example `_index.md`) and the allowlist names that file, or state that acceptance of ADR-013 waits for ADR-012's path map. | reviewer-agent (design) | ADR-013 stands alone; minimum protocol restated in Decision Outcome. Revised 2026-12-09: S0 writes its own `pipeline/runs/s0-retirement-log.md` (retired script, replacement, file list, counts). The path map of ADR-012 is no longer used here; ADR-012 S2 folds the log into it later. | Resolved, to verify |
| DR-7 | Considered Options (lines 52-54); Decision Outcome line 69; Pros and Cons table (lines 90-97) | Minor | Option set omits the ordering alternative the text itself raises (line 69: S0 can run before or after S1), and the other ADR-006 Q-1 limb (wait for two Python-only features) is mentioned in Context but not judged. The table marks D4 "met" for all three options, so it does not discriminate. D4 for A also rests on the known differences in ADR-006 (items the owner confirmed on 2026-11-21); say so. Resolve: add a short reason why S0 before S1 and why not waiting, or a fourth option. **Re-review: closed.** More Information gives the reasons for S0 first and for not waiting; D4 evidence is named in Context. | reviewer-agent (design) | Reasons for S0 first and for not waiting added to More Information. D4 evidence named (pre-S0 parity run). | Closed |
| DR-8 | Context evidence table, row "Parity tests passing" (line 29) | Minor | I ran the suite: the full suite is 173 tests, OK (matches). The file `test_cli_and_parity.py` has 24 test methods, but only the `ParityTests` class (8 test methods, OK when run alone) compares `.ps1` and Python. Writing "parity tests: 24 ran" counts the Sandbox, JSON-shape and regression tests as parity tests. Reword to say 8 parity tests of 24 in the file. **Re-review: closed.** Counted in `test_cli_and_parity.py`: ParityTests 8, RegressionTests 13, JsonShapeTests 3 = 24. I did not re-run the suite. | reviewer-agent (design) | Reworded: 8 parity tests of 24 in the file. | Closed |
| DR-9 | Confirmation, bullet 4 (line 85) | Major | "check by a test that stubs the launcher lookup" is not checkable as written. `.githooks/pre-push` is a POSIX sh script and `scripts/tests/` has no test that runs it. Name where the test lives, how it runs on Windows (needs sh from Git for Windows) and what it asserts (exit code non-zero and the message text). Also the Confirmation bullet 1 compares Python commands before and after S0, which cannot detect a behaviour difference from the removed `.ps1` (S0 deletes the parity tests in the same change); say the pre-S0 parity run is the evidence for D4. **Re-review: closed.** Test file, runner (`sh` from Git for Windows) and assertions are named; the pre-S0 run is named as D4 evidence. A detail is raised as DR-14. | reviewer-agent (design) | Test named (`scripts/tests/test_pre_push_hook.py`, new) with what it asserts; pre-S0 parity run named as D4 evidence. | Closed |
| DR-10 | Confirmation, bullets 2 and 3 (lines 83-84) | Minor | "Expected exit: only those files appear" does not give an exit code (`git grep` exits 0 when it finds a match). `ls scripts/*.ps1` is shell specific and its failure code differs by shell. Give a check with a defined result, for example `git ls-files -- "scripts/*.ps1"` printing nothing. **Re-review: closed.** Checks now have defined results. Today `git ls-files -- "scripts/*.ps1"` prints 7 files, as expected before S0. | reviewer-agent (design) | Checks reworded: `git ls-files` prints nothing; a script compares the grep list with the allowlist. | Closed |
| DR-11 | Decision Drivers D5 (line 48); Decision Outcome step 1 | Minor | D5 says the files remain "under a tag". A local tag is not a backup. The remote is public (security-baseline rule), and pushing a tag needs the owner. Say that `pre-S0` is pushed to origin before the `git rm`, and add that to the Confirmation (`git ls-remote --tags origin pre-S0`). **Re-review: closed.** Step 1 pushes the tag before `git rm` and the Confirmation checks the remote. No `pre-S0` tag exists yet, as expected. | reviewer-agent (design) | `pre-S0` is pushed to origin before the `git rm`; `git ls-remote` added to the Confirmation. | Closed |
| DR-12 | Decision Outcome steps 4 and 5; Decision Driver D3 (line 46) | Minor | Step 4 edits `_index.md`, which holds the ADR-006 row ("the `.ps1` scripts stay until retired") and the Developer gate command (`scripts/check-gates.ps1`). ADR-000 allows only the status line to change on an accepted ADR and the index row follows it. Say exactly which index lines change (the gate command and a retirement note) and that the ADR-006 row text is left or follows the status rule, so D3 is true. **Re-review: reopened.** The ADR-006 row is left alone (good). But `_index.md` has two lines that match the retirement regex: line 33 (gate named as `scripts/check-gates.ps1`) and line 62 (Feature 2 start condition: `powershell -NoProfile -File scripts/check-gates.ps1 -Role Developer -Feature 2`). "Only the Developer gate command" names neither exactly, and `_index.md` is not in the allowlist, so both must change. Resolve: name lines 33 and 62 (or the two sentences) in step 5. | reviewer-agent (design) | Only the Developer gate command and one retirement note change in `_index.md`; the ADR-006 row is left alone. Revised 2026-12-09: Step 5 names the two `_index.md` lines (33 and 62) that change; ADR-006 row left alone. | Resolved, to verify |
| DR-13 | Decision Outcome step 2 (line 63) and Context line 37 (`test_guard_shell.py`) | Minor | In `scripts/tests/test_guard_shell.py` only line 295 (`powershell -NoProfile -File scripts/pipeline-status.ps1 -Feature 2`, expected ALLOW, IR-9) names a retired script. Lines 133-142 use `x.ps1` download payloads for IR-4, and they must not be touched by a blanket `.ps1` replacement. State this and that IR-9 coverage is kept by replacing line 295 with the Python command, not by deleting it. **Re-review: closed.** Confirmed in `test_guard_shell.py`: line 295 is the only retired-script name; lines 133-142 are `x.ps1` payloads. Step 4 says so. | reviewer-agent (design) | Step 4 states that only line 295 changes and the IR-4 `x.ps1` payloads are untouched. | Closed |
| DR-14 | Confirmation, bullet 4 (`scripts/tests/test_pre_push_hook.py`) | Minor | `.githooks/pre-push` calls `scan` only inside `while read ... done` over stdin ref lines. A test that runs the hook with an empty PATH and no stdin lines exits 0 and prints nothing, so it would fail the "non-zero exit and message" assertion for the wrong reason. Also `command -v python` can succeed for the Windows Store alias stub (ADR-014 Consequences). Resolve: say the test pipes one non-delete ref line (local sha not all zeros) into the hook, and whether the alias stub case is in scope. | reviewer-agent (design) | The hook test feeds one ref line on stdin (empty stdin exits 0 without scanning); stated in the Confirmation. | Resolved, to verify |
| DR-15 | Design review table, rows DR-1 to DR-13 | Minor | The header has 7 columns (ID, Item, Severity, Comment, Raised by, Resolution, Status) but rows DR-1 to DR-13 have 6 cells: the `Raised by` cell is missing, so the Resolution and Status sit one column to the left in a rendered table. DR-14 and later follow the 7-column format. Resolve: the maker adds the missing `Raised by` cell to DR-1 to DR-13 (I did not change the row structure). | reviewer-agent (design) | Rows restored to seven cells (Raised by re-inserted where my earlier script overwrote it). | Resolved, to verify |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-09 | Proposed, after the owner chose to retire the `.ps1` scripts before the layer move (ADR-006 Q-1 approval recorded) | Architect agent (assistant, on the owner's instruction) |
