<!-- discovery: discovery-003 -->
# Technical debt inventory

Refresh of baseline v2 for workflow discovery-003, branch final/discovery-003. Code was read at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894; tests ran at f584974dbd5f85eb0350369f5aecba803e41c682, where 352 backend tests, 46 frontend tests and 14 e2e tests passed [F-0330], [F-0332], [F-0333]. Each row is a fact cited as [F-nnnn] with the fact's own confidence. Items that described Angular, Java 17, Spring Boot 3.2.5, the missing frontend test runner or the 13-file backend suite are dropped; see "Resolved since baseline v2". Nothing was observed at run time beyond the validation results.

## Untested or unmeasured

| Item | Confidence | Fact |
|---|---|---|
| Coverage is not measured for backend, frontend or e2e: no coverage plugin in the pom and no coverage package in `package.json`; no figure is known | high | [F-0269], [F-0270] |
| What 27 of the 35 backend test files assert is Unknown (eight were read, most in part); this includes the Feature 3 and Feature 4 tests and `WrongContentTypeIsKnownGapTest` | low | [F-0290], [F-0315] |
| The e2e specs run only on Windows/PowerShell; the first six of 14 results are not in the recorded tail | high, medium | [F-0274], [F-0333] |
| No backend test or e2e file mentions CORS, so the CORS mapping is expected to be untested for every method | medium | [F-0227] |
| The NFR-3 response-time test asserts a 500 ms wall clock and may fail on a slow machine; not re-read in this run, not observed to fail | low | [F-0158] |

## Concurrency and data handling

| Item | Confidence | Fact |
|---|---|---|
| Feature 1 booking checks for a conflict and then saves with no lock, so two concurrent bookings could overlap; `bookJob` has no lock (re-read) | medium | [F-0189], [F-0319] |
| The jobs list is a plain `ArrayList` in `MockDataStore` (re-checked) that request threads read and write; `changeJobStatus` writes status under the Feature 2 lock while the Feature 1 paths do not take it. Whether an unsafe interleaving can occur was not examined | medium | [F-0190], [F-0313], [F-0066], [F-0067] |
| Times are `LocalDateTime` with no time zone; the JSON text of date-time fields is Unknown | high, low | [F-0100], [F-0309], [F-0324] |
| Memory grows with every booking; no cap or rate limit seen | medium | [F-0174] |
| No upper bound on `customerName` length or reservation line count (no `@Size` in backend main code, re-checked) | medium | [F-0173] |

## Capabilities not built yet (gaps, not defects)

| Item | Confidence | Fact |
|---|---|---|
| A job leaves SCHEDULED only through `PATCH /api/jobs/{jobId}/status`; there is no way back, because a job that is not SCHEDULED is rejected with 409 | medium | [F-0314], [F-0313] |
| Cancelling a job does not release its reserved parts: `changeJobStatus` does not touch parts or reservations, and no code releases a reservation | medium | [F-0313], [F-0327] |
| Three of the eight endpoints have no frontend caller: `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status`; no screen completes or cancels a job | medium | [F-0252] |
| The README lists work orders, a portal and mobile dispatch that the code does not have; whether they are planned is Unknown | medium | [F-0297], [F-0011] |

## Differences between rules and code

| Item | Confidence | Fact |
|---|---|---|
| 405, 415 and unknown routes are expected to lack an `ApiError` body, against the rule that every 4xx carries one. `ApiExceptionHandler` still has six handlers. The response body is Unknown | medium, low | [F-0058], [F-0059], [F-0102] |
| Two failures on the reservation path have no handler | medium | [F-0132], [F-0061] |
| Two error styles coexist: controller-local 404 and 409 in Feature 1 (`JobController` catches `IllegalArgumentException` and `IllegalStateException`), handler-based in Feature 2 and 3 | high | [F-0063], [F-0062], [F-0191] |
| CORS allows GET, POST, PUT, DELETE and OPTIONS but not PATCH, although `PATCH /api/jobs/{jobId}/status` exists. What a browser at `http://localhost:4200` would receive is Unknown. No frontend code calls the PATCH, so no screen is affected today. Held as bug-005 (Deferred) in the earlier baseline; that record was not re-read | high, low | [F-0216], [F-0229], [F-0252] |
| `JobStatusController.changeStatus` is declared `ResponseEntity<Job>` but returns a `JobView`; the other typed endpoints declare what they return | high | [F-0339], [F-0307] |
| `canReserve` in `frontend/src/lib/jobs.ts` repeats the backend rule that only SCHEDULED jobs can be reserved; the logic is outside the components now | medium | [F-0257], [F-0313] |
| The main Javadoc cites `pipeline/features/`, `pipeline/decisions/`, `pipeline/rules/` and `pipeline/bugs/` paths that do not exist in the working tree | medium | [F-0311] |
| A comment in `TechnicianController` calls the technician jobs endpoint a "paged job list", but it returns every job of the technician (comment re-read on line 17) | high | [F-0208], [F-0209] |

## Stale comments and text

| Item | Confidence | Fact |
|---|---|---|
| `application.properties` line 4 says "CORS for the local Angular dev server"; the frontend is React on Vite | high | [F-0337], [F-0239] |
| The Javadoc of `Adr005JacksonPremiseTest` says "Spring Boot 3.2"; the pom declares 4.0.10 | high | [F-0338], [F-0237] |
| Frontend comments refer to the former Angular app as parity notes; not errors | high | [F-0342] |
| The README lists three endpoints and says nothing beyond Feature 1 exists yet; the backend has eight endpoints | medium | [F-0014], [F-0015], [F-0215] |

## Duplication and unused code

| Item | Confidence | Fact |
|---|---|---|
| The same request checks appear in DTOs, the service and the store | medium | [F-0192] |
| `serviceforge.cors.allowed-origin` is defined and never read | high | [F-0044], [F-0337] |
| CORS allows PUT and DELETE, and no endpoint uses either; the eight endpoints are GET, POST and one PATCH | medium | [F-0017], [F-0215] |
| Four classes (`JobController`, `JobStatusController`, `TechnicianAvailabilityService`, `PartsReservationService`) have two public constructors each; the short one is kept for existing tests | high | [F-0306] |

## Configuration and build

| Item | Confidence | Fact |
|---|---|---|
| The API address can be set with `VITE_API_BASE_URL`; the backend CORS origin is still written in code, so another frontend origin needs a Java edit | medium | [F-0265] |
| No CI, Dockerfile, compose file or `.github/workflows` found; the only automation file is the framework's `.githooks/pre-push` | medium | [F-0336] |
| No documented backend packaging or hosting command; the e2e config expects a jar at `backend/target/serviceforge-backend-0.1.0.jar`. Hosting and release process are Unknown | medium, low | [F-0278], [F-0273], [F-0165] |
| `e2e/package.json` has a placeholder `test` script that exits 1; the real command is `npx playwright test` from `e2e/` | high | [F-0275], [F-0335] |
| No `engines` field, `.nvmrc` or Maven wrapper; tool versions Unknown | low | [F-0271] |

## Markers and deprecated API use

A text search found no TODO, FIXME, XXX or HACK marker in `backend/src` [F-0301] or `frontend/src` [F-0302]. The e2e source was not covered by those two facts, so markers there are Unknown. No `Deprecated`, `deprecat` or `SuppressWarnings` text is in `backend/src` [F-0303] or `frontend/src` [F-0304]. These are absence claims from text search. They do not show whether the code calls a deprecated framework API [F-0198].

## Resolved since baseline v2 (dropped from the inventory)

| Earlier item | Why it is gone | Fact |
|---|---|---|
| Frontend has no automated test; no test runner | Seven Vitest files, 46 tests pass | [F-0299], [F-0332], [F-0300] |
| Backend holds 25 or 13 test files; response counts Unknown | 35 files; 352 tests passed | [F-0007], [F-0330] |
| `mvn -q` hides the test summary | The run printed the totals | [F-0330] |
| `npm run build` makes an Angular development build; 2.48 MB | Build is `tsc --noEmit && vite build`; 229 kB JS | [F-0239], [F-0331] |
| `@angular/router` and `@angular/animations` appear unused | Angular is not a dependency | [F-0241] |
| Garbled dash in the root page heading | The React page is checked with the real em dash by an e2e test that passes | [F-0341], [F-0244] |
| Java 17, Spring Boot 3.2.5, Angular 17 out of support | The versions are gone; support status of the new ones is Unknown | [F-0272], [F-0009] |

## Unknowns and gaps in discovery (not debt)

| Item | Fact |
|---|---|
| Owners of packages and components | [F-0042] |
| Number of e2e results before the recorded tail, and what the specs assert | [F-0333], [F-0276] |
| Whether the frontend and e2e lockfiles hold vulnerable versions | [F-0178], [F-0183] |

## Not re-checked in this run

Two items from baseline v2 were not re-checked against the current files and are not carried forward: the `exception` package missing from the package list in `stack-conventions.md` [F-0068], and rule documents linking to folders that do not exist [F-0070].
