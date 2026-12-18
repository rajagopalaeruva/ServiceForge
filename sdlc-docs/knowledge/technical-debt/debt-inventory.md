<!-- discovery: discovery-002 -->
# Technical debt inventory

Rows come from two reads. Rows carried over from baseline 1 cite facts at commit 9d20279710f09c16a78b1683868b22a0dee4685f or earlier. Rows refreshed by the rescan (discovery-002) cite facts at 79d4ec08c53aad517333c698db7573699118e639 or 619b818b36e992330c45e68be908884b89bed5ae. The validation run was at 60f38fe [F-0220]. Each row is one fact, cited as [F-nnnn], with the fact's own confidence. Nothing was run by the maker, so effects described as "could" were not observed. Several items sit in code the project rules accept for now; the row says so where the fact does.

## Untested or unmeasured

| Item | Confidence | Fact |
|---|---|---|
| Frontend has no automated test; UI criteria are reported as not verified under the project rules | high | [F-0187], [F-0148], [F-0008] |
| Coverage is not measured for backend or frontend | high | [F-0188] |
| Backend holds 25 test files (controller 18, service 5, model 1, dto 1); one of them, `Feature3HttpSupport`, is a shared helper that the scan also counts | high | [F-0207], [F-0007] |
| Which backend modules the tests reach is mostly Unknown: eight of the earlier 13 test files were read, most only in part, and the 12 files added since were not read, so 17 of 25 were not read for content | medium | [F-0204], [F-0207] |
| The number of backend test cases and their outcomes in the latest validation run are Unknown. The run exited 0 | high | [F-0221], [F-0218] |
| No backend test mentions CORS, so the CORS mapping is expected to be untested for every method | medium | [F-0227] |
| Response-time test (NFR-3) asserts 500 ms wall clock and may fail on a slow machine; not observed to fail | low | [F-0158] |

## Concurrency and data handling

| Item | Confidence | Fact |
|---|---|---|
| Feature 1 booking checks then saves with no lock; two concurrent bookings could overlap | medium | [F-0189], [F-0066] |
| Jobs list is a plain `ArrayList` used by several request threads | medium | [F-0190] |
| Feature 1 state is unguarded where the rule asks for one guarded component (the rule's example is Feature 2, so this may be accepted) | medium | [F-0067] |
| `changeJobStatus` writes `Job.status` under the Feature 2 lock, and the Feature 1 paths that read or add jobs do not take that lock; whether an unsafe interleaving can occur was not examined | medium | [F-0210], [F-0190], [F-0066] |
| Times have no time zone | high | [F-0100] |
| Memory grows with every booking; no cap or rate limit seen | medium | [F-0174] |

## Capabilities not built yet (gaps, not defects)

| Item | Confidence | Fact |
|---|---|---|
| A job leaves SCHEDULED only through `PATCH /api/jobs/{jobId}/status`, in the main code by a text search of `setStatus`; there is no way back, because a job that is not SCHEDULED is rejected with 409. Seeded statuses were not re-read | medium | [F-0213], [F-0210] |
| Cancelling a job does not release its reserved parts: `changeJobStatus` does not touch parts or reservations, and no code releases a reservation | medium | [F-0210], [F-0099] |
| No frontend code calls the PATCH endpoint, so no screen completes or cancels a job | medium | [F-0214], [F-0217] |

## Differences between rules and code

| Item | Confidence | Fact |
|---|---|---|
| 405, 415 and unknown routes are expected to lack an `ApiError` body. A test class `WrongContentTypeIsKnownGapTest` exists and its log output is in the latest run's tail; what it asserts is Unknown | medium | [F-0059], [F-0221] |
| Two failures on the reservation path have no handler | medium | [F-0132], [F-0061] |
| Two error styles coexist: controller-local in Feature 1, handler-based in Feature 2 and in the PATCH controller (the rule says leave Feature 1 as is) | high | [F-0063], [F-0062], [F-0206] |
| CORS allows GET, POST, PUT, DELETE and OPTIONS but not PATCH, although `PATCH /api/jobs/{jobId}/status` exists. What a browser would receive is Unknown. It is held as bug-005 (a change request, status Deferred, option B: deferred into the frontend feature that first calls the PATCH); it is recorded here as a risk and is not fixed in this run | high | [F-0216], [F-0214], [F-0227] |
| `exception` package missing from the package list in `stack-conventions.md` | high | [F-0068] |
| Reservation form logic and `canReserve` in a component, against "no business logic in components" | medium | [F-0083] |
| Rule documents link to folders that do not exist under `sdlc-docs/knowledge` | medium | [F-0070] |
| Javadoc cites `pipeline/` paths; the `pipeline/` folder in the working tree holds only `memory` and `validation` and is git-ignored, so the cited paths are probably dead | medium | [F-0071], [F-0202] |
| A comment in `TechnicianController` calls the technician jobs endpoint a "paged job list", but the method takes only the path id and returns every job of the technician | high | [F-0208], [F-0209] |

## Code quality

| Item | Confidence | Fact |
|---|---|---|
| `JobController` maps every `IllegalArgumentException` to 404; no wrong mapping exists today, and `api-error-contract.md` leaves the local 404 and 409 mappings unchanged | medium | [F-0191] |

## Duplication and unused code

| Item | Confidence | Fact |
|---|---|---|
| The same request checks appear in DTOs, the service and the store | medium | [F-0192] |
| `canReserve` repeats the backend rule that only SCHEDULED jobs can be reserved | medium | [F-0083] |
| Three of the eight endpoints have no frontend caller: `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` | medium | [F-0217], [F-0057], [F-0214] |
| `@angular/router` and `@angular/animations` declared, appear unused | medium, low | [F-0185], [F-0186] |
| `serviceforge.cors.allowed-origin` defined and never read | high | [F-0044] |
| CORS allows PUT and DELETE, and no endpoint uses either; the eight endpoints are GET, POST and one PATCH | medium | [F-0170], [F-0215] |

## Configuration and build

| Item | Confidence | Fact |
|---|---|---|
| API address and CORS origin fixed in code; one environment file | medium | [F-0195], [F-0162] |
| `npm run build` makes a development build; no production command is documented. The latest run exited 0 after 8.7 s | medium | [F-0196], [F-0142], [F-0219] |
| `mvn -q -B test` exited 0 in the latest run; `-q` hides the test summary | high | [F-0218], [F-0221] |
| No CI, Dockerfile, wrapper or `.nvmrc` at the earlier commit; tool versions unknown | medium | [F-0134], [F-0164] |
| Hosting and release process unknown | low | [F-0165] |

## Documentation

| Item | Confidence | Fact |
|---|---|---|
| README says nothing exists beyond Feature 1 and lists three of the eight endpoints | medium | [F-0015], [F-0014], [F-0215] |
| Root page heading names Feature 1 only and has a garbled dash | medium | [F-0194] |

## Unknowns and gaps in discovery (not debt)

| Item | Confidence | Fact |
|---|---|---|
| The README lists work orders, a portal, SLA tracking and dispatch that the code does not have; whether they are planned is Unknown | medium | [F-0048] |
| Owners of packages and components are unknown | low | [F-0042] |
| Number of backend test cases and outcomes in the latest run are Unknown | low | [F-0221] |

## Markers and deprecated API use

A text search found no TODO, FIXME, XXX or HACK marker in `backend/src` [F-0223] or `frontend/src` [F-0224], and no `Deprecated`, `deprecat` or `SuppressWarnings` text in either [F-0225], [F-0226]. These are absence claims from a search of the working tree. They do not show whether the code calls a deprecated framework API: no compiler deprecation output is recorded, and the validation run used `-q` [F-0198], [F-0222]. This narrows the earlier Unknown [F-0197] for markers. It does not close [F-0198].
