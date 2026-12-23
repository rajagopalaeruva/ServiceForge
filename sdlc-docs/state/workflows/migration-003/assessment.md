# Migration assessment: Angular 17 to React (migration-003, slug react)

Stage: assessment. Owner: architect-agent. Status: In Review (not approved). Branch `demo/migration-react` at `a1adf2b` (tag `migration-002-done`).
Written by the assistant. No product file, framework file or accepted ADR was changed.

## 1. Source stack (cited as file:line)

| Item | Value | Source |
|---|---|---|
| Angular (core, common, compiler, forms, router, animations, platform-browser) | `^17.3.0` | `frontend/package.json:10-17` (core at line 13) |
| Angular CLI, build-angular, compiler-cli | `^17.3.0` | `frontend/package.json:23-25` |
| TypeScript | `~5.4.2` | `frontend/package.json:26` |
| rxjs | `~7.8.0` | `frontend/package.json:18` |
| zone.js | `~0.14.4` | `frontend/package.json:20` |
| Scripts | `start` = `ng serve`, `build` = `ng build`; no `test` script, no test framework, no spec files | `frontend/package.json:4-7` |
| Builder | `@angular-devkit/build-angular:browser`, entry `src/main.ts`, styles `src/styles.css` | `frontend/angular.json:13-22` |
| Dev server | `@angular-devkit/build-angular:dev-server`, no port set, so the Angular CLI default 4200 applies | `frontend/angular.json:35-46` |
| App TS config | `tsconfig.app.json` extends `tsconfig.json`, `types: []`, `files: ["src/main.ts"]`, `include: ["src/**/*.d.ts"]` | `frontend/tsconfig.app.json:1-8` |
| Bootstrap | NgModule (`AppModule`), `platformBrowserDynamic().bootstrapModule` | `frontend/src/main.ts:1-5`, `frontend/src/app/app.module.ts:10-24` |
| TS strictness | `strict`, `noImplicitReturns`, `strictTemplates` and others | `frontend/tsconfig.json:5-9,23` |
| API base URL | hardcoded `http://localhost:8080/api` | `frontend/src/environments/environment.ts:3` |
| Backend Spring Boot (context only, not migrated) | `4.0.10` | `backend/pom.xml:10` |
| Backend Java (context only) | `21` | `backend/pom.xml:21` |
| Backend CORS | only origin `http://localhost:4200`, methods GET/POST/PUT/DELETE/OPTIONS, on `/api/**` | `backend/src/main/java/com/serviceforge/ServiceForgeApplication.java:19-26` |

`@angular/router` and `@angular/animations` are declared dependencies but no file under `frontend/src` imports them. There are no routes (see section 4).

## 2. Target stack, path, scope, success measures

**Target:** React app in `frontend-react/` (Vite, TypeScript, Vitest + Testing Library), end-to-end flows in `e2e/` (Playwright). Versions are decisions in section 6; none is verified against a registry here (no network tool in this stage), so exact versions are `Unknown` until the poc installs them.

**Path:** one step, Angular 17 to React. There is no intermediate version. Angular and React coexist (`frontend/`, `frontend-react/`) until all flows pass on React. Then Angular is removed in one step and the folder moves per the folder plan.

**In scope**
- Rewrite of every file under `frontend/src` (section 3) as React components, an API client and tests.
- A Playwright suite recording the flows in section 5, passing on Angular first, then on React.
- Project configuration edits in section 7, all made by the owner in the one "block 3 config commit" after assessment approval. No `project.yaml` edit is made in poc or transformation.
- After Angular removal: files naming the frontend (`README.md`, `AGENTS.md`, `project.yaml` values), as the target guide says.

**Out of scope**
- Backend code, REST contract and seed data. No backend change is planned. If the CORS or base-URL question (section 8, Q1) needs one, that is a decision for the owner.
- New features, new screens, routing, state libraries, styling redesign.
- Fixing existing frontend quirks (section 5, "Behaviour to preserve").

**Success measures**
1. All flows F1 to F12 (section 5) pass on Angular at the base tag and on React, with counts in `regression-evidence.md`.
2. Backend tests unchanged and passing (baseline in section 9; known exempt: Feature2RestartHttpTest uses port 8080, F1-7).
3. React build exit code 0; React unit tests pass, count stated (baseline for React unit tests: none exists, 0).
4. Same REST calls: same paths, methods, bodies, error-message handling and date/time handling (section 3.3).
5. Layout or text differences are listed even when flows pass.

## 3. Screen and file inventory

### 3.1 Every file under `frontend/src` (and root config)

| File | Role | React counterpart (proposal) |
|---|---|---|
| `src/index.html` | page shell, `<app-root>`, `<base href="/">`, title `ServiceForge` | `index.html` (Vite), `<div id="root">` |
| `src/main.ts` | bootstraps `AppModule` | `src/main.tsx` |
| `src/styles.css` | global styles: body, `.app-shell`, `.card`, button, input/label, `.error` | `src/styles.css` |
| `src/environments/environment.ts` | `apiBaseUrl` = `http://localhost:8080/api` | `import.meta.env.VITE_API_BASE_URL` with the same default |
| `src/app/app.module.ts` | declares 3 components; imports BrowserModule, HttpClientModule, FormsModule | not needed |
| `src/app/app.component.ts/.html/.css` | shell: h1 "ServiceForge", paragraph "Feature 1 — Technician Availability Calendar", hosts calendar and stock view; `onReserved()` calls `stockView.loadParts()` via `@ViewChild`. CSS only `:host {display:block}` | `App.tsx`; refresh via a callback or shared state instead of a ref |
| `src/app/technician-calendar/technician-calendar.component.ts/.html/.css` | technician list, jobs table, reserve-parts form, book-job form. CSS (`.component.css`): `.success` and `.error` colours; layout rules `.reserve-form fieldset` (margin-bottom 16px), `.reserve-form select, .reserve-form input` (display block, margin-bottom 8px), `.reserve-form button` (margin-right and margin-bottom 8px); and a `:focus-visible` outline (3px, offset 2px) for `button`, `select`, `input`. Angular scopes these to the component, so the focus rule applies only inside the calendar. The `.reserve-form` class (on the `<form>`) must be kept or recreated in React, and the scoping difference is listed in validation | `TechnicianCalendar.tsx` |
| `src/app/stock-view/stock-view.component.ts/.html/.css` | parts stock table, Refresh button. CSS: `.error` | `StockView.tsx` |
| `src/app/services/technician.service.ts` | 3 REST calls | `api/technicians.ts` |
| `src/app/services/parts.service.ts` | 3 REST calls (one unused by any component) | `api/parts.ts` |
| `src/app/models/technician.model.ts`, `job.model.ts`, `part.model.ts` | TS interfaces | `types.ts` |

Root config (outside `src`): `frontend/package.json` (scripts `start` = `ng serve`, `build` = `ng build`), `frontend/angular.json` (build and serve targets), `frontend/tsconfig.json`, `frontend/tsconfig.app.json`. No test files exist under `frontend/`.

### 3.2 Screens

There is one page and no router. The page has two areas.

| Area | Route | Shows | Service calls | Inputs | States |
|---|---|---|---|---|---|
| Technician calendar | `/` (only) | Technician buttons "name (region)"; selected one is bold. For the selected technician: jobs table (Customer, Start, End, Status, Parts), a reserve-parts form, a "Book a new job" form | `GET /technicians`, `GET /technicians/{id}/jobs`, `POST /jobs`, `GET /parts`, `POST /jobs/{id}/reservations` | customer name (text), start and end (`datetime-local`), per reserve line: part select, quantity number (min 1, step 1) | **Empty jobs:** "No jobs scheduled yet." **Loading:** none shown. **Error booking:** `errorMessage` (server `message` or "Could not book this job."). **Error parts list:** `reserveErrorMessage`. **Error reserve:** `reserveErrorMessage`. **Technician-list or jobs-list failure:** no handler, nothing shown. **No technician selected:** the jobs and booking card is hidden |
| Stock view | `/` (same page) | "Parts stock" table (Part, Available), "Refresh stock" button | `GET /parts` | none | **Empty:** "No parts in stock." (only when no error). **Loading:** none shown. **Error:** `role="alert"` with server `message` or "Could not load the stock." |

### 3.3 REST calls (all through `environment.apiBaseUrl`)

| Method and path | Used by | Request body | Response fields used by the UI |
|---|---|---|---|
| `GET /technicians` | calendar `ngOnInit` | none | `id`, `name`, `region` |
| `GET /technicians/{id}/jobs` | calendar `loadJobs` | none | `id`, `customerName`, `startTime`, `endTime`, `status`; list is sorted client-side by `startTime` string compare |
| `POST /jobs` | calendar `bookJob` | `{technicianId, customerName, startTime, endTime}` (times as the `datetime-local` string, no seconds, no zone) | response not used (list is reloaded); on error `error.message` |
| `GET /parts` | stock view `loadParts`; calendar `startReserve` | none | `id`, `name`, `available` |
| `POST /jobs/{jobId}/reservations` | calendar `confirmReservation` | `{lines:[{partId:number, quantity:number}]}` (values converted with `Number()`) | `reserved[].partId`, `reserved[].quantity` (success text); on error `error.message`. Backend answers 201 (`PartsController.java:36-41`) |
| `GET /jobs/{jobId}/reservations` | `PartsService.getJobReservations` | none | defined but not called by any component. Port it only if the owner wants dead code kept (proposal: do not) |

Backend error body is `ApiError` with a `message` field (`ApiExceptionHandler.java:38-73`): 400 validation, 404 not found, 409 conflict (job overlap incl. 45-minute travel buffer, `TechnicianAvailabilityService.java:30`; insufficient stock, `PartsReservationService.java:98-100`).

### 3.4 Behaviour to preserve (read from the code)

- Selecting a technician: clears booking error, closes the reserve form, clears the reserve success message, loads jobs.
- First technician is selected automatically after the list loads.
- Booking validation message: "Fill in customer name, start time, and end time." (client-side, no request sent).
- Successful booking clears the three fields and reloads the jobs. It does not clear the reserve success message.
- "Reserve parts" button appears only when `status === 'SCHEDULED'`. The UI has no way to change status.
- Reserve form: starts with one line; "Add another part" adds; "Remove line" shows only when more than one line; "Review reservation" requires part and quantity on every line ("Choose a part and enter a quantity on every line."); review step lists "{qty} x {part name}" and offers Confirm, Back, Cancel.
- Reserve success text: `Reserved for job #{id} ({customer}, {startTime}): {qty} x {part name}, ….` inside a `role=status` `aria-live=polite` region. Errors in a `role=alert` region.
- Reserve error returns the form to the edit step (`confirming=false`) and keeps the lines.
- After a granted reservation the stock view reloads.
- Times are shown as the raw ISO string from the backend (for example `2026-07-10T09:00:00`); there is no date formatting.
- Aria labels: "Reserve parts for job #id (customer, start)" and "Remove line N". Labels "Part (line N)" and "Quantity (line N)". These are the selectors the Playwright specs use, so React must keep them.

## 4. Routes

None. `@angular/router` is declared (`frontend/package.json:17`) but unused, and there is no `RouterModule` in `app.module.ts`. React needs no router.

## 5. Flows (each recorded as a Playwright test)

Data the backend seeds at every start (`MockDataStore.java`, in-memory): technicians 1 Jordan Reyes (North), 2 Priya Nair (South), 3 Sam Okafor (East). Jobs (today's date at the time of the start, so tests read dates from the page, never hardcode them): #1 Acme Corp 09:00-11:00 and #2 Northwind Traders 14:00-15:30 for technician 1; #3 Globex 10:00-12:00 for technician 2; none for technician 3. Parts: 1 Capacitor 40µF 12, 2 Air filter 25, 3 Contactor relay 6, 4 Thermostat 3, 5 Refrigerant valve 0.

Because the store is in-memory and flows change it, the flows are grouped into four spec files and **the backend is restarted (fresh seed) before each spec file**, for each app. Specs run serially (`workers: 1`, `fullyParallel: false`), and tests inside a file run in the order listed below. A fresh backend per spec file is accepted (about four restarts per app). How the restart is done is a poc design and `Unknown` until tried. If it proves too slow, the fallback is to run each spec file as its own `npx playwright test <file>` call with a fresh backend. See "Order and reset" below.

| Spec file | Flows (in this order) |
|---|---|
| `load.spec` | F1, F2, F3 |
| `booking.spec` | F4, F5, F6 |
| `reserve.spec` | F7, F8, F9, F10 |
| `stock.spec` | F11, F12 |

| Flow | Steps | Expected visible result |
|---|---|---|
| F1 Page loads | 1. Open `/`. | Heading "ServiceForge". Text "Feature 1 — Technician Availability Calendar". Three technician buttons "Jordan Reyes (North)", "Priya Nair (South)", "Sam Okafor (East)". The first is bold. The "Parts stock" table has 5 rows with the seed names and counts. |
| F2 First technician's jobs | 1. Open `/`. | "Scheduled jobs" table lists 2 rows, Acme Corp then Northwind Traders (ordered by start), status SCHEDULED, each with a "Reserve parts" button. |
| F3 Switch technician | 1. Click "Priya Nair (South)". 2. Click "Sam Okafor (East)". | After 1: one row, Globex, and Priya's button is bold. After 2: text "No jobs scheduled yet." and no table. |
| F4 Book a job | 1. Select Sam Okafor. 2. Fill Customer name "E2E Customer", start and end times on one future day (for example 10:00 and 11:00). 3. Click "Book job". | A row appears with customer "E2E Customer", status SCHEDULED, start and end showing the entered times. The three inputs are empty. "No jobs scheduled yet." is gone. |
| F5 Booking needs all fields | 1. Select Sam Okafor. 2. Click "Book job" with empty fields. | Message "Fill in customer name, start time, and end time." No request is sent. |
| F6 Booking conflict | 1. Select Jordan Reyes. 2. Enter a time range that overlaps Acme Corp (today 10:00-10:30). 3. Click "Book job". | An error message containing "conflicts with an existing job" and "45-minute travel buffer" is shown. The jobs table still has the same rows. |
| F7 Reserve parts, happy path | 1. Click the button "Priya Nair (South)". 2. Click "Reserve parts" on the Globex row. 3. Choose "Thermostat (3 available)" for "Part (line 1)", enter 2 in "Quantity (line 1)". 4. Click "Review reservation". 5. Click "Confirm reservation". | After 4: "Reserve the following for job …?" and the list item "2 x Thermostat". After 5: a status message `Reserved for job #3 (Globex, <start>): 2 x Thermostat.`, the form is gone, and the stock table shows Thermostat available 1. |
| F8 Reserve needs part and quantity | 1. Click the button "Jordan Reyes (North)". 2. Click the button with aria-label starting "Reserve parts for job #1" (Acme Corp row). 3. Click "Review reservation" without choosing anything. | After 2: the form with legend "Reserve parts for job #1 …" and one line. After 3: alert "Choose a part and enter a quantity on every line." The form stays in the edit step. |
| F9 Reserve, insufficient stock | 1. Click the button "Jordan Reyes (North)". 2. Click the button with aria-label starting "Reserve parts for job #1" (Acme Corp row). 3. Choose "Refrigerant valve (0 available)" for "Part (line 1)" and enter 1 in "Quantity (line 1)". 4. Click "Review reservation". 5. Click "Confirm reservation". | After 4: the review text with "1 x Refrigerant valve". After 5: an alert containing "Insufficient stock"; the form is back in the edit step with the line kept (part and quantity still set). Stock table unchanged (Refrigerant valve 0). |
| F10 Reserve form lines, back and cancel | 1. Click the button "Jordan Reyes (North)". 2. Click the button with aria-label starting "Reserve parts for job #1". 3. Click "Add another part". 4. Click the button with aria-label "Remove line 2". 5. Click "Add another part", then click "Cancel". 6. Click the "Reserve parts for job #1" button again, choose "Capacitor 40µF (12 available)" for "Part (line 1)", enter 1 in "Quantity (line 1)", click "Review reservation", then click "Back". | After 2: one line and no "Remove line" button. After 3: lines 1 and 2, each with a "Remove line" button (aria-labels "Remove line 1" and "Remove line 2"). After 4: one line again and no "Remove line" button. After 5: the form is gone. After 6: the form is in the edit step again with line 1 kept. |
| F11 Refresh stock | 1. Open `/` and read the Air filter count in the stock table (25). 2. In the test, send `POST /jobs/1/reservations` with `{lines:[{partId:2, quantity:1}]}` to the backend under test through Playwright `request` (not through the UI). 3. Check the table still shows 25. 4. Click "Refresh stock". | After 3: Air filter still 25 (the page did not reload by itself). After 4: Air filter shows 24, all other counts unchanged. |
| F12 Stock load failure | 1. Block `GET /api/parts` with a Playwright route returning a network failure. 2. Open `/`. | "Could not load the stock." shown with `role=alert`; no "No parts in stock." text. Unblock and click "Refresh stock": the table appears. |

**Order and reset.** Flows are not independent of the backend state. F1 expects the seed stock counts and F3 expects Sam Okafor to have no jobs, while F7 and F11 change stock and F4 books a job for Sam. They are kept apart by file: each spec file starts on a fresh backend, and the flows that change data (F4 in `booking.spec`, F7 in `reserve.spec`, F11 in `stock.spec`) are never in the same file as F1 or F3. Inside a file the order is as listed and the flows do not depend on each other's changes: F4 books for Sam and F5 only checks the empty-field message; F6, F8, F9 and F10 change no data (they fail or cancel); F7 changes Thermostat and Globex only and no later flow in `reserve.spec` reads those two. F11 changes Air filter and F12 reads no counts. F9 and F10 start from the seed data apart from F7. `workers: 1` is required, not a precaution, because specs share one backend at a time.

**Not covered by a flow (no UI path exists):** job status other than SCHEDULED (no screen shows a non-scheduled job without an API call); technician-list and jobs-list failure (the Angular code shows nothing; React must do the same, noted as a difference to confirm in validation).

## 6. Choices to record (owner decides; proposals are defaults)

| Choice | Proposal | Alternative | Note |
|---|---|---|---|
| React version | React 19 (guide suggestion) | React 18 | Exact patch is `Unknown` until installed. |
| Build tool | Vite with `@vitejs/plugin-react` | Next.js, CRA | CRA is not maintained; Next.js is a framework change beyond this migration. |
| Language | TypeScript, `strict` (as in `frontend/tsconfig.json:5`) | JavaScript | |
| Unit test tools | Vitest + `@testing-library/react` + `@testing-library/user-event` + jsdom | Jest | Angular has no unit tests today (0). React tests are new work and added per screen. |
| End-to-end | `@playwright/test` in `e2e/` with its own `package.json` | Cypress | Per the run plan. |
| Folder plan | `frontend-react/` while both apps exist; move to `frontend/` after the Angular app is removed | build directly in `frontend/` | The Angular app must stay runnable at the base tag worktree for parity. |
| Data fetching | `fetch` in `api/` modules, no extra library | axios, TanStack Query | Keeps same paths and error handling; no new dependency. |
| API base URL | `VITE_API_BASE_URL`, default `http://localhost:8080/api` | hardcode as Angular does | See Q1: e2e uses backend port 18080, so the base URL must be settable. |
| Dev server port for e2e | 4200 for both apps, one at a time | 5173 | Backend CORS allows only the page origin 4200 (section 8). Port 4200 must be free (R11). |

## 7. Product configuration edits for the "block 3 config commit" (owner makes them)

Target file: `sdlc-docs/knowledge/development/project.yaml`. The owner makes every entry below in **one commit** (the "block 3 config commit", after assessment approval). It is the only commit before the `commit` stage. There is no `project.yaml` edit in poc or transformation. This is the YAML that commit contains (this is the recommendation of Q4, option A):

```yaml
tester_write_paths:
  - "backend/src/test"
  - "frontend/src"
  - "frontend-react/src"
  - "e2e"

discovery_roots:
  - backend
  - frontend
  - frontend-react
  - e2e
  - README.md
discovery_exclude:
  - backend/target
  - frontend/dist
  - frontend/node_modules
  - frontend/.angular
  - frontend-react/node_modules
  - frontend-react/dist
  - frontend-react/coverage
  - e2e/node_modules
  - e2e/test-results
  - e2e/playwright-report
validation_commands:
  - name: backend-tests
    cwd: backend
    run: ["mvn", "-q", "-B", "test"]
    timeout: 1200
  - name: frontend-build
    cwd: frontend
    run: ["npm", "run", "build"]
    timeout: 1200
  - name: frontend-react-unit-tests
    cwd: frontend-react
    run: ["npx", "vitest", "run"]
    timeout: 1200
  - name: frontend-react-build
    cwd: frontend-react
    run: ["npm", "run", "build"]
    timeout: 1200
  - name: e2e-playwright
    cwd: e2e
    run: ["npx", "playwright", "test"]
    timeout: 1800
```



Notes:
- **Plain statement:** the three new entries (`frontend-react-unit-tests`, `frontend-react-build`, `e2e-playwright`) fail if run before `frontend-react/` and `e2e/` exist, because their `cwd` is missing. Likewise `discovery_roots` lists `frontend-react` and `e2e`; whether discovery stops on a missing root is `Unknown` (not read in this stage). Until the poc creates the folders, the orchestrator and tester run only `backend-tests` and `frontend-build` by name, and do not call `run-commands` for the whole list. This is Q4, option A (recommended). Option B (only the path lists in block 3, the new commands run by name outside `project.yaml`) would need a later `project.yaml` edit, which the run plan does not allow before the `commit` stage.
- `frontend-build` stays on Angular (`cwd: frontend`) until the React app exists and Angular is removed. The cwd edits that follow the folder move (React back to `frontend/`, Angular entry removed) happen in the `commit` stage, not earlier.
- `e2e-playwright` needs the backend on 18080 and a front end on 4200. The Playwright config starts both through its `webServer` option with `reuseExistingServer: false`, so the command itself needs no arguments. How the front end is chosen (Angular or React) is an environment variable read by `playwright.config` (`E2E_APP=angular|react`); the validation stage sets it. This is a design for the poc and is `Unknown` until tried.
- `discovery_exclude` adds the output folders `frontend-react/coverage` and `e2e/playwright-report` that tests will create.
- `npm` and `npx` are named in the target guide as allowed executables. `.githooks` and the allow-list were not read in this stage.

## 8. Ports, processes and the base-URL problem

- The backend for e2e runs with `--server.port=18080`. Never 8080. Long processes start detached with output to a file in `$env:TEMP` and are stopped after the run.
- Two separate limits, read from the code:
  1. **CORS** (`ServiceForgeApplication.java:19-26`) allows the page origin `http://localhost:4200` on `/api/**`. It checks the origin of the page, not the backend port. A backend on 18080 accepts a page served from 4200. The limit applies to the front end port: a React dev server on Vite's default 5173 would be rejected, so both apps are served on 4200, one at a time.
  2. **Base URL** is hardcoded to `http://localhost:8080/api` (`frontend/src/environments/environment.ts:3`). This is the only thing that stops the Angular app from reaching a backend on 18080. The React app reads `VITE_API_BASE_URL`, so it has no such problem. See Q1.
- Port 4200 must be free before an e2e run (R11).
- Angular parity run runs from a worktree of tag `migration-003-base` (`targets/react.md`, `validation.md`), not from the working tree.

## 9. Baseline numbers

Measured by the product session (orchestrator) on 2026-12-14 at commit a1adf2b (branch demo/migration-react, tag migration-002-done), because the architect-agent has no shell (F5-17). Each command ran in its own call with output redirected to `$env:TEMP`. Environment: JDK 21.0.2 (`mvn -v`: Apache Maven 3.10.0, Java 21.0.2, runtime `.jdks\openjdk-21.0.2`), node v26.13.1, npm 11.20.0. Test counts come from the Surefire `TEST-*.xml` files written in the run (25 files; the folder also holds 47 stale report files from older runs, which were excluded by write time).

| Check | Command | cwd | Environment | Exit code | Duration | Test counts |
|---|---|---|---|---|---|---|
| Backend tests | `mvn -q -B test` (redirect output to a file in `$env:TEMP`, read once) | `backend` | `$env:JAVA_HOME = "$env:USERPROFILE\.jdks\openjdk-21.0.2"` set in the same shell; run `mvn -v` first and record it | 0 | 47.1 s | 289 run, 0 failures, 0 errors, 0 skipped (equals the block 2 result) |
| Angular build | `npm run build` | `frontend` | `node -v`, `npm -v` recorded | 0 | 5.3 s | not applicable (no tests exist: no `test` script in `frontend/package.json:4-7`, no `*.spec.ts` found under `frontend/src`) |
| Angular unit tests | none | | | not applicable | not applicable | 0 (none exist) |
| React unit tests | none yet | | | not applicable | not applicable | 0 (app does not exist) |
| Playwright flows on Angular | recorded in poc | `e2e` | | unavailable | unavailable | unavailable |

Totals as reported by the run (given by the orchestrator; the temp logs are not kept in the repo, so these lines are the record for a later comparison):
- Backend: `mvn -q -B test`, exit 0, 47.1 s. Summed from the 25 Surefire `TEST-*.xml` files written in the run: 289 tests run, 0 failures, 0 errors, 0 skipped.
- Angular: `npm run build`, exit 0, 5.3 s. `main.js` 2.37 MB raw, initial total 2.48 MB.
- Environment: node v26.13.1, npm 11.20.0.

Known and not to be reported as new: `Feature2RestartHttpTest` uses port 8080 (F1-7, exempt). Do not start any other server on 8080 while it runs; if the owner's dev server is on 8080 the test may fail for that reason and that is the known issue.

## 10. Risks and open points

| ID | Risk or open point | Effect | Handling |
|---|---|---|---|
| R1 | Angular base URL is hardcoded to port 8080 (`environment.ts:3`). | Angular at the base tag cannot reach a backend on 18080 without a change. CORS is not the cause: it checks the page origin 4200 (section 8). | Q1. Recommendation: option B, edit `environment.ts` to 18080 only in the temporary base-tag worktree. No request rewriting, so no preflight question. The poc checks, with port 8080 closed or held by a sentinel, that no request reaches 8080. If request rewriting (option A) were chosen, the JSON `POST /jobs` and `POST /jobs/{id}/reservations` send a preflight `OPTIONS`, and whether it is rewritten too is `Unknown`; if it went to 8080 it could reach the owner's dev server. |
| R2 | Seed jobs use the current date. | Hardcoded dates in specs break the next day. | Specs read dates from the page and build booking times from the current date. |
| R3 | In-memory backend state is changed by flows. | Flows depend on order or on earlier runs. | Fresh backend per spec file, fixed order inside a file (section 5, "Order and reset"). |
| R4 | The Angular app has no unit tests. | Parity rests on Playwright only. | Add Testing Library tests per React screen; counts stated in validation. |
| R5 | No network tool in this stage. | Versions of React, Vite, Vitest, Playwright, Node requirement are not verified; compatibility sources are `Unknown`. | The poc installs and records the versions and the owner or reviewer checks the sources. |
| R6 | `datetime-local` handling. | Angular sends the raw string `YYYY-MM-DDTHH:mm`. React with a controlled input gives the same string. Playwright `fill` on `datetime-local` needs the same format. | Keep the raw string; no `Date` conversion (target guide step 2). |
| R7 | Playwright needs browser downloads and a Node version suitable for Vite and Playwright. | Install can fail in the owner's environment. | Owner installs after approval (run plan); versions recorded in the poc. |
| R8 | The Angular quirks (no error shown on technician or job list failure; unused `getJobReservations`; `@angular/router` unused). | A literal port keeps the quirks. | Port behaviour as is; list differences in validation. |
| R9 | Config commands for folders that do not exist yet. | `run-commands` fails for the three new entries until the folders exist; a missing discovery root may stop discovery (`Unknown`). | Q4: all entries in the one block 3 commit; run only `backend-tests` and `frontend-build` by name until the poc creates the folders. |
| R10 | Reviewer findings. | See the `## Review` section below for the rows and their status. | Resolved by this revision except RV-10 (owner decision) and RV-14 (Question 5). |
| R11 | The owner's `npm start` may be running on port 4200. | A Playwright `webServer` with `reuseExistingServer: true` would test the owner's server (Angular there is hardcoded to 8080); with it false, start fails on a taken port. | Rule: before an e2e run check that 4200 is free (`Get-NetTCPConnection -LocalPort 4200`); set `reuseExistingServer: false`; if 4200 is taken, stop and ask the owner. Same rule as for 8080. |

## 11. Questions

Questions are in `sdlc-docs/state/workflows/migration-003/assessment/assessment-questions.md` (5 questions).

## Review

Reviewed by reviewer-agent (design mode; checklist `ai-sdlc/stages/migration/assessment.md` plus `targets/react.md` "Assessment additions"). Raised by: reviewer-agent (design). Resolution is left empty for the maker.

Checked: versions and line cites against `frontend/package.json`, `angular.json`, `tsconfig.json`, `main.ts`, `app.module.ts`, `backend/pom.xml`; the file inventory (20 files under `frontend/src`, all listed; no spec files); the 5 REST calls, states and texts against both services, all 3 components, and the controllers, `MockDataStore.java` seed data and error messages; CORS in `ServiceForgeApplication.java:19-26` and `environment.ts:3`; the YAML in section 7 against the real `project.yaml`. Not checked: I have no shell, so I did not re-run the section 9 numbers (backend 289/0/0/0 exit 0 47.1 s; Angular build exit 0 5.3 s). The 289/0/0/0 count equals the final count in `migration-002/transformation-notes.md`. The run plan file was not found in the workspace, so the commit rule below is taken from the owner's request. YAML was read, not parsed by a tool.

| ID | Severity | Finding (what, where, suggested fix) | Status |
|---|---|---|---|
| RV-1 | Blocker | Q4 option A (recommended) and section 7 notes say `project.yaml` gets the two new `validation_commands` entries "in the same commit as the first files in `frontend-react/` and `e2e/` (poc)", and `frontend-react-build` "in the transformation stage". The run plan allows no commit before the `commit` stage except the owner's one block 3 config commit, so the recommended option cannot be carried out, and section 2 "In scope" says the config edits are made by the owner in that one commit. Fix: drop the poc and transformation commits. Offer instead: (a) all entries, including `frontend-react-build`, in the block 3 commit and accept failing commands until the folders exist (current option B); or (b) only the three path lists in block 3, and the new commands run by name by the orchestrator outside `project.yaml` until the `commit` stage. Re-state the recommendation. | Resolved: poc/transformation commits dropped; all entries (incl. `frontend-react-build`) go in the one block 3 commit, failing until folders exist, tester runs by name meanwhile; Q4 option A recommended (sections 2, 7, 10). |
| RV-2 | Major | Section 7 calls its YAML the "exact" result of the block 3 edit, and it already contains `frontend-react-unit-tests` and `e2e-playwright`. Q4 option A says those two are not in the block 3 commit. The note under the YAML says they fail until the folders exist. The three statements disagree. Fix: after RV-1 is decided, make the YAML show exactly what the chosen option commits. | Resolved: "exact" wording replaced; section 7 YAML is the block 3 commit content and matches Q4 A and R9. |
| RV-3 | Major | Section 8, R1 and Q1 treat CORS as part of the 18080 problem ("Therefore an Angular run against 18080 needs ..."). It is not. `ServiceForgeApplication.java:22-23` allows the page origin `http://localhost:4200`; the backend port does not enter CORS. The only blocker for Angular is the hardcoded URL `environment.ts:3` (port 8080). Q1 option C ("change backend CORS to allow another origin") would not help 18080 at all. The CORS limit matters for the front end port (React on Vite 5173 is rejected), which the assessment handles correctly in row 34 and the section 6 port row. Fix: reword section 8, R1 and Q1 to separate the two limits, and remove or rewrite option C. | Resolved: section 8, R1 and Q1 now separate CORS (page origin 4200, read at `ServiceForgeApplication.java:19-26`) from the hardcoded URL (`environment.ts:3`); option C dropped. |
| RV-4 | Major | Q1 option A (recommended): Playwright rewrites `http://localhost:8080/api/**` to 18080. `GET`s are simple requests, but `POST /jobs` and `POST /jobs/{id}/reservations` send JSON and trigger a CORS preflight `OPTIONS`. Whether the preflight is rewritten too, or goes to the original URL on 8080, is not analysed ("Unknown", R1). If it goes to 8080, it either fails or reaches the owner's dev server, which breaks the rule "never 8080" (react.md, working agreement). Fix: state this risk in Q1 and R1, give the poc a check that no request reaches 8080 (for example a closed or sentinel port), and compare option B (edit `environment.ts` in the temporary base-tag worktree), which has no preflight question. Reconsider which option is recommended. | Resolved: preflight risk stated in R1 and Q1; recommendation changed to option B (edit `environment.ts` only in the temporary worktree); poc check that nothing reaches 8080 added. |
| RV-5 | Major | Section 6 and Q1 serve both apps on port 4200 for e2e. If the owner's `npm start` is on 4200, a Playwright `webServer` with `reuseExistingServer` would silently test the owner's server (hardcoded to 8080 for Angular), and without it the start fails. This is not in section 10. Fix: add a risk and a rule (check 4200 is free; `reuseExistingServer: false`; stop on conflict), as is done for 8080. | Resolved: risk R11 and rule added (port 4200 free, `reuseExistingServer: false`, stop on conflict); also in sections 7 and 8. |
| RV-6 | Major | Section 5 "Isolation" says no flow depends on another. Two do. F1 expects the seed stock counts, but F7 (Thermostat 3 to 1) and F11 (Air filter) change them, so F1 passes only if it runs first. F3 expects Sam Okafor to have "No jobs scheduled yet.", but F4 books a job for Sam. Both pass only by file order. Fix: restart the backend per spec file, or have F1 and F3 assert only what no flow changes (names, the technician with no seed jobs removed from F3, relative counts), and correct the Isolation paragraph. | Resolved: flows grouped in four spec files, fresh backend per spec file, order stated; paragraph replaced by "Order and reset". |
| RV-7 | Minor | Flow step quality in section 5. F11: step 1 says "change nothing", but the expected result and the text depend on a `request` POST that changes Air filter; write the POST as a numbered step. F10: step 3 "Click 'Remove line' on line 2" has two buttons of that name when line 1 also shows one (aria-label "Remove line 2" is the unique selector); the "Back" check at the end of the expected column is not a numbered step. F9 and F8 expected results name role alert but the steps do not say which job (F8 "a row"). Fix: number every action and name the exact control. | Resolved: F7 to F11 steps renumbered with exact controls (aria-labels, job #1); F10 "Back" is now step 6; F11 POST is step 2. |
| RV-8 | Minor | Wrong line cites. Section 1: `@angular/core` is `frontend/package.json:13`, not 12 (line 12 is `@angular/compiler`). `app.module.ts:9-21` should be 10-24 (`@NgModule` starts at line 10, the class ends at 24). Compatibility row 24 cites `package.json:11` for `@angular/compiler`; line 11 is `@angular/common`, the compiler is line 12. Row 36: `JobController.java:24-37` ends at 39 and `TechnicianController.java:25-41` ends at 45. Other cites sampled were correct (`package.json:10,17-20,23-26`, `angular.json:13-22`, `tsconfig.json:5-9,23`, `main.ts:1-5`, `pom.xml:10,21`, `environment.ts:3`, `ServiceForgeApplication.java:19-26`, `PartsController.java:36-41`). | Resolved: files re-read; core is `package.json:13`, `app.module.ts:10-24`, compat row 24 now `12,15,16,24,25`, row 36 `JobController.java:24-39`, `TechnicianController.java:25-45`. |
| RV-9 | Minor | Section 3.1 says the calendar CSS holds `.success` and `.error`, and compat row 13 says the rules are "small (`.success`, `.error`)". `technician-calendar.component.css` also has `.reserve-form fieldset/select/input/button` layout rules (display:block, margins) and a `:focus-visible` outline rule for button, select and input. Layout parity (a required comparison) needs these listed. Fix: list them in 3.1 and row 13, and note the `.reserve-form` class selectors must be kept or recreated. | Resolved: calendar CSS rules listed in 3.1 and compat row 13, with the `.reserve-form` note. |
| RV-10 | Major | Compatibility report: 35 of 37 rows are `Unknown` with source `Unknown`; the "Expected (unsourced)" column is the only content. This follows the rule "no source means Unknown", but the owner gets no basis to approve a path. At least rows 28 to 32 (React, Vite, Vitest, Testing Library, Playwright versions and peer ranges, Node requirement) and the "changes" calls in rows 1 to 13 and 23 can be sourced from official docs. Fix: have a session with a fetch tool fill in verdicts and sources (doc name and version) before the owner approves, or add a question asking the owner to accept `Unknown` until the poc. Rows 36 and 37 ("works" from repo code) are not migration items for the frontend; row 37 (Java, Spring Boot) can be dropped or labelled context. | open: owner decision (no network in this session; rows stay `Unknown`) |
| RV-11 | Minor | Missing rows in the compatibility report: `frontend/tsconfig.app.json` (`types: []`, `files: src/main.ts`), the `serve` builder `@angular-devkit/build-angular:dev-server` and port 4200 default (`angular.json:35-46`), and `package.json` scripts `start` (row 23 names only the build). Fix: add them, or say why they are covered. | Resolved: rows 38 to 40 added to the compatibility report (tsconfig.app.json, serve builder, `start` script); also in section 1. |
| RV-12 | Minor | Section 7 YAML. Structure and key names match the real `project.yaml` and read as valid YAML (list form, quoted strings, same style). Two points: `discovery_roots` adds `frontend-react` and `e2e`, which do not exist until poc; whether discovery stops on a missing root is not stated (Unknown). `discovery_exclude` omits Playwright and test output folders that will appear (`e2e/playwright-report`, `frontend-react/coverage` if coverage is run). Fix: state the missing-root behaviour or add the roots later (see RV-1), and add the output folders. | Resolved: missing-root behaviour stated as `Unknown` (section 7 notes, R9); `frontend-react/coverage` and `e2e/playwright-report` added to `discovery_exclude`. |
| RV-13 | Minor | Baseline (section 9). I could not re-run it. The backend count 289/0/0/0 matches the final count in `migration-002/transformation-notes.md`. The 47.1 s, 5.3 s, `node v26.13.1`, `npm 11.20.0` and the "25 current plus 47 stale Surefire files" cannot be checked from the repo, and the logs are in a temp folder that is not kept. Fix: quote the Maven totals line and the `ng build` result line in the section, as migration-002 did, so a later reader can compare. | Resolved: totals quoted in section 9 as given by the orchestrator (numbers unchanged). Raw Maven and `ng build` output lines were not available to me. |
| RV-14 | Question | Section 3.2 and R8 decide to keep the quirks (no error when the technician or job list fails; unused `getJobReservations`; unused router and animations packages). The `getJobReservations` and the two unused packages are dropped in the proposal, but the technician-list failure is kept. Does the owner want the quirk kept, or fixed as a listed difference? Put it in the question file so it is decided, not left to validation. | open: owner question; added as Question 5 in `assessment/assessment-questions.md` (recommend keep). |

Verified without findings: all 20 files under `frontend/src` (index.html, main.ts, styles.css, environment.ts, app.module.ts, 3 component folders with ts, html, css, 2 services, 3 models) are listed; no spec files exist. Seed data (technicians, three jobs with today's date, five parts with 12, 25, 6, 3, 0) matches section 5. The conflict text ("conflicts with an existing job", "45-minute travel buffer") and "Insufficient stock" match the backend messages used in F6 and F9. Reservation POST returns 201. States and texts in sections 3.2 and 3.4 match the component code.
