# poc-e2e: the 12 flows as Playwright tests, run on the Angular app (migration-003)

Status: executed on Angular only. React not run (no React app used here).

## Evidence

| Field | Content |
|---|---|
| Command | `npx playwright test` in `e2e/`, with `FRONTEND=angular` and `ANGULAR_DIR=$env:TEMP\sf-base-angular\frontend`; started detached, output in `$env:TEMP\sf-e2e-run2.txt` |
| Code state | Angular: worktree of tag `migration-003-base`, with `environment.ts` pointing to `http://localhost:18080/api` (Q1 option B). Backend: existing `backend/target/serviceforge-backend-0.1.0.jar` run with `java -jar ... --server.port=18080` (no build, no `mvn clean`). The jar's file date is 1980-02-01 (reproducible build), so it does not show when it was built; it was not compared with the source. e2e files are untracked. |
| Totals | Final run (run 3): 14 run, 14 passed (13 plain, 1 expected failure F1 dash), 0 skipped. Run time 1.0 min (tester); the product session re-run took 1.1 min. Run 2 (before the F1 split and the control): 12 run, 12 passed, 50.2 s. |
| Run 1 (before fixes) | 12 run, 6 passed, 2 failed (F1, F4), 4 did not run (F2, F3 after F1 in serial mode; F5, F6 after F4). Causes below. |
| Ports | 4200, 18080 and 8080 were free before both runs and 4200, 18080 and 8080 were free after the last run. A Maven daemon java process (pid 29232) that was already running was left alone. |

## Per flow (run 2)

| Flow | Spec | Result | Time |
|---|---|---|---|
| F1 Page loads | load.spec.ts | pass (adjusted, see below) | 363 ms |
| F2 First technician's jobs | load.spec.ts | pass | 297 ms |
| F3 Switch technician | load.spec.ts | pass | 376 ms |
| F4 Book a job | booking.spec.ts | pass | 651 ms |
| F5 Booking needs all fields | booking.spec.ts | pass | 852 ms |
| F6 Booking conflict | booking.spec.ts | pass | 416 ms |
| F7 Reserve parts, happy path | reserve.spec.ts | pass | 655 ms |
| F8 Reserve needs part and quantity | reserve.spec.ts | pass | 464 ms |
| F9 Reserve, insufficient stock | reserve.spec.ts | pass | 551 ms |
| F10 Reserve form lines, back and cancel | reserve.spec.ts | pass | 774 ms |
| F11 Refresh stock | stock.spec.ts | pass | 1.0 s |
| F12 Stock load failure | stock.spec.ts | pass | 309 ms |

Specs run in file-name order (booking, load, reserve, stock), not the order in the assessment table. The order does not matter because each file gets a fresh backend.

## Restart mechanism (fresh seed before each spec file)

- **Tried and worked: restart inside one run.** `playwright.config.ts` starts the backend once as a `webServer` entry. Each spec file calls `freshBackendPerFile()` (`e2e/support/fixtures.ts`), a `beforeAll` that calls `restartBackend()` (`e2e/support/backend.ts`). That function stops whatever listens on port 18080 (PowerShell `Get-NetTCPConnection` then `Stop-Process`), starts `java -jar <jar> --server.port=18080` detached with output to `$env:TEMP\sf-e2e-backend-restart.log`, and polls `GET /api/technicians` until it answers. A `globalTeardown` stops the last restarted backend, because the `webServer` only knows its first process.
- **Time per restart:** run 2: 7.5, 7.1, 6.9, 7.0 s (4 restarts, about 28.5 s of the 50.2 s). Run 1: 8.9, 6.8, 8.3, 6.9 s.
- The backend started by the `webServer` entry is replaced by the first restart, so one start is wasted (about 7 s). It is kept because Playwright requires the `webServer` entry to wait for readiness and to own the first process.
- **Why it is safe:** it kills by listening port 18080 only. The precheck that 4200 and 18080 are free is still done by hand before a run.
- The fallback (one `npx playwright test <file>` per spec file, with `NO_RESTART=1`) was not needed. The `NO_RESTART` switch exists in the code but was not exercised.
- Playwright did not report an error when the `webServer` backend process was killed during the run.

## 8080 check
Updated in run 3 (RV-3 A). Every test has an auto fixture (e2e/support/fixtures.ts): a context-level request listener that records, per test, every URL containing :8080 and every /api/ request. assertNo8080() runs in an afterEach and asserts that test's list is empty, so a hit fails only its own test and the log line names the test. Run 3: 0 page requests to :8080 in all 13 flow tests. The request fixture of F11 is not a page request, so the recorder cannot see it; F11 asserts instead that the response URL is exactly http://localhost:18080/api/jobs/1/reservations and does not contain :8080.

**Positive control (e2e/control.spec.ts, passed).** Port 8080 is never used, so the control does not touch it. It attaches the same recorder function (attachRecorder, the one the guard uses) with the marker :18999 to a fresh context and opens http://localhost:18999/x (a closed port). The connection is refused, the request event still fires, and the recorder logged GET http://localhost:18999/x. This proves the recorder code path catches a request that is refused; it does not prove the literal marker :8080 (a single constant, MONITORED). Port 18999 was free before and after.

## Adjustments to the assessment text

| Flow | Adjustment | Reason |
|---|---|---|
| F1 | Changed in run 3 (owner decision RV-4 A). The spec expects the real em dash U+2014 only: `Feature 1 — Technician Availability Calendar`. It is its own test, `F1 subtitle shows the real em dash`, and on Angular it is marked `test.fail()` (only when `FRONTEND` is `angular` or unset). With `FRONTEND=react` it is a plain test and must pass. The rest of F1 (3 technician buttons, bold first technician, stock table) is a separate test, `F1 page loads`, so a dash failure cannot hide other checks. | The Angular source (`frontend/src/app/app.component.html`, bytes `C3 A2 E2 82 AC E2 80 9D`) has a double-encoded em dash, so the page shows mojibake. **Known, listed difference: F1 dash fails on Angular on purpose; it shows as an expected failure (x in the list output) and the run stays green.** If the Angular app is ever fixed, `test.fail()` turns this test red (unexpectedly passing), which is the signal to remove the annotation. |
| F4, F5, F6 (selectors only) | Start and end inputs are found with `getByLabel('Start time', { exact: true })` and `getByLabel('End time', { exact: true })` (RV-11c). | Run 1: `getByLabel(/^Start/)` did not match and F4 timed out; the cause is `Unknown` (not investigated). The template labels are exactly `Start time` and `End time` (`technician-calendar.component.html:76-83`). Exact strings now fail if a React label differs. |

No expectation was weakened for any other flow.

## Differences between the assessment flow text and the real Angular behaviour

1. F1: subtitle dash, listed as a known difference (expected failure on Angular), see Adjustments.
2. The assessment does not give the label text of the booking inputs. The real labels are "Customer name", "Start time", "End time" (button "Book job"). The React app must keep them for the specs to pass.
3. F7: the status text matched the assessment pattern `Reserved for job #3 (Globex, <start>): 2 x Thermostat.` with a start such as `YYYY-MM-DDTHH:mm:ss`; the test checks the date and time with a pattern, not a fixed value.
4. F8: the assessment says "the form with legend". Run 3 also asserts the group role named `Reserve parts for job #1` (the fieldset legend), plus the text and one `Part (line n)` select.
5. F11: `POST /jobs/1/reservations` through the Playwright `request` returned 201, as the assessment states for the backend.
6. No other difference found. F2 (order by start), F3 (bold technician, "No jobs scheduled yet." and no table), F5 (no POST after clicking), F6 (two phrases, rows unchanged), F9 (line kept, stock unchanged), F10 (lines and Remove buttons) and F12 behaved as written.

## How the specs avoid hardcoded dates

`seedDate()` reads the date part of the Acme Corp row start from the page. F6 uses that date (10:00 to 10:30, which overlaps Acme 09:00-11:00). F4 uses that date plus one day, computed in the test (`addDays`).

## Files

`e2e/playwright.config.ts`, `e2e/support/{fixtures,backend,global-teardown}.ts`, `e2e/{load,booking,reserve,stock,control}.spec.ts`. `e2e/test-results/` holds only `.last-run.json` (run 2 cleared run 1's artifacts). Nothing was committed, pushed or tagged.

## Not verified

- The same flows on React were not run (the em dash test is the one expected to differ).
- `Playwright 1.66.0` is the installed version; the browser build was not recorded.
- The suite is Windows/PowerShell only (backend restart); `backend.ts` throws on other platforms.
- Whether the jar in `backend/target` matches the source at the base tag.
## Run 3 (review fixes RV-3, RV-4, RV-8, RV-10, RV-11)
Command: `npx playwright test` in `e2e/` with `FRONTEND=angular` and `ANGULAR_DIR=$env:TEMP\sf-base-angular\frontend`, detached, output in `$env:TEMP\sf-e2e-run3.txt`. Ports 8080, 18080, 4200 and 18999 were free before and after (separate checks).
Result: **14 tests, 14 passed (1.0 min)**: 12 flows plus the split of F1 plus the control. Of those, **1 is an expected failure** (`F1 subtitle shows the real em dash`, marked x in the list output). The 13 others are plain passes: F1 page loads, F2 to F12, and the control. Restarts: 9.6, 8.3, 9.1, 8.5 s.
| Row | What changed |
|---|---|
| RV-3 | Per-test recorder (no shared array), positive control in `control.spec.ts`, F11 asserts the `request` fixture URL is on 18080, log line reworded. |
| RV-4 | F1 expects U+2014 only; Angular failure is expected and listed (see Adjustments). |
| RV-8 | Playwright 1.66.0 is the version reported by `npx playwright --version` in this session. The React package versions in `poc-result.md` are marked as reported by the developer. |
| RV-10 | Variable names kept: `FRONTEND` (angular default, or react) and `ANGULAR_DIR` (required for angular). The assessment calls the switch `E2E_APP`; the difference is recorded in `poc-result.md`. The suite is Windows-only and the config says so; `backend.ts` throws a clear error on other platforms. |
| RV-11 | (a) `waitForTimeout` removed from F5 and F11: each now waits for a later, unrelated response (switch technician) as a barrier, then checks the request log (no POST for F5, no GET /api/parts for F11). (b) `mode: 'serial'` removed from all specs; the flows do not depend on each other. (c) Start/End labels exact. (d) F8 asserts the group role; F1 asserts exactly 3 technician buttons. (e) Not changed: `seedDate` reads the day from the backend data shown on the page, so it is the seed day by construction; a midnight crossing changes the data and the page together. |
