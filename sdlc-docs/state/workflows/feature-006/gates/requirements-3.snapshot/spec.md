# Feature 6 — Technician Jobs Paging

| Field | Value |
|---|---|
| **Status** | In Review |
| **Version** | 0.3 |
| **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
| **Depends on** | Feature 1 decisions log: *Decision: buffered interval detection* (a job occupies `[start, end + 45 min)`; read-only here, not changed); `api-error-contract.md` (every 4xx carries an `ApiError` body); `stack-conventions.md` (in-memory data only). |
| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, and updating the existing tests that pin the bare list. |
| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (2026-12-13, recorded by the product session): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test whose expectation depends on technician 2's job count or the next job id (4) has at most a narrow expectation edit caused only by the seed change, listed by file and method in the plan (FR-26), all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |

## 1. Business context
`GET /api/technicians/{id}/jobs` returns every job of a technician as a bare list. The response grows without limit as jobs accumulate. Feature 6 bounds the response by paging it and adds totals so a caller can tell how many jobs exist.

Personas: **API consumer** (the Angular calendar and any other client of the API); **dispatcher** (sees a technician's jobs in the calendar); **tester** (needs deterministic paging data).

The change is deliberately breaking: the response changes from a JSON array to a JSON object. There are two known consumers. The Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`) is changed in this feature so it keeps working. The dispatcher MCP server (`tools/mcp-server`, `client.py` `technician_jobs` and `all_jobs`) also reads the bare list; by owner decision (2026-12-13) it is out of scope and **will break** until a follow-up feature updates it (R-5, D-5).

## 2. Glossary, assumptions and constraints

| Term | Meaning |
|---|---|
| Page | A slice of a technician's jobs, `size` jobs long, selected by zero-based index `page`. |
| Paged response | The JSON object `{ "items": [...], "page": n, "size": n, "totalItems": n, "totalPages": n }`. |
| totalItems | Number of jobs the technician has in total, of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED` and any other), independent of `page` and `size`. |
| Integer form | The accepted text form of `page` and `size`: an optional `-` followed by one or more ASCII digits, with a value in the 32-bit signed range. |
| totalPages | `ceil(totalItems / size)`; 0 when `totalItems` is 0. |
| Default size / maximum size | 20 / 100. |

| ID | Assumption | Status |
|---|---|---|
| A-1 | Field names are `items`, `page`, `size`, `totalItems`, `totalPages` (from Q1). | Confirmed (owner accepted default) |
| A-2 | Page numbering is zero-based (Q2). | Confirmed |
| A-3 | Defaults are `page=0`, `size=20` when omitted (Q3). | Confirmed |
| A-4 | Maximum `size` is 100; a larger value is rejected, not clamped (Q4). | Confirmed |
| A-5 | Minimum `size` is 1 (Q5). | Confirmed |
| A-6 | Invalid values are rejected with 400 and an `ApiError`; nothing is clamped or defaulted silently (Q6). | Confirmed |
| A-7 | A page beyond the last returns 200 with empty `items` and the true totals (Q7). | Confirmed |
| A-8 | An unknown technician returns 404 before parameter validation runs (Q8). | Confirmed |
| A-9 | Order is `startTime` ascending, then job `id` ascending; the caller cannot choose a sort (Q9). | Confirmed |
| A-10 | The Angular calendar change is in scope and minimal (Q10). | Confirmed |
| A-11 | The calendar requests pages of size 100 in a loop until `totalPages` is reached (Q11). | Confirmed |
| A-12 | The bare-list shape is not kept; the old tests that pin it change (Q12). | Confirmed |
| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (owner confirmed placement on technician 2, 2026-12-13, RV-31) |
| A-14 | Unknown query parameters are ignored; a repeated `page` or a repeated `size` is rejected with 400 (Q14), and `page` is checked before `size`. | Confirmed (owner, 2026-12-13, recorded by the product session; RV-14) |
| A-15 | No response-time target is set for in-memory data. | Confirmed |
| A-16 | If any page request of the calendar fails (including page 0), the calendar shows no jobs and a failed-load message (Q-1, option A; owner decision 2026-12-13). | Confirmed (owner decision; text "Could not load jobs." in the existing `errorMessage` line confirmed 2026-12-13, RV-32) |
| A-17 | `page` and `size` accept only the integer form (optional `-`, then digits). `+1`, a value with spaces, and `1e2` are 400. `007` is accepted as 7. `-0` is accepted as 0 (RV-26; owner decision 2026-12-13). | Confirmed (owner decision) |
| A-18 | The dispatcher MCP client is out of scope and breaks until a follow-up (owner decision 2026-12-13, RV-17). | Confirmed (owner decision) |

Constraints: Java 17 / Spring Boot 3, Angular, in-memory mock data only, no database (`AGENTS.md`). Errors use `ApiError` through the shared handler (`api-error-contract.md`). Package-by-layer and constructor injection as in `stack-conventions.md`.

## 3. Dependencies

| ID | Upstream artifact | What this feature relies on | What this feature must not change |
|---|---|---|---|
| DEP-1 | `feature-001/decisions.md`, *Decision: buffered interval detection* | Jobs already stored for a technician are the population being paged. | The buffered interval `[start, end + 45 min)`, `TRAVEL_BUFFER_MINUTES = 45`, the 409 / `ApiError` booking contract and the no-persistence-on-rejection rule. Seed jobs added here must obey them. |
| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md` | Every 4xx has an `ApiError` body `{ "message": "..." }`; request-level 400 mapping lives in the shared handler. | The shape of `ApiError`; messages name the parameter and contain no exception class names or stack traces. |
| DEP-3 | Current `GET /api/technicians/{id}/jobs` (`TechnicianController`) | 404 with `ApiError` "No technician with id {id}" for an unknown technician. | That 404 status and message. |
| DEP-4 | `feature-002` and `feature-003` decisions and tests that read this endpoint | Existing tests (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, users of `listing()`) read the bare list. | Their intent. They change only to read `items`. |
| DEP-5 | `stack-conventions.md` and `AGENTS.md` | No database; mock data seeded at startup. | The in-memory approach. |
| DEP-6 | `tools/mcp-server` (`client.py` `technician_jobs`, `all_jobs`; fakes in `tests/test_logic.py` and `tests/smoke_stdio.py`; `README.md`) | Nothing. It is a downstream reader of this endpoint, read-only for this feature. | Every file under `tools/`. Not touched (owner decision 2026-12-13); it breaks until the follow-up in D-5 (R-5). |

## 4. User stories

| ID | Story | Priority |
|---|---|---|
| US-1 | As an API consumer I want the technician's jobs in pages with totals so that responses stay bounded and I know how many jobs exist. | Must |
| US-2 | As an API consumer I want clear 400 errors for bad paging parameters so that I can correct my request. | Must |
| US-3 | As an API consumer I want a stable order so that pages never overlap or skip jobs. | Must |
| US-4 | As a dispatcher I want the calendar to keep showing all of a technician's jobs so that paging does not hide work. | Must |
| US-5 | As a tester I want seeded data that spans several pages so that paging is verifiable against real data. | Must |

## 5. Functional requirements

| ID | Requirement | Story | Priority | Status |
|---|---|---|---|---|
| FR-1 | The system shall answer `GET /api/technicians/{id}/jobs` for an existing technician with status 200 and a JSON object with the fields `items`, `page`, `size`, `totalItems` and `totalPages`, and no bare array. | US-1 | Must | Confirmed |
| FR-2 | The system shall return in `items` the `Job` objects with the same fields and values as the bare list returned before this feature. | US-1 | Must | Confirmed |
| FR-3 | The system shall treat `page` as zero-based and echo the requested page number in the `page` field. | US-1 | Must | Confirmed |
| FR-4 | The system shall use `page=0` and `size=20` when the parameters are omitted, and echo the values used. | US-1 | Must | Confirmed |
| FR-5 | The system shall return at most `size` jobs in `items`, and `totalItems` shall equal the technician's total number of jobs of every status, regardless of `page` and `size`. | US-1 | Must | Confirmed |
| FR-6 | The system shall set `totalPages` to `ceil(totalItems / size)`, and to 0 when `totalItems` is 0. | US-1 | Must | Confirmed |
| FR-7 | The system shall reject `size` greater than 100 with status 400 and an `ApiError`, and shall not clamp it. | US-2 | Must | Confirmed |
| FR-8 | The system shall reject `size` less than 1 (including 0 and negative values) with status 400 and an `ApiError`. | US-2 | Must | Confirmed |
| FR-9 | The system shall reject a negative `page` with status 400 and an `ApiError`. | US-2 | Must | Confirmed |
| FR-10 | The system shall accept a `page` or `size` value only in the integer form (an optional `-` followed by one or more ASCII digits) with a value in the 32-bit signed range, and shall reject every other value (for example `abc`, `1.5`, an empty value, `+1`, ` 1` with a space, `1e2`, or `99999999999`) with status 400 and an `ApiError`. A value with leading zeros (`007`) is read as 7, and `-0` is read as 0. | US-2 | Must | Confirmed |
| FR-11 | The system shall name the offending parameter (`page` or `size`) in the `message` of every paging 400 response, without exception class names, stack traces or package names. | US-2 | Must | Confirmed |
| FR-12 | The system shall reject a request that carries `page` more than once, or `size` more than once, with status 400 and an `ApiError` naming the repeated parameter. A repeated parameter counts as an invalid parameter for FR-17. | US-2 | Must | Confirmed (owner, 2026-12-13, RV-14) |
| FR-13 | The system shall ignore query parameters other than `page` and `size`. | US-2 | Should | Confirmed |
| FR-14 | The system shall answer a `page` beyond the last page with status 200, an empty `items` list and the true `totalItems`, `totalPages`, `page` and `size`. | US-1 | Must | Confirmed |
| FR-15 | The system shall answer an existing technician with no jobs with status 200, an empty `items` list, `totalItems=0` and `totalPages=0`. | US-1 | Must | Confirmed |
| FR-16 | The system shall answer an unknown technician id with status 404 and the `ApiError` message "No technician with id {id}", before any `page` or `size` validation, so an unknown technician with invalid paging parameters returns 404. | US-2 | Must | Confirmed |
| FR-17 | The system shall, when both `page` and `size` are invalid (invalid value or repeated), report `page` in the error message (`page` is checked first). | US-2 | Should | Confirmed (owner, 2026-12-13, RV-14) |
| FR-18 | The system shall order `items` across all pages by `startTime` ascending, then job `id` ascending. | US-3 | Must | Confirmed |
| FR-19 | The system shall make no change to stored data on any request to this endpoint, including rejected ones. | US-2 | Must | Confirmed |
| FR-20 | The system shall seed 44 additional jobs for technician 2 (Priya Nair), so that her `totalItems` is exactly 45 (3 pages at the default size; the exact count makes the page assertions deterministic). Every added job shall start on a date after the date of application startup, so none falls on "today", and every seeded job shall obey the Feature 1 buffered-interval rule. The three existing seeded jobs (ids 1, 2, 3) and technician 3 (no jobs) shall stay unchanged. The technician id shall be recorded in `feature-006/decisions.md`. | US-5 | Must | Confirmed (owner, 2026-12-13, RV-31) |
| FR-21 | The calendar shall request the pages of a technician's jobs with `size=100`, starting at page 0 and continuing until `totalPages` pages are read, and shall display the jobs of all pages. | US-4 | Must | Confirmed |
| FR-22 | The calendar shall display the same jobs, in the same positions (same order and same start and end times shown), as before this feature for a technician whose jobs fit on one page. | US-4 | Must | Confirmed |
| FR-23 | The system shall leave the behaviour of `GET /api/technicians`, `GET /api/technicians/{id}`, and all job and parts endpoints unchanged. | US-1 | Must | Confirmed |
| FR-24 | The existing tests that read the bare list (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test` and users of `listing()`) shall be updated to read `items`, with their assertions otherwise unchanged in intent. | US-1 | Must | Confirmed |
| FR-25 | The calendar shall, when the request for any page of a technician's jobs fails (including page 0), display no jobs and show the failed-load message "Could not load jobs." in the calendar's existing error-message line, and shall not display the jobs of pages already read. The message shall stay shown until the next successful load of a technician's jobs, which clears it. | US-4 | Must | Confirmed (owner decision A, 2026-12-13; message text and line confirmed, RV-32) |
| FR-26 | The system shall allow an existing test whose expectation depends on technician 2's job count or on the next new job id (4) to receive a narrow expectation edit that is caused only by the seed change of FR-20 (a changed expected count, total or id value). Each such test shall be listed by file and method in the work plan, and no other change shall be made to it or to any other existing test outside FR-24. | US-1 | Must | Proposed (RV-35) |

## 6. Acceptance criteria

| ID | Given / When / Then | Verifies | Priority |
|---|---|---|---|
| AC-1 | Given the seeded technician 2 with 45 jobs (FR-20), when `GET .../jobs` is sent with no parameters, then the status is 200, the body is a JSON object (not an array) with the keys `items`, `page`, `size`, `totalItems`, `totalPages`. | FR-1 | Must |
| AC-2 | Given the same technician, when the request is sent with no parameters, then `page=0`, `size=20`, `items` has 20 entries, `totalItems=45`, `totalPages=3`. | FR-3, FR-4, FR-5, FR-6 | Must |
| AC-3 | Given the seed data and a seed date D (the date of application startup), when `GET /api/technicians/1/jobs` is sent with no parameters, then `items` is exactly two objects, in this order: `{id: 1, technicianId: 1, customerName: "Acme Corp", status: "SCHEDULED", startTime: D 09:00, endTime: D 11:00}` and `{id: 2, technicianId: 1, customerName: "Northwind Traders", status: "SCHEDULED", startTime: D 14:00, endTime: D 15:30}`. When `GET /api/technicians/2/jobs` is sent with no parameters, then `items[0]` is `{id: 3, technicianId: 2, customerName: "Globex", status: "SCHEDULED", startTime: D 10:00, endTime: D 12:00}`. Each object has the same field names as the `Job` objects returned before this feature (exactly the six fields of the `Job` model today: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`; no field is added, removed or renamed). | FR-2 | Must |
| AC-4 | Given 45 jobs, when `page=2&size=20` is sent, then `items` has 5 entries, `page=2`, `totalItems=45`, `totalPages=3`. | FR-3, FR-5, FR-6 | Must |
| AC-5 | Given 45 jobs, when `page=0&size=100` is sent, then `items` has 45 entries, `size=100`, `totalPages=1`. | FR-5, FR-6 | Must |
| AC-6 | Given 45 jobs, when `size=100` is sent, then the status is 200. When `size=101` is sent, then the status is 400, the body is an `ApiError` whose `message` contains `size`, and `items` is absent. | FR-7, FR-11 | Must |
| AC-7 | Given technician 2 (45 jobs), when `size=1` is sent, then the status is 200 and `items` has 1 entry. When `size=0` is sent, then the status is 400 and the `message` contains `size`. When `size=-1` is sent, then the status is 400. | FR-8, FR-11 | Must |
| AC-8 | Given any technician, when `page=0` is sent, then the status is 200. When `page=-1` is sent, then the status is 400 and the `message` contains `page`. | FR-9, FR-11 | Must |
| AC-9 | Given technician 2, when `page=abc`, `size=abc`, `page=1.5`, `size=`, `page=`, `page=99999999999`, `page=%2B1` (that is `+1`), `size=%2B1`, `page=%201` (a leading space), `size=1%20` (a trailing space) or `page=1e2` is sent, then each request returns 400 with an `ApiError` whose `message` names the offending parameter and contains no `Exception`, `java.` or `org.` text. | FR-10, FR-11 | Must |
| AC-10 | Given 45 jobs, when `?page=0&page=1` is sent, then the status is 400 and the `message` contains `page`. When `?size=10&size=20` is sent, then the status is 400 and the `message` contains `size`. | FR-12 | Must |
| AC-11 | Given 45 jobs, when `?foo=bar` is sent, then the response is identical to the response with no parameters. | FR-13 | Should |
| AC-12 | Given 45 jobs and 3 pages at size 20, when `page=99` is sent, then the status is 200, `items` is empty, `page=99`, `totalItems=45`, `totalPages=3`. | FR-14 | Must |
| AC-13 | Given seeded technician 3, who has no jobs, when `GET .../jobs` is sent with no parameters, then the status is 200, `items` is empty, `totalItems=0`, `totalPages=0`. | FR-15 | Must |
| AC-14 | Given technician id 999999 does not exist, when `GET /api/technicians/999999/jobs` is sent, then the status is 404 and the `message` is "No technician with id 999999". | FR-16 | Must |
| AC-15 | Given technician id 999999 does not exist, when `?page=-1&size=0` is sent, then the status is 404 and the `message` is "No technician with id 999999". | FR-16 | Must |
| AC-16 | Given any existing technician, when `?page=-1&size=0` is sent, then the status is 400 and the `message` names `page`. | FR-17 | Should |
| AC-17 | Given 45 jobs, when pages 0, 1 and 2 are read at size 20 and the `items` are concatenated, then the 45 job ids are all distinct, and the sequence is ordered by `startTime` ascending with ties in `id` ascending. | FR-5, FR-18 | Must |
| AC-18 | Given a test that inserts two jobs of one technician with the same `startTime` and ids a < b directly into the in-memory job store (bypassing the booking service, because Feature 1 booking rejects such jobs and its rules are not changed), when that technician's jobs are listed, then job a appears before job b. The test shall remove the inserted jobs or use its own store instance so no other test sees them. | FR-18 | Must |
| AC-19 | Given a snapshot of all jobs before the request, when any request (valid or rejected) is sent to this endpoint, then the snapshot after the request is identical. | FR-19 | Must |
| AC-20 | Given the seed data at startup, when technician 2 is read, then `totalItems` is exactly 45, no two of her jobs violate the Feature 1 buffered-interval rule (`[start, end + 45 min)`), jobs 1, 2 and 3 are unchanged (AC-3), all 44 added jobs start on a date after the startup date, and technician 3 has `totalItems=0`. | FR-20 | Must |
| AC-21 | Given a technician whose jobs span 2 pages at size 100 (test double), when the calendar loads, then it requests `page=0&size=100` and `page=1&size=100`, makes no further request, and displays the jobs of both pages. | FR-21 | Must |
| AC-22 | Given a technician whose jobs fit on one page, when the calendar loads, then it makes exactly one request and displays the same jobs, in the same order and with the same start and end times, as the calendar showed for that technician before this feature (fixed expectation: technician 1 shows job 1 then job 2 with the times in AC-3). | FR-21, FR-22 | Must |
| AC-23 | Given the existing backend and frontend suites with only the FR-24 tests and the FR-26 listed tests changed, when they run, then all tests pass. | FR-23, FR-24, FR-26 | Must |
| AC-24 | Given the listed old tests, when they are read after the change, then each reads the jobs from `items` and no listed test still expects a bare array. | FR-24 | Must |
| AC-25 | Given technician 2, when `page=2147483647&size=100` is sent, then the status is 200, `items` is empty, `page=2147483647`, `size=100`, `totalItems=45`, `totalPages=1`. Also when `page=2147483647&size=1`, then the status is 200 and `items` is empty. | FR-14 | Must |
| AC-26 | Given technician 2, when `?page=-1&size=1&size=2` is sent, then the status is 400 and the `message` contains `page`. When `?page=1&page=2&size=0` is sent, then the status is 400 and the `message` contains `page`. When `?page=0&size=1&size=2` is sent, then the status is 400 and the `message` contains `size`. | FR-12, FR-17 | Must |
| AC-27 | Given technician id 999999 does not exist, when `?page=0&page=1` is sent, then the status is 404 and the `message` is "No technician with id 999999". | FR-16 | Must |
| AC-28 | Given technician 2, when `page=007&size=007` is sent, then the status is 200, `page=7`, `size=7`. When `page=-0` is sent, then the status is 200 and `page=0`. When `size=-0` is sent, then the status is 400 and the `message` contains `size`. | FR-10 | Must |
| AC-29 | Given the running application, when `GET /api/technicians` and `GET /api/technicians/1` are sent, then each returns the same status and the same body structure as before this feature (a JSON array of 3 technicians, and one technician object). When `GET /api/technicians/abc/jobs` is sent, then the status is 400 and the body is an `ApiError`. | FR-23 | Must |
| AC-30 | Given a technician with jobs of status `SCHEDULED`, `COMPLETED` and `CANCELLED` (set through the existing Feature 3 status change, or inserted directly by the test), when `GET .../jobs` is sent with no parameters, then `totalItems` equals the count of all of them. | FR-5 | Must |
| AC-31 | Given a technician with 2 pages at size 100 (test double) where the request for `page=1&size=100` fails with an HTTP error, when the calendar loads, then it displays no jobs (including none from page 0) and shows "Could not load jobs." in the error-message line. | FR-25 | Must |
| AC-32 | Given a test double where the request for `page=0&size=100` fails with an HTTP error, when the calendar loads, then it displays no jobs, shows "Could not load jobs." and makes no further request. | FR-25 | Must |
| AC-33 | Given the calendar shows "Could not load jobs." after a failed load, when the next load of a technician's jobs succeeds (test double), then the message is no longer shown and the jobs of that load are displayed. | FR-25 | Must |
| AC-34 | Given the change set of this feature (`git diff --name-status` against the commit before the feature, over `backend/src/test` and `frontend/src`), when the changed test files are compared with the FR-24 list and the FR-26 list in the plan, then (a) every modified existing test file is in one of the two lists, (b) in each FR-26 file the modified lines lie inside the listed methods and each modified line changes only an expected count, total or id literal, and (c) the plan lists every existing test method found by the R-3 search whose expectation changed. New test files and new test methods added for this feature are not modified existing tests. | FR-26 | Must |

## 7. Edge cases and error handling

Error precedence for this endpoint, first match wins: (1) a path `id` that is not a number: 400 through the existing shared handler; (2) unknown technician: 404; (3) `page` repeated or invalid: 400 naming `page`; (4) `size` repeated or invalid: 400 naming `size`; (5) success. A repeated parameter counts as invalid, so when both parameters are rejected the message names `page` (FR-12, FR-17). All rejections leave data unchanged.

| ID | Scenario | Expected outcome | Verifies |
|---|---|---|---|
| EC-1 | `page=0&size=20` with exactly 20 jobs | 200, 20 items, `totalPages=1`. | AC-2, FR-6 |
| EC-2 | Exactly 21 jobs, `size=20` | `totalPages=2`; page 1 has 1 item. | FR-6, AC-4 |
| EC-3 | `size=100` boundary | Accepted. | AC-6 |
| EC-4 | `size=101` just beyond | 400, not clamped. | AC-6 |
| EC-5 | `size=0` and `size=-1` | 400 naming `size`. | AC-7 |
| EC-6 | `page=-1` | 400 naming `page`. | AC-8 |
| EC-7 | `page=abc`, `page=1.5`, `page=` (empty), `size=abc`, `size=`, `+1`, a value with a space, `1e2` | 400 naming the parameter. | AC-9 |
| EC-8 | `page=99999999999` (beyond 32-bit range) | 400 naming `page`. | AC-9 |
| EC-9 | `page` beyond the last page | 200, empty `items`, true totals. | AC-12 |
| EC-10 | Technician with no jobs | 200, empty `items`, `totalItems=0`, `totalPages=0`. | AC-13 |
| EC-11 | Unknown technician, valid parameters | 404, existing message. | AC-14 |
| EC-12 | Unknown technician and invalid parameters | 404, not 400. | AC-15 |
| EC-13 | Existing technician, both `page` and `size` invalid | 400 naming `page`. | AC-16 |
| EC-14 | Repeated `page` or repeated `size` | 400 naming the repeated parameter. | AC-10 |
| EC-15 | Unknown parameter (`foo=bar`) | Ignored. | AC-11 |
| EC-16 | Two jobs with equal `startTime` | Lower `id` first on every page. | AC-18 |
| EC-17 | Path id not numeric (`/api/technicians/abc/jobs`) | 400 `ApiError` from the existing shared handler, unchanged. | FR-23 |
| EC-18 | Concurrent job creation while a caller reads pages | Each response is internally consistent for the data at the time of that request; consistency across pages is not guaranteed. This feature adds no locking. Not covered by an AC (R-2 accepts the risk). | FR-5 (see R-2) |
| EC-19 | Rejected request | No state change. | AC-19 |
| EC-20 | Calendar request for a later page fails (HTTP error) | The calendar shows no jobs and the failed-load message "Could not load jobs."; it does not show the pages already read. | AC-31, FR-25 |
| EC-21 | `page=2147483647` (largest 32-bit value) with `size=100` or `size=1` | 200, empty `items`, true totals; no 400 or 500 from integer overflow of `page * size`. | AC-25 |
| EC-22 | `page=007`, `page=-0`, `size=-0` | `007` is 7; `-0` is 0, so `page=-0` is accepted and `size=-0` is 400. | AC-28 |
| EC-23 | Repeated parameter together with an invalid parameter | 400 naming `page` when `page` is repeated or invalid; otherwise naming `size`. | AC-26 |
| EC-24 | Unknown technician with a repeated parameter | 404, not 400. | AC-27 |
| EC-25 | Technician with jobs of several statuses | `totalItems` counts every status. | AC-30 |
| EC-26 | Calendar request for page 0 fails | No jobs shown, failed-load message, no further request. | AC-32 |
| EC-27 | Next successful load after a failed load | The failed-load message is cleared and the jobs are shown. | AC-33 |
| EC-28 | Existing test depends on technician 2's job count or on next job id 4 | Narrow expectation edit only, listed by file and method in the plan. | AC-34, FR-26 |

## 8. Non-functional requirements

| ID | Requirement | ISO 25010 | How verified |
|---|---|---|---|
| NFR-1 | The system shall return at most 100 jobs in any single 200 response from this endpoint. | Performance efficiency | AC-5, AC-6 |
| NFR-2 | The system shall return every 400 and 404 from this endpoint with an `ApiError` body (`{ "message": "..." }`) and never Spring's default error body. | Reliability / Compatibility | AC-6 to AC-10, AC-14; full-context HTTP tests |
| NFR-3 | The system shall be deterministic: the same request on unchanged data returns the same body. | Reliability | AC-17, AC-18 |
| NFR-4 | The system shall introduce no database or external service. | Maintainability | Code review against `stack-conventions.md` |
| NFR-5 | *Withdrawn in v0.2* (RV-29). It was a test-design instruction, not a product requirement. It moves to the work plan and test guidance: new HTTP tests use the full Spring context and never port 8080. | n/a | n/a |

## 9. Success metrics

Delivery and quality metrics (measurable in this build):

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must AC pass rate | Must AC passing / Must AC total | 100% | Test run output |
| M-2 | Existing tests unchanged in intent | Failing existing tests, and existing tests modified outside the FR-24 and FR-26 lists | 0 | Full backend and frontend suite; AC-34 diff check |
| M-3 | Rejection contract coverage | Every AC that asserts a 400 or 404 from this endpoint, with a test asserting status and `ApiError` message | 100% of AC-6 to AC-10, AC-14 to AC-16, AC-26 to AC-29 | Test list vs spec |
| M-4 | Max response size | Largest `items.length` in any 200 response | 100 or fewer | AC-5, AC-6 |

Outcome KPIs (not measurable in the mock build): lower payload size per request for technicians with many jobs; fewer client errors from oversize responses.

## 10. Risks and open questions

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | Breaking response shape breaks a consumer not listed here. | A client fails to parse the response. | The repo has two known consumers: the calendar (covered by FR-21, FR-24 and AC-23) and the MCP client (R-5, out of scope). A full-text search of the repository, excluding `.venv` and `node_modules`, for other readers of `/technicians/{id}/jobs` is part of the Developer's gate. |
| R-2 | Data changes between page requests, so a caller can see a job twice or miss one. | Minor inconsistency across pages. | Accepted for this feature (EC-18); cursor paging is out of scope. |
| R-3 | Seed data change breaks earlier tests that count jobs per technician, or that assume the next new job id is 4. | Existing tests fail. | FR-26 allows a narrow expectation edit for such tests, listed in the plan, and AC-23 and AC-34 check it. The Developer finds affected tests by searching `backend/src/test` for technician id 2, for job counts and sizes of job lists, and for hard-coded job ids of 4 or higher, and by the full-suite run. Seeded jobs 1 to 3 and technician 3 are unchanged (FR-20), which limits the exposure. The technician is recorded (FR-20). |
| R-4 | The calendar loop makes many requests for a technician with very many jobs. | Slow calendar load. | Size 100 per request; accepted for in-memory mock data. |
| R-5 | **Known break (owner decision 2026-12-13):** the dispatcher MCP client (`tools/mcp-server/src/serviceforge_mcp/client.py` `technician_jobs`, `all_jobs`; fakes in `tests/test_logic.py` and `tests/smoke_stdio.py`; `README.md`) reads the bare list and is not changed. After this feature `all_jobs` extends its list with the keys of the response object, so the availability check, which duplicates the 45-minute rule, gives wrong results or fails against a live backend. Its own tests keep passing because they use fakes that return arrays. | The MCP availability tool and `dispatch_brief` are wrong or fail against a live backend until the follow-up. | Follow-up feature D-5. Until then the MCP server is not to be used against the new backend. The seed (FR-20) puts the 44 added jobs on dates after startup, so the "today's open afternoon jobs" content of the dispatch brief and its 2 KB limit are not affected by the seed itself, and README's list "jobs 1, 2, 3" stays correct. The break comes from the response shape, not from the seed. |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 | How should the calendar behave when a later page request fails (EC-20)? | Option A: show a failed-load state and no jobs. | Owner | Resolved: option A chosen by the owner on 2026-12-13 (recorded by the product session); see FR-25, A-16, RV-24. |
| Q1 to Q14 | The 14 questions in `planning/requirements-questions.md` | Recommended option of each | Owner | Resolved: the owner replied "yes" (take all recommended defaults); recorded as A-1 to A-14 (see RV-1 to RV-14). |

Deferred decisions:

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | Next/previous page controls in the calendar | Not needed: the calendar loads all pages. | A technician's job list is shown as a table. | New feature with its own spec. |
| D-2 | `sort` and filter parameters | Out of scope (Q9). | A caller needs another order. | New feature. |
| D-3 | Paging for `GET /api/technicians` | Out of scope. | The technician list grows. | New feature reusing the paged shape. |
| D-4 | Cursor-based paging | Out of scope. | Consistency across pages matters (R-2). | New ADR and feature. |
| D-5 | Update the dispatcher MCP client (`client.py` `technician_jobs` and `all_jobs`, fakes in its tests, README) to read `items` and loop all pages at size 100 | Owner decision 2026-12-13: out of scope for Feature 6 (RV-17, R-5). | Before the MCP server is used again against the backend, ideally right after Feature 6 ships. | New feature with its own spec (or a bug record if treated as a defect), so no job is silently dropped. |

## 11. Traceability matrix

| US | FR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1 | AC-1 | pending | pending |
| US-1 | FR-2 | AC-3 | pending | pending |
| US-1 | FR-3, FR-4 | AC-2, AC-4, EC-1 | pending | pending |
| US-1 | FR-5, FR-6 | AC-2, AC-4, AC-5, AC-17, AC-30, EC-1, EC-2, EC-25 | pending | pending |
| US-1 | FR-14 | AC-12, AC-25, EC-9, EC-21 | pending | pending |
| US-1 | FR-15 | AC-13, EC-10 | pending | pending |
| US-1 | FR-23 | AC-23, AC-29, EC-17 | pending | pending |
| US-1 | FR-24 | AC-23, AC-24 | pending | pending |
| US-1 | FR-26 | AC-23, AC-34, EC-28 | pending | pending |
| US-2 | FR-7 | AC-6, EC-3, EC-4 | pending | pending |
| US-2 | FR-8 | AC-7, EC-5 | pending | pending |
| US-2 | FR-9 | AC-8, EC-6 | pending | pending |
| US-2 | FR-10 | AC-9, AC-28, EC-7, EC-8, EC-22 | pending | pending |
| US-2 | FR-11 | AC-6, AC-7, AC-8, AC-9 | pending | pending |
| US-2 | FR-12 | AC-10, AC-26, EC-14, EC-23 | pending | pending |
| US-2 | FR-13 | AC-11, EC-15 | pending | pending |
| US-2 | FR-16 | AC-14, AC-15, AC-27, EC-11, EC-12, EC-24 | pending | pending |
| US-2 | FR-17 | AC-16, AC-26, EC-13, EC-23 | pending | pending |
| US-2 | FR-19 | AC-19, EC-19 | pending | pending |
| US-3 | FR-18 | AC-17, AC-18, EC-16 | pending | pending |
| US-4 | FR-21 | AC-21, AC-22 | pending | pending |
| US-4 | FR-22 | AC-22 | pending | pending |
| US-4 | FR-25 | AC-31, AC-32, AC-33, EC-20, EC-26, EC-27 | pending | pending |
| US-5 | FR-20 | AC-20 | pending | pending |

## 12. Review and approval

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Q1 / A-1 | n/a | Response field names | BA-agent | Option A taken: owner "yes" (recorded by the assistant on the owner's instruction). | Resolved |
| RV-2 | Q2 / A-2 | n/a | Page numbering | BA-agent | Option A (zero-based). | Resolved |
| RV-3 | Q3 / A-3 | n/a | Default page and size | BA-agent | Option A (0 and 20). | Resolved |
| RV-4 | Q4 / A-4 | n/a | Maximum size | BA-agent | Option A (100, reject). | Resolved |
| RV-5 | Q5 / A-5 | n/a | Minimum size | BA-agent | Option A (at least 1). | Resolved |
| RV-6 | Q6 / A-6 | n/a | Invalid values | BA-agent | Option A (400, no clamping). | Resolved |
| RV-7 | Q7 / A-7 | n/a | Page beyond last | BA-agent | Option A (200, empty). | Resolved |
| RV-8 | Q8 / A-8 | n/a | Error precedence | BA-agent | Option A (404 before 400). | Resolved |
| RV-9 | Q9 / A-9 | n/a | Ordering | BA-agent | Option A (`startTime`, then `id`; no sort parameter). | Resolved |
| RV-10 | Q10 / A-10 | n/a | Frontend in scope | BA-agent | Option A. | Resolved |
| RV-11 | Q11 / A-11 | n/a | Calendar loads all pages | BA-agent | Option A (loop at size 100). | Resolved |
| RV-12 | Q12 / A-12 | n/a | Old tests | BA-agent | Option A (breaking change; tests updated). | Resolved |
| RV-13 | Q13 / A-13 | n/a | Seed data | BA-agent | Option A (at least 3 pages). | Resolved |
| RV-14 | Q14 / A-14, FR-17 | n/a | Other parameters. The owner's default names only `page`; the BA also applied the repeated-parameter rule to `size`, and chose `page`-first as the tie-break when both are invalid (Q8 left it open). Please confirm. | BA-agent | v0.2: still needs the owner's answer, not resolved. A-14, FR-12 and FR-17 now carry status Proposed (pending confirmation) instead of Confirmed (RV-25); FR-17 now says a repeated parameter counts as invalid (RV-21). RV-15 is merged into this item. v0.3: owner confirmed on 2026-12-13 (recorded by the product session) that a repeated `size` is 400 and that `page` is checked before `size`. A-14, FR-12 and FR-17 are Confirmed. | Resolved |
| RV-15 | A-14 | n/a | Extension of the repeated-parameter rule to `size`. | BA-agent | Duplicate of RV-14; merged into RV-14 in v0.2 (RV-25). The decision is tracked in RV-14. | Resolved |
| RV-16 | Q-1 / EC-20 | n/a | Calendar behaviour when a later page fails. | BA-agent | Decided by the owner on 2026-12-13, option A; see RV-24. | Resolved |
| RV-17 | Section 1, R-1, DEP-4, FR-23, FR-24, Out of scope | Blocker | The claim "the only known consumer is the Angular calendar" is wrong. The dispatcher MCP server under `tools/mcp-server` reads this endpoint as a bare list: `src/serviceforge_mcp/client.py` `technician_jobs` (GET `/api/technicians/{id}/jobs`, returns the parsed body as `list[dict]`) and `all_jobs` (`jobs.extend(...)` per technician); its fakes in `tests/test_logic.py` (lines 36-40) and `tests/smoke_stdio.py` (line 11) return arrays; `README.md` line 33 states it depends on this endpoint. After this feature the body is an object, so `all_jobs` would extend with dict keys and the availability check (which duplicates the 45-minute rule) would be wrong or fail. Nothing in scope, DEP, FR, AC or Out of scope covers it, and R-1 mitigates only by a later search. Resolve by deciding explicitly: (a) bring the MCP client, its tests and its README into scope with FR/AC (reads `items`, loops all pages at size 100, so no job is silently dropped), or (b) put it out of scope with an owner-recorded decision that it breaks until a named follow-up. Update Section 1, DEP-4, R-1 and the DoD to match. | reviewer-agent (requirements) | Option (b), owner decision 2026-12-13 (recorded by the product session): the MCP client is out of scope and `tools/` is not touched. Recorded in Out of scope, Section 1, DEP-6, R-1, R-5 (known break), D-5 (follow-up), A-18 and the Definition of Done. | Resolved |
| RV-18 | FR-20, R-3, AC-23 | Major | The seed change (45 jobs for one technician) is checked only against backend tests. `tools/mcp-server/README.md` line 33 lists the seeded jobs as 1, 2 and 3 and says the dispatch brief is under 2 KB (`server.py`, `dispatch_brief`, "today's open afternoon jobs"). Say which seeded technician receives the 45 jobs, whether they may fall on "today", and that the MCP brief limit and tests stay valid (or are in the scope decided in RV-17). Also name how earlier backend tests that count jobs per technician are found (R-3 gives no method). | reviewer-agent (requirements) | The seed avoids the README and brief problem: the 44 added jobs go to technician 2, start after the startup date (so none is "today") and leave jobs 1 to 3 and technician 3 unchanged (FR-20, AC-20, A-13). README's list of seeded jobs stays correct and the dispatch brief (today's afternoon jobs) and its 2 KB cap are unaffected by the seed. The MCP break itself comes from the response shape and is recorded in R-5. R-3 now names the search method. The placement on technician 2 is a BA choice, see RV-31. | Resolved |
| RV-19 | AC-3, FR-2 | Major | "when it is compared with the same job read before this feature" cannot be run after the change: there is no "before" response to read. Replace with fixed expected values for named seeded jobs (id, technicianId, customerName, status, startTime, endTime) so the criterion is pass/fail. | reviewer-agent (requirements) | AC-3 now fixes the expected values of seeded jobs 1, 2 and 3 (id, technicianId, customerName, status, start and end time). | Resolved |
| RV-20 | Section 7 (EC list), FR-9, FR-14 | Major | Missing upper boundary for `page`: `page=2147483647` with `size=100` is a valid 32-bit integer under FR-10 but `page * size` exceeds 32 bits. Add an EC and an AC: the expected result is 200 with empty `items` and true totals (FR-14), not 400 or 500. | reviewer-agent (requirements) | Added EC-21 and AC-25 (traced to FR-14). | Resolved |
| RV-21 | Section 7 precedence, FR-12, FR-17, AC-10, AC-16 | Major | Precedence puts "repeated" (3) before "page invalid" (4). So `page=-1&size=1&size=2` reports `size`, which sits uneasily with FR-17 ("when both are invalid, report `page`"), and the spec does not say whether a repeated parameter counts as "invalid" for FR-17. Also no AC/EC covers repeated parameters together with an invalid value, or with an unknown technician (404 first per FR-16, but only invalid values are tested in AC-15). State the rule once and add an AC for each combination. | reviewer-agent (requirements) | The rule is stated once in the Section 7 precedence: `page` (repeated or invalid) is checked before `size` (repeated or invalid); a repeated parameter counts as invalid (FR-12, FR-17). Added AC-26 (repeated plus invalid), AC-27 (unknown technician plus repeated), EC-23 and EC-24. The BA tie-break itself still awaits the owner (RV-14). | Resolved |
| RV-22 | FR-18, AC-18, EC-16 | Major | AC-18 needs two jobs of one technician with the same `startTime`. Feature 1 booking rejects them (buffered interval `[start, end + 45 min)`, DEP-1), and FR-20 requires seed jobs to obey that rule, so the case cannot be set up through the API or the seed data. Say how the precondition is created (for example direct insertion into the data store in a test, not allowed to change booking rules) or drop the AC and EC and keep the tie-break as untested. | reviewer-agent (requirements) | AC-18 now states the precondition: the test inserts the two jobs directly into the in-memory job store, bypassing the booking service, and cleans up. Booking rules are not changed. | Resolved |
| RV-23 | EC-20, FR-21, Section 11 | Major | EC-20 (a later page fails) has no FR and no AC. The traceability matrix maps it to FR-21 and AC-21/22, but neither tests a failure. Add a requirement and an AC (including the case where page 0 itself fails), and cite the existing "failed jobs load" state by name instead of "its existing error state". Depends on the decision in RV-24. | reviewer-agent (requirements) | Added FR-25, AC-31 (later page fails), AC-32 (page 0 fails), EC-26; EC-20 and the matrix updated. The existing state is not named because the code has none (RV-32): FR-25 names the message and where it is shown. | Resolved |
| RV-24 | Q-1 / RV-16 | Question | Decision for the owner: when a later page request fails, (A, proposed) show the existing failed-load state and no jobs, or (B) show the pages already loaded with a visible "incomplete" notice. A hides work behind an error; B needs a new UI element and is a larger scope than A-10 ("minimal"). Recommendation: A. | reviewer-agent (requirements) | Owner chose option A on 2026-12-13 (recorded by the product session). Applied in FR-25, A-16, EC-20 and Q-1. | Resolved |
| RV-25 | A-14, FR-12, FR-17, RV-14, RV-15 | Major | Status fields say "Confirmed" for A-14, FR-12 and FR-17, while RV-14 and RV-15 (the same two points) are Open and the A-14 row itself says the extension to `size` is a BA inference. The owner's "yes" covered Q14 as written (only `page`). Set those statuses to reflect "pending confirmation" until the owner answers, and merge RV-15 into RV-14 (duplicate). | reviewer-agent (requirements) | A-14, FR-12 and FR-17 are now `Proposed` (pending confirmation); RV-15 is merged into RV-14, which stays Open for the owner. | Resolved |
| RV-26 | FR-10, AC-9, EC-7 | Question | "whole number" leaves forms open: `+1`, `007`, `-0`, ` 1` (spaces), `1e2`. Owner or BA to decide which are accepted; proposed default: accept an optional `-` and digits only (so `007` is 7 and `+1` is rejected), and add the chosen cases to AC-9. | reviewer-agent (requirements) | Owner option A, 2026-12-13: optional `-` then digits only. `+1`, spaces and `1e2` are 400; `007` is 7; `-0` is 0 (so `page=-0` is 200 and `size=-0` is 400). Applied in FR-10, A-17, the glossary, AC-9, new AC-28, EC-7 and EC-22. | Resolved |
| RV-27 | AC-7, AC-13, A-13 vs FR-20 | Minor | AC-7 says "any technician" gets 1 item for `size=1`, which is false for a technician with no jobs. Name the seeded technician. AC-13 also does not name which seeded technician has no jobs (or that one exists). A-13 (and Q13) say "at least 3 pages" while FR-20 says exactly 45; the narrowing is reasonable, but say in A-13 that the owner's default was narrowed for determinism. | reviewer-agent (requirements) | AC-1, AC-7 and AC-9 name technician 2 (45 jobs); AC-13 and AC-20 name technician 3 (no jobs); A-13 states the narrowing from "at least 3 pages" to exactly 45. | Resolved |
| RV-28 | FR-22, FR-23, EC-17, FR-5 | Minor | FR-22 says "in the same positions" but AC-22 checks only "the same jobs". FR-23 is verified only indirectly by AC-23 (suite passes), and EC-17 has no AC. FR-5 and the Glossary do not say whether `totalItems` counts jobs of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED`); state it, since Feature 3 added statuses. | reviewer-agent (requirements) | FR-22 now defines "same positions" and AC-22 checks order and times; new AC-29 verifies FR-23 directly, including EC-17; FR-5 and the glossary state that `totalItems` counts every status, with new AC-30 and EC-25. | Resolved |
| RV-29 | NFR-5, Section 13 | Minor | NFR-5 (full Spring context, no port 8080) is a test-design instruction, not a product requirement. Move it to the plan or the test guidance. The change log date cell reads "not recorded by BA (orchestrator to add)" and needs a date. | reviewer-agent (requirements) | NFR-5 withdrawn (ID kept); the test guidance moves to the work plan. Change log dates set. | Resolved |
| RV-31 | A-13, FR-20 | n/a | Placement of the 45 seeded jobs on technician 2 (Priya Nair, who already has job 3) with the 44 added jobs on dates after startup, chosen by the BA to keep jobs 1 to 3 and technician 3 unchanged and to keep "today" free for the MCP brief (RV-18). The alternative is technician 3, but then no seeded technician has zero jobs for AC-13. Please confirm. | BA-agent | v0.3: owner confirmed on 2026-12-13 (recorded by the product session): the 45 seed jobs go on technician 2. A-13 and FR-20 are Confirmed. | Resolved |
| RV-32 | FR-25, A-16, RV-23 | n/a | The calendar has no existing failed-jobs-load state: `loadJobs()` subscribes with no error handler, so a failed request shows nothing today. Option A "show the existing failed-load state" therefore needs a small new behaviour. FR-25 specifies the smallest form: no jobs, and the text "Could not load jobs." in the existing `errorMessage` line. Please confirm the text and the use of that line. | BA-agent | v0.3: owner confirmed the text "Could not load jobs." in the existing `errorMessage` line on 2026-12-13 (recorded by the product session). FR-25 and A-16 are Confirmed. | Resolved |
| RV-30 | Whole spec (checks that passed) | n/a | Checked and found acceptable: every FR is a single "shall" and maps to a story and at least one AC (FR-1 to FR-24, with the gaps above); no banned vague wording found in FR/AC apart from RV-19 and RV-28; boundaries `size` 0/1/100/101 and `page` -1/0/beyond-last are covered; unknown-technician precedence is fixed (FR-16); no conflict with `api-error-contract.md` shape, the Feature 1 buffer decision (DEP-1) or the no-database rule; Out of scope names the next tempting features (paging `GET /api/technicians`, `GET /api/jobs`, sorting, cursors, UI controls); metrics have targets and are separated from outcome KPIs; the question file's Q1-Q14 defaults match A-1 to A-13. Mechanical lint: the product session reported "24 FR, 24 AC, OK"; the reviewer did not run it (no shell) and does not count it as a reviewer check. | reviewer-agent (requirements) | | Resolved |
| RV-33 | v0.2 re-check: RV-17 to RV-29 resolutions | n/a | Read each resolution against the spec text and found it present: RV-17 (Out of scope, Section 1, DEP-6, R-1, R-5, D-5, A-18, DoD all say the MCP client is untouched and breaks); RV-18 (FR-20 technician 2, after-startup dates, jobs 1 to 3 and technician 3 unchanged; R-3 names the search method); RV-19 (AC-3 fixed values); RV-20 (EC-21, AC-25); RV-21 (Section 7 precedence, FR-12, FR-17, AC-26, AC-27, EC-23, EC-24); RV-22 (AC-18 direct store insertion and cleanup); RV-23 (FR-25, AC-31, AC-32, EC-20, EC-26); RV-24 (FR-25, A-16, Q-1); RV-25 (A-14, FR-12, FR-17 are Proposed; RV-15 merged); RV-26 (FR-10, A-17, glossary, AC-9, AC-28, EC-22 agree: `-0` is 0, `size=-0` is 400); RV-27 (AC-1, AC-7, AC-9 name technician 2; AC-13, AC-20 name technician 3; A-13 states the narrowing); RV-28 (FR-22 and AC-22, AC-29, AC-30, EC-25, FR-5 and glossary); RV-29 (NFR-5 withdrawn, change log dated). RV-14, RV-31 and RV-32 correctly stay Open for the owner. | reviewer-agent (requirements) | | Resolved |
| RV-34 | v0.2 re-check: FR-23/FR-24 edit and matrix integrity | n/a | The spot between FR-23 and FR-24 reads correctly: FR-23 and FR-24 are separate complete rows with 5 cells each. FR-1 to FR-25 are all present once. AC-1 to AC-32 and EC-1 to EC-26 are all present once. Every FR appears in the Section 11 matrix, and every AC appears there too. Every EC is in the matrix except EC-18, which is deliberately untested (R-2). Every AC "Verifies" cell and every EC "Verifies" cell points to an existing FR or AC. Section 12 (this log) kept the 7-column header. Lint figures (25 FR, 32 AC, OK) match my count; the reviewer did not run lint. RV-30 still quotes the old "24 FR, 24 AC" figure: that is history, not an error. | reviewer-agent (requirements) | | Resolved |
| RV-35 | DoD, AC-23, FR-24, R-3, FR-20 | Major | The seed change (45 jobs for technician 2) can break existing backend tests that count technician 2's jobs or assume the next job id is 4 (R-3 names this risk). But the DoD says "all other existing backend and frontend tests pass unchanged" and AC-23 runs the suites "with only the FR-24 tests changed". No rule says what happens when the search in R-3 finds a seed-dependent test outside the FR-24 list: the spec would be unsatisfiable, or the Developer would edit tests silently. State the rule, for example: such a test may be updated only to the new seed values, is added to the FR-24 list or to a named list, and is reported in `decisions.md`. Resolve by changing the DoD, FR-24 and AC-23 to match. | reviewer-agent (requirements) | v0.3: new FR-26 (separate from FR-24) allows a narrow expectation edit, caused only by the seed change, for an existing test that depends on technician 2's job count or next job id 4; it must be listed by file and method in the plan, with no other test change. New AC-34 is the mechanical check (diff of test files against the FR-24 and FR-26 lists; modified lines only change count, total or id literals; plan lists every method the R-3 search found). DoD, AC-23, M-2, R-3, EC-28 and the matrix updated. FR-26 is Proposed until a human approves it. | Resolved |
| RV-36 | M-3 vs AC-26, AC-28 | Minor | M-3 targets "AC-6 to AC-10, AC-14, AC-15" for rejection coverage, but AC-26, AC-27 and AC-28 also assert 400 or 404 rejections and AC-16 asserts a 400. Extend M-3 to name them, or define it as every AC that asserts a 400 or 404. | reviewer-agent (requirements) | v0.3: M-3 is defined as every AC that asserts a 400 or 404 and names AC-6 to AC-10, AC-14 to AC-16, AC-26 to AC-29. | Resolved |
| RV-37 | FR-25, AC-31, AC-32 | Minor | FR-25 says when the failed-load message appears but not when it goes away. After a failed load the user can pick another technician or reload; whether the message and the old jobs are cleared on the next request is untested, so a stale message can stay on screen. Add one sentence to FR-25 (the message is cleared at the start of each new load) and an AC, or state that the existing `errorMessage` behaviour already does this. Not a block if RV-32 is answered first. | reviewer-agent (requirements) | v0.3: FR-25 now says the message stays until the next successful load, which clears it. New AC-33 and EC-27. | Resolved |
| RV-38 | AC-3 | Minor | AC-3 ends with "and any other field the `Job` model has". That part cannot be checked as written. Name the fields of `Job` as they are today (or say the test compares against the fields of the existing `Job` class), so the criterion is pass/fail. | reviewer-agent (requirements) | v0.3: AC-3 names the six fields of `Job.java` as they are today: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`. | Resolved |
| RV-39 | Section 3, Section 11 | Minor | Cosmetic: DEP-6 is listed before DEP-5, and the matrix lists FR-25 before FR-22. No content is lost; reorder if convenient. | reviewer-agent (requirements) | v0.3: DEP-5 now precedes DEP-6; the matrix lists FR-22 before FR-25. | Resolved |
| RV-40 | FR-26, R-3, FR-20, AC-34(b) | Major | FR-26 permits only an edit of "a changed expected count, total or id value" for tests that depend on technician 2's job count or next job id 4. The seed also adds 44 jobs on future dates (FR-20 says only "after the startup date", no upper bound or range). An existing test that books or lists technician 2 on a future date, or reads the Feature 1 availability calendar for her, can now get a 409 or different slots. That is not a count or id literal, so FR-26 and AC-34(b) forbid the fix and the DoD cannot be met. Also, R-3 searches for "job counts and sizes of job lists" and "ids of 4 or higher" for any technician, while FR-26 names only technician 2's count and id 4 (a global total of jobs, or a created id of 4 becoming 48, is not clearly covered). Resolve by (a) fixing the date range of the 44 jobs in FR-20 (name the first and last date) and stating that existing tests use no date in it, or by widening FR-26 to the cases the R-3 search can find; and (b) making FR-26 and R-3 use the same wording. | reviewer-agent (requirements) | | Open |
| RV-41 | DoD, FR-24, AC-23, AC-34(a) | Major | AC-34 compares changed files over `frontend/src` and `backend/src/test` with the FR-24 and FR-26 lists, and (a) requires every modified existing test file to be listed. FR-24 names only backend tests. The calendar change (FR-21, FR-25) will change `technician.service.ts` and `technician-calendar.component.ts`, and existing frontend specs that stub the bare array will need edits, while the DoD says all other frontend tests pass unchanged. Also, adding new test methods (AC-21, AC-31 to AC-33) normally goes into the existing calendar and service spec files, and adding a helper to `Feature3HttpSupport` modifies an existing file, so (a) would fail on a correct build. Resolve by naming the frontend specs in FR-24 (or a frontend list), and by saying that (a) applies to modified or deleted existing test methods, not to files that only gain new methods. | reviewer-agent (requirements) | | Open |
| RV-42 | AC-34 | Minor | "the commit before the feature" is not identified, so the diff cannot be run as written. Name the base (for example the commit recorded in `decisions.md`, or the parent of the first Feature 6 commit). Also clause (c) checks the plan against the "R-3 search", which is a method and not a fixed list; say the plan records the search commands and their result so a tester can repeat them. State what happens to a test that is in both the FR-24 and FR-26 lists. | reviewer-agent (requirements) | | Open |
| RV-43 | FR-26 | Minor | FR-26 is a Must but its status is "Proposed (RV-35)", while the DoD, AC-23, AC-34 and M-2 already depend on it. It is also written as "shall allow" plus "shall be listed": a permission and a process rule, not system behaviour, and two obligations in one row. Split or reword to one testable obligation (for example "each existing test edited because of the seed change shall be listed in the plan by file and method, and its edit shall change only an expected count, total or id literal"). A human must approve FR-26 before the spec is accepted; this is the open decision. | reviewer-agent (requirements) | | Open |
| RV-44 | RV-14, RV-31, RV-32, A-13, A-14, A-16 | Minor | The owner answers are recorded as "the owner" with the date and "recorded by the product session". The working agreement asks for the owner's name (Rajagopal Aeruva) and a note that the assistant recorded it on the owner's instruction. Add the name, or confirm the product session's wording is accepted. | reviewer-agent (requirements) | | Open |
| RV-45 | v0.3 re-check: RV-35 to RV-39, owner answers, new rows | n/a | Read against the text and found present: RV-35 (FR-26, AC-34, EC-28, DoD, AC-23, M-2, R-3, matrix row FR-26), but with the gaps in RV-40 and RV-41; RV-36 (M-3 names AC-6 to AC-10, AC-14 to AC-16, AC-26 to AC-29); RV-37 (FR-25 "stays shown until the next successful load", AC-33, EC-27); RV-38 (AC-3 names the six `Job` fields); RV-39 (DEP-5 before DEP-6, FR-22 before FR-25 in the matrix). Owner answers: RV-14 is in A-14, FR-12, FR-17 (all Confirmed, with date); RV-31 in A-13 and FR-20 (Confirmed); RV-32 in A-16 and FR-25 (Confirmed, text "Could not load jobs."). AC-33 is testable (test double, message gone, jobs shown) and consistent with FR-25 and A-16. EC-27 matches AC-33. FR-1 to FR-26, AC-1 to AC-34 and EC-1 to EC-28 are each present once; every FR and AC is in the matrix, every EC except EC-18 (deliberately untested, R-2); every Verifies cell points to an existing ID. Section 12 keeps the 7-column header. Not checked: lint (the reviewer has no shell; the product session reports 26 FR / 34 AC OK, and my count of rows gives the same figures). | reviewer-agent (requirements) | | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | | | |
| Reviewer | | | |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | Date not recorded at the time | BA-agent | First draft from the intent and the owner's acceptance of the recommended defaults for Q1 to Q14. |
| 0.2 | 2026-12-13 | BA-agent | Resolved RV-15 to RV-29 (RV-14 stays open). Owner decisions: MCP client out of scope (RV-17; DEP-6, R-5, D-5, A-18); calendar failure option A (RV-24; FR-25, AC-31, AC-32, EC-20, EC-26, A-16); integer form (RV-26; FR-10, AC-28, A-17). Seed placed on technician 2 (FR-20, AC-20, A-13). AC-3 and AC-22 made pass/fail; AC-18 precondition stated; precedence rule restated (FR-12, FR-17, AC-26, AC-27); added AC-25 to AC-32, EC-21 to EC-26; `totalItems` counts every status; NFR-5 withdrawn; A-14, FR-12, FR-17 set to Proposed. New review items RV-31, RV-32. |
| 0.3 | 2026-12-13 | BA-agent | Resolved RV-35 to RV-39. Added FR-26 (narrow seed-caused test edits, listed in the plan), AC-33, AC-34, EC-27, EC-28; FR-25 says the message clears on the next successful load; AC-3 lists the six `Job` fields; M-2 and M-3 extended; DoD, AC-23 and R-3 updated; DEP and matrix order fixed. Recorded owner answers of 2026-12-13 (product session): RV-31 (technician 2), RV-32 (text and line), RV-14 (repeated `size` is 400, `page` before `size`); A-13, A-14, A-16, FR-12, FR-17, FR-20 set to Confirmed; RV-14, RV-31, RV-32 Resolved. FR-26 is Proposed pending human approval. Lint not run (no shell). |

## Artifacts this feature touches
Filled in later by the developer and tester agents.
