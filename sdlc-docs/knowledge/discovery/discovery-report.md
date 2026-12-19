<!-- discovery: discovery-004 -->
# Discovery report
Workflow discovery-004 (refresh) on repository ServiceForge, branch `final/discovery-004`, commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c. It refreshes version 2 (workflow discovery-002, commit 67395df, 224 facts). Nothing was run on the product. Facts are cited as [F-nnnn].
## Scope
Discovery roots: `backend`, `frontend`, `e2e` and `README.md`, 110 tracked files [F-0006]. Backend 67 files, 35 of them test files [F-0007]. Frontend 31 files, 7 of them test files [F-0008]. e2e 11 files, 5 of them test files [F-0231]. Between 67395df and this commit 105 files changed in scope: the frontend was replaced (Angular to React with Vite), the backend moved to Java 21 and Spring Boot 4.0.10 [F-0009][F-0010], an SLA feature was added to the backend and frontend [F-0273], and an e2e package was added [F-0238].
## Commits
| Commit | Role |
|---|---|
| 67395df | Baseline of version 2 and scan base of this refresh |
| 1434933 | Parent state of the branch (state before the previous refresh, run 8, wrote anything) |
| e38fa37 | Commit read in this refresh. Every new fact cites it; 56 stale facts were confirmed against it and their source commit moved to it |
## Commands run and results
* `discovery scan --since 67395df --refresh`: rewrote the five scan facts F-0006 to F-0010 (new counts and versions) and added F-0231 and F-0232; the verdicts of the five replaced facts moved to `history/scan-20261219T061424Z.jsonl`.
* `discovery impact --since 67395df --brief`: 105 changed files, 125 stale facts of 195 cited, ratio 0.641, 70 facts on the carry list, 5 skipped as fresh, 0 with an unresolved commit. After the maker pass: 2 stale of 196 (the two Human Approved facts, later superseded by the owner).
* `discovery check` and `discovery check --strict`: used after each stage; `--strict` exits 0 after validation.
* `discovery run-commands`: NOT run (owner decision). No build, test or e2e command was run. The recorded results in `validation-commands.json` are from commits 08c07df and 60f38fe, when the frontend was another framework, and say nothing about this commit [F-0300][F-0322].
## What changed in the ledger
| Measure | Count |
|---|---|
| Facts at the start (after the scan) | 226 |
| Facts at the end | 328 (102 added) |
| Stale facts confirmed in place, source commit moved | 56 |
| Stale facts superseded (restated or withdrawn) | 66 by the maker, plus 1 closed by an older fact |
| Stale Human Approved facts: not rewritten by the maker, reported to the owner | 2 (F-0204 and F-0205; the owner superseded them by F-0290 and F-0264) |
| Carry-list facts found wrong and superseded | 7 (F-0079, F-0099, F-0119, F-0122, F-0148, F-0170, F-0195) |
| Facts outside both lists superseded | 8 |
| Facts with no old fact behind them | 15 (SLA, e2e, search results, rule-versus-code, gaps) |
Restated facts withdrawn because the stack changed: the frontend facts about the old framework and its build (F-0030 to F-0039, F-0080 to F-0082, F-0110 to F-0112, F-0117, F-0131, F-0142, F-0146, F-0147, F-0161, F-0185 to F-0187, F-0196), the version-support statements (F-0180 to F-0182), and the versions in the pom and package facts (F-0028, F-0133, F-0144, F-0184).
## What was validated
The 100 facts without a verdict (all new facts and the refreshed scan facts) were checked by two validator passes and all 100 are validated; the SLA rules F-0284 and F-0285 were traced line by line and compared with `SlaCalculatorTest` [F-0284][F-0285]. 114 active facts keep a verdict from an earlier run and were not checked again here. Details and limits: [confidence-and-gaps.md](confidence-and-gaps.md).
## What was not validated or known
* Any behaviour that needs a run: test results, build, e2e, response bodies for unhandled errors, CORS preflight of PATCH, load [F-0300][F-0302][F-0229][F-0128].
* Test contents [F-0305], coverage [F-0303], tool versions [F-0304], Node range [F-0301].
* Support status and vulnerabilities of the current versions [F-0306][F-0178].
* Git history for secrets [F-0168]; deployment, hosting and CI [F-0043][F-0165]; ownership [F-0042].
## Documents written or rewritten
`project-overview.md`, `technology-stack.md`, `repository-structure.md` (repository-discovery); `development/coding-standards.md`, `development/design-patterns.md`, `architecture/module-inventory.md`, `architecture/api-inventory.md`, `architecture/database-inventory.md` (code-analysis); `architecture/current-architecture.md`, `component-diagram.md`, `service-dependencies.md`, `data-flow.md`, `integration-map.md` (architecture-runtime); `development/build-instructions.md`, `testing/test-strategy.md`, `testing/test-execution.md`, `operations/deployment.md` (build-test-deploy, written from files only); `security/security-baseline.md`, `security/dependency-risks.md`, `technical-debt/debt-inventory.md`, `technical-debt/improvement-backlog.md` (debt-risk); this report and `confidence-and-gaps.md` (validation). `testing/test-coverage.md` is not written because no coverage figure exists [F-0303].
