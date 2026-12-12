# Feature 005 — Work order list with filters and paging

| Field | Value |
|---|---|
| **Status** | In Review |
| **Version** | 0.2 |
| **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician and returned one page at a time. |
| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Upstream decision headings are not yet cited; see Q-9. |
| **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
| **Out of scope** | Changing the per-technician route or its response shape. Sorting options and a configurable or different size cap (deferred, D-1 and D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, authentication or access control, a frontend work-order list screen. |
| **Definition of Done** | Every Must AC passes, and every test that was green in the recorded baseline run (A-6) is still green with unchanged assertions, run as in A-3. |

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
| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime into a shared store, so the store can hold more than 100 jobs and test expectations are relative to jobs the test creates, not absolute totals. | Confirmed (from question file) |
| A-2 | A test needs jobs in other statuses (for example `COMPLETED`, `CANCELLED`) to exercise the `status` filter. Tests create them through the store, since this feature adds no endpoint to do so. | Confirmed |
| A-3 | Backend test runs use `-Dserver.port=0` (random free port), use the full Spring context, and exclude `Feature2RestartHttpTest`. Port 8080 is never used. (Process rule, formerly NFR-3.) | Confirmed (owner instruction) |
| A-4 | Order is by job `id` ascending (Q-4, answered A). | Confirmed |
| A-5 | Access: no authentication or access control exists in the application. `GET /api/jobs` has the same open access as every existing endpoint: any caller can read all jobs, including customer names. This follows `ai-sdlc/config/security-baseline.md` item 5, which asks a new endpoint that returns other users' data to say who may call it. Access control is out of scope until an authentication feature exists. Owner: Rajagopal Aeruva. | Confirmed (stated on the owner's instruction; owner may correct) |
| A-6 | A baseline run of the full backend suite (as in A-3) is recorded before the first code change of this feature. "Passed before" in AC-12 and in the Definition of Done means passed in that run. (Process rule, formerly FR-16.) | Confirmed |

Constraints: in-memory mock data only, no database (AGENTS.md); Java 17 / Spring Boot 3, `ResponseEntity<T>` returns; every 4xx carries an `ApiError` body produced by the shared handler, with no new local mapping for 400 (api-error-contract.md).

## 3. Dependencies

| ID | Upstream artifact | Relies on | Must not change |
|---|---|---|---|
| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set | Field names, JSON shape, status values |
| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md`, ADR-004 | Every 4xx has an `ApiError` `{ "message": ... }`; 400 mapped centrally; 404 via its own exception type | The existing `ApiError` shape and existing 404/409 mappings |
| DEP-3 | `GET /api/technicians/{id}/jobs` (`TechnicianController.getJobsForTechnician`) and its consumers | The route returns a bare `List<Job>`, 404 `ApiError` for an unknown technician | The path, response shape, ordering, status codes and message. Consumers listed below. |
| DEP-4 | `MockDataStore.getAllJobs()` | A way to read all jobs | Its behaviour for existing callers |

**Confirmed readers of the per-technician list.** Source: a grep run by the orchestrator over `backend/src` and `frontend/src`, pattern A `technicians/.*jobs|getJobsForTechnician|listing\(` (hit counts in brackets).

Main code (the route and its internals):
1. `TechnicianController` (2): the route itself.
2. `TechnicianAvailabilityService` (3) and `MockDataStore` (1): the service method and store read behind the route. Their shape does not change.

Backend tests that read the route or its helper:
3. `Feature3HttpSupport` (7): `listing()`, `jobFromListing()`, `statusOf()`, `totalJobs()`, used by the Feature 3 tests below.
4. `Feature3StatusChangeStateHttpTest` (8)
5. `Feature3StatusChangeValidationHttpTest` (2)
6. `Feature3CompatibilityHttpTest` (2)
7. `Feature2RegressionHttpTest` (3)
8. `Feature2PartsHttpPart1Test` (1)
9. `TechnicianAvailabilityServiceTest` (1): calls the service method.

Frontend:
10. `frontend/src/app/services/technician.service.ts` (2) `getJobsForTechnician(): Observable<Job[]>`
11. `frontend/src/app/technician-calendar/technician-calendar.component.ts` (1) `loadJobs()` (sorts the array by `startTime`)

**Second pass (pattern B).** Pattern A finds one-line URL literals and two names only. A broader pattern B (`/jobs`, `` `jobs ``, `\bjobs"` in `backend/src/test` and `frontend/src`) was run to catch URLs built in pieces. Files that hit B but not A: `BookingOverlapRegressionTest` (3), `Feature2NonFunctionalHttpTest` (2), `Feature2RestartHttpTest` (4), `JobTimeRangeRegressionTest` (1), `PartsReservationAtomicityHttpTest` (11), `ValidationErrorContractRegressionTest` (1), `WrongContentTypeIsKnownGapTest` (1), `frontend/.../parts.service.ts` (2), `technician-calendar.component.html` (1). Per the orchestrator, most B hits are POST, PATCH or reservations URLs, not the list route. These files are not confirmed readers of the list and are not claimed to be. The whole-suite run (AC-12) and the frontend build (AC-19) cover them. Files already in the pattern A list also hit B and add nothing new.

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
| FR-15 | The change for this feature shall require no edit to the code or assertions of any consumer in the section 3 list. (Adds to FR-13: FR-13 fixes the route's behaviour, FR-15 fixes that no consumer file is modified.) | US-5 | Must | Confirmed |
| FR-16 | *Withdrawn in 0.2.* It restated the Definition of Done. The regression rule now sits in the Definition of Done and A-6, and AC-12 verifies it through FR-15. | US-5 | n/a | Withdrawn |
| FR-17 | The system shall return 400 with an `ApiError` whose message names the parameter when `status`, `technicianId`, `page` or `size` is supplied more than once. The check sits at that parameter's position in the FR-11 order. | US-4 | Must | Confirmed (Q-8, owner decision) |
| FR-18 | The system shall accept for `technicianId`, `page` and `size` only a value written as optional leading `-` followed by decimal digits only (no `+`, no spaces, no decimal point, no exponent, no hex), and shall return 400 naming the parameter for any other text. `technicianId` shall also be within the 64-bit signed integer range, and `page` and `size` within the 32-bit signed integer range, else 400 naming the parameter. A `page` inside that range but past the last page, including 2147483647, shall return 200 with empty `items` (FR-8). | US-4 | Must | Proposed (Q-10) |

## 6. Acceptance criteria

| ID | Criterion | Verifies | Priority |
|---|---|---|---|
| AC-1 | Given jobs exist, when `GET /api/jobs` is called with no parameters, then the response is 200 with a JSON object holding `items` (array), `page` 0, `size` 20, `totalItems`, `totalPages`, and `items` contains no more than 20 jobs. | FR-1, FR-6, FR-7 | Must |
| AC-2 | Given a test has created jobs, when the test requests `size=100` pages from `page=0` upward until `page` is at least `totalPages`, then within each page the item ids are strictly ascending, the ids across pages are strictly ascending with no duplicate, the number of items collected equals `totalItems` of the first response, and every job the test created is among them. The test needs no knowledge of the store size beforehand: the store total is the first response's `totalItems`, and no other writer runs during the test (EC-12). | FR-2 | Must |
| AC-3 | Given a `COMPLETED` job and a `SCHEDULED` job exist, when `status=COMPLETED` is requested, then every returned item has status `COMPLETED` and the `COMPLETED` job is present. | FR-3 | Must |
| AC-4 | Given jobs for technicians 1 and 2, when `technicianId=2` is requested, then every returned item has `technicianId` 2 and technician 2's job is present. | FR-4 | Must |
| AC-5 | Given jobs of several statuses for technician 1, when `status=COMPLETED&technicianId=1` is requested, then every item matches both, and a job matching only one filter is absent. | FR-5 | Must |
| AC-6 | Given no filter is supplied, when `GET /api/jobs?size=100` is called, then `totalItems` equals the number of jobs the test reads directly from the store (DEP-4) at that time. | FR-5, FR-7 | Must |
| AC-7 | Given at least 3 matching jobs, when `size=2&page=1` is requested, then `items` holds the 3rd and 4th matching jobs in id order (only the 3rd if exactly 3 match), `page` is 1, `size` is 2, and `totalPages` equals ceil(`totalItems`/2). | FR-6, FR-7 | Must |
| AC-8 | Given N matching jobs, when `page` equal to the last page index plus 1 is requested, then the response is 200, `items` is empty, `totalItems` is N. | FR-8 | Must |
| AC-9 | Given a filter that matches no job (for example a status no job has), when requested, then 200, `items` empty, `totalItems` 0, `totalPages` 0. | FR-7 | Must |
| AC-10 | Given `size=100` and `size=1`, when requested, then both return 200 and the echoed `size` equals the request. | FR-6 | Must |
| AC-11 | Given an invalid value, when requested with `status=BOGUS`, `status=completed`, `technicianId=abc`, `page=-1`, `page=x`, `size=0`, `size=101`, `size=x`, `status=`, `page=` or `size=`, then each returns 400 with an `ApiError` whose message names the offending parameter. | FR-9 | Must |
| AC-12 | Given the baseline run recorded before the first code change (A-6), when the full backend suite is run again as in A-3 on this feature's code, then every test that passed in the baseline passes again, no assertion is edited, and the two run reports are kept as evidence. | FR-15 | Must |
| AC-13 | Given no technician 999, 0 or -1, when `technicianId=999`, `technicianId=0` and `technicianId=-1` are each requested, then each returns 404 with `ApiError` message "No technician with id N" for that N. | FR-10 | Must |
| AC-14 | Given several bad parameters in one request (`status=BOGUS&technicianId=abc&page=-1&size=0`), when requested, then the 400 message names `status`; and with `technicianId=999&size=0` the response is 400 naming `size`, not 404. | FR-11 | Must |
| AC-15 | Given the job store before and after any `GET /api/jobs` request, accepted or rejected, then the store contents are identical. | FR-12 | Must |
| AC-16 | Given an existing technician, when `GET /api/technicians/{id}/jobs` is called, then the body is a JSON array (not an object) of that technician's jobs in the same order as before this feature. | FR-13 | Must |
| AC-17 | Given an unknown technician id, when `GET /api/technicians/{id}/jobs` is called, then 404 with the same `ApiError` message as before this feature. | FR-13 | Must |
| AC-18 | Given `POST /api/jobs` and `PATCH /api/jobs/{jobId}/status`, when called as before, then their status codes and bodies are unchanged and a job created by POST appears in `GET /api/jobs`. | FR-14 | Must |
| AC-19 | Given the diff of this feature, when it is compared with the baseline, then no file in the section 3 consumer list is modified; and `npm run build` in `frontend/` exits with code 0. The backend consumers are exercised by AC-12. No frontend unit-test command is named because none was confirmed for this repo. | FR-15 | Must |
| AC-20 | Given a repeated parameter, when `status=SCHEDULED&status=COMPLETED`, `technicianId=1&technicianId=2`, `page=0&page=1` and `size=5&size=6` are each requested, then each returns 400 with an `ApiError` naming the repeated parameter, and the store is unchanged. | FR-17 | Must |
| AC-21 | Given numeric limits, when each of these is requested, then `technicianId=9223372036854775808` (one above the 64-bit maximum), `page=2147483648` and `size=2147483648` return 400 naming the parameter; and `technicianId=9223372036854775807` returns 404 "No technician with id 9223372036854775807"; and `page=2147483647&size=100` returns 200 with empty `items` and the real totals. | FR-18, FR-8 | Must |
| AC-22 | Given malformed numbers and padded text, when `technicianId=1.5`, `technicianId=+1`, `technicianId=%201` (leading space), `technicianId=1%20` (trailing space), `page=+1`, `page=1.0`, `size=1e1` and `status=%20COMPLETED` (leading space) are each requested, then each returns 400 naming the parameter. | FR-18, FR-9 | Must |
| AC-23 | Given a request with no credentials or authorisation header, when `GET /api/jobs` is called, then it is answered exactly as with any header (200 for a valid request). | FR-1 (A-5, NFR-5) | Must |

## 7. Edge cases and error handling

| ID | Scenario | Expected outcome | Verifies |
|---|---|---|---|
| EC-1 | `size=100` exactly | 200, accepted | AC-10 |
| EC-2 | `size=101` | 400 naming `size` | AC-11 |
| EC-3 | `size=0`, `page=-1` | 400 naming the parameter | AC-11 |
| EC-4 | `page` far beyond the end | 200, empty `items`, real totals | AC-8 |
| EC-5 | Empty parameter value (`status=`, `page=`, `size=`) | 400 naming the parameter | AC-11 |
| EC-6 | Lower-case or mixed-case status (`completed`) | 400 naming `status` | AC-11 |
| EC-7 | `technicianId=0` or negative, well-formed | 404 "No technician with id N" (no such technician) | AC-13 |
| EC-8 | Repeated parameter (`status=A&status=B`) | 400 naming the parameter (Q-8 closed) | AC-20 |
| EC-9 | Filters match nothing | 200, empty `items`, `totalPages` 0 | AC-9 |
| EC-10 | Two bad parameters at once | First in order status, technicianId, page, size is reported | AC-14 |
| EC-11 | Bad parameter plus unknown technician | 400 wins over 404 | AC-14 |
| EC-12 | Job added or status changed between two page requests | Each response reflects the store at its own time; no snapshot guarantee | none (documented behaviour) |
| EC-13 | Request rejected | Store unchanged | AC-15 |
| EC-14 | Unknown technician on old route | Unchanged 404 | AC-17 |
| EC-15 | `technicianId` above the 64-bit maximum | 400 naming `technicianId` | AC-21 |
| EC-16 | `technicianId` at the 64-bit maximum | 404 "No technician with id 9223372036854775807" | AC-21 |
| EC-17 | `technicianId` `1.5`, `+1`, or with a leading or trailing space | 400 naming `technicianId` | AC-22 |
| EC-18 | `page` or `size` above the 32-bit maximum | 400 naming the parameter | AC-21 |
| EC-19 | `page=2147483647` with `size=100` (page times size exceeds the 32-bit range) | 200, empty `items`, real totals | AC-21 |
| EC-20 | `page` or `size` written `+1`, `1.0` or `1e1` | 400 naming the parameter | AC-22 |
| EC-21 | `status` with a leading or trailing space | 400 naming `status` | AC-22 |
| EC-22 | Request without credentials | Answered like any request (A-5) | AC-23 |

## 8. Non-functional requirements

| ID | Requirement | Characteristic | How verified |
|---|---|---|---|
| NFR-1 | The system shall return every 4xx from `GET /api/jobs` with an `ApiError` body produced by the shared handler, with no exception class or package name in the message. | Reliability / consistency | AC-11, AC-13 assert on the body |
| NFR-2 | The system shall use in-memory data only and add no new dependency. | Maintainability | Code review of the diff |
| NFR-3 | *Withdrawn in 0.2.* A process rule, not a product requirement. Moved to A-3 and the Definition of Done. | n/a | n/a |
| NFR-4 | The system should answer `GET /api/jobs` with seed data in under 1 second on the developer machine. Non-gating observation: no AC depends on it, and a miss does not fail the feature. | Performance efficiency | One timed request recorded in the test evidence. Target to be confirmed by the owner (Q-11). |
| NFR-5 | The system shall apply no authentication or access control to `GET /api/jobs`, the same as every existing endpoint (A-5). | Security (stated, not enforced) | AC-23 |

## 9. Success metrics

Delivery and quality metrics:

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must AC pass rate | Must AC passing / Must AC total | 100% (23 of 23) | Test report |
| M-2 | Regression | Tests green in the baseline run (A-6) that fail afterwards | 0 | Full suite run per A-3 vs. baseline |
| M-3 | Error contract | 4xx responses without an `ApiError` body | 0 | AC-11, AC-13 |

Outcome KPIs (not measurable in the mock build): time a dispatcher needs to find a work order; share of list requests that need a second page.

## 10. Risks and open questions

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | The consumer list in section 3 comes from two grep patterns and cannot show readers that build the URL in ways neither matches | A hidden consumer breaks | AC-12 runs the whole backend suite and AC-19 builds the frontend |
| R-2 | `GET /api/jobs` shares a path with POST and with the PATCH base path | Mapping clash | AC-18 |
| R-3 | `Feature2RestartHttpTest` is excluded from runs (A-3), so it is not checked for regression | A break in it goes unseen | Owner accepts the exclusion; run it separately when the environment allows |
| R-4 | Later addition of `sort` and a size cap changes the order and the limit | Spec churn | IDs are stable; see D-1, D-2 |
| R-5 | `GET /api/jobs` exposes all customer names with no access control | Data readable by any caller | A-5 states it; closes when an authentication feature exists |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 to Q-6 | Endpoint, paging, response shape, order, filters, error precedence | Option A for each | Rajagopal Aeruva | Answered A, recorded in `planning/requirements-questions.md` |
| Q-7 | Confirm the consumer list in section 3 by grep | Keep the list, add any hit | Orchestrator | Closed. Grep pattern A and a broader pattern B were run; results are in section 3. |
| Q-8 | Repeated parameter, for example `status=A&status=B`: reject with 400 or take the first value? | 400 naming the parameter | Rajagopal Aeruva | Closed. 400 naming the parameter (FR-17, AC-20). Recorded by the assistant on the owner's instruction; the owner may correct. |
| Q-9 | Which upstream decision headings should DEP-1/DEP-2 cite from the Feature 3 decision log? | Cite by file now; add headings on review | BA-agent | Open |
| Q-10 | Number format and range rules in FR-18 (decimal digits with optional `-`; `+`, spaces, decimals, exponents rejected; 64-bit and 32-bit range limits; `page` at the 32-bit maximum returns 200 empty). Accept? | As written in FR-18 | Rajagopal Aeruva | Open |
| Q-11 | Keep NFR-4 (under 1 second, non-gating) as written? | Keep | Rajagopal Aeruva | Open (owner has not objected) |

Deferred decisions:

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | `sort` parameter | Owner will add it later | Next spec change | Add new FR/AC IDs; FR-2 becomes the default order |
| D-2 | Size cap change or configuration | Owner will add it later | Next spec change | Change FR-6, AC-10, EC-1, EC-2 under change control; keep their IDs |

## 11. Traceability matrix

| Story | FR / NFR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1 | AC-1, AC-6, AC-23 | pending | pending |
| US-1, US-3 | FR-2 | AC-2 | pending | pending |
| US-2 | FR-3 | AC-3, EC-6 | pending | pending |
| US-2 | FR-4 | AC-4 | pending | pending |
| US-2 | FR-5 | AC-5, AC-6, EC-9 | pending | pending |
| US-3 | FR-6 | AC-1, AC-7, AC-10, EC-1, EC-2 | pending | pending |
| US-3 | FR-7 | AC-1, AC-7, AC-9 | pending | pending |
| US-3 | FR-8 | AC-8, AC-21, EC-4, EC-19 | pending | pending |
| US-4 | FR-9 | AC-11, AC-22, EC-2, EC-3, EC-5, EC-6 | pending | pending |
| US-4 | FR-10 | AC-13, EC-7, EC-16 | pending | pending |
| US-4 | FR-11 | AC-14, EC-10, EC-11 | pending | pending |
| US-4 | FR-12 | AC-15, EC-13 | pending | pending |
| US-5 | FR-13 | AC-16, AC-17, EC-14 | pending | pending |
| US-5 | FR-14 | AC-18 | pending | pending |
| US-5 | FR-15 | AC-12, AC-19 | pending | pending |
| US-5 | FR-16 (Withdrawn) | none | n/a | n/a |
| US-4 | FR-17 | AC-20, EC-8 | pending | pending |
| US-4 | FR-18 | AC-21, AC-22, EC-15 to EC-21 | pending | pending |
| US-4 | NFR-1 | AC-11, AC-13 | pending | pending |
| US-5 | NFR-2 | Code review of the diff (no AC) | pending | pending |
| n/a | NFR-3 (Withdrawn) | none | n/a | n/a |
| US-1 | NFR-4 | Non-gating observation (no AC) | pending | pending |
| US-1 | NFR-5 | AC-23, EC-22 | pending | pending |

## 12. Review and approval

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Q-7, section 3 | Question | Confirm consumer list by grep | BA-agent | Grep run by the orchestrator (patterns A and B). Section 3 now lists the confirmed readers. Q-7 closed. | Resolved |
| RV-2 | Q-8, EC-8 | Question | Decide repeated-parameter behaviour | BA-agent | Owner decision: 400 naming the parameter. Added FR-17, AC-20; EC-8 now verified. Q-8 closed. Recorded by the assistant on the owner's instruction. | Resolved |
| RV-3 | Q-9, DEP-1, DEP-2 | Question | Cite upstream decision headings | BA-agent | Not done. The Feature 3 decision log was not re-read in this revision. Q-9 owner set to BA-agent. | Open |
| RV-4 | A-3, R-3 | Question | Confirm that excluding `Feature2RestartHttpTest` is acceptable | BA-agent | Unchanged. Owner confirmation still needed. | Open |
| RV-5 | Section 3 consumer list, DEP-3, FR-15, Q-7 | Blocker | The list does not match the grep run for this review. (a) `Feature2PartsHttpPart1Test` hit once and is not listed. (b) `BookingOverlapRegressionTest` and `Feature2RestartHttpTest` are listed as "probable" readers but had no hit, so that claim is unsupported; remove them or show another reason. (c) `Feature3StatusChangeStateHttpTest` (8 hits) and `Feature3StatusChangeValidationHttpTest` (2) are only covered by "every Feature 3 HTTP test"; name them, as hit counts show direct use beyond `Feature3HttpSupport`. (d) `Feature3CompatibilityHttpTest` and `Feature2RegressionHttpTest` are confirmed (2 and 3 hits). (e) `TechnicianAvailabilityServiceTest` (1), `TechnicianAvailabilityService` (3) and `MockDataStore` (1) are confirmed internals; keep item 5 and mention the main-code callers. Frontend items 1 and 2 are confirmed. Replace section 3 with the confirmed list, then close Q-7 and RV-1. | reviewer-agent (requirements) | Section 3 replaced with the confirmed list: 11 items with hit counts (main code, 7 backend test files, 2 frontend files). "Probable" claims removed. `BookingOverlapRegressionTest` and `Feature2RestartHttpTest` now appear only as pattern B hits, not as readers. Q-7 and RV-1 closed. | Resolved |
| RV-6 | Q-7 grep pattern | Major | The pattern `technicians/.*jobs\|getJobsForTechnician\|listing(` finds one-line URL literals and two names only. It misses a test that builds the URL in pieces or through another helper (for example `"/jobs"` appended to a base path), and any other client of the route. State a second pass (for example search for `/jobs` and `jobs"` in `backend/src/test` and `frontend/src`) or a reason it is not needed, so the list is complete rather than the hits of one pattern. | reviewer-agent (requirements) | Section 3 states pattern B as the second pass, lists the files that hit B only, and says they are not claimed as readers. R-1 and AC-12/AC-19 cover the remainder. | Resolved |
| RV-7 | FR-15, FR-16, AC-12, AC-19 | Major | FR-15 ("every consumer keeps working") and FR-16 ("every earlier test passes") restate FR-13 and the Definition of Done, so they are not separate testable obligations. AC-19 says "existing unit tests and build still pass" without naming the frontend test command or the build command. AC-12 compares with "passed before" but no baseline run is required to be recorded first. Resolve by: naming the commands in AC-19, requiring a recorded baseline run before the change, and stating which requirement FR-15 adds beyond FR-13. | reviewer-agent (requirements) | FR-16 withdrawn; its rule is in the Definition of Done and A-6. FR-15 reworded to state what it adds beyond FR-13 (no consumer file edited). AC-19 names `npm run build`, and checks the diff for consumer edits. AC-12 requires the baseline run (A-6) and kept reports. No frontend test command named: none confirmed. | Resolved |
| RV-8 | Q-8, EC-8, FR-9 | Question | Repeated parameter (`status=A&status=B`): the proposed default is 400 naming the parameter, but FR-9 does not say so and EC-8 has no AC. Owner to decide; then add the rule to FR-9 and an AC, and fill EC-8's "Verifies" cell. | reviewer-agent (requirements) | Owner decision recorded (400 naming the parameter). Rule added as FR-17 (kept apart from FR-9 so each requirement stays singular), AC-20, and EC-8 "Verifies" filled. | Resolved |
| RV-9 | FR-9, EC list | Major | Missing boundary and wrong-type cases. (a) `technicianId` is a `Long` in the existing code; a value beyond the `Long` range, `1.5`, `+1`, or a value with spaces is not covered by "not a number". (b) `page` or `size` beyond the `int` range, and a `page` large enough that `page * size` overflows, are not covered; FR-8 says "beyond the last page" returns 200 but not what happens at the numeric limit. (c) `status` with surrounding spaces. Add the expected outcome (400 naming the parameter, or 200 empty) and an EC and AC for each. | reviewer-agent (requirements) | Added FR-18 (Proposed), AC-21, AC-22, EC-15 to EC-21. Outcomes: out-of-range or malformed text gives 400 naming the parameter; `page=2147483647&size=100` gives 200 empty; padded `status` gives 400. The format rules are a proposal until the owner answers Q-10. | Open |
| RV-10 | EC-7, AC-13 | Minor | EC-7 (`technicianId=0` or negative) lists AC-13 as verifier, but AC-13 only tests 999. Add the cases to AC-13 or add an AC. | reviewer-agent (requirements) | AC-13 now covers 999, 0 and -1. | Resolved |
| RV-11 | A-1, AC-2, AC-6 | Major | Tests add jobs at runtime into a shared store (A-1), so the store can hold more than 100 jobs. AC-2 ("every seeded and created job appears" with `size=100`) and AC-6 (`totalItems` equals all jobs; fine) can then fail or flake, as AC-2 cannot show every job on one page. Restate AC-2 to check ascending order on each page and presence by paging or by a technician filter, and say how the test knows the store total. | reviewer-agent (requirements) | AC-2 now walks all pages, checks ascending ids within and across pages, count equals the first response's `totalItems`, and presence of the test's own jobs. AC-6 says the test reads the store total directly (DEP-4). A-1 notes the store can exceed 100 jobs. | Resolved |
| RV-12 | Section 2 constraints, FR-1, `ai-sdlc/config/security-baseline.md` item 5 | Major | `GET /api/jobs` returns every technician's jobs and customer names, and there is no authentication. The baseline requires a new endpoint that returns other users' data to state who may call it, or to say that none is enforced. The spec is silent. Add a statement (for example "no access control until authentication exists; any caller can read all jobs") as a requirement or recorded assumption with an owner. | reviewer-agent (requirements) | Added A-5 (owner Rajagopal Aeruva), NFR-5, AC-23, EC-22 and R-5. Out of scope now names authentication. Stated on the owner's instruction; the owner may correct. | Resolved |
| RV-13 | NFR-4 | Minor | "Under 1 second on the developer machine" is quantified but has one timed request as evidence and no AC or test ID. Either tie it to an AC or mark it as a non-gating observation. | reviewer-agent (requirements) | NFR-4 marked non-gating (no AC). Target kept as an owner-confirm item, Q-11. | Resolved |
| RV-14 | NFR-3, Q-9, section 11 | Minor | (a) NFR-3 and A-3 describe how tests are run, a process rule rather than a product requirement; consider moving them to constraints. (b) Q-9 lists "BA / Reviewer" as owner; a reviewer cannot answer, so name a person or the BA only. (c) The traceability matrix has no rows for NFR-1 to NFR-4. | reviewer-agent (requirements) | (a) NFR-3 withdrawn; its content is in A-3 and the Definition of Done. (b) Q-9 owner is BA-agent. (c) Section 11 has rows for NFR-1 to NFR-5. | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | | | |
| Reviewer | | | |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | | BA-agent | First draft from owner answers (A for Q-1 to Q-6). Date left blank: no date source in this session. |
| 0.2 | | BA-agent | Resolves RV-5 to RV-14 except RV-9 pending Q-10. Section 3 rebuilt from the grep results. Q-7 and Q-8 closed (owner decision: repeated parameter gives 400). Added FR-17, FR-18, AC-20 to AC-23, EC-15 to EC-22, A-5, A-6, NFR-5, R-5, Q-10, Q-11. Withdrew FR-16 and NFR-3. Reworded FR-15, AC-2, AC-6, AC-7, AC-12, AC-13, AC-19, NFR-4. Review-log rows rewritten to the 7-column layout with a Severity column. Date left blank: no date source. |

## Artifacts this feature touches
To be filled in later by the developer and tester agents.
