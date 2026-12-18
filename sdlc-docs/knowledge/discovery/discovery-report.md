<!-- discovery: discovery-002 -->
# Discovery report

Workflow discovery-002 (rescan) on repository ServiceForge, branch `demo/discovery-rescan`, branch tip 619b818b36e992330c45e68be908884b89bed5ae. This report builds on baseline 1 (discovery-001, branch `discovery/serviceforge-baseline`). Counts and gaps are in [confidence-and-gaps.md](confidence-and-gaps.md). The rescan stages are not all finished: this version covers the debt-risk stage. The orchestrator runs `discovery check`; the maker did not.

## Scope

Discovery roots: `backend`, `frontend` and `README.md`, 76 tracked files at 79d4ec08c5 [F-0006]. Backend 51 files, 25 of them test files [F-0007]. Frontend 24 files, no tests [F-0008]. To compare code with rules, a few files outside the roots were also read: the project rules under `sdlc-docs/knowledge/development/` (for example [F-0062], [F-0135]), the draft security baseline `ai-sdlc/config/security-baseline.md` [F-0167][F-0200], and the `pipeline/` listing and `.gitignore` [F-0202]. For the debt-risk stage the maker also read the bug record `sdlc-docs/state/workflows/bug-005/bug.md` and the earlier review files; these are state files, not ledger facts, and no claim of this report rests on them except the status of the CORS item, which is stated as read from the record. The feature specs were not read [F-0172].

## Commits

| Commit | Role |
|---|---|
| 08c07dfce2f64e023c1b1a4ee497620b360074f9 | Baseline 1 product code. Facts such as [F-0008] and [F-0009] still cite it; the baseline 1 validation commands [F-0140][F-0141] ran there |
| 9d20279710f09c16a78b1683868b22a0dee4685f and earlier baseline 1 commits | Other baseline 1 facts. The orchestrator stated at baseline 1 that the product code was unchanged between them. Neither the maker nor the validator ran git to confirm this |
| 79d4ec08c53aad517333c698db7573699118e639 | Rescan: scan facts [F-0006], [F-0007], [F-0010] and code facts [F-0206] to [F-0217] |
| 60f38fea21413e19a16957c6c12239782ac984ee | Commit at which the latest validation commands ran, at 2026-12-13T16:14:51Z [F-0220] |
| 619b818b36e992330c45e68be908884b89bed5ae | Branch tip. The results file was committed here [F-0220]; facts [F-0218] to [F-0230] cite it. The test tree and `frontend/src` at 60f38fe equal those counted at 79d4ec08c5, per the orchestrator's `git diff`; no fact records that diff |

## Commands run and results

The orchestrator ran these commands at 60f38fe, recorded at 2026-12-13T16:14:51Z in `validation-commands.json` [F-0220]:

| Name | Command | Directory | Exit code | Time | Result |
|---|---|---|---|---|---|
| backend-tests | `mvn -q -B test` | `backend/` | 0 | 49.9 s | The recorded tail holds 20 log lines and no test summary, so the number of tests and their outcomes are Unknown [F-0218][F-0221] |
| frontend-build | `npm run build` | `frontend/` | 0 | 8.7 s | Development build, initial total 2.48 MB [F-0219]; no warning or error line in the recorded tail [F-0222] |

The earlier run at 08c07df gave the same exit codes in 45.0 s and 5.5 s and the same bundle sizes [F-0140][F-0141]. The scan facts [F-0006], [F-0007] and [F-0010] come from `discovery scan` at the rescan commit. The maker and the validator have no shell. The maker used the text-search tool for the facts [F-0223] to [F-0227]; this is a search of the working tree, not a run of the application.

## What was validated

At baseline 1 the validator-agent checked all 177 live non-Unknown facts in four batches:

| Batch | File | Facts | validated | contradicted | unverifiable |
|---|---|---|---|---|---|
| 1 | `verdicts/discovery-001-1.jsonl` | 50 | 50 | 0 | 0 |
| 2 | `verdicts/discovery-001-2.jsonl` | 50 | 49 | 1 | 0 |
| 3 | `verdicts/discovery-001-3.jsonl` | 50 | 48 | 1 | 1 ([F-0160]) |
| 4 | `verdicts/discovery-001-4.jsonl` | 27 | 23 | 1 | 3 ([F-0180], [F-0181], [F-0182]) |
| **Total, batches 1 to 4** | | **177** | **170** | **3** | **4** |
| 5 (restated facts) | `verdicts/discovery-001-5.jsonl` | 3 | 3 | 0 | 0 |

The three contradicted facts were restated as [F-0203], [F-0204] and [F-0205], which batch 5 validated. Method: `cross-check` against the source files, except the two validation-run facts, which were checked by `command` against `validation-commands.json`.

Rescan facts [F-0206] to [F-0230] have no verdict yet. The scan facts [F-0006], [F-0007] and [F-0010] were rewritten at the rescan commit, and any baseline 1 verdict on them relates to the earlier text. The status of the whole ledger is computed by `discovery status`, which the maker did not run.

## What was not validated

- **Unknown facts.** They have no source and are not checked by design. Each is listed in [confidence-and-gaps.md](confidence-and-gaps.md) with the evidence that would close it (for example [F-0043], [F-0168], [F-0178], [F-0221], [F-0229], [F-0230]).
- **4 unverifiable facts.** [F-0160] needs a packaging run. [F-0180], [F-0181] and [F-0182] are support-status statements from general knowledge and need a person to check the vendor pages.
- **Rescan facts**, all of them, until the validation stage runs.
- **Files outside the roots**, apart from the rule and baseline files named under Scope. This includes the feature specs [F-0172], the push-check scanner [F-0201] and any deployment material [F-0043].
- **Parts of the roots not read**: 17 of the 25 backend test files were not read for content, and the other eight were read mostly in part [F-0230][F-0204]. The content of `frontend/package-lock.json` was not read, and no fact records a change to it in the rescan [F-0183].
- **Absence claims** come from reading files or from a text search, not from a compiler or a run: for example [F-0124], [F-0205], [F-0213], [F-0214], [F-0215], [F-0217], [F-0227]. Markers and deprecation text were searched in `backend/src` and `frontend/src` and found nothing [F-0223][F-0224][F-0225][F-0226]; calls into deprecated framework APIs are not shown [F-0198].

## Debt and risk summary

The detail is in `technical-debt/debt-inventory.md`, `technical-debt/improvement-backlog.md`, `security/security-baseline.md` and `security/dependency-risks.md`. The backlog proposes and schedules nothing.

Top risks, in the maker's suggested order:

1. Three data-changing endpoints have no authentication: `POST /api/jobs`, `POST /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` [F-0228]. The data is mock and the baseline accepts open endpoints until a spec says otherwise; whether the specs say so is Unknown [F-0172].
2. Dependency vulnerabilities are Unknown: no scan was run and none is configured [F-0178][F-0179]. Spring Boot 3.2 and Angular 17 are likely out of support, from general knowledge and not verified [F-0180][F-0181].
3. Feature 1 booking checks then saves with no lock, and `changeJobStatus` writes `Job.status` under a different lock [F-0189][F-0210]. Not run.
4. Cancelling a job does not release its reserved parts, and no code releases a reservation [F-0210][F-0099].
5. The CORS method list omits PATCH although the PATCH endpoint exists [F-0216]. No frontend code calls it and no backend test mentions CORS [F-0214][F-0227]. The owner has held it as bug-005, a change request with status Deferred (option B, deferred into the frontend feature that first calls the PATCH). Nothing is fixed in this run, and the browser outcome is Unknown [F-0229].
6. Test evidence is thin: no frontend test, coverage not measured, test counts and outcomes of the latest run Unknown, and most backend test content unread [F-0187][F-0188][F-0221][F-0230].
7. Response bodies for unhandled failures (405, 415, unknown route, two unmapped exceptions) are Unknown, and a rule asks for an `ApiError` body [F-0059][F-0102].

## Limits

- The validator had no shell. At baseline 1 it read the working tree, not the commit, and could not check the commit or the branch recorded in each fact's source (verdict on [F-0006]).
- The maker had no shell either. The commit equivalence across the cited commits rests on the orchestrator's statements.
- The baseline 1 limit on the wording of [F-0010] no longer applies: the fact now states 11 dependencies and 4 devDependencies.
- No fact records a change to the frontend lock file in the rescan, so none is claimed [F-0183].
- Reviewer items remain open from baseline 1 and from the rescan reviews; see [confidence-and-gaps.md](confidence-and-gaps.md).
