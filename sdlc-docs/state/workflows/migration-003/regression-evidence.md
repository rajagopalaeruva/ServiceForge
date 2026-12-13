# Regression evidence: migration-003 (Angular 17 to React)
Stage: validation. Owner: tester-agent. Written by the assistant. Not a sign-off; the human approves the stage. No commit, push, tag or merge was made. Product code, specs and config were not edited.
Tree: branch `demo/migration-react`, HEAD 1f6c488 (= tag `migration-003-base`), uncommitted migration changes. Run on 2026-12-14. Environment: JDK 21.0.2 (`JAVA_HOME=$env:USERPROFILE\.jdks\openjdk-21.0.2`; `mvn -v`: Apache Maven 3.10.0, Java 21.0.2, Windows 11), node v26.13.1 and npm 11.20.0 (as in the baseline; not re-queried in this run), Playwright 1.66.0 (as recorded in poc-e2e.md; not re-queried).
Method: each command ran in its own call, detached, output to a file in `$env:TEMP` (`v3-*.txt`), duration measured by the wrapper script, exit code from `$LASTEXITCODE`. Ports 4200, 18080 and 8080 were free before and after each e2e run and after the backend runs (checked with `Get-NetTCPConnection -State Listen`). Exception: the pre-check output of the React e2e run was lost to a shell error; the run itself proves 4200 and 18080 were free (`reuseExistingServer: false`), and 8080 was checked free right after start and after the run. Everything I started was stopped by the Playwright teardown (ports free afterwards).

## Parity table
| # | Check | Command, cwd | Baseline (source) | Now (measured) | Verdict |
|---|---|---|---|---|---|
| 1 | Backend tests | `mvn -q -B test`, `backend` | 289 run, 0 failures, 0 errors, 0 skipped; exit 0; 47.1 s (assessment s.9, at a1adf2b) | exit 0; 62.7 s; 289 run, 0 failures, 0 errors, 0 skipped, summed from the 25 Surefire `TEST-*.xml` written in this run (72 files in the folder, 47 stale excluded by write time). `git diff --stat migration-003-base -- backend`: empty (0 lines); `git status --short backend`: 0 lines | Pass (count equal, none skipped). Duration 15.6 s longer (machine load not controlled) |
| 2 | Angular build at the tag | `npm run build`, `$env:TEMP\sf-base-angular\frontend` (worktree of the tag; `environment.ts` edited to `http://localhost:18080/api`; `node_modules` is a junction) | exit 0; 5.3 s; main.js 2.37 MB; initial total 2.48 MB (assessment s.9) | exit 0; 10.3 s wall (Angular reports "Time: 7372ms"); main.js 2.39 MB (2,500,893 bytes on disk); initial total 2.50 MB | Pass (builds). Numbers differ from baseline: +5.0 s wall, +0.02 MB. Likely causes (not tested): the edited `environment.ts`, a cold cache, machine load |
| 3 | Angular unit tests | none (no `test` script, no `*.spec.ts` at the tag) | 0 | 0 (not run; nothing exists) | Equal |
| 4 | React unit tests | `npx vitest run`, `frontend-react` | 0 (app did not exist) | exit 0; 6.7 s wall (vitest "Duration 5.41s"); 5 files, 31 tests passed, 0 failed, 0 skipped | Pass (31 vs 0; expected 31) |
| 5 | React build | `npm run build` (= `tsc --noEmit && vite build`), `frontend-react` | Angular: exit 0, 5.3 s, 2.37 MB (not like-for-like) | exit 0; 1.5 s wall (vite "built in 171ms"); 28 modules; `index-*.js` 228.19 kB (71.18 kB gzip), css 1.11 kB, html 0.39 kB | Pass. Smaller than Angular (228.19 kB vs 2.39 MB main.js); an app-for-app size claim is not made beyond these numbers |
| 6 | Playwright flows on Angular at the tag | `npx playwright test`, `e2e`, `FRONTEND=angular`, `ANGULAR_DIR=$env:TEMP\sf-base-angular\frontend`, new jar | 14 tests: 13 plain passes + 1 expected failure (poc-e2e.md run 3: 14 passed, 1.0 to 1.1 min) | exit 0; 14 passed (Playwright 59.9 s; wrapper 61.6 s); 0 failed, 0 skipped; test 5 "F1 subtitle shows the real em dash" shows `✘` = the expected failure (`test.fail()`, Angular only); 13 plain `✓`; every flow logged "page requests to :8080: 0" | Pass, equal to baseline |
| 7 | Playwright flows on React | `npx playwright test`, `e2e`, `FRONTEND=react`, new jar | not applicable (app did not exist); validation-e2e-react.md: 14 passed, 55.4 s / 56.5 s | exit 0; 14 passed (Playwright 54.3 s; wrapper 55.7 s); 0 failed, 0 skipped; test 5 F1 em dash passes plain; flows F1 to F12 plus the control all `✓`; every flow logged ":8080: 0" | Pass: same 14 flows as row 6, F1 plain instead of expected failure |

## F5-20: backend jar
| | Old jar (as found, provenance unknown) | New jar (rebuilt this run) |
|---|---|---|
| Command | unknown | `mvn -q -B -DskipTests package`, `backend`, JDK 21, no `clean`; exit 0; 11.0 s |
| SHA256 | `4BD321136DA5752D45FD15BD3BB62E0E74DA69197FAF510A9297A47E1B139EAE` | `72761A56F7E13B8D38FAD05B17CDB6596361CC7A29ED8BCEF317E0994C30E5C7` |
| Size | 21,341,113 bytes | 21,605,791 bytes |
The two jars differ (hash, +264,678 bytes), so the old jar did not come from the current source (or from another JDK/plugin state; the cause is not investigated). Both e2e runs (rows 6 and 7) used the new jar, built from `backend/` that is identical to the tag. The jar file date is 1980-02-01 (reproducible build), so it cannot show build time; the build exit and the Maven run in this call are the provenance. The earlier e2e results in poc-e2e.md and validation-e2e-react.md used the old jar; the new runs give the same 14/14 result with the new jar.

## project.yaml entries that cannot run as written (finding)
- `frontend-build` (cwd `frontend`, `npm run build`): run from the main tree (read-only). Exit -4058 (ENOENT). First error: `npm error code ENOENT` ... `npm error path ...\ServiceForge\frontend\package.json` / `Could not read package.json`. Reason: the Angular app was deleted in transformation (24 tracked files). `frontend/` holds only untracked `.angular`, `dist`, `node_modules`. A `run-commands` over the whole list would fail on this entry. The assessment (s.7) says the `commit` stage edits the cwd entries; until then this entry is stale.
- `e2e-playwright` (cwd `e2e`, `npx playwright test`, no arguments): run without variables, `playwright.config.ts` throws at load: `Error: ANGULAR_DIR must point to the Angular frontend folder when FRONTEND=angular` (`e2e/playwright.config.ts:32`). The default of `FRONTEND` is `angular`. Needed: `FRONTEND=react`, or `FRONTEND=angular` plus `ANGULAR_DIR`; `JAVA_HOME`/`java` on PATH (JDK 21). I checked this with `npx playwright test --list` (no server started). The assessment s.7 calls the switch `E2E_APP`; the suite uses `FRONTEND`/`ANGULAR_DIR`. The suite is Windows/PowerShell only. `VITE_API_BASE_URL` is set by the config itself for React (no variable needed from the caller).
- The other entries (`backend-tests`, `frontend-react-unit-tests`, `frontend-react-build`) ran as written.

## REST contract: how it was checked, and no more
- `git diff --stat migration-003-base -- backend` is empty (0 lines) and `git status --short backend` is empty: the backend source is unchanged, so the endpoints and the `ApiError` shape (`api-error-contract.md`) are unchanged by this migration.
- Backend tests: 289 run, 0 failures (row 1). They test the contract on the backend side only.
- Flows exercise the contract from both frontends against the same backend: F5 (booking with missing fields: a 400 `ApiError` message is shown, no POST sent), F6 (booking conflict message shown), F9 (insufficient stock message shown), F11 (stock changed outside the UI is shown after refresh; response URL is `http://localhost:18080/api/jobs/1/reservations`), F12 (stock load failure shows an alert and recovers). Result on Angular 14/14 and React 14/14.
- Not done: no direct request-by-request comparison of status codes and bodies between the two frontends; no check of every error response (404, other 400 reasons) from the UI.

## Differences in behaviour found
1. **F1 subtitle dash.** Angular at the tag shows mojibake (`â€”`; source bytes `C3 A2 E2 82 AC E2 80 9D` in `app.component.html`); React shows the real em dash U+2014. The spec test fails on Angular on purpose (`test.fail()`) and passes on React. Owner decision RV-4 A. Found by e2e row 6 vs row 7.
2. **`PartsService.getJobReservations` (`GET /jobs/{id}/reservations`) not ported.** No component calls it. Found in transformation-notes.md; not re-checked in this run by code search.
3. **Stale-answer guard.** React ignores a jobs answer for a technician that is no longer selected; Angular has none (a late answer overwrites). Not visible in any flow; found in transformation-notes.md, not tested here.
4. **Default API base.** Both default to `http://localhost:8080/api` (owner decision RV-1 A); React can be overridden with `VITE_API_BASE_URL` (the e2e config sets it to 18080). Angular has it hardcoded (`environment.ts:3`) and needed the worktree edit to 18080 for the e2e run. So the Angular e2e run is not of the byte-identical tag source: one line in `environment.ts` differs (`git -C worktree status`: ` M frontend/src/environments/environment.ts`).
5. **Extra DOM in React.** Wrapper `div`s `.technician-calendar` and `.stock-view` (`display:block`) replace Angular's host elements (transformation-notes.md). Not checked in a browser.
6. **Static text check (done in this run, not a visual comparison).** I read the three Angular templates at the tag (`git show migration-003-base:frontend/src/app/...`) and searched `frontend-react/src` for 20 visible strings (headings Technicians, Scheduled jobs, Parts stock; "No jobs scheduled yet."; "No parts in stock."; labels Customer name, Start time, End time, Part (line n), Quantity (line n); buttons Book job, Reserve parts, Review reservation, Confirm reservation, Add another part, Remove line, Refresh stock; option "Choose a part"; "(n available)"; "Reserve the following for job"). All 20 were found in React sources (match counts 1 to 3, includes test files). No text difference found for those strings. Attributes, aria-labels, roles, the legend text and the order of elements were not compared one by one. Angular `jobLabel` and `canReserve` logic was not compared line by line; the flows F7 to F10 cover them.
7. **Duration and size numbers differ between runs** (rows 1 and 2): see the table. No functional meaning shown.
8. **Timings of the React e2e**: 54.3 s Playwright, against 59.9 s on Angular; one `webServer` backend start is wasted per run by design (poc-e2e.md).

## Not covered
- Visual layout, colours, spacing, fonts: no screenshots or visual diff were taken.
- Browsers other than the Playwright default (Chromium); other OS (the suite is Windows/PowerShell only); mobile or narrow viewports; accessibility audit beyond the roles the specs assert; keyboard use beyond what the specs do.
- Production build served by a static server (e2e uses the dev servers: `ng serve` and `vite`).
- The real default API base (8080) was not exercised end to end: e2e overrides it to 18080 by design; the default is covered only by the unit test `services.test.ts` (BASE constant).
- Date handling across midnight and time zones; the `datetime-local` string passed unchanged was not tested beyond the flows.
- `getJobReservations` and the stale-answer guard (differences 2 and 3).
- Playwright and node versions were taken from earlier records, not re-queried.

## Verdict
**parity shown with differences.**
Reason: backend 289/289 passed with the backend tree identical to the tag (diff 0 lines); the same 14 Playwright tests pass on Angular at the tag (14 passed, 59.9 s, 1 of them the expected F1 dash failure) and on React (14 passed, 54.3 s, F1 dash plain); React unit tests 31 passed (0 before); React build exit 0. The differences are listed above (F1 dash, `getJobReservations` not ported, stale-answer guard, extra wrapper DOM, Angular e2e run uses a worktree with a one-line `environment.ts` edit). Two `project.yaml` entries cannot run as written (`frontend-build`, `e2e-playwright` without variables). Visual layout, other browsers and other OS were not shown.

## After the folder move (frontend/)
The React app is now in `frontend/`. Config change: `e2e/playwright.config.ts` line 7 now defaults `FRONTEND` to `react`, and the header comment says Angular is only for a base-tag worktree with `ANGULAR_DIR`. Nothing else in the config or specs was changed.

| Command (cwd) | Result | Exit | Duration |
|---|---|---|---|
| `npx vitest run` (frontend) | 5 files, 31 tests passed | 0 (not captured directly; all passed) | 6.2 s |
| `npm run build` (frontend) | built, 28 modules | 0 | under 18 s (149 ms Vite build) |
| `npx playwright test` (e2e), no `FRONTEND` or `ANGULAR_DIR` | 13 passed, 1 failed (not 14 passed) | 1 | 1.1 min |

The e2e failure is `load.spec.ts:17` "F1 subtitle shows the real em dash": "Expected to fail, but passed". `e2e/load.spec.ts` line 18 has its own `process.env.FRONTEND ?? 'angular'` default, so with no variables the spec still marks that test as an expected failure (`test.fail`) while the config now serves React. The app is correct (the dash renders); the spec default is stale. Fix, not applied (scope: no spec changes): change `'angular'` to `'react'` on `load.spec.ts` line 18. Backend jar `backend/target/serviceforge-backend-0.1.0.jar` SHA256 `72761A56F7E13B8D38FAD05B17CDB6596361CC7A29ED8BCEF317E0994C30E5C7`. Ports 4200, 18080 and 8080 were free before and after.

Product session re-run after the one-word fix in e2e/load.spec.ts line 18 (default FRONTEND 'angular' to 'react', so the expected-failure marker no longer applies when no variable is set): npx playwright test in e2e with no FRONTEND or ANGULAR_DIR variable: 14 passed, 59.7 s, F1 em dash plain, 13 flow logs with 0 requests to :8080, ports 4200/18080/8080 free after. This supersedes the 13 passed, 1 failed line above (cause: the spec default, not the app).
