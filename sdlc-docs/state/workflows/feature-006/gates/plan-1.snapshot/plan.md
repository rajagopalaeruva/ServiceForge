# Feature 6 — Work plan and agent blueprint (tech-jobs-paging)

Small tasks, each with dependencies, an owner and a done check. Phase 4 of `ai-sdlc/docs/orchestration.md`; coverage is checked by `python ai-sdlc/scripts/pipeline.py plan --feature 6` (run by the orchestrator, not by the planner). Depth: standard. Units are the recorded ids `u-1-backend-paging`, `u-2-seed-and-test-edits`, `u-3-frontend-test-setup`, `u-4-calendar-paging` (`planning/workflow-plan.md` section 5). Each task names its unit in square brackets at the start of the Task cell.

| Field | Value |
|---|---|
| **Feature / spec** | `sdlc-docs/state/workflows/feature-006/spec.md` (Status `Approved`, version 0.8) |
| **ADRs** | ADR-020, ADR-021, ADR-022, ADR-023. All four are `proposed` when this plan is written. The plan cannot be set `Approved` and the build cannot start until a human has accepted them (section 3, gates). |
| **Status** | In Review |
| **Version** | 0.1 |
| **Planner** | Architect agent (planner duty) |
| **Approved by** | (human only; empty) |

## 1. Coverage rule

Every `Must` FR appears in at least one task, every ADR appears in at least one task, every unproved ADR claim has a `T-v` task scheduled before the work that relies on it, every task has an owner, inputs, output and done check, and no task depends on a later one. The orchestrator runs the `plan` command to check this; the planner has no shell and did not run it.

Requirement-to-task map (all 30 FRs, 4 NFRs; every AC is mapped in section 2.2):

| Requirement | Tasks |
|---|---|
| FR-1, FR-2 | T-1, T-4, T-6 |
| FR-3, FR-4, FR-7 to FR-13, FR-16, FR-17 | T-4, T-v1, T-6 |
| FR-5, FR-6, FR-14, FR-18, FR-19 | T-3, T-6 |
| FR-15 | T-3, T-6 |
| FR-20 | T-2, T-6 |
| FR-21, FR-22 | T-15, T-17, T-19 |
| FR-23 | T-4, T-6, T-11 |
| FR-24 | T-5, T-10, T-11 |
| FR-25 | T-16, T-18, T-19 |
| FR-26 | T-8, T-9, T-10, T-11 |
| FR-27, FR-28, FR-29, FR-30 | T-12, T-13, T-14, T-19 |
| NFR-1 | T-3, T-6 |
| NFR-2 | T-4, T-6 |
| NFR-3 | T-3, T-6 |
| NFR-4 | T-20 (review item), T-12 |
| ADR-020 | T-1, T-5, T-20 |
| ADR-021 | T-v1, T-4, T-6 |
| ADR-022 | T-3, T-6 |
| ADR-023 | T-v5, T-15, T-16, T-17, T-18 |

## 2. Tasks

Stage values: `build`, `test`, `review`. A test task stays Todo until the `test` stage is done. Status of every task: Todo.

| ID | Task | Covers (FR / NFR / ADR) | Depends on | Owner (role or sub-agent) | Inputs | Output | Done check | Human gate | Status | Stage |
|---|---|---|---|---|---|---|---|---|---|---|
| T-v3 | [u-1-backend-paging] Confirm the backend test command. Candidate: `mvn test -Dtest='!Feature2RestartHttpTest' -Dsurefire.failIfNoSpecifiedTests=false` from `/backend`. The exclusion of `Feature2RestartHttpTest` and the Surefire syntax are both unconfirmed. Read `Feature2RestartHttpTest` first (it starts its own application contexts and calls `port(...)`) to find out whether it binds a fixed port; then run the candidate on the unchanged tree and compare with a plain `mvn test`. Never use port 8080; set a random or non-8080 port if any test needs one; do not run `mvn clean` while a dev server runs. If the exclusion is needed, record why. | AC-23 | none | Tester | `backend/pom.xml`, `Feature2RestartHttpTest`, working agreement | Section 2.3 below filled in: exact command, whether the exclusion is needed and why, baseline result on the unchanged tree | Command run once on the unchanged tree and its output (pass count, failures) written in 2.3; no process on 8080 touched | Owner decides whether an excluded test is acceptable evidence for AC-23 (see Q-4) | Todo | test |
| T-v1 | [u-1-backend-paging] Verify the ADR-021 claim that `request.getParameterValues("page")` returns `[""]` for `page=` and two entries for `?page=0&page=1`, in a full-context test (not port 8080). If it fails, switch to ADR-021 Option D (typed `String` parameters) and tell the Architect, because that changes an accepted decision. | ADR-021, FR-10, FR-12 | none | Developer | ADR-021 Decision Outcome, AC-9, AC-10 | A short probe test (kept as part of T-6 tests if useful) and the result in section 4 | Probe result written in section 4 as Pass or Fail | none | Todo | build |
| T-1 | [u-1-backend-paging] Add the generic `PageResponse<T>` class in `dto` with fields `items`, `page`, `size`, `totalItems`, `totalPages`. No field added to `Job`; no `Map` in the controller. | FR-1, FR-2, ADR-020 | none | Developer | ADR-020, `stack-conventions.md`, `build-code-skill` | `backend/src/main/java/com/serviceforge/dto/PageResponse.java` | `mvn compile` passes; review item: five keys only, `Job` untouched | ADR-020 accepted before this task | Todo | build |
| T-2 | [u-1-backend-paging] Seed 44 jobs for technician 2 in `MockDataStore`: 09:00 to 10:00 on each of the 44 dates 2040-03-01 to 2040-04-13. Jobs 1 to 3 and technician 3 unchanged. Record the technician id (2) in `feature-006/decisions.md`. | FR-20 | none | Developer | Spec FR-20, AC-20, DEP-1 | Seed change in `MockDataStore`; `sdlc-docs/state/workflows/feature-006/decisions.md` | AC-20 test passes (45 jobs, no buffered-interval clash, dates exact, technician 3 has 0); `decisions.md` names technician 2 | none | Todo | build |
| T-3 | [u-1-backend-paging] Add a new paging method to `TechnicianAvailabilityService` returning `PageResponse<Job>`: copy the technician's jobs, sort by `startTime` then `id`, compute the offset in `long`, take `totalItems` and the slice from the same copy, `totalPages = ceil(totalItems/size)` and 0 for no jobs, empty slice past the end, no lock, no change to the store. `getJobsForTechnician(Long)` keeps its list return and order. | FR-5, FR-6, FR-14, FR-15, FR-18, FR-19, NFR-1, NFR-3, ADR-022 | T-1 | Developer | ADR-022, spec FR-5, FR-6, FR-14, FR-18 | Service method | `mvn compile` passes; review items of ADR-022 Confirmation (copy sorted, old method unchanged, same-copy totals) | none | Todo | build |
| T-4 | [u-1-backend-paging] In `TechnicianController` change `GET /api/technicians/{id}/jobs`: read `page` and `size` with `getParameterValues`, check the technician first (404 before any paging error), then parse `page` before `size` with one private helper that throws `InvalidRequestException` (integer form only, 32-bit range, `007` is 7, `-0` is 0, `size` 1 to 100, `page` 0 or more, repeated parameter is 400, other parameters ignored, defaults 0 and 20). Return `ResponseEntity<PageResponse<Job>>`. No new `@ExceptionHandler`, no change to `ApiExceptionHandler`. Messages name the parameter and contain no class or package name. `GET /api/technicians` and `GET /api/technicians/{id}` unchanged. | FR-1 to FR-4, FR-7 to FR-13, FR-16, FR-17, FR-19, FR-23, NFR-2, ADR-021 | T-1, T-3, T-v1 | Developer | ADR-021, ADR-004, ADR-017, `api-error-contract.md` | Controller change | `mvn compile` passes; ADR-021 review items (no new handler, parser is a private helper, service does no parsing) | none | Todo | build |
| T-5 | [u-1-backend-paging] Update the four FR-24 test files to read `items` (and `totalItems` where a count is read): `Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, all under `backend/src/test/java/com/serviceforge/controller/`. Intent unchanged. Tests that reach the list through the `Feature3HttpSupport` helpers (`listing`, `jobFromListing`, `statusOf`, `totalJobs`) get no edit of their own. | FR-24, ADR-020 | T-4 | Developer | Spec FR-24, AC-24, ADR-020 Consequences | Edited test files | AC-24: each of the four reads `items`, none expects a bare array (checked by reading and by T-10) | none | Todo | build |
| T-7 | [u-1-backend-paging] Search the repository (excluding `.venv` and `node_modules`) for other readers of `/technicians/{id}/jobs`; record the hits. The MCP client under `tools/` is a known reader (R-5) and is not edited. | R-1 (spec) | T-4 | Developer | Spec R-1, R-5 | Search command and hit list in section 4 | List written; any reader other than the calendar, the FR-24 tests and `tools/mcp-server` is raised to the owner | none | Todo | build |
| T-6 | [u-1-backend-paging] Independent tests for the backend contract in new test file(s), full Spring context or MockMvc, never port 8080: AC-1 to AC-20, AC-25 to AC-30 (AC-18 inserts two equal-`startTime` jobs directly into a store instance of its own and leaves nothing behind; AC-19 compares a snapshot of all jobs before and after valid and rejected requests; AC-29 covers `GET /api/technicians`, `GET /api/technicians/1` and `/api/technicians/abc/jobs`). Test names carry the AC id. Written from spec and ADRs only. | AC-1 to AC-20, AC-25 to AC-30, FR-1 to FR-20, NFR-1 to NFR-3 | T-4 | Independent test writer (sub-agent) | Spec, ADR-020 to ADR-023, `test-verification-skill` | New backend test files | The new tests pass with the T-v3 command; M-3 list (AC-6 to AC-10, AC-14 to AC-16, AC-26 to AC-29 each asserts status and `ApiError` message) covered | none | Todo | test |
| T-8 | [u-2-seed-and-test-edits] Find the existing tests hit by the seed (AC-34 c, spec R-3). Run the R-3 searches over `backend/src/test` (number of jobs of technician 2, any total of jobs over all technicians, the id of a newly created job: 4 before, 48 after), then run the full backend suite with the FR-20 seed, with the T-5 FR-24 edits applied and no other test edit. Record the commands, the run output summary and the failing methods in section 2.1. | FR-26 | T-5, T-v3 | Developer | Spec R-3, FR-26, AC-34, T-v3 command | Section 2.1 filled in by file and method | Section 2.1 lists every failing existing method (or says none), with the exact commands and the run result | none | Todo | build |
| T-9 | [u-2-seed-and-test-edits] Edit each method listed in 2.1 so that only an expected count, total or id literal changes. Methods that also have an FR-24 edit may have both kinds of edit. No existing test method is deleted. | FR-26 | T-8 | Developer | Section 2.1, FR-26 | Edited test methods | Each edited line is a count, total or id literal (or an FR-24 edit); the suite passes with the T-v3 command | FR-26 is still `Proposed` in the approved spec: owner confirms it at the plan gate (Q-1); T-9 does not start before that | Todo | build |
| T-10 | [u-2-seed-and-test-edits] AC-34 diff check: `git diff ee4e97c -- backend/src/test` compared with the FR-24 list and the 2.1 list; every modified or deleted existing method is in one of them, (b) literal-only edits, (c) every failing method of the T-8 run is listed. | FR-24, FR-26 | T-9 | Reviewer (sub-agent, code mode) | `git diff ee4e97c`, section 2.1 | Review note with the method-by-method comparison | AC-34 holds. Passes only here, at the end of u-2, not at the end of u-1 | none | Todo | review |
| T-11 | [u-2-seed-and-test-edits] AC-23: run the full backend suite with the T-v3 command and the edits of T-5 and T-9; record counts. | FR-23, FR-24, FR-26 | T-9, T-6 | Tester | T-v3 command | Evidence in the spec (Test column) | All backend tests pass. AC-23 passes only here, at the end of u-2 | none | Todo | test |
| T-12 | [u-3-frontend-test-setup] Edit `frontend/package.json`: add the `test` script `ng test` and exactly the seven `devDependencies` with the FR-27 ranges (`jasmine-core ~5.1.0`, `karma ~6.4.0`, `karma-chrome-launcher ~3.2.0`, `karma-coverage ~2.2.0`, `karma-jasmine ~5.1.0`, `karma-jasmine-html-reporter ~2.1.0`, `@types/jasmine ~5.1.0`). No change under `dependencies`, `start`, `build`. | FR-27, FR-28, FR-30, NFR-4 | none | Developer | Spec FR-27, FR-28, FR-30, DEP-7 | `package.json` | Diff shows only the new script and the seven ranges | none | Todo | build |
| T-13 | [u-3-frontend-test-setup] Add the `test` target to `frontend/angular.json` (builder `@angular-devkit/build-angular:karma`, polyfills `["zone.js", "zone.js/testing"]`, `tsconfig.spec.json`) and create `frontend/tsconfig.spec.json`. Add `karma.conf.js` only if needed. `build` and `serve` untouched. | FR-29, FR-30 | T-12 | Developer | Spec FR-29, DEP-7 | `angular.json`, `tsconfig.spec.json` | Diff shows only the new `test` target | none | Todo | build |
| T-v4 | [u-3-frontend-test-setup] Check that Chrome or Chromium is on the machine (or `CHROME_BIN` set to a Chromium-based browser). If none can be used, AC-21, AC-22, AC-31 to AC-33 and AC-35 are reported "not run", never "passed" (R-7). | AC-35, R-7 | none | Tester | Spec R-7 | One line in section 4: browser path and version, or "none" | Line written | Owner decides on the manual-check fallback only if no browser exists (Q-5) | Todo | test |
| T-14 | [u-3-frontend-test-setup] Run `npm install` in `/frontend`, then `npm run build`. Read the `package-lock.json` diff: entries added, no existing `version` or `resolved` changed. | FR-30, AC-36, AC-37 (e) | T-13 | Tester | `frontend/` | Evidence | `npm run build` exits 0 (AC-36); lock diff read | none | Todo | test |
| T-15 | [u-4-calendar-paging] In `technician.service.ts` add `getJobsPage(technicianId, page, size)` returning `Observable<PageResponse<Job>>` and make `getJobsForTechnician(technicianId)` the loader returning `Observable<Job[]>`: read page 0 with `size=100`, then the following pages one after another, up to the `totalPages` of page 0 (a later different `totalPages` is ignored; the number of requests is `max(1, totalPages)`, so a technician with no jobs still costs one request, ADR-023 DR-7); any failed request ends the stream with an error and no partial result. Add the page interface to the models. No HTTP call in the component. No runtime dependency. | FR-21, FR-22, ADR-023 | T-4, T-13 | Developer | ADR-023, AC-21, AC-22 | Service and model change | `npm run build` exits 0; ADR-023 review items | none | Todo | build |
| T-16 | [u-4-calendar-paging] In `technician-calendar.component.ts` handle the loader's error in `loadJobs()`: set `jobs` to an empty array and `errorMessage` to "Could not load jobs."; clear `errorMessage` when a load succeeds; keep the existing sort by `startTime`. `selectTechnician()` keeps its existing clear. Only the calendar files named in AC-37 (a) change. | FR-22, FR-25 | T-15 | Developer | Spec FR-25, AC-33 | Component change | `npm run build` exits 0 | none | Todo | build |
| T-17 | [u-4-calendar-paging] New spec file(s) with an `HttpClient` test double (no real network call). Top-level `describe` names: `F6_AC_21_two_pages` with two `it`s (two pages: exactly `page=0&size=100` and `page=1&size=100`, jobs of both pages shown; and the ADR-023 count-rule spec, see 2.4) and `F6_AC_22_one_page` with two `it`s (technician 1: one request, job 1 then job 2 with the AC-3 times; and a technician with no jobs: one request, empty `jobs`, ADR-023 DR-7). | FR-21, FR-22, AC-21, AC-22, ADR-023 | T-16, T-14 | Independent test writer (sub-agent) | Spec AC-21, AC-22, glossary "Calendar displays", ADR-023 | `*.spec.ts` file(s) under `frontend/src` | The four specs pass with the AC-35 command | none | Todo | test |
| T-18 | [u-4-calendar-paging] New spec file(s) with an `HttpClient` test double: `F6_AC_31_page1_fails` (page 1 fails: no jobs, "Could not load jobs."), `F6_AC_32_page0_fails` (page 0 fails: no jobs, message, no further request), `F6_AC_33_message_cleared` with two `it`s (next successful load clears `errorMessage` and holds that load's jobs; `selectTechnician()` clears it before the result returns). | FR-25, AC-31, AC-32, AC-33 | T-16, T-14 | Independent test writer (sub-agent) | Spec AC-31 to AC-33 | `*.spec.ts` file(s) | The four specs pass with the AC-35 command | none | Todo | test |
| T-v5 | [u-4-calendar-paging] Verify two unproved claims: (1) the RxJS `expand`-style sequential loop gives the request order and the stop behaviour of ADR-023 (checked by the T-17 and T-18 specs once they exist); (2) on Windows PowerShell `npm test -- --watch=false --browsers=ChromeHeadless` exits and does not stay in watch mode; otherwise use `npx ng test --watch=false --browsers=ChromeHeadless` (AC-35 allows it). Use any Karma port except 8080. | ADR-023, AC-35 | T-17, T-18, T-v4 | Tester | AC-35, ADR-023 Confirmation | Result in section 4 | Both claims recorded Pass or Fail | none | Todo | test |
| T-19 | [u-4-calendar-paging] AC-35, AC-36, AC-37: run the AC-35 command, record `Executed N of N` with N equal on both sides and no failed or skipped count, check N is at least 8 (the number this plan commits to, 2.4), text-search the spec files for `F6_AC_21_`, `F6_AC_22_`, `F6_AC_31_`, `F6_AC_32_`, `F6_AC_33_` each in a top-level `describe` with at least one `it`, and for `fdescribe`, `fit`, `xdescribe`, `xit` (none allowed); run `npm run build`; read `git diff ee4e97c -- frontend` (excluding `node_modules`, `dist`) against AC-37 (a) to (e). Without a browser: "not run". | FR-21, FR-22, FR-25, FR-27 to FR-30, AC-21, AC-22, AC-31 to AC-33, AC-35 to AC-37 | T-17, T-18, T-v5 | Tester | AC-35 to AC-37 | Evidence in the spec | AC-35 (a) to (c), AC-36 and AC-37 pass. AC-37 covers the whole feature, so it is judged here, at the end of u-4 | none | Todo | test |
| T-20 | Code review of the whole change (code mode): conventions, security, `AGENTS.md` rules, ADR Confirmation review items of ADR-020 to ADR-023, NFR-4 (no database or external service, no runtime dependency), `git diff --stat ee4e97c -- tools/` is empty (R-5, A-18). The read-versus-booking 500 (ADR-022) is listed as a known, untested gap (default of ADR-022 DR-7). Render the Mermaid diagram of `planning/workflow-plan.md` if a renderer is available (RV-4); otherwise leave it "checked by hand". | ADR-020 to ADR-023, NFR-4 | T-11, T-19 | Code review agent / Reviewer | Full diff, ADRs | Review report | No unresolved Major finding | none | Todo | review |
| T-21 | Record evidence per AC and EC in the spec traceability matrix; run `python ai-sdlc/scripts/pipeline.py traceability --feature 6` (orchestrator); list any AC not verified. | all Must AC | T-20 | Tester | Evidence from T-6, T-11, T-14, T-19 | Updated Test column and a list of unverified AC | Every Must AC has evidence or is listed as unverified | Human signs off any unverified criterion | Todo | test |

### 2.1 FR-26 list (edited existing backend test methods, by file and method)

AC-34 needs this list, the R-3 search commands and the full-suite result. The planner has no shell and could not run the suite, so **this list is empty until T-8 fills it in**. It is not a finding that no test is affected.

Planner's partial static search (patterns for `technicians/2`, `getAllJobs().size()`, total-of-jobs helpers, literal `4`), capped by the search tool, found no literal count of technician 2's jobs and no literal total of jobs. Places for the Developer to inspect first, not findings:

* `Feature2RegressionHttpTest`, line near 86, `assertEquals(4, beforeList.size())` on `jobsOf(3)`. Technician 3 is not seeded, so this is probably an FR-24 edit only.
* Tests that create a job and then read its id: `Feature3CompatibilityHttpTest` (the created job is listed), the `Feature3StatusChange*` tests that call `newJob(...)`, `BookingOverlapRegressionTest`, `PartsReservationServiceTest` (`store.getAllJobs().size()` is compared with a count taken earlier, so it is probably unaffected).

| File | Method | Literal changed (before to after) | Found by |
|---|---|---|---|
| (to be filled in by T-8) | | | |

R-3 commands (to be run and recorded by T-8; PowerShell, from the git root):

* `grep`-style search of `backend/src/test` for the count of technician 2's jobs, for any total of jobs over all technicians (`getAllJobs().size()`, `totalJobs()`), and for the id of a newly created job (`4L`, `isEqualTo(4)`, `.value(4)`);
* the full backend suite command of 2.3, with the FR-20 seed and the T-5 edits, no other test edit. Assumption (Q-3): the "no test edit" run of AC-34 (c) keeps the T-5 FR-24 edits, because without them every FR-24 test fails on the shape change and says nothing about the seed.

### 2.2 AC to task map

| AC | Task that proves it | Unit |
|---|---|---|
| AC-1 to AC-20, AC-25 to AC-30 | T-6 (built by T-1 to T-4) | u-1-backend-paging (AC-20 data by T-2) |
| AC-24 | T-5, checked in T-10 | u-1-backend-paging |
| AC-23 | T-11 | u-2-seed-and-test-edits |
| AC-34 | T-10 | u-2-seed-and-test-edits |
| AC-21, AC-22 | T-17 | u-4-calendar-paging |
| AC-31, AC-32, AC-33 | T-18 | u-4-calendar-paging |
| AC-35 | T-19 (T-v4, T-v5 first) | u-4-calendar-paging |
| AC-36 | T-14, again in T-19 | u-3-frontend-test-setup |
| AC-37 | T-19 (partial read in T-14) | u-4-calendar-paging |

**AC-23 and AC-34 pass only at the end of u-2** (RV-13 of the workflow plan). At the end of u-1 only AC-1 to AC-20, AC-24 and AC-25 to AC-30 are claimed, and the full backend suite is expected to show failures in the FR-26 methods until T-9 is done.

### 2.3 Backend test command (T-v3, unconfirmed)

| Item | Value |
|---|---|
| Candidate command | `mvn test -Dtest='!Feature2RestartHttpTest' -Dsurefire.failIfNoSpecifiedTests=false` from `/backend` |
| Confirmed | No. T-v3 fills this in |
| Rules | Never port 8080. No `mvn clean` while a dev server runs. Write, then compile, then test, as separate commands. |

### 2.4 Frontend spec count N and the ADR-023 DR-8 spec

The plan commits to **N = 8** executed specs (`it`s), counted by AC-35 (b):

| Top-level `describe` | `it`s | AC |
|---|---|---|
| `F6_AC_21_two_pages` | 2 (two pages; count rule) | AC-21 |
| `F6_AC_22_one_page` | 2 (technician 1; no jobs) | AC-22 |
| `F6_AC_31_page1_fails` | 1 | AC-31 |
| `F6_AC_32_page0_fails` | 1 | AC-32 |
| `F6_AC_33_message_cleared` | 2 (load success; `selectTechnician()`) | AC-33 |

ADR-023 DR-8, the extra spec where a later page reports a different `totalPages`: it is named `F6_AC_21_totalPages_changes_between_pages` (a second `it` in the `F6_AC_21_two_pages` describe, so a text search for `F6_AC_21_` still finds a top-level describe with an `it`). It carries **AC-21** ("makes no further request" after the pages fixed by page 0) and also checks the ADR-023 count rule. It **counts toward N**, because AC-35 counts every spec executed. AC-35 requires N of at least 5 and at least the plan's number, so dropping this spec or the DR-7 no-jobs spec would lower N below 8 and the plan would need a new version. The AC-35 minimum of 5 does not depend on it. The same approach covers ADR-023 DR-7: the no-jobs `it` under `F6_AC_22_` carries AC-22 (exactly one request).

## 3. Agent blueprint

| Role or sub-agent | Tasks | May read | May write | Must not see | Returns |
|---|---|---|---|---|---|
| Context-gatherer (sub-agent), optional | Impact analysis before T-4, T-8 and T-15 | Spec IDs in scope, ADR index, `backend/src`, `frontend/src` | Nothing | none | Files to change, contracts and tests that must not break, ADR constraints |
| Developer | T-v1, T-1 to T-5, T-7 to T-9, T-12, T-13, T-15, T-16 | Spec, ADR-020 to ADR-023, `AGENTS.md`, `stack-conventions.md`, `build-code-skill`, backend and frontend source | `backend/src/main`, the FR-24 and FR-26 test files, `frontend/package.json`, `package-lock.json`, `angular.json`, `tsconfig.spec.json`, `karma.conf.js` (only if needed), the calendar files and models of AC-37 (a), `feature-006/decisions.md` | Independent tests before they are written | Code, section 2.1 and section 4 entries |
| Independent test writer (sub-agent) | T-6, T-17, T-18 | Spec, ADRs, `test-verification-skill` | New test and spec files only | The implementation and the diff | Test files |
| Tester | T-v3, T-v4, T-v5, T-11, T-14, T-19, T-21 | Everything under test, the plan | Evidence in the spec, sections 2.3 and 4 of this plan | none | Evidence, "not run" where a check could not run |
| Reviewer (code mode) / Code review agent | T-10, T-20 | Full diff, spec, ADRs, plan | The review log only | none | Review report |
| Architect | Plan revision, ADR text fixes while proposed (section 5), `_index.md` Developer-gate paragraph | Spec, ADRs, plan | ADR files while `proposed`, `_index.md`, this plan | Application source edits | Revised ADRs and plan |
| Live-check runner (sub-agent), only if a live check is added | none planned | Port, requests, expected responses | Nothing | none | Table of results, "server stopped: yes/no" (port never 8080) |

**Approval gates in this plan:**

1. A human accepts ADR-020 to ADR-023 before T-1. Open ADR minors (section 5) are fixed or waived at the same time.
2. A human approves this plan, and at that gate confirms FR-26 (Q-1) and the N = 8 commitment (Q-2).
3. T-9 does not start until FR-26 is confirmed.
4. Owner decision on the AC-23 evidence if T-v3 shows the `Feature2RestartHttpTest` exclusion is needed (Q-4).
5. Owner decision on the manual-check fallback only if T-v4 finds no browser (Q-5).
6. A human signs off any unverified criterion after T-21.

Dependency order (units): u-1 and u-3 start first and can run in parallel; u-2 follows u-1; u-4 follows u-1 and u-3; test and review stages follow build.

## 4. Verification of unverified claims

| Claim (ADR) | Verified by | Runs before | Result |
|---|---|---|---|
| `getParameterValues("page")` gives `[""]` for `page=` and two entries for a repeated parameter (ADR-021, fallback Option D) | T-v1 | T-4 | Not run |
| The backend test command with `Feature2RestartHttpTest` excluded is valid and necessary (not a framework ADR claim; AC-23 evidence) | T-v3 | T-8, T-11 | Not run |
| A Chrome or Chromium browser is available for Karma (R-7) | T-v4 | T-17, T-18, T-19 | Not run |
| The `expand`-style sequential loop gives the order and stop behaviour (ADR-023); `npm test -- --watch=false` exits on PowerShell (AC-35) | T-v5 (with T-17, T-18) | T-19 | Not run |
| No other reader of the endpoint besides the calendar, the FR-24 tests and the MCP client (spec R-1) | T-7 | T-10 | Not run |
| Spring behaviour recalled in ADR-021 Options B, C, D (conversion, `+1`, empty value) and `forkJoin` in ADR-023 Option B | Not verified and not needed: the chosen options do not rely on them | n/a | Not run |

## 5. Risks and open questions

### Carried minors and where each is handled

| Item | What it says | Handled by / place |
|---|---|---|
| RV-4 (workflow plan) | Mermaid diagram checked by hand, not rendered | T-20: render if a renderer exists, otherwise leave "checked by hand". The plan needs no change. |
| RV-12 (workflow plan) | RV-6 log row still says "FR-20, FR-26 in U-2" (history, superseded by RV-11) | No task. Log row only; the plan body is correct (FR-20 is T-2 in u-1, FR-26 is T-8 to T-11 in u-2). The Reviewer may leave it. |
| RV-13 (workflow plan) | State that AC-23 and AC-34 are verified at the end of u-2 | Done in 2.2 and in the done checks of T-10 and T-11. |
| ADR-020 DR-5 (b) | The Developer-gate paragraph for Feature 6 in `_index.md` is added when the ADRs are accepted and the plan is Approved | Architect, after both events and before T-1 starts; recorded as gate 1 in section 3. Needs a human acceptance first, so it is not done here. |
| ADR-020 DR-9 | H1 says "generic page DTO", the file name and index say "dedicated page DTO" | Architect aligns the H1 and the index title while ADR-020 is `proposed`. After acceptance the title cannot be edited (revision route), so this must happen before gate 1. |
| ADR-021 DR-8 | The reason for A over D is wording of the message and independence from Spring's joining, not a spec requirement | Text fix in ADR-021 by the Architect while `proposed`. T-v1 is the practical check, and D is the fallback. No code effect. |
| ADR-022 DR-8 | Only a booking (`MockDataStore.save`) can make the read fail; a status change only sets `Job.status` | Text fix in ADR-022 while `proposed`. T-20 lists "read versus booking" as the known untested gap. |
| ADR-023 DR-7 | A technician with no jobs has `totalPages` 0 but page 0 is still requested | T-15 implements the count as `max(1, totalPages)`; T-17 has the no-jobs spec under `F6_AC_22_`. The ADR text needs the same wording while `proposed`. |
| ADR-023 DR-8 | How the extra `totalPages`-change spec is named and counted | Section 2.4: second `it` of `F6_AC_21_two_pages`, named `F6_AC_21_totalPages_changes_between_pages`, carries AC-21, counts toward N (N = 8). |

### Risks and questions

| ID | Item | Mitigation or proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 | **FR-26 is `Proposed` in the approved spec v0.8.** AC-23, AC-34 and the Definition of Done depend on it. Does the owner confirm the FR-26 wording (edit only an expected count, total or id literal; list by file and method) at this plan gate? | Default: confirm. If not confirmed, T-9 stays blocked and the spec needs a BA decision. | Owner | Open |
| Q-2 | Commit to N = 8 frontend specs (section 2.4), including the two extra specs of ADR-023 DR-7 and DR-8? | Default: yes. The minimum of AC-35 is 5. | Owner | Open |
| Q-3 | AC-34 (c) says "full suite run with the FR-20 seed and no test edit". The plan reads this as "with the FR-24 edits of T-5 and no other edit". | Default: as stated here. Otherwise every FR-24 test also fails the run and the FR-26 list cannot be told apart. | Owner or BA | Open |
| Q-4 | The Maven command that excludes `Feature2RestartHttpTest` is unconfirmed (T-v3). If the exclusion is needed, AC-23 ("all tests pass") is evidenced with one test excluded. Accept that, or require that test to run too? | Default: confirm by T-v3 first. If the exclusion is needed, record why, and run that one test separately on a non-8080 port if it can be. | Owner | Open |
| Q-5 | R-7: if no browser is available, report AC-21, AC-22, AC-31 to AC-33, AC-35 as "not run" and decide on the manual check (former Q-2 option B) | Default: install or point `CHROME_BIN`; manual check only on the owner's decision. | Owner | Open |
| Q-6 | ADR-022 DR-7: should the BA add a gap row for the read-versus-booking 500 to the Approved spec, or is the ADR text enough? | Default: ADR text is enough; T-20 lists it as a known untested gap. | Owner | Open |
| Q-7 | ADR wording minors (ADR-020 DR-9, ADR-021 DR-8, ADR-022 DR-8, ADR-023 DR-7) are fixed by the Architect while the ADRs are `proposed`; or accepted as they are with this plan carrying the effect? | Default: fix before acceptance (none changes a decision). | Owner | Open |
| R-A | The MCP client under `tools/mcp-server` breaks when this feature ships (spec R-5, A-18, D-5). | Out of scope; T-20 checks `tools/` is untouched. Follow-up feature D-5. | Owner | Accepted by owner |
| R-B | The full backend suite is not green between the end of u-1 and the end of u-2 (seed-hit tests). | Order tasks as in section 2; claim AC-23 only after T-9. | Planner | Accepted |

## 6. Plan review and approval

| ID | Item | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|
| RV-1 | FR-26 confirmation (Q-1) | `Proposed` in the approved spec; the owner decided on 2026-12-13 to carry it to this gate | Planner | | Open |
| RV-2 | Section 2.1 FR-26 list is empty until T-8 | By design: the planner could not run the suite. Does the owner accept that the list is filled by T-8 and not at plan approval, or must the list exist before approval? | Planner | | Open |
| RV-3 | N = 8 (Q-2) | Needs the owner's yes | Planner | | Open |
| RV-4 | Maven command unconfirmed (Q-4, T-v3) | Needs T-v3 | Planner | | Open |
| RV-5 | ADR minors (Q-7) | Fix while `proposed`, or accept | Planner | | Open |
| RV-6 | Coverage check `pipeline.py plan --feature 6` | To be run by the orchestrator; the planner did not run it | Planner | | Open |

Reviewer log (plan mode, reviewer-agent, against plan v0.1, spec v0.8, ADR-020 to ADR-023, `planning/workflow-plan.md`). The table above has six columns and no Severity; the reviewer rows use the seven-column format of the review skill (see RV-14).

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-7 | T-6 Depends on | Major | T-6 depends only on T-4, but AC-1, AC-2, AC-4, AC-5, AC-12, AC-17, AC-20 and AC-25 need technician 2's 45 jobs (T-2), and its done check uses the T-v3 command. Add T-2 and T-v3 to Depends on. | reviewer-agent (plan) | | Open |
| RV-8 | T-8 and T-11 Depends on | Major | T-8 runs the suite "with the FR-20 seed" but depends only on T-5 and T-v3; T-2 is not an ancestor. Run before T-2, it finds no seed-hit test and 2.1 would be wrongly empty (AC-34 (c)). Add T-2 to T-8. | reviewer-agent (plan) | | Open |
| RV-9 | T-v3 order | Major | T-v3 must run "on the unchanged tree" and has no ordering against T-1, T-2, T-5 (all `none` or later). Section 4 says it runs before T-8 only. Make T-1, T-2 and T-5 depend on T-v3, or state that T-v3 runs first. | reviewer-agent (plan) | | Open |
| RV-10 | T-v5, T-17, T-18 order | Major | T-v5 (claim 1: the `expand` loop of ADR-023; claim 2: `npm test -- --watch=false` exits on PowerShell) runs after T-15 builds on claim 1 and after T-17 and T-18, whose done check runs the AC-35 command (claim 2). A verification must run before the work that relies on it. Add a check of claim 2 before T-17, and say what T-15 does if claim 1 fails. Section 4 says T-v4 runs before T-17 and T-18, but their Depends on does not list T-v4. | reviewer-agent (plan) | | Open |
| RV-11 | Section 2.1 empty at approval; RV-2 (planner) | Major | FR-26 and AC-34 say the methods are "listed in the work plan". T-8 fills 2.1 after approval, which edits an approved plan with no version or re-approval route. RV-2 is not among Q-1 to Q-7 and has no default or owner. Make it a question with a default (for example T-8 runs first, or plan 0.2 notes the list without re-approval). | reviewer-agent (plan) | | Open |
| RV-12 | Q-3 (AC-34 (c) reading) | Question | The plan reads "no test edit" as "with the T-5 edits". The reading is sensible, but AC-34 is Approved and T-10 judges the literal text. Name who decides (the owner, then the BA amends the spec or records the reading) and where it is recorded. "Owner or BA" is not an owner. | reviewer-agent (plan) | | Open |
| RV-13 | Q-1 (FR-26 `Proposed`) | Minor | Q-1 is framed right. Missing: which artifact records the confirmation (the spec row FR-26 and its date, by the BA) so T-9's gate and the Definition of Done can be read from the spec, not from chat. | reviewer-agent (plan) | | Open |
| RV-14 | Section 6 table header | Minor | The planner's table has six columns (no Severity). The gate card reads columns by header name. Align it to the seven-column format. | reviewer-agent (plan) | | Open |
| RV-15 | T-14 owner against section 3 | Minor | T-14 (Tester) runs `npm install`, which rewrites `package-lock.json`. Section 3 gives write access to that file to the Developer only. Say who owns the lock file change. | reviewer-agent (plan) | | Open |
| RV-16 | T-17, T-18, T-6 and the "must not see the implementation" rule | Minor | The writers depend on the finished implementation (T-16, T-4) and need the service and component names to build an `HttpClient` double. State what they are given (spec names `loadJobs`, `errorMessage`, `selectTechnician()`, the URL form) so the independence rule holds. | reviewer-agent (plan) | | Open |
| RV-17 | Carried ADR minors (section 5) | Minor | Each has a place, but no task ID: the Architect text fixes (ADR-020 DR-9, ADR-021 DR-8, ADR-022 DR-8, ADR-023 DR-7) and the `_index.md` paragraph (ADR-020 DR-5 b) must precede gate 1, and the status tool does not track them. Add one Architect task before T-1. T-v1 also says "an accepted decision" for ADRs that are still `proposed`. | reviewer-agent (plan) | | Open |
| RV-18 | T-v3 command | Minor | Windows PowerShell can split an unquoted `-Dname.with.dots=value` at the dot. Have T-v3 check the quoted form (`"-Dsurefire.failIfNoSpecifiedTests=false"`). AC-23 names plain `mvn test`, so Q-4 should show the difference. | reviewer-agent (plan) | | Open |
| RV-19 | T-20, T-21 | Minor | T-20 owner is "Code review agent / Reviewer" (pick one). It is the only code review, after u-4. T-21 Inputs omit T-10 (AC-24, AC-34) and T-7, and it depends only on T-20. | reviewer-agent (plan) | | Open |
| RV-20 | Checks that passed | n/a | Checked: every FR-1 to FR-30, NFR-1 to NFR-4 and AC-1 to AC-37 maps to a task, with a done check that names the AC, the counts or the diff; EC-1 to EC-28 are reached through those AC (EC-18 is an accepted risk, R-2); the plan check was reported as PLAN COVERAGE OK by the requester and was not re-run by me (no shell); AC-23 and AC-34 pass only at the end of u-2 (2.2, T-10, T-11); N = 2+2+1+1+2 = 8 matches 2.4 and T-19, and the DR-7 and DR-8 specs sit under `F6_AC_22_` and `F6_AC_21_`; the Maven command task exists (T-v3, Q-4); RV-4, RV-12, RV-13 and ADR-020 DR-5 and DR-9, ADR-021 DR-8, ADR-022 DR-8, ADR-023 DR-7 and DR-8 each have a place; builders and independent test writers are separate roles; no task or check uses port 8080; no file under `ai-sdlc/` or `tools/` is written (T-20 checks `tools/`); the unit order matches `planning/workflow-plan.md`. Q-2, Q-4, Q-5, Q-6 and Q-7 are framed with a default and an owner. Not checked: the ADR design-review tables beyond the items the plan cites. | reviewer-agent (plan) | | Resolved |

Sign-off (human only):

| Role | Name | Decision | Date |
|---|---|---|---|
| | | | |

## 7. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | (set by the orchestrator) | Architect agent (planner duty) | First draft for review. Status In Review. Nothing approved. |
