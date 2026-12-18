<!-- discovery: discovery-003 -->
# Discovery report

## Scope
Refresh of baseline version 2 (workflow discovery-002, commit 67395df, 224 facts) on branch final/discovery-003. Roots: backend, frontend, e2e, README.md (110 tracked files in scope, F-0006). Code read at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Stack now: Java 21, Spring Boot 4.0.10, React 19 (Vite, TypeScript), Playwright e2e, SLA feature (feature-004) [F-0009, F-0010, F-0231].

## How the refresh ran
- `discovery scan --since 67395df --refresh`: 5 scan facts changed (F-0006 to F-0010), 2 added (F-0231, F-0232), 12 derived facts flagged. `discovery impact --since 67395df`: 105 changed files, 96 facts citing them, advice "full rediscovery" (ratio 0.505; the ratio counts new facts too).
- Stages: repository-discovery, code-analysis, architecture-runtime, build-test-deploy, debt-risk, validation. Reviewer passes on repository-discovery and code-analysis (no Blocker; the Major F-0073 was fixed).
- Ledger movement of the 224 facts of v2: 111 carried forward unchanged, 109 superseded (new fact with provenance, old fact kept), 4 scan facts rewritten in place (F-0006, F-0007, F-0009, F-0010). New facts: 113 (F-0231, F-0232, F-0233 to F-0343), of which 3 are already superseded. Ledger: 337 facts.

## Commands run (committed results)
`sdlc-docs/state/workflows/discovery-003/commands.json`, 2026-12-18T14:46:51Z, code commit 1434933, committed in f584974 [F-0343]:
- backend `mvn -B test`: exit 0, 352 tests, 0 failures [F-0330].
- frontend `npm run build`: exit 0 [F-0331].
- frontend `npx vitest run`: exit 0, 7 files, 46 tests [F-0332].
- e2e `npx playwright test`: exit 0, 14 passed, backend on 18080, frontend on 4200 [F-0333, F-0335].
The results file records no tool versions (F-0343, F-0271). No coverage figure exists (F-0270).

## What was validated
validator-agent wrote 110 verdicts: 109 validated, 1 contradicted (F-0334, restated as F-0343, validated), 0 unverifiable. `discovery check --strict` exits 0. Validated scope: all live facts that are not Unknown and had no verdict (stack, scan, SLA and endpoint, run results, debt-risk facts).

## What was not validated
- The 19 Unknown facts (see confidence-and-gaps.md).
- Carried-forward facts whose verdict dates from earlier workflows (discovery-001, discovery-002) and whose cited files did not change; they were not re-verdicted.
- The validator did not run git; scan file counts were checked from directory listings. The statement that commands.json was committed in f584974 rests on the earlier check.
- The e2e specs' content and 27 of 35 backend test files were not read.

## Known defects of the tools seen in this run
See FINDINGS-8 (scan test-file regex F-0008, impact ratio, usage-log totals).
