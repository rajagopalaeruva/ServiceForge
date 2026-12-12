# Feature 005 — Work order list with filters and paging

| Field | Value |
|---|---|
| **Status** | In Review |
| **Version** | 0.1 |
| **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician and returned one page at a time. |
| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Specific upstream decision headings were not re-read in this session; see Q-7. |
| **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
| **Out of scope** | Changing the per-technician route or its response shape. Sorting options and a configurable or different size cap (deferred, D-1 and D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, a frontend work-order list screen. |
| **Definition of Done** | Every Must AC passes, and every test that was green before this feature is still green with unchanged assertions (AC-12). |

## 1. Business context
The API has no way to list all work orders. The only list is per technician (`GET /api/technicians/{id}/jobs`), returned as a bare array. Dispatchers need to see work orders across technicians, narrow them by status or technician, and page through them. Personas: dispatcher (primary), frontend developer consuming the API.

Finding that shaped the scope: a "technician" filter on the existing per-technician route would be redundant (technician is in the path), and changing that route's bare-list shape would break its consumers (section 3, DEP-3). The owner chose a new route and an unchanged old route (Q-1, answered A).

## 2. Glossary, assumptions and constraints

| Term | Meaning |
|---|---|
| Work order | A `Job` (fields: id, technicianId, customerName, startTime, endTime, status). |
| Status | A `JobStatus` enum value, written in upper case. |
| Page | A 0-based slice of the ordered result list. |
| Bare list | A JSON array of `Job` as the whole response body. |

| ID | Assumption | Status |
|---|---|---|
| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime, so test expectations are relative to jobs the test creates, not absolute totals. | Confirmed (from question file) |
| A-2 | A test needs jobs in other statuses (for example `COMPLETED`, `CANCELLED`) to exercise the `status` filter. Tests create them through the store, since this feature adds no endpoint to do so. | Confirmed |
| A-3 | Test runs use `-Dserver.port=0` (random free port) and exclude `Feature2RestartHttpTest`. Port 8080 is never used. | Confirmed (owner instruction) |
| A-4 | Order is by job `id` ascending (Q-4, answered A). | Confirmed |

Constraints: in-memory mock data only, no database (AGENTS.md); Java 17 / Spring Boot 3, `ResponseEntity<T>` returns; every 4xx carries an `ApiError` body produced by the shared handler, with no new local mapping for 400 (api-error-contract.md).

## 3. Dependencies

| ID | Upstream artifact | Relies on | Must not change |
|---|---|---|---|
| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set | Field names, JSON shape, status values |
| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md`, ADR-004 | Every 4xx has an `ApiError` `{ "message": ... }`; 400 mapped centrally; 404 via its own exception type | The existing `ApiError` shape and existing 404/409 mappings |
| DEP-3 | `GET /api/technicians/{id}/jobs` (`TechnicianController.getJobsForTechnician`) and its consumers | The route returns a bare `List<Job>`, 404 `ApiError` for an unknown technician | The path, response shape, ordering, status codes and message. Consumers listed below. |
| DEP-4 | `MockDataStore.getAllJobs()` | A way to read all jobs | Its behaviour for existing callers |

Consumers of the bare per-technician list (found by reading code in an earlier session; the grep was **not** run, see Q-7 and RV-1):
1. `frontend/src/app/services/technician.service.ts` `getJobsForTechnician(): Observable<Job[]>`
2. `frontend/src/app/technician-calendar/technician-calendar.component.ts` `loadJobs()` (sorts the array by `startTime`)
3. `backend/src/test/java/com/serviceforge/controller/Feature3HttpSupport.java` `listing()`, `jobFromListing()`, `statusOf()`, `totalJobs()`, and every Feature 3 HTTP test built on it
4. Probable direct readers among the backend tests, unconfirmed: `Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `BookingOverlapRegressionTest`, `Feature2RestartHttpTest`
5. `TechnicianAvailabilityServiceTest` uses the service method, whose shape does not change.

The confirmed list replaces this one before approval (Q-7).

## 4. User stories

| ID | Story | Priority |
|---|---|---|
| US-1 | As a dispatcher I want to list all work orders so that I can see work across technicians. | Must |
| US-2 | As a dispatcher I want to filter work orders by status and by technician so that I see only the relevant ones. | Must |
| US-3 | As a dispatcher I want results in pages so that large lists stay manageable. | Must |
| US-4 | As a frontend developer I want clear 400 and 404 errors for bad input so that I can show useful messages. | Must |
| US-5 | As a maintainer I want the per-technician list and its consumers unchanged so that nothing existing breaks. | Must |

## 5. Functional requirements

| ID | Requirement | Story | Priority | Status |
|---|---|---|---|---|
| FR-1 | The system shall provide `GET /api/jobs` that returns work orders as a paged object with fields `items`, `page`, `size`, `totalItems`, `totalPages`. | US-1, US-3 | Must | Confirmed |
| FR-2 | The system shall return the items of `GET /api/jobs` ordered by `id` ascending. | US-3 | Must | Confirmed |
| FR-3 | The system shall accept an optional `status` parameter holding one exact upper-case `JobStatus` name and return only jobs with that status. | US-2 | Must | Confirmed |
| FR-4 | The system shall accept an optional `technicianId` parameter holding one number and return only jobs of that technician. | US-2 | Must | Confirmed |
| FR-5 | The system shall return only jobs matching all supplied filters (AND), and all jobs when no filter is supplied. | US-2 | Must | Confirmed |
| FR-6 | The system shall accept an optional 0-based `page` parameter, default 0, and an optional `size` parameter, default 20, minimum 1, maximum 100. | US-3 | Must | Confirmed |
| FR-7 | The system shall echo the applied `page` and `size` in the response, set `totalItems` to the number of jobs matching the filters before paging, and set `totalPages` to the page count (0 when `totalItems` is 0). | US-3 | Must | Confirmed |
| FR-8 | The system shall return 200 with empty `items` and the real totals when `page` is beyond the last page. | US-3 | Must | Confirmed |
| FR-9 | The system shall return 400 with an `ApiError` whose message names the parameter when `status` is not a `JobStatus` name, `technicianId` is not a number, `page` is not an integer or is below 0, or `size` is not an integer, below 1 or above 100. | US-4 | Must | Confirmed |
| FR-10 | The system shall return 404 with an `ApiError` with message "No technician with id N" when `technicianId` is a number and no technician has that id. | US-4 | Must | Confirmed |
| FR-11 | The system shall report the first failing check in this order: `status`, `technicianId`, `page`, `size` (all 400), then unknown technician (404). | US-4 | Must | Confirmed |
| FR-12 | The system shall change no state on any request to `GET /api/jobs`, accepted or rejected. | US-4 | Must | Confirmed |
| FR-13 | The system shall leave `GET /api/technicians/{id}/jobs` unchanged: same path, bare array response, same ordering, same 404 `ApiError` for an unknown technician. | US-5 | Must | Confirmed |
| FR-14 | The system shall leave `POST /api/jobs` and `PATCH /api/jobs/{jobId}/status` unchanged when `GET /api/jobs` is added on the same path. | US-5 | Must | Confirmed |
| FR-15 | The system shall keep every consumer of the bare per-technician list working without edits to its code or assertions (DEP-3 list). | US-5 | Must | Confirmed |
| FR-16 | The system shall keep every test that passed before this feature passing with its assertions unchanged. | US-5 | Must | Confirmed |

## 6. Acceptance criteria

| ID | Criterion | Verifies | Priority |
|---|---|---|---|
| AC-1 | Given jobs exist, when `GET /api/jobs` is called with no parameters, then the response is 200 with a JSON object holding `items` (array), `page` 0, `size` 20, `totalItems`, `totalPages`, and `items` contains no more than 20 jobs. | FR-1, FR-6, FR-7 | Must |
| AC-2 | Given a test has created jobs, when `GET /api/jobs?size=100` is called, then `items` ids are strictly ascending and every seeded and created job appears. | FR-2 | Must |
| AC-3 | Given a `COMPLETED` job and a `SCHEDULED` job exist, when `status=COMPLETED` is requested, then every returned item has status `COMPLETED` and the `COMPLETED` job is present. | FR-3 | Must |
| AC-4 | Given jobs for technicians 1 and 2, when `technicianId=2` is requested, then every returned item has `technicianId` 2 and technician 2's job is present. | FR-4 | Must |
| AC-5 | Given jobs of several statuses for technician 1, when `status=COMPLETED&technicianId=1` is requested, then every item matches both, and a job matching only one filter is absent. | FR-5 | Must |
| AC-6 | Given no filter is supplied, when `GET /api/jobs?size=100` is called, then `totalItems` equals the number of all jobs in the store. | FR-5, FR-7 | Must |
| AC-7 | Given at least 3 matching jobs, when `size=2&page=1` is requested, then `items` holds the 3rd and following jobs in id order (up to 2), `page` is 1, `size` is 2, and `totalPages` equals ceil(`totalItems`/2). | FR-6, FR-7 | Must |
| AC-8 | Given N matching jobs, when `page` equals the last page index plus 1 is requested, then the response is 200, `items` is empty, `totalItems` is N. | FR-8 | Must |
| AC-9 | Given a filter that matches no job (for example a status no job has), when requested, then 200, `items` empty, `totalItems` 0, `totalPages` 0. | FR-7 | Must |
| AC-10 | Given `size=100` and `size=1`, when requested, then both return 200 and the echoed `size` equals the request. | FR-6 | Must |
| AC-11 | Given an invalid value, when requested with `status=BOGUS`, `status=completed`, `technicianId=abc`, `page=-1`, `page=x`, `size=0`, `size=101`, or `size=x`, then each returns 400 with an `ApiError` whose message names the offending parameter. | FR-9 | Must |
| AC-12 | Given the full backend test suite run as in A-3, when it runs on this feature's code, then every test that passed before still passes with no assertion edited. | FR-16 | Must |
| AC-13 | Given no technician 999, when `technicianId=999` is requested, then 404 with `ApiError` message "No technician with id 999". | FR-10 | Must |
| AC-14 | Given several bad parameters in one request (`status=BOGUS&technicianId=abc&page=-1&size=0`), when requested, then the 400 message names `status`; and with `technicianId=999&size=0` the response is 400 naming `size`, not 404. | FR-11 | Must |
| AC-15 | Given the job store before and after any `GET /api/jobs` request, accepted or rejected, then the store contents are identical. | FR-12 | Must |
| AC-16 | Given an existing technician, when `GET /api/technicians/{id}/jobs` is called, then the body is a JSON array (not an object) of that technician's jobs in the same order as before this feature. | FR-13 | Must |
| AC-17 | Given an unknown technician id, when `GET /api/technicians/{id}/jobs` is called, then 404 with the same `ApiError` message as before this feature. | FR-13 | Must |
| AC-18 | Given `POST /api/jobs` and `PATCH /api/jobs/{jobId}/status`, when called as before, then their status codes and bodies are unchanged and a job created by POST appears in `GET /api/jobs`. | FR-14 | Must |
| AC-19 | Given the Feature 3 HTTP tests that use `Feature3HttpSupport`, the calendar component and `TechnicianService`, when built and run unchanged, then they pass (frontend: existing unit tests and build still pass). | FR-15 | Must |

## 7. Edge cases and error handling

| ID | Scenario | Expected outcome | Verifies |
|---|---|---|---|
| EC-1 | `size=100` exactly | 200, accepted | AC-10 |
| EC-2 | `size=101` | 400 naming `size` | AC-11 |
| EC-3 | `size=0`, `page=-1` | 400 naming the parameter | AC-11 |
| EC-4 | `page` far beyond the end | 200, empty `items`, real totals | AC-8 |
| EC-5 | Empty parameter value (`status=`, `page=`) | 400 naming the parameter | AC-11 |
| EC-6 | Lower-case or mixed-case status (`completed`) | 400 naming `status` | AC-11 |
| EC-7 | `technicianId=0` or negative, well-formed | 404 "No technician with id N" (no such technician) | AC-13 |
| EC-8 | Repeated parameter (`status=A&status=B`) | Not specified; see Q-8 | none until answered |
| EC-9 | Filters match nothing | 200, empty `items`, `totalPages` 0 | AC-9 |
| EC-10 | Two bad parameters at once | First in order status, technicianId, page, size is reported | AC-14 |
| EC-11 | Bad parameter plus unknown technician | 400 wins over 404 | AC-14 |
| EC-12 | Job added or status changed between two page requests | Each response reflects the store at its own time; no snapshot guarantee | none (documented behaviour) |
| EC-13 | Request rejected | Store unchanged | AC-15 |
| EC-14 | Unknown technician on old route | Unchanged 404 | AC-17 |

## 8. Non-functional requirements

| ID | Requirement | Characteristic | How verified |
|---|---|---|---|
| NFR-1 | The system shall return every 4xx from `GET /api/jobs` with an `ApiError` body produced by the shared handler, with no exception class or package name in the message. | Reliability / consistency | AC-11, AC-13 asserts on body |
| NFR-2 | The system shall use in-memory data only and add no new dependency. | Maintainability | Code review of the diff |
| NFR-3 | Tests for this feature shall use the full Spring context, `-Dserver.port=0`, and never port 8080. | Testability | Test run command in the evidence |
| NFR-4 | The system shall answer `GET /api/jobs` with seed data in under 1 second on the developer machine. | Performance efficiency | One timed request recorded in test evidence |

## 9. Success metrics

Delivery and quality metrics:

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must AC pass rate | Must AC passing / Must AC total | 100% (19 of 19) | Test report |
| M-2 | Regression | Previously green tests that fail | 0 | Full suite run per A-3 vs. baseline |
| M-3 | Error contract | 4xx responses without an `ApiError` body | 0 | AC-11, AC-13 |

Outcome KPIs (not measurable in the mock build): time a dispatcher needs to find a work order; share of list requests that need a second page.

## 10. Risks and open questions

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | The consumer list in section 3 came from reading, not grep, and may miss a test or file | A hidden consumer breaks | Q-7: run the grep before approval; AC-12 runs the whole suite |
| R-2 | `GET /api/jobs` shares a path with POST and with the PATCH base path | Mapping clash | AC-18 |
| R-3 | `Feature2RestartHttpTest` is excluded from runs (A-3), so it is not checked for regression | A break in it goes unseen | Owner accepts the exclusion; run it separately when the environment allows |
| R-4 | Later addition of `sort` and a size cap changes the order and the limit | Spec churn | IDs are stable; see D-1, D-2 |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 to Q-6 | Endpoint, paging, response shape, order, filters, error precedence | Option A for each | Rajagopal Aeruva | Answered A, recorded in `planning/requirements-questions.md` |
| Q-7 | Confirm the consumer list in section 3 with `grep -rn "technicians/.*jobs\|getJobsForTechnician\|listing(" backend/src frontend/src` | Keep the list as written, add any hit | Orchestrator or Tester | Open |
| Q-8 | Repeated parameter, for example `status=A&status=B`: reject with 400 or take the first value? | 400 naming the parameter | Owner | Open |
| Q-9 | Which upstream decision headings should DEP-1/DEP-2 cite from the Feature 3 decision log? | Cite by file now; add headings on review | BA / Reviewer | Open |

Deferred decisions:

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | `sort` parameter | Owner will add it later | Next spec change | Add new FR/AC IDs; FR-2 becomes the default order |
| D-2 | Size cap change or configuration | Owner will add it later | Next spec change | Change FR-6, AC-10, EC-1, EC-2 under change control; keep their IDs |

## 11. Traceability matrix

| Story | FR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1 | AC-1, AC-6 | pending | pending |
| US-1, US-3 | FR-2 | AC-2 | pending | pending |
| US-2 | FR-3 | AC-3, EC-6 | pending | pending |
| US-2 | FR-4 | AC-4 | pending | pending |
| US-2 | FR-5 | AC-5, AC-6, EC-9 | pending | pending |
| US-3 | FR-6 | AC-1, AC-7, AC-10, EC-1, EC-2 | pending | pending |
| US-3 | FR-7 | AC-1, AC-7, AC-9 | pending | pending |
| US-3 | FR-8 | AC-8, EC-4 | pending | pending |
| US-4 | FR-9 | AC-11, EC-2, EC-3, EC-5, EC-6 | pending | pending |
| US-4 | FR-10 | AC-13, EC-7 | pending | pending |
| US-4 | FR-11 | AC-14, EC-10, EC-11 | pending | pending |
| US-4 | FR-12 | AC-15, EC-13 | pending | pending |
| US-5 | FR-13 | AC-16, AC-17, EC-14 | pending | pending |
| US-5 | FR-14 | AC-18 | pending | pending |
| US-5 | FR-15 | AC-19 | pending | pending |
| US-5 | FR-16 | AC-12 | pending | pending |

## 12. Review and approval

| ID | Section / ID | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|
| RV-1 | Q-7, section 3 | Confirm consumer list by grep | BA-agent | | Open |
| RV-2 | Q-8, EC-8 | Decide repeated-parameter behaviour | BA-agent | | Open |
| RV-3 | Q-9, DEP-1, DEP-2 | Cite upstream decision headings | BA-agent | | Open |
| RV-4 | A-3, R-3 | Confirm that excluding `Feature2RestartHttpTest` is acceptable | BA-agent | | Open |
| RV-5 | Section 3 consumer list, DEP-3, FR-15, Q-7 | **Blocker.** The list does not match the grep run for this review. (a) `Feature2PartsHttpPart1Test` hit once and is not listed. (b) `BookingOverlapRegressionTest` and `Feature2RestartHttpTest` are listed as "probable" readers but had no hit, so that claim is unsupported; remove them or show another reason. (c) `Feature3StatusChangeStateHttpTest` (8 hits) and `Feature3StatusChangeValidationHttpTest` (2) are only covered by "every Feature 3 HTTP test"; name them, as hit counts show direct use beyond `Feature3HttpSupport`. (d) `Feature3CompatibilityHttpTest` and `Feature2RegressionHttpTest` are confirmed (2 and 3 hits). (e) `TechnicianAvailabilityServiceTest` (1), `TechnicianAvailabilityService` (3) and `MockDataStore` (1) are confirmed internals; keep item 5 and mention the main-code callers. Frontend items 1 and 2 are confirmed. Replace section 3 with the confirmed list, then close Q-7 and RV-1. | reviewer-agent (requirements) | | Open |
| RV-6 | Q-7 grep pattern | **Major.** The pattern `technicians/.*jobs\|getJobsForTechnician\|listing(` finds one-line URL literals and two names only. It misses a test that builds the URL in pieces or through another helper (for example `"/jobs"` appended to a base path), and any other client of the route. State a second pass (for example search for `/jobs` and `jobs"` in `backend/src/test` and `frontend/src`) or a reason it is not needed, so the list is complete rather than the hits of one pattern. | reviewer-agent (requirements) | | Open |
| RV-7 | FR-15, FR-16, AC-12, AC-19 | **Major.** FR-15 ("every consumer keeps working") and FR-16 ("every earlier test passes") restate FR-13 and the Definition of Done, so they are not separate testable obligations. AC-19 says "existing unit tests and build still pass" without naming the frontend test command or the build command. AC-12 compares with "passed before" but no baseline run is required to be recorded first. Resolve by: naming the commands in AC-19, requiring a recorded baseline run before the change, and stating which requirement FR-15 adds beyond FR-13. | reviewer-agent (requirements) | | Open |
| RV-8 | Q-8, EC-8, FR-9 | **Question (becomes Blocker if left open at approval).** Repeated parameter (`status=A&status=B`): the proposed default is 400 naming the parameter, but FR-9 does not say so and EC-8 has no AC. Owner to decide; then add the rule to FR-9 and an AC, and fill EC-8's "Verifies" cell. | reviewer-agent (requirements) | | Open |
| RV-9 | FR-9, EC list | **Major.** Missing boundary and wrong-type cases. (a) `technicianId` is a `Long` in the existing code; a value beyond the `Long` range, `1.5`, `+1`, or a value with spaces is not covered by "not a number". (b) `page` or `size` beyond the `int` range, and a `page` large enough that `page * size` overflows, are not covered; FR-8 says "beyond the last page" returns 200 but not what happens at the numeric limit. (c) `status` with surrounding spaces. Add the expected outcome (400 naming the parameter, or 200 empty) and an EC and AC for each. | reviewer-agent (requirements) | | Open |
| RV-10 | EC-7, AC-13 | **Minor.** EC-7 (`technicianId=0` or negative) lists AC-13 as verifier, but AC-13 only tests 999. Add the cases to AC-13 or add an AC. | reviewer-agent (requirements) | | Open |
| RV-11 | A-1, AC-2, AC-6 | **Major.** Tests add jobs at runtime into a shared store (A-1), so the store can hold more than 100 jobs. AC-2 ("every seeded and created job appears" with `size=100`) and AC-6 (`totalItems` equals all jobs; fine) can then fail or flake, as AC-2 cannot show every job on one page. Restate AC-2 to check ascending order on each page and presence by paging or by a technician filter, and say how the test knows the store total. | reviewer-agent (requirements) | | Open |
| RV-12 | Section 2 constraints, FR-1, `ai-sdlc/config/security-baseline.md` item 5 | **Major.** `GET /api/jobs` returns every technician's jobs and customer names, and there is no authentication. The baseline requires a new endpoint that returns other users' data to state who may call it, or to say that none is enforced. The spec is silent. Add a statement (for example "no access control until authentication exists; any caller can read all jobs") as a requirement or recorded assumption with an owner. | reviewer-agent (requirements) | | Open |
| RV-13 | NFR-4 | **Minor.** "Under 1 second on the developer machine" is quantified but has one timed request as evidence and no AC or test ID. Either tie it to an AC or mark it as a non-gating observation. | reviewer-agent (requirements) | | Open |
| RV-14 | NFR-3, Q-9, section 11 | **Minor.** (a) NFR-3 and A-3 describe how tests are run, a process rule rather than a product requirement; consider moving them to constraints. (b) Q-9 lists "BA / Reviewer" as owner; a reviewer cannot answer, so name a person or the BA only. (c) The traceability matrix has no rows for NFR-1 to NFR-4. | reviewer-agent (requirements) | | Open |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | | | |
| Reviewer | | | |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | | BA-agent | First draft from owner answers (A for Q-1 to Q-6). Date left blank: no date source in this session. |

## Artifacts this feature touches
To be filled in later by the developer and tester agents.
