<!-- discovery: discovery-004 -->
# Confidence and gaps
Workflow discovery-004 (refresh of version 2, baseline commit 67395df) at commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c. Ledger: `sdlc-docs/knowledge/discovery/facts.jsonl`. Counts are from `discovery status` and from the verdict files; no command was run on the product (`run-commands` was off by owner decision).
## Counts
| Group | Count | Notes |
|---|---|---|
| Facts in the ledger | 328 | 226 at the start of the refresh (224 of version 2 plus the 2 scan facts F-0231 and F-0232), 102 added (F-0233 to F-0334) |
| Effective status: Validated | 213 | |
| Effective status: Human Approved | 1 | F-0203 (a statement about `MockDataStore`, file unchanged). F-0204 and F-0205 were Human Approved and stale; the owner had them superseded by F-0290 and F-0264, which are not approved |
| Effective status: Unknown | 20 | all listed below |
| Effective status: Superseded | 94 | 9 in version 2, 85 in this refresh |
| Active facts that are not Unknown | 214 | confidence high 142, medium 70, low 2 (F-0158, F-0326) |
| Active Inferred facts | 58 | these rest on other facts and are listed below for the owner |
## What was validated
* 100 facts had no verdict and were checked in this run by two validator passes (verdict files `discovery-004-1.jsonl` and `discovery-004-2.jsonl`): 100 validated, 0 contradicted, 0 unverifiable. Methods: 97 cross-check, 3 test (F-0284, F-0285, F-0330, read against `SlaCalculatorTest`; no test was run).
* 114 active facts keep a verdict from an earlier run (discovery-001 and discovery-002), written at older commits: 56 of them were stale and the maker re-read them at this commit and moved their source commit; 58 were not stale by the brief's rule and were carried untouched. The validator did not check them again in this run. The refresh found 7 carried facts that were wrong (F-0079, F-0099, F-0119, F-0122, F-0148, F-0170, F-0195, all restated), so a carried fact is not proof that it is still true.
* No command result exists for this commit [F-0300]. No verdict uses the method `command`.
## Gaps: every Unknown fact
| Fact | Gap | Evidence that would close it |
|---|---|---|
| [F-0042] | Owners of packages and components | CODEOWNERS or a maintainer list from the owner |
| [F-0043] | Packaging, deployment, CI | The deployment description or pipeline from the owner; none is in the repository |
| [F-0128] | Behaviour under load | A load test run on a free port |
| [F-0129] | Logging, monitoring, health checks of the running backend | A run with the log captured; the code has no logging call [F-0331] |
| [F-0143] | Test case count and outcomes in the 2026-12-13 run | The Surefire reports of a run without `-q` |
| [F-0165] | Hosting and release process | The owner's description |
| [F-0168] | Secrets or personal details in git history | A secret scan over history (B-05) |
| [F-0178] | Known vulnerabilities of dependencies | A dependency scan (B-02) |
| [F-0183] | Exact installed dependency versions | A read of `package-lock.json` and a Maven dependency tree |
| [F-0201] | Whether the framework's push check is enabled and what it found | The hook configuration and a run of the check |
| [F-0221] | Test outcomes of the 2026-12-13 run | Same as F-0143 |
| [F-0229] | What a browser receives for the CORS preflight of PATCH | A preflight request against a backend on a free port (not 8080) |
| [F-0300] | Whether tests pass and the frontend builds at this commit | `discovery run-commands` after the owner installs the packages |
| [F-0301] | Required Node.js version | An `engines` field or `.nvmrc`, or the owner's statement |
| [F-0302] | Response bodies for 405, 415, unknown routes and the two unmapped exceptions | A run of those requests, or a read of `WrongContentTypeIsKnownGapTest` |
| [F-0303] | Test coverage as a figure | A coverage tool configured and run (B-11) |
| [F-0304] | Maven, JDK, Node and npm versions | The versions printed by a run |
| [F-0305] | What the 35 backend, 7 frontend and 5 e2e test files assert | A read of the test files (B-10) |
| [F-0306] | Support status and vulnerabilities of the current versions | The vendors' support pages and a scan (B-03) |
| [F-0333] | Whether any spec states who may call `POST /api/jobs` | A read of the Feature 1 requirements |
## Contradicted and unverifiable facts
`discovery status` still lists seven facts from earlier runs as gaps. All seven are superseded and no current document cites them:
* Contradicted at an earlier run: F-0098 (replaced by F-0203), F-0156 (by F-0204, then F-0290), F-0176 (by F-0205, then F-0264).
* Unverifiable at an earlier run: F-0160 (restated as F-0241), F-0180, F-0181, F-0182 (the support statements from general knowledge; replaced by the Unknown F-0306).
No active fact is contradicted or unverifiable.
## Low-confidence facts
* [F-0158] The response-time test may fail on a slow machine; it was not observed to fail in the one earlier run.
* [F-0326] Test areas inferred from file names only.
## Facts that need a person (for baseline-approval)
* Human Approved status of the replacements for F-0204 and F-0205: F-0290 (backend test layout) and F-0264 (no unsafe HTML in the frontend). The owner decides at baseline-approval; they are validated, not approved.
* Architecture and flow assumptions that rest on reading several places (Inferred): [F-0293] booking flow, [F-0294] read flows, [F-0295] how the two features meet in the store, [F-0296] two-process runtime, [F-0297] backend layering, [F-0309] reservation flow, [F-0310] error flow, [F-0321] status change flow, [F-0262] the pair works only on one machine by default, [F-0283] no authentication or authorization, [F-0228] three data-changing endpoints are open.
* Facts the refresh superseded because they were wrong in the version 2 ledger (restated): see the list in [discovery-report.md](discovery-report.md).
