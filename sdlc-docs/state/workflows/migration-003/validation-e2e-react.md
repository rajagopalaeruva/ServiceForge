# Run on React (migration-003, parity check before removing Angular)

Status: evidence note written by the Tester. Not a sign-off.

## Setup
- Command: `FRONTEND=react npx playwright test` in `e2e/` (Playwright 1.66.0), detached, output in `$env:TEMP\sf-e2e-react.txt`.
- Frontend: `npm run dev` in `frontend-react/` on 4200. Backend: `java -jar backend/target/serviceforge-backend-0.1.0.jar --server.port=18080` (no mvn run).
- Jar (provenance unknown, F5-20): SHA256 `4BD321136DA5752D45FD15BD3BB62E0E74DA69197FAF510A9297A47E1B139EAE`, size 21341113 bytes.
- Specs and `frontend-react/` were not changed.

## Result
14 passed, 0 failed, 0 skipped. Run time 55.4 s (wall 56.6 s).

| # | Flow | Result |
|---|---|---|
| 1 | booking F4 book a job | pass |
| 2 | booking F5 needs all fields | pass |
| 3 | booking F6 conflict | pass |
| 4 | control: recorder catches closed port 18999 | pass |
| 5 | load F1 subtitle shows the real em dash | pass (plain; `test.fail()` applies only on Angular) |
| 6 | load F1 page loads | pass |
| 7 | load F2 first technician jobs | pass |
| 8 | load F3 switch technician | pass |
| 9 | reserve F7 happy path | pass |
| 10 | reserve F8 needs part and quantity | pass |
| 11 | reserve F9 insufficient stock | pass |
| 12 | reserve F10 form lines, back and cancel | pass |
| 13 | stock F11 refresh | pass |
| 14 | stock F12 load failure | pass |

Every flow that records requests reported 0 page requests to :8080.

## Differences in text or layout
None found by the specs. Specs assert only what they check; no visual comparison was done.

## Cleanup
Ports 4200, 18080 and 8080 are free after the run. The Playwright teardown stopped the servers. The remaining java (IDE Maven) and node (Kiro) processes were not started by this run.

## Run 2 (default 8080, env override)
- React default API base is now http://localhost:8080/api (RV-1 A). e2e/playwright.config.ts passes VITE_API_BASE_URL=http://localhost:18080/api to the React dev server (webServer env). No spec changes.
- Result: 14 passed (56.5 s), FRONTEND=react. Every flow logged page requests to :8080: 0, so the app used 18080.
- Same jar, SHA256 4BD321136DA5752D45FD15BD3BB62E0E74DA69197FAF510A9297A47E1B139EAE.
- Cleanup: ports 4200, 18080 and 8080 free afterwards; nothing started on 8080.
