# Feature 6 — Technician Jobs Paging

| Field | Value |
|---|---|
| **Status** | In Review |
| **Version** | 0.1 |
| **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
| **Depends on** | Feature 1 decisions log: *Decision: buffered interval detection* (a job occupies `[start, end + 45 min)`; read-only here, not changed); `api-error-contract.md` (every 4xx carries an `ApiError` body); `stack-conventions.md` (in-memory data only). |
| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, and updating the existing tests that pin the bare list. |
| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules. |
| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes, all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. |

## 1. Business context
`GET /api/technicians/{id}/jobs` returns every job of a technician as a bare list. The response grows without limit as jobs accumulate. Feature 6 bounds the response by paging it and adds totals so a caller can tell how many jobs exist.

Personas: **API consumer** (the Angular calendar and any other client of the API); **dispatcher** (sees a technician's jobs in the calendar); **tester** (needs deterministic paging data).

The change is deliberately breaking: the response changes from a JSON array to a JSON object. The only known consumer, the Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`), is changed in this feature so it keeps working.

## 2. Glossary, assumptions and constraints

| Term | Meaning |
|---|---|
| Page | A slice of a technician's jobs, `size` jobs long, selected by zero-based index `page`. |
| Paged response | The JSON object `{ "items": [...], "page": n, "size": n, "totalItems": n, "totalPages": n }`. |
| totalItems | Number of jobs the technician has in total, independent of `page` and `size`. |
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
| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). | Confirmed |
| A-14 | Unknown query parameters are ignored; a repeated `page` or `size` is rejected with 400 (Q14; the same rule is applied to `size`, which Q14 does not name). | Confirmed (the extension to `size` is a BA inference, see RV-15) |
| A-15 | No response-time target is set for in-memory data. | Confirmed |

Constraints: Java 17 / Spring Boot 3, Angular, in-memory mock data only, no database (`AGENTS.md`). Errors use `ApiError` through the shared handler (`api-error-contract.md`). Package-by-layer and constructor injection as in `stack-conventions.md`.

## 3. Dependencies

| ID | Upstream artifact | What this feature relies on | What this feature must not change |
|---|---|---|---|
| DEP-1 | `feature-001/decisions.md`, *Decision: buffered interval detection* | Jobs already stored for a technician are the population being paged. | The buffered interval `[start, end + 45 min)`, `TRAVEL_BUFFER_MINUTES = 45`, the 409 / `ApiError` booking contract and the no-persistence-on-rejection rule. Seed jobs added here must obey them. |
| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md` | Every 4xx has an `ApiError` body `{ "message": "..." }`; request-level 400 mapping lives in the shared handler. | The shape of `ApiError`; messages name the parameter and contain no exception class names or stack traces. |
| DEP-3 | Current `GET /api/technicians/{id}/jobs` (`TechnicianController`) | 404 with `ApiError` "No technician with id {id}" for an unknown technician. | That 404 status and message. |
| DEP-4 | `feature-002` and `feature-003` decisions and tests that read this endpoint | Existing tests (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, users of `listing()`) read the bare list. | Their intent. They change only to read `items`. |
| DEP-5 | `stack-conventions.md` and `AGENTS.md` | No database; mock data seeded at startup. | The in-memory approach. |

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
| FR-5 | The system shall return at most `size` jobs in `items`, and `totalItems` shall equal the technician's total number of jobs regardless of `page` and `size`. | US-1 | Must | Confirmed |
| FR-6 | The system shall set `totalPages` to `ceil(totalItems / size)`, and to 0 when `totalItems` is 0. | US-1 | Must | Confirmed |
| FR-7 | The system shall reject `size` greater than 100 with status 400 and an `ApiError`, and shall not clamp it. | US-2 | Must | Confirmed |
| FR-8 | The system shall reject `size` less than 1 (including 0 and negative values) with status 400 and an `ApiError`. | US-2 | Must | Confirmed |
| FR-9 | The system shall reject a negative `page` with status 400 and an `ApiError`. | US-2 | Must | Confirmed |
| FR-10 | The system shall reject a `page` or `size` value that is not a whole number in the range of a 32-bit signed integer (for example `abc`, `1.5`, an empty value, or `99999999999`) with status 400 and an `ApiError`. | US-2 | Must | Confirmed |
| FR-11 | The system shall name the offending parameter (`page` or `size`) in the `message` of every paging 400 response, without exception class names, stack traces or package names. | US-2 | Must | Confirmed |
| FR-12 | The system shall reject a request that carries `page` more than once, or `size` more than once, with status 400 and an `ApiError` naming the repeated parameter. | US-2 | Must | Confirmed |
| FR-13 | The system shall ignore query parameters other than `page` and `size`. | US-2 | Should | Confirmed |
| FR-14 | The system shall answer a `page` beyond the last page with status 200, an empty `items` list and the true `totalItems`, `totalPages`, `page` and `size`. | US-1 | Must | Confirmed |
| FR-15 | The system shall answer an existing technician with no jobs with status 200, an empty `items` list, `totalItems=0` and `totalPages=0`. | US-1 | Must | Confirmed |
| FR-16 | The system shall answer an unknown technician id with status 404 and the `ApiError` message "No technician with id {id}", before any `page` or `size` validation, so an unknown technician with invalid paging parameters returns 404. | US-2 | Must | Confirmed |
| FR-17 | The system shall, when both `page` and `size` are invalid, report `page` in the error message (`page` is validated first). | US-2 | Should | Confirmed (BA-chosen tie-break, see RV-14) |
| FR-18 | The system shall order `items` across all pages by `startTime` ascending, then job `id` ascending. | US-3 | Must | Confirmed |
| FR-19 | The system shall make no change to stored data on any request to this endpoint, including rejected ones. | US-2 | Must | Confirmed |
| FR-20 | The system shall seed enough jobs for at least one technician that `totalItems` is exactly 45 (3 pages at the default size; the exact count makes the page assertions deterministic), with every seeded job obeying the Feature 1 buffered-interval rule, and shall record that technician's id in `feature-006/decisions.md`. | US-5 | Must | Confirmed |
| FR-21 | The calendar shall request the pages of a technician's jobs with `size=100`, starting at page 0 and continuing until `totalPages` pages are read, and shall display the jobs of all pages. | US-4 | Must | Confirmed |
| FR-22 | The calendar shall display the same jobs, in the same positions, as before this feature for a technician whose jobs fit on one page. | US-4 | Must | Confirmed |
| FR-23 | The system shall leave the behaviour of `GET /api/technicians`, `GET /api/technicians/{id}`, and all job and parts endpoints unchanged. | US-1 | Must | Confirmed |
| FR-24 | The existing tests that read the bare list (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test` and users of `listing()`) shall be updated to read `items`, with their assertions otherwise unchanged in intent. | US-1 | Must | Confirmed |

## 6. Acceptance criteria

| ID | Given / When / Then | Verifies | Priority |
|---|---|---|---|
| AC-1 | Given the seeded technician with 45 jobs (FR-20), when `GET .../jobs` is sent with no parameters, then the status is 200, the body is a JSON object (not an array) with the keys `items`, `page`, `size`, `totalItems`, `totalPages`. | FR-1 | Must |
| AC-2 | Given the same technician, when the request is sent with no parameters, then `page=0`, `size=20`, `items` has 20 entries, `totalItems=45`, `totalPages=3`. | FR-3, FR-4, FR-5, FR-6 | Must |
| AC-3 | Given a job returned in `items`, when it is compared with the same job read before this feature, then its fields and values are identical. | FR-2 | Must |
| AC-4 | Given 45 jobs, when `page=2&size=20` is sent, then `items` has 5 entries, `page=2`, `totalItems=45`, `totalPages=3`. | FR-3, FR-5, FR-6 | Must |
| AC-5 | Given 45 jobs, when `page=0&size=100` is sent, then `items` has 45 entries, `size=100`, `totalPages=1`. | FR-5, FR-6 | Must |
| AC-6 | Given 45 jobs, when `size=100` is sent, then the status is 200. When `size=101` is sent, then the status is 400, the body is an `ApiError` whose `message` contains `size`, and `items` is absent. | FR-7, FR-11 | Must |
| AC-7 | Given any technician, when `size=1` is sent, then the status is 200 and `items` has 1 entry. When `size=0` is sent, then the status is 400 and the `message` contains `size`. When `size=-1` is sent, then the status is 400. | FR-8, FR-11 | Must |
| AC-8 | Given any technician, when `page=0` is sent, then the status is 200. When `page=-1` is sent, then the status is 400 and the `message` contains `page`. | FR-9, FR-11 | Must |
| AC-9 | Given any technician, when `page=abc`, `size=abc`, `page=1.5`, `size=`, or `page=99999999999` is sent, then each request returns 400 with an `ApiError` whose `message` names the offending parameter and contains no `Exception`, `java.` or `org.` text. | FR-10, FR-11 | Must |
| AC-10 | Given 45 jobs, when `?page=0&page=1` is sent, then the status is 400 and the `message` contains `page`. When `?size=10&size=20` is sent, then the status is 400 and the `message` contains `size`. | FR-12 | Must |
| AC-11 | Given 45 jobs, when `?foo=bar` is sent, then the response is identical to the response with no parameters. | FR-13 | Should |
| AC-12 | Given 45 jobs and 3 pages at size 20, when `page=99` is sent, then the status is 200, `items` is empty, `page=99`, `totalItems=45`, `totalPages=3`. | FR-14 | Must |
| AC-13 | Given a technician with no jobs, when `GET .../jobs` is sent with no parameters, then the status is 200, `items` is empty, `totalItems=0`, `totalPages=0`. | FR-15 | Must |
| AC-14 | Given technician id 999999 does not exist, when `GET /api/technicians/999999/jobs` is sent, then the status is 404 and the `message` is "No technician with id 999999". | FR-16 | Must |
| AC-15 | Given technician id 999999 does not exist, when `?page=-1&size=0` is sent, then the status is 404 and the `message` is "No technician with id 999999". | FR-16 | Must |
| AC-16 | Given any existing technician, when `?page=-1&size=0` is sent, then the status is 400 and the `message` names `page`. | FR-17 | Should |
| AC-17 | Given 45 jobs, when pages 0, 1 and 2 are read at size 20 and the `items` are concatenated, then the 45 job ids are all distinct, and the sequence is ordered by `startTime` ascending with ties in `id` ascending. | FR-5, FR-18 | Must |
| AC-18 | Given two jobs of the same technician with the same `startTime` and ids a < b, when the jobs are listed, then job a appears before job b. | FR-18 | Must |
| AC-19 | Given a snapshot of all jobs before the request, when any request (valid or rejected) is sent to this endpoint, then the snapshot after the request is identical. | FR-19 | Must |
| AC-20 | Given the seed data at startup, when the seeded technician is read, then `totalItems` is exactly 45, and no two of that technician's jobs violate the Feature 1 buffered-interval rule (`[start, end + 45 min)`). | FR-20 | Must |
| AC-21 | Given a technician whose jobs span 2 pages at size 100 (test double), when the calendar loads, then it requests `page=0&size=100` and `page=1&size=100`, makes no further request, and displays the jobs of both pages. | FR-21 | Must |
| AC-22 | Given a technician whose jobs fit on one page, when the calendar loads, then it makes exactly one request and displays the same jobs as before this feature. | FR-21, FR-22 | Must |
| AC-23 | Given the existing backend and frontend suites with only the FR-24 tests changed, when they run, then all tests pass. | FR-23, FR-24 | Must |
| AC-24 | Given the listed old tests, when they are read after the change, then each reads the jobs from `items` and no listed test still expects a bare array. | FR-24 | Must |

## 7. Edge cases and error handling

Error precedence for this endpoint, first match wins: (1) a path `id` that is not a number: 400 through the existing shared handler; (2) unknown technician: 404; (3) repeated `page` or `size`: 400; (4) `page` invalid; (5) `size` invalid; (6) success. All rejections leave data unchanged.

| ID | Scenario | Expected outcome | Verifies |
|---|---|---|---|
| EC-1 | `page=0&size=20` with exactly 20 jobs | 200, 20 items, `totalPages=1`. | AC-2, FR-6 |
| EC-2 | Exactly 21 jobs, `size=20` | `totalPages=2`; page 1 has 1 item. | FR-6, AC-4 |
| EC-3 | `size=100` boundary | Accepted. | AC-6 |
| EC-4 | `size=101` just beyond | 400, not clamped. | AC-6 |
| EC-5 | `size=0` and `size=-1` | 400 naming `size`. | AC-7 |
| EC-6 | `page=-1` | 400 naming `page`. | AC-8 |
| EC-7 | `page=abc`, `page=1.5`, `page=` (empty), `size=abc`, `size=` | 400 naming the parameter. | AC-9 |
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
| EC-18 | Concurrent job creation while a caller reads pages | Each response is internally consistent for the data at the time of that request; consistency across pages is not guaranteed. This feature adds no locking. | FR-5 (see R-2) |
| EC-19 | Rejected request | No state change. | AC-19 |
| EC-20 | Calendar request for a later page fails (HTTP error) | The calendar shows its existing error state used for a failed jobs load; it does not show a partial list as if complete. | FR-21 (see Q-1) |

## 8. Non-functional requirements

| ID | Requirement | ISO 25010 | How verified |
|---|---|---|---|
| NFR-1 | The system shall return at most 100 jobs in any single 200 response from this endpoint. | Performance efficiency | AC-5, AC-6 |
| NFR-2 | The system shall return every 400 and 404 from this endpoint with an `ApiError` body (`{ "message": "..." }`) and never Spring's default error body. | Reliability / Compatibility | AC-6 to AC-10, AC-14; full-context HTTP tests |
| NFR-3 | The system shall be deterministic: the same request on unchanged data returns the same body. | Reliability | AC-17, AC-18 |
| NFR-4 | The system shall introduce no database or external service. | Maintainability | Code review against `stack-conventions.md` |
| NFR-5 | The new HTTP tests shall use the full Spring context and shall not use port 8080. | Testability | Test configuration review |

## 9. Success metrics

Delivery and quality metrics (measurable in this build):

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must AC pass rate | Must AC passing / Must AC total | 100% | Test run output |
| M-2 | Existing tests unchanged in intent | Failing existing tests other than FR-24 tests | 0 | Full backend and frontend suite |
| M-3 | Rejection contract coverage | Paging rejection cases with a test asserting status and `ApiError` message | 100% of AC-6 to AC-10, AC-14, AC-15 | Test list vs spec |
| M-4 | Max response size | Largest `items.length` in any 200 response | 100 or fewer | AC-5, AC-6 |

Outcome KPIs (not measurable in the mock build): lower payload size per request for technicians with many jobs; fewer client errors from oversize responses.

## 10. Risks and open questions

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | Breaking response shape breaks a consumer not listed here. | A client fails to parse the response. | The repo has one known consumer (the calendar); FR-21, FR-24 and AC-23 cover it. A full-text search for other readers is part of the Developer's gate. |
| R-2 | Data changes between page requests, so a caller can see a job twice or miss one. | Minor inconsistency across pages. | Accepted for this feature (EC-18); cursor paging is out of scope. |
| R-3 | Seed data change breaks earlier tests that count jobs per technician. | Existing tests fail. | AC-23 requires a full-suite run; the seeded technician is recorded (FR-20) so tests can avoid or account for it. |
| R-4 | The calendar loop makes many requests for a technician with very many jobs. | Slow calendar load. | Size 100 per request; accepted for in-memory mock data. |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 | How should the calendar behave when a later page request fails (EC-20)? | Use the existing failed-load behaviour; show no partial list as complete. | Owner | Open |
| Q1 to Q14 | The 14 questions in `planning/requirements-questions.md` | Recommended option of each | Owner | Resolved: the owner replied "yes" (take all recommended defaults); recorded as A-1 to A-14 (see RV-1 to RV-14). |

Deferred decisions:

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | Next/previous page controls in the calendar | Not needed: the calendar loads all pages. | A technician's job list is shown as a table. | New feature with its own spec. |
| D-2 | `sort` and filter parameters | Out of scope (Q9). | A caller needs another order. | New feature. |
| D-3 | Paging for `GET /api/technicians` | Out of scope. | The technician list grows. | New feature reusing the paged shape. |
| D-4 | Cursor-based paging | Out of scope. | Consistency across pages matters (R-2). | New ADR and feature. |

## 11. Traceability matrix

| US | FR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1 | AC-1 | pending | pending |
| US-1 | FR-2 | AC-3 | pending | pending |
| US-1 | FR-3, FR-4 | AC-2, AC-4, EC-1 | pending | pending |
| US-1 | FR-5, FR-6 | AC-2, AC-4, AC-5, AC-17, EC-1, EC-2 | pending | pending |
| US-1 | FR-14 | AC-12, EC-9 | pending | pending |
| US-1 | FR-15 | AC-13, EC-10 | pending | pending |
| US-1 | FR-23 | AC-23, EC-17 | pending | pending |
| US-1 | FR-24 | AC-23, AC-24 | pending | pending |
| US-2 | FR-7 | AC-6, EC-3, EC-4 | pending | pending |
| US-2 | FR-8 | AC-7, EC-5 | pending | pending |
| US-2 | FR-9 | AC-8, EC-6 | pending | pending |
| US-2 | FR-10 | AC-9, EC-7, EC-8 | pending | pending |
| US-2 | FR-11 | AC-6, AC-7, AC-8, AC-9 | pending | pending |
| US-2 | FR-12 | AC-10, EC-14 | pending | pending |
| US-2 | FR-13 | AC-11, EC-15 | pending | pending |
| US-2 | FR-16 | AC-14, AC-15, EC-11, EC-12 | pending | pending |
| US-2 | FR-17 | AC-16, EC-13 | pending | pending |
| US-2 | FR-19 | AC-19, EC-19 | pending | pending |
| US-3 | FR-18 | AC-17, AC-18, EC-16 | pending | pending |
| US-4 | FR-21 | AC-21, AC-22, EC-20 | pending | pending |
| US-4 | FR-22 | AC-22 | pending | pending |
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
| RV-14 | Q14 / A-14, FR-17 | n/a | Other parameters. The owner's default names only `page`; the BA also applied the repeated-parameter rule to `size`, and chose `page`-first as the tie-break when both are invalid (Q8 left it open). Please confirm. | BA-agent | Pending human confirmation. | Open |
| RV-15 | A-14 | n/a | Extension of the repeated-parameter rule to `size`. | BA-agent | Pending human confirmation. | Open |
| RV-16 | Q-1 / EC-20 | n/a | Calendar behaviour when a later page fails. | BA-agent | Pending human decision. | Open |
| RV-17 | Section 1, R-1, DEP-4, FR-23, FR-24, Out of scope | Blocker | The claim "the only known consumer is the Angular calendar" is wrong. The dispatcher MCP server under `tools/mcp-server` reads this endpoint as a bare list: `src/serviceforge_mcp/client.py` `technician_jobs` (GET `/api/technicians/{id}/jobs`, returns the parsed body as `list[dict]`) and `all_jobs` (`jobs.extend(...)` per technician); its fakes in `tests/test_logic.py` (lines 36-40) and `tests/smoke_stdio.py` (line 11) return arrays; `README.md` line 33 states it depends on this endpoint. After this feature the body is an object, so `all_jobs` would extend with dict keys and the availability check (which duplicates the 45-minute rule) would be wrong or fail. Nothing in scope, DEP, FR, AC or Out of scope covers it, and R-1 mitigates only by a later search. Resolve by deciding explicitly: (a) bring the MCP client, its tests and its README into scope with FR/AC (reads `items`, loops all pages at size 100, so no job is silently dropped), or (b) put it out of scope with an owner-recorded decision that it breaks until a named follow-up. Update Section 1, DEP-4, R-1 and the DoD to match. | reviewer-agent (requirements) | | Open |
| RV-18 | FR-20, R-3, AC-23 | Major | The seed change (45 jobs for one technician) is checked only against backend tests. `tools/mcp-server/README.md` line 33 lists the seeded jobs as 1, 2 and 3 and says the dispatch brief is under 2 KB (`server.py`, `dispatch_brief`, "today's open afternoon jobs"). Say which seeded technician receives the 45 jobs, whether they may fall on "today", and that the MCP brief limit and tests stay valid (or are in the scope decided in RV-17). Also name how earlier backend tests that count jobs per technician are found (R-3 gives no method). | reviewer-agent (requirements) | | Open |
| RV-19 | AC-3, FR-2 | Major | "when it is compared with the same job read before this feature" cannot be run after the change: there is no "before" response to read. Replace with fixed expected values for named seeded jobs (id, technicianId, customerName, status, startTime, endTime) so the criterion is pass/fail. | reviewer-agent (requirements) | | Open |
| RV-20 | Section 7 (EC list), FR-9, FR-14 | Major | Missing upper boundary for `page`: `page=2147483647` with `size=100` is a valid 32-bit integer under FR-10 but `page * size` exceeds 32 bits. Add an EC and an AC: the expected result is 200 with empty `items` and true totals (FR-14), not 400 or 500. | reviewer-agent (requirements) | | Open |
| RV-21 | Section 7 precedence, FR-12, FR-17, AC-10, AC-16 | Major | Precedence puts "repeated" (3) before "page invalid" (4). So `page=-1&size=1&size=2` reports `size`, which sits uneasily with FR-17 ("when both are invalid, report `page`"), and the spec does not say whether a repeated parameter counts as "invalid" for FR-17. Also no AC/EC covers repeated parameters together with an invalid value, or with an unknown technician (404 first per FR-16, but only invalid values are tested in AC-15). State the rule once and add an AC for each combination. | reviewer-agent (requirements) | | Open |
| RV-22 | FR-18, AC-18, EC-16 | Major | AC-18 needs two jobs of one technician with the same `startTime`. Feature 1 booking rejects them (buffered interval `[start, end + 45 min)`, DEP-1), and FR-20 requires seed jobs to obey that rule, so the case cannot be set up through the API or the seed data. Say how the precondition is created (for example direct insertion into the data store in a test, not allowed to change booking rules) or drop the AC and EC and keep the tie-break as untested. | reviewer-agent (requirements) | | Open |
| RV-23 | EC-20, FR-21, Section 11 | Major | EC-20 (a later page fails) has no FR and no AC. The traceability matrix maps it to FR-21 and AC-21/22, but neither tests a failure. Add a requirement and an AC (including the case where page 0 itself fails), and cite the existing "failed jobs load" state by name instead of "its existing error state". Depends on the decision in RV-24. | reviewer-agent (requirements) | | Open |
| RV-24 | Q-1 / RV-16 | Question | Decision for the owner: when a later page request fails, (A, proposed) show the existing failed-load state and no jobs, or (B) show the pages already loaded with a visible "incomplete" notice. A hides work behind an error; B needs a new UI element and is a larger scope than A-10 ("minimal"). Recommendation: A. | reviewer-agent (requirements) | | Open |
| RV-25 | A-14, FR-12, FR-17, RV-14, RV-15 | Major | Status fields say "Confirmed" for A-14, FR-12 and FR-17, while RV-14 and RV-15 (the same two points) are Open and the A-14 row itself says the extension to `size` is a BA inference. The owner's "yes" covered Q14 as written (only `page`). Set those statuses to reflect "pending confirmation" until the owner answers, and merge RV-15 into RV-14 (duplicate). | reviewer-agent (requirements) | | Open |
| RV-26 | FR-10, AC-9, EC-7 | Question | "whole number" leaves forms open: `+1`, `007`, `-0`, ` 1` (spaces), `1e2`. Owner or BA to decide which are accepted; proposed default: accept an optional `-` and digits only (so `007` is 7 and `+1` is rejected), and add the chosen cases to AC-9. | reviewer-agent (requirements) | | Open |
| RV-27 | AC-7, AC-13, A-13 vs FR-20 | Minor | AC-7 says "any technician" gets 1 item for `size=1`, which is false for a technician with no jobs. Name the seeded technician. AC-13 also does not name which seeded technician has no jobs (or that one exists). A-13 (and Q13) say "at least 3 pages" while FR-20 says exactly 45; the narrowing is reasonable, but say in A-13 that the owner's default was narrowed for determinism. | reviewer-agent (requirements) | | Open |
| RV-28 | FR-22, FR-23, EC-17, FR-5 | Minor | FR-22 says "in the same positions" but AC-22 checks only "the same jobs". FR-23 is verified only indirectly by AC-23 (suite passes), and EC-17 has no AC. FR-5 and the Glossary do not say whether `totalItems` counts jobs of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED`); state it, since Feature 3 added statuses. | reviewer-agent (requirements) | | Open |
| RV-29 | NFR-5, Section 13 | Minor | NFR-5 (full Spring context, no port 8080) is a test-design instruction, not a product requirement. Move it to the plan or the test guidance. The change log date cell reads "not recorded by BA (orchestrator to add)" and needs a date. | reviewer-agent (requirements) | | Open |
| RV-30 | Whole spec (checks that passed) | n/a | Checked and found acceptable: every FR is a single "shall" and maps to a story and at least one AC (FR-1 to FR-24, with the gaps above); no banned vague wording found in FR/AC apart from RV-19 and RV-28; boundaries `size` 0/1/100/101 and `page` -1/0/beyond-last are covered; unknown-technician precedence is fixed (FR-16); no conflict with `api-error-contract.md` shape, the Feature 1 buffer decision (DEP-1) or the no-database rule; Out of scope names the next tempting features (paging `GET /api/technicians`, `GET /api/jobs`, sorting, cursors, UI controls); metrics have targets and are separated from outcome KPIs; the question file's Q1-Q14 defaults match A-1 to A-13. Mechanical lint: the product session reported "24 FR, 24 AC, OK"; the reviewer did not run it (no shell) and does not count it as a reviewer check. | reviewer-agent (requirements) | | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | | | |
| Reviewer | | | |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | not recorded by BA (orchestrator to add) | BA-agent | First draft from the intent and the owner's acceptance of the recommended defaults for Q1 to Q14. |

## Artifacts this feature touches
Filled in later by the developer and tester agents.
