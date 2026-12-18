# Review: discovery-002, stage build-test-deploy

Mode: discovery review (checker: reviewer-agent). Artifacts: `sdlc-docs/knowledge/development/build-instructions.md`, `sdlc-docs/knowledge/testing/test-strategy.md`, `sdlc-docs/knowledge/testing/test-execution.md`, facts F-0218..F-0222 in `sdlc-docs/knowledge/discovery/facts.jsonl`, `sdlc-docs/knowledge/discovery/validation-commands.json` (619b818). Checked against `ai-sdlc/stages/discovery/build-test-deploy.md`, `ai-sdlc/stages/discovery/ledger-format.md` and `discovery-skill`.

## Verdict

Changes requested. No Blocker. One Major (RV-1) and one Major (RV-2) should be fixed before a human accepts. This review does not approve anything.

## Findings

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | F-0221 and F-0222 (line counts) | Major | F-0221 says the recorded mvn tail holds 18 log lines. `validation-commands.json` `backend-tests.tail` has 20 entries. F-0222 evidence says the frontend tail has 19 lines. `frontend-build.tail` has 18 entries. The claims about content (no test summary; no warning or error line) are right, but the stated counts are checkable and wrong. Correct both counts or drop them. | reviewer-agent (discovery) | | Open |
| RV-2 | `test-strategy.md`, "Not covered or Unknown", first bullet (415 and 405 handling) | Major | The bullet says whether a test pins 405/415 behaviour is Unknown [F-0102]. The results file now shows `c.s.c.WrongContentTypeIsKnownGapTest` logging `HttpMediaTypeNotSupportedException: Content-Type 'application/x-www-form-urlencoded;charset=UTF-8' is not supported` (`backend-tests.tail`, entries 1 and 6). A test for the wrong-content-type case therefore exists and ran. What it asserts is still Unknown, but "whether a test pins it" is no longer open in the same way, and F-0221 already names this class without the strategy using it. Update the bullet and add a fact for the class, or say why it is left out. Also name `WrongContentTypeIsKnownGapTest` in the "not read" part, since it is not among the five unplaced files. | reviewer-agent (discovery) | | Open |
| RV-3 | Source column of command tables: `build-instructions.md` (Backend table, row "Run the tests"; Frontend table, row "Build"), `test-execution.md` Commands table (rows 1 and 4), `test-strategy.md` Summary (Frontend row) | Minor | The "validated" commands cite F-0140 and F-0141, the earlier runs at 08c07df that the text itself calls superseded. The current validation is F-0218 and F-0219, which also name the command. Cite those, keep F-0140/F-0141 only where the earlier run is described. | reviewer-agent (discovery) | | Open |
| RV-4 | "Commit read" lines in `build-instructions.md` and `test-execution.md` | Minor | Both still say "Commit read: b640c49 (product code identical to 08c07df)". The results are from 60f38fe, and the file counts are from 79d4ec08 (F-0207). Only `test-strategy.md` was updated to say which commit each part comes from. State the commits in the two other documents too. | reviewer-agent (discovery) | | Open |
| RV-5 | `test-execution.md`, Unknown, first bullet: "The scan counts 25 test files [F-0007]" next to a run at 60f38fe | Question | Is the backend test tree at 60f38fe the same as at 79d4ec08, where the 25 files were counted? No fact says so (F-0220 gives only the run commit). If unknown, the sentence should say the run and the count are at different commits. Owner or orchestrator to answer (for example from `git diff 79d4ec08 60f38fe --stat -- backend/src/test`). | reviewer-agent (discovery) | | Open |
| RV-6 | `operations/deployment.md` left unchanged | Minor | Leaving it unchanged is justified. It cites F-0134 (no CI, Dockerfile or compose file) and F-0165 (Unknown hosting), and it already says infrastructure files beyond those were not searched. A file-name search I ran in the workspace found no `Dockerfile`, no `.github/workflows` and no `compose` file outside `frontend/node_modules`. I read only the lines of deployment.md that matched a search, not the whole file. One gap: F-0134 is at commit b640c49, so absence at the current commit has no fact. Optional: restate F-0134 at 619b818. | reviewer-agent (discovery) | | Open |
| RV-7 | F-0140/F-0141 superseded handling (prose only, no `superseded_by`) | Question | Acceptable as it stands. `ledger-format.md` defines `superseded_by` as the id of the fact that restates one "after a contradiction". The two runs are separate observations at different commits (45.0 s vs 49.9 s, 5.5 s vs 8.7 s, same exit codes and bundle sizes), so nothing contradicts and both facts stay true for their commit. The prose "is superseded" in `test-execution.md` is slightly stronger than that: "replaced as the latest record" would be accurate. F-0142 still derives from F-0141, which is fine because the sizes match. Question for the owner: keep both facts without `superseded_by` (recommended), or set it on F-0140/F-0141? | reviewer-agent (discovery) | | Open |
| RV-8 | Facts F-0218..F-0220 against `validation-commands.json` | n/a | Passed. Exit codes 0 and 0, times 49.9 s and 8.7 s, chunk sizes (2.37 MB, 114.75 kB, 5.92 kB, 1.33 kB, total 2.48 MB), commit 60f38fe, at 2026-12-13T16:14:51Z all match. Each cites the results file path with a symbol that occurs in it, and commit 619b818. | reviewer-agent (discovery) | | Resolved |
| RV-9 | Unknown handling | n/a | Passed. Test count and per-test outcomes (F-0143, F-0221), coverage (F-0159), tool versions (F-0164) and hosting (F-0165) are marked Unknown with a cited Unknown fact. `test-coverage.md` is correctly not written. | reviewer-agent (discovery) | | Resolved |
| RV-10 | Stale counts | n/a | Passed. A search of `development/`, `testing/` and `operations/` for "13 tests", "three packages" and "six of eight" finds none in the three documents. `test-strategy.md` uses 25 files, four packages (18/5/1/1) and "eight of the earlier 13", which agree with F-0204 and F-0207. The remaining "13" in `development/coding-standards.md` is outside this stage and is worded as "first 13". | reviewer-agent (discovery) | | Resolved |
| RV-11 | Stage scope | n/a | Passed as far as read. The three named documents and the F-0218..F-0222 facts match Steps 1 to 3 of the stage guide. Nothing was run by the maker, and no coverage or monitoring content was invented. I had no shell, so I did not check with `git` that no other file changed in the stage commits. | reviewer-agent (discovery) | | Resolved |

## Re-review (cycle 1)

Mode: discovery review (checker: reviewer-agent). Re-read: `validation-commands.json`, the three documents in full, and F-0218..F-0222 in `facts.jsonl` (by search). Not run: `git` and `discovery check` (no shell). The empty `git diff 79d4ec0 60f38fe` result is the orchestrator's report; I did not re-run it.

Recount of `validation-commands.json` tails, by counting entries: `backend-tests.tail` has 20, `frontend-build.tail` has 18. Both match the expectation.

| ID | Status | Check |
|---|---|---|
| RV-1 | Resolved | F-0221 now says "20 log lines" and F-0222 evidence says "18 lines". Both agree with my recount. |
| RV-2 | Resolved | The first bullet of "Not covered or Unknown" in `test-strategy.md` now names `WrongContentTypeIsKnownGapTest`, says it ran (log output in the recorded tail, cites F-0218 and F-0221), says what it asserts is Unknown because the class was not read, and says it is in neither the five unplaced files nor the eight read. F-0221 also names the class. No separate fact was added for the class. That is acceptable because the bullet cites F-0221 and the claim is Unknown. |
| RV-3 | Resolved | The validated-command rows in `build-instructions.md` (Backend "Run the tests", Frontend "Build"), `test-execution.md` (rows 1 and 4) and the `test-strategy.md` Frontend summary row cite F-0218 or F-0219 first. F-0140 and F-0141 appear only as "earlier run". |
| RV-4 | Resolved | `build-instructions.md` and `test-execution.md` now give three commits: b640c49 for file contents, 60f38fe for results (F-0220), and 79d4ec08 for file counts (F-0207). |
| RV-5 | Resolved, with note N-1 | `test-execution.md` Unknown and `test-strategy.md` now say the run (60f38fe) and the count (79d4ec08) are different commits, and give the empty diff, attributed to the orchestrator, as the reason the trees are equal. |
| RV-7 | Resolved (wording) | `test-execution.md` now says the earlier run "is replaced as the latest record" instead of "superseded". No `superseded_by` is set, which was the recommended option. The owner has not answered the question in this log, so the default was applied. |

### New findings

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-12 | N-1: the empty `git diff 79d4ec0 60f38fe` result appears only as prose in `test-execution.md` and `test-strategy.md` | Minor | The claim "test tree at 60f38fe equals the tree counted at 79d4ec08" supports how the 25 test files relate to the run. No fact in `facts.jsonl` records it, so a later reader cannot trace it to a commit and path. Optional: add a Discovered fact citing the diff command and the two commits, or keep the attribution to the orchestrator as written. | reviewer-agent (discovery) | | Open |

RV-6 (optional restatement of F-0134 at 619b818) is unchanged and still optional. RV-8 to RV-11 stay as passed. I found no stale counts or contradictions introduced by the revision.

Verdict: RV-1 to RV-5 and RV-7 are fixed. No Blocker and no Major is open. One optional Minor (RV-12) and the optional RV-6 remain. This review does not approve anything; approval is for the human.

## What was checked

Stage guide steps 1 to 4; the three documents in full; `validation-commands.json` in full; F-0218..F-0222, F-0134, F-0140..F-0143, F-0164, F-0165, F-0204 (start only), F-0207 (start only) in the ledger; `ledger-format.md` on `superseded_by`; `deployment.md` by search only. Not run: `discovery check`, `git`.
