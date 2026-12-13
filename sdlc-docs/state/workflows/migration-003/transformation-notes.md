# Transformation notes: Angular 17 to React (migration-003)
Stage: transformation. Owner: developer-agent. Written by the assistant. Not committed. The Angular app (`frontend/`) is untouched; its removal and the naming-file updates are a second brief after the tester's React e2e run.

Commands (all in `frontend-react/`, run detached from `$env:TEMP\fr-run.ps1`, output in `$env:TEMP\fr-<step>-test.txt` and `-build.txt`): `npm test` (= `vitest run`), then `npm run build` (= `tsc --noEmit && vite build`). No port 8080, no server started, no mvn.

| Step | What | Files (under `frontend-react/src`) | Test exit | Build exit | Tests |
|---|---|---|---|---|---|
| 1 | Types, config (`VITE_API_BASE_URL`, default `http://localhost:18080/api`), fetch helper with `ApiError` message handling, two service modules, job helpers, global and component CSS | `types.ts`, `config.ts`, `vite-env.d.ts` (comment only), `styles.css`, `services/http.ts`, `services/technicianService.ts`, `services/partsService.ts`, `lib/jobs.ts`, `lib/jobs.test.ts`, `services/services.test.ts`, `components/*.css` | 0 | 0 | 3 files, 10 passed (1 PoC App test, 3 jobs, 6 services) |
| 2 | Technician calendar: hook with all state and actions, `TechnicianCalendar`, `ReserveForm` | `hooks/useTechnicianCalendar.ts`, `components/TechnicianCalendar.tsx`, `components/ReserveForm.tsx`, `components/TechnicianCalendar.test.tsx` | 0 | 0 | 4 files, 24 passed (+14) |
| 3 | Stock view: hook and component | `hooks/useStock.ts`, `components/StockView.tsx`, `components/StockView.test.tsx` | 0 | 0 | 5 files, 29 passed (+5) |
| 4 | App shell (subtitle with real U+2014, refresh of stock after a granted reservation), `main.tsx` imports `styles.css` | `App.tsx`, `main.tsx`, `App.test.tsx` | 0 | 0 | 5 files, 31 passed (+2) |

Baseline for React unit tests was 0; no step made the count worse. No step failed.

Final: `npm test` exit 0, 5 files, 31 tests passed. `npm run build` exit 0, 28 modules, `dist/assets/index-*.js` 228.19 kB (71.18 kB gzip), CSS 1.11 kB.

## Decisions and differences to confirm in validation
- Default API base URL is `http://localhost:8080/api` (owner decision 2026-12-14, RV-1 option A): parity with Angular, so this is behaviour-neutral for users (RV-1, RV-3). It is a string in code; nothing is started on 8080. Set `VITE_API_BASE_URL` to point elsewhere. The e2e config sets `VITE_API_BASE_URL=http://localhost:18080/api` (tester's change in `e2e/`). Earlier text in this step that said 18080 was the default is superseded. No `.env` or `.env.*` file exists in `frontend-react` (checked with Get-ChildItem, excluding node_modules).
- `App.test.tsx` (PoC test) kept its heading test; I added `vi.mock` of the two service modules because the App now fetches on mount, and two more tests (em dash, stock reload). No assertion was weakened.
- `PartsService.getJobReservations` (`GET /jobs/{id}/reservations`) is not ported: no component calls it (assessment 3.3 proposal).
- Failed technician-list or jobs-list load shows nothing, as in Angular (assessment section 5, "Not covered").
- Added a guard in the hook: a jobs answer for a technician that is no longer selected is ignored. Angular has no such guard (a late answer would overwrite). Not visible in the flows.
- Parent refresh uses a counter prop (`reloadSignal`) instead of Angular's `@ViewChild` call. Stock view also loads once on mount and on "Refresh stock", as before.
- Component CSS: Angular's scoped rules are reproduced with wrapper classes `.technician-calendar` and `.stock-view` (both `display:block`). The wrapper `div`s are extra DOM compared with the Angular host elements. The focus-visible outline applies only inside the calendar, as before.
- `datetime-local` strings are sent unchanged and times are shown as the raw ISO strings (no formatting), as in Angular.
- The mojibake in the Angular subtitle is not copied: the React subtitle is `'Feature 1 \u2014 Technician Availability Calendar'` (owner decision RV-4 A).
- Not run: Playwright flows on React (tester's task), backend tests, Angular build. Not checked by a browser: the visual layout.
- Untracked files `booking.spec.ts`, `load.spec.ts`, `reserve.spec.ts`, `stock.spec.ts` at the repo root existed before this stage; I did not touch them.

## Changed files by category (all new, under `frontend-react/` unless noted)
- build: none changed in this brief (`package.json`, `vite.config.ts`, `tsconfig.json`, `index.html` are the PoC files, unchanged).
- source: `src/types.ts`, `src/config.ts`, `src/vite-env.d.ts` (comment), `src/App.tsx`, `src/main.tsx`, `src/services/http.ts`, `src/services/technicianService.ts`, `src/services/partsService.ts`, `src/lib/jobs.ts`, `src/hooks/useTechnicianCalendar.ts`, `src/hooks/useStock.ts`, `src/components/TechnicianCalendar.tsx`, `src/components/ReserveForm.tsx`, `src/components/StockView.tsx`.
- styles: `src/styles.css`, `src/components/TechnicianCalendar.css`, `src/components/StockView.css`.
- test: `src/App.test.tsx` (extended), `src/lib/jobs.test.ts`, `src/services/services.test.ts`, `src/components/TechnicianCalendar.test.tsx`, `src/components/StockView.test.tsx`.
- config: none.
- docs: `sdlc-docs/state/workflows/migration-003/transformation-notes.md` (this file).

## Step: remove the Angular app (second brief)
- Deleted the 24 tracked files under `frontend/` in the working tree (not staged): `angular.json`, `package.json`, `package-lock.json`, `tsconfig.json`, `tsconfig.app.json`, `src/` (folders `src`, `src/app`, `src/app/models`, `src/app/services`, `src/app/stock-view`, `src/app/technician-calendar`, `src/environments`, now removed as empty). Untracked `frontend/node_modules` (junction target for `sf-base-angular`), `.angular` and `dist` were left.
- Not done: moving `frontend-react/` to `frontend/` (assessment 2 and 6 say to move it). It would collide with `frontend/node_modules`. Open question for the owner.
- Docs updated: `README.md` frontend section; `stack-conventions.md` frontend and testing sections. Not edited: `AGENTS.md` (protected), `project.yaml` (owner's commit, section 7), discovery docs that cite Angular (`build-instructions.md`, `coding-standards.md`, `design-patterns.md`, `data-model-conventions.md`, `consumer-roots.txt`).
- Re-run after removal: `npm test` exit 0, 5 files, 31 tests; `npm run build` exit 0, 28 modules, JS 228.19 kB. Playwright not run.
## Changed files by category (Angular removal step)
- build: deleted `frontend/angular.json`, `package.json`, `package-lock.json`, `tsconfig.json`, `tsconfig.app.json`
- source: deleted `frontend/src/**` (19 files)
- test: none
- config: none changed (`project.yaml` untouched)
- docs: `README.md`, `sdlc-docs/knowledge/development/stack-conventions.md`, this file
- Deleted total: 24 tracked files in `frontend/` (folders listed above).

## Step: default API base URL set to 8080 (RV-1)
- Changed `config.ts` default, the `vite-env.d.ts` comment, and README (default 8080, `VITE_API_BASE_URL` override, e2e runs use 18080). In `services.test.ts` only the `BASE` constant changed from 18080 to 8080 (the expected default); no assertion was otherwise touched. No other 18080 in `frontend-react`.
- Re-run: `npm test` exit 0, 5 files, 31 tests; `npm run build` exit 0, 28 modules, JS 228.19 kB. Playwright not run.
- The four empty `booking.spec.ts`, `load.spec.ts`, `reserve.spec.ts`, `stock.spec.ts` are at the repo root, untracked (F5-21); the owner deletes them. `e2e/` is untracked until the commit stage.

## Review

Mode: code (migration; checklist `transformation.md`, `assessment.md`, `targets/react.md`, `api-error-contract.md`). Reviewer had no shell: `git show migration-003-base:...`, `git status`, `npm test`, Playwright and `frontend/node_modules` existence were not run or checked. The Angular originals could not be read (deleted, no git access), so parity rows rest on the notes and the React source only.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | README.md, Frontend (React) section, line 25 | Major | It says the React app on 4200 "calls the backend above", and the backend section says 8080. `config.ts` defaults to `http://localhost:18080/api`. Following the README gives a frontend that cannot reach the backend. State the default, the `VITE_API_BASE_URL` override and the backend port to use. | reviewer-agent (code) | Fixed (owner option A): default is `http://localhost:8080/api`; README states default, `VITE_API_BASE_URL` override and that e2e uses 18080. See step "default API base URL". | Resolved |
| RV-2 | Parity with Angular services/screens (assessment, services/, labels, roles) | Question | Not verified: the Angular files are deleted and the reviewer cannot run `git show migration-003-base:frontend/src/app/...`. Please have a reader with a shell diff paths, error fallback texts, labels and roles against the base tag, or point to the validation-e2e 14/14 result as the parity evidence. | reviewer-agent (code) | Parity check was done by the tester's 14/14 flows on React (validation-e2e). The reviewer may compare against `migration-003-base`. | Resolved |
| RV-3 | Notes, "Decisions" list, `.env`/default API base URL | Minor | The default changes from 8080 to 18080 for every user, not only e2e. Record it as a behaviour change for the owner (README and `vite-env.d.ts` already mention it) and confirm no `.env` file exists that sets 8080. | reviewer-agent (code) | Recorded as a behaviour-neutral choice (parity with Angular, 8080). No `.env` or `.env.*` file in `frontend-react` (Get-ChildItem checked). | Resolved |
| RV-4 | Notes, "Decisions": `getJobReservations` not ported; stale jobs answer ignored | n/a | Both recorded in the notes. `getJobReservations` has no caller in `src/`; the stale-answer guard in `useTechnicianCalendar.ts` (`latestTechnician`) does not change a visible flow. Acceptable as recorded. | reviewer-agent (code) | | Resolved |
| RV-5 | Notes, section "Step: remove the Angular app", file listing | Minor | The notes say untracked `booking.spec.ts`, `load.spec.ts`, `reserve.spec.ts`, `stock.spec.ts` sit at the repo root, but `e2e/stock.spec.ts` and `e2e/playwright.config.ts` exist. Correct the location, and state whether the `e2e/` files are tracked, since `stack-conventions.md` line 37 points to `e2e/`. | reviewer-agent (code) | Corrected: the four empty spec files are at the repo root, untracked (F5-21), and the owner deletes them. `e2e/` (incl. `stock.spec.ts`, `playwright.config.ts`) is untracked until the commit stage. | Resolved |
| RV-6 | Notes, "Not done": `frontend-react/` not moved to `frontend/` | Question | `assessment.md` sections 2 and 6 say to move it. The notes leave it open. The owner must decide, and `README.md` and `stack-conventions.md` name `frontend-react/` as the final path until then. | reviewer-agent (code) | Owner decision: move `frontend-react/` to `frontend/` after validation, not now. | Resolved |
| RV-7 | `services/http.ts`, `technicianService.ts`, `partsService.ts` against `api-error-contract.md` | n/a | Paths `/technicians`, `/technicians/{id}/jobs`, `/jobs`, `/parts`, `/jobs/{id}/reservations` match README endpoints. Error text uses the ApiError `message` with a fallback. `datetime-local` strings are sent unchanged. Passed. | reviewer-agent (code) | | Resolved |
| RV-8 | Components and hooks: no business logic in components, empty and error states | n/a | `TechnicianCalendar.tsx` and `StockView.tsx` render and delegate to hooks. Empty states ("No jobs scheduled yet.", "No parts in stock.") and error alerts are present. Passed. No separate loading state exists in React. Whether Angular had one could not be checked (see RV-2). | reviewer-agent (code) | | Resolved |
| RV-9 | Port 8080 in code and config | n/a | No 8080 in `frontend-react/src`, `e2e/playwright.config.ts` or e2e support files. Hits are only the backend docs in `README.md` and `stack-conventions.md`, where it is correct to name it. Passed. Update after RV-1 A: the default 8080 now sits in `config.ts`, `vite-env.d.ts` and `services.test.ts` by owner decision; e2e config names 8080 only in comments and Run 2 logged 0 requests to :8080. | reviewer-agent (code) | | Resolved |
| RV-10 | `stack-conventions.md` frontend and testing sections | n/a | No remaining Angular or `frontend/` references. Section describes React, Vitest and Playwright correctly. Passed. | reviewer-agent (code) | | Resolved |
| RV-11 | Weakened tests, deleted-file scope (24 files, `frontend/node_modules` still present) | Question | Not checked: no shell for `git status` or a test diff against the base. The notes say no assertion was weakened in `App.test.tsx`. Please confirm that the deleted files are all Angular files and that `frontend/node_modules` exists. | reviewer-agent (code) | Product session verified: 24 deleted files, all tracked under `frontend/`, 0 other changes; `frontend/node_modules` exists. | Resolved |



