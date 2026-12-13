# Compatibility report: Angular 17 to React (migration-003)

Written by architect-agent. Rule: a verdict without a source is `Unknown`. This stage had no network or fetch tool, so no official page was read. Every row therefore has verdict `Unknown` with source `Unknown`. The column "Expected (unsourced)" is the author's expectation from general knowledge. It is not evidence and must be checked in the poc or by the reviewer against the official docs of the installed versions.

This is a rewrite, not an upgrade. "works" would mean the same code runs unchanged; for Angular APIs the realistic verdicts are "changes" (a React equivalent is needed) or "works" (behaviour is kept by plain browser or backend code).

## A. Source dependencies and Angular APIs used

| # | What | Where used | Verdict | Source | Expected (unsourced) |
|---|---|---|---|---|---|
| 1 | `@angular/core` `@Component`, `OnInit`, constructor injection | all 3 components (`*.component.ts`) | Unknown | Unknown | changes: function components with hooks |
| 2 | `@Output` + `EventEmitter` (`reserved`) | `technician-calendar.component.ts` | Unknown | Unknown | changes: callback prop |
| 3 | `@ViewChild` (`StockViewComponent`) calling `loadParts()` | `app.component.ts` | Unknown | Unknown | changes: lift state or pass a refresh key |
| 4 | `@angular/common/http` `HttpClient` (`get`, `post`) | `services/technician.service.ts`, `services/parts.service.ts` | Unknown | Unknown | changes: `fetch`; error object shape differs (`err.error.message` becomes the parsed body) |
| 5 | HTTP error shape `err?.error?.message` with fallbacks | calendar and stock components | Unknown | Unknown | changes: must reproduce the fallback when the body is absent (network failure) |
| 6 | `rxjs` Observable, `subscribe` | components and services | Unknown | Unknown | changes: Promises with `async/await` |
| 7 | `@angular/forms` `FormsModule`, `ngModel`, `ngSubmit` | `technician-calendar.component.html`, `app.module.ts` | Unknown | Unknown | changes: controlled inputs and `onSubmit` |
| 8 | `ngModel` with `[ngValue]` (number or null in `<select>`) | reserve form select | Unknown | Unknown | changes: React select values are strings; convert to number (the Angular code also applies `Number()` at confirm) |
| 9 | Structural directives `*ngIf`, `*ngFor`, `ng-container` | all templates | Unknown | Unknown | changes: conditional rendering, `map` with `key` |
| 10 | Bindings `[style.fontWeight]`, `[attr.aria-label]`, `[attr.for]`, `[id]` | calendar template | Unknown | Unknown | changes: `style`, `aria-label`, `htmlFor`, `id` |
| 11 | Interpolation `{{ }}` | all templates | Unknown | Unknown | works in JSX via `{}`; escaping is by default in both |
| 12 | `NgModule` / `BrowserModule` / `platformBrowserDynamic` bootstrap | `app.module.ts`, `main.ts` | Unknown | Unknown | changes: `createRoot().render()` |
| 13 | Component-scoped CSS (`styleUrls`) | 3 `.component.css` files | Unknown | Unknown | changes: Angular emulates encapsulation; React with plain CSS is global. Rules are few but include layout, not only colours: calendar CSS has `.success`, `.error`, `.reserve-form fieldset/select/input/button` margins and display rules, and a `:focus-visible` outline for `button`, `select`, `input` (scoped to the calendar by Angular). Keep or recreate the `.reserve-form` class; use global CSS or CSS Modules |
| 14 | Global stylesheet `src/styles.css` | `angular.json:21` | Unknown | Unknown | works: import in `main.tsx` |
| 15 | `environment.ts` constant `apiBaseUrl` | both services | Unknown | Unknown | changes: Vite `import.meta.env` |
| 16 | `<base href="/">` | `index.html` | Unknown | Unknown | works (static); no router uses it |
| 17 | `@angular/router` (declared, no import found in `frontend/src`) | `package.json:17` | Unknown | Unknown | works: drop, nothing uses it |
| 18 | `@angular/animations` (declared, no import found) | `package.json:10` | Unknown | Unknown | works: drop |
| 19 | `zone.js` polyfill | `angular.json:18` | Unknown | Unknown | works: not needed in React |
| 20 | `tslib`, `importHelpers: true` | `package.json:19`, `tsconfig.json:14` | Unknown | Unknown | works: TS config differs under Vite |
| 21 | `typescript ~5.4.2`, `strict`, `noPropertyAccessFromIndexSignature`, `noImplicitOverride` | `package.json:26`, `tsconfig.json:5-9` | Unknown | Unknown | changes: React + Vite template tsconfig; version must be compatible with the chosen Vite and Vitest |
| 22 | `experimentalDecorators`, `strictTemplates`, `angularCompilerOptions` | `tsconfig.json:12,19-24` | Unknown | Unknown | works: removed, Angular only |
| 23 | Builder `@angular-devkit/build-angular:browser`, `ng build`, `ng serve` | `angular.json:13`, `package.json:5-6` | Unknown | Unknown | changes: Vite `vite build`, `vite` |
| 24 | `@angular/cli`, `compiler`, `compiler-cli`, `platform-browser(-dynamic)` | `package.json:12,15,16,24,25` | Unknown | Unknown | works: removed with Angular |
| 25 | `datetime-local` inputs, raw string sent to API | calendar template | Unknown | Unknown | works: browser behaviour in both; React must not convert |
| 26 | `localeCompare` sort of `startTime` strings | `loadJobs` | Unknown | Unknown | works: plain JavaScript; keep identical |
| 27 | ARIA: `role=alert`, `role=status`, `aria-live=polite` | calendar and stock templates | Unknown | Unknown | works: same attributes in JSX |

## B. Target dependencies (to be installed in the poc)

| # | What | Where it will be used | Verdict | Source | Notes |
|---|---|---|---|---|---|
| 28 | `react`, `react-dom` (19 proposed) | `frontend-react/` | Unknown | Unknown | Version not verified. Compatibility with Testing Library and Vitest at that version is `Unknown`. |
| 29 | `vite`, `@vitejs/plugin-react` | build and dev server | Unknown | Unknown | Required Node version `Unknown`. |
| 30 | `typescript` (version `Unknown`) | `frontend-react/` | Unknown | Unknown | Not necessarily the same as `~5.4.2`. |
| 31 | `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `@testing-library/jest-dom` | unit tests | Unknown | Unknown | Peer ranges for React 19 `Unknown`. |
| 32 | `@playwright/test` | `e2e/` | Unknown | Unknown | Browser download needed. Node requirement `Unknown`. |

## C. Build, runtime and environment settings

| # | What | Where | Verdict | Source | Notes |
|---|---|---|---|---|---|
| 33 | Node and npm versions on the owner's machine | not in repo (no `engines`, no `.nvmrc` found in `frontend/package.json`) | Unknown | Unknown | Record `node -v` and `npm -v` in the baseline. |
| 34 | Backend CORS: only origin `http://localhost:4200` | `ServiceForgeApplication.java:19-26` | Unknown | Unknown (repo code is the fact; the effect on a Vite default port 5173 is not verified) | CORS checks the page origin, not the backend port. A React dev server on 5173 would be rejected unless it is served on 4200 or proxied. A backend on 18080 is not affected. Q1. |
| 35 | API base URL hardcoded to port 8080 | `environment.ts:3` | Unknown | Unknown | The only blocker for an Angular run against a backend on 18080. Recommended: edit it in the temporary base-tag worktree only (Q1 option B). |
| 36 | Backend REST contract (paths, bodies, status codes, `ApiError.message`) | `backend/src/main/java/com/serviceforge/controller/*.java` | works (repo evidence, not a doc) | Repo: `ApiExceptionHandler.java:38-73`, `PartsController.java:31-46`, `JobController.java:24-39`, `TechnicianController.java:25-45` | The backend is unchanged by this migration. This row is the only one with a verdict, and it rests on repo code, not on an official document. |
| 37 | Backend runtime Java 21, Spring Boot 4.0.10 | `backend/pom.xml:10,21` | works (unchanged, not part of this migration) | Repo: `backend/pom.xml:10,21` | Context only. |
| 38 | `tsconfig.app.json`: extends `tsconfig.json`, `types: []`, `files: ["src/main.ts"]`, `include: ["src/**/*.d.ts"]` | `frontend/tsconfig.app.json:1-8`; used by `angular.json:19` | Unknown | Unknown | works: removed with Angular; Vite template has its own `tsconfig.app.json` with different options |
| 39 | Dev server builder `@angular-devkit/build-angular:dev-server`, no port set (CLI default 4200) | `frontend/angular.json:35-46` | Unknown | Unknown | changes: Vite dev server (default 5173) must be set to port 4200 for CORS; port 4200 must be free for e2e |
| 40 | npm script `start` = `ng serve` | `frontend/package.json:5` | Unknown | Unknown | changes: `vite` (or `vite --port 4200`) |

## D. Summary

- 40 rows. Rows with an official-doc source: 0. Rows with verdict from repo code: 2 (36, 37). All others `Unknown`. Row 37 is context only, not a frontend migration item.
- Expected effort sits in rows 1 to 13 and 23: every Angular template and binding must be rewritten; no Angular API has a drop-in.
- Open check list for the poc: rows 28 to 32 (install and record exact versions and peer ranges), row 33, row 34 (React served on 4200), row 35 (base URL set to 18080 in the worktree), row 39 (port 4200 free).
- Rows 28 to 32 and the verdicts in rows 1 to 13 and 23 stay `Unknown`: this session has no network. Open owner decision (RV-10).
