<!-- discovery: discovery-004 -->
# Technical debt inventory
Refresh at commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c. Each row is one fact, cited as [F-nnnn], with the fact's own confidence. Nothing was run by the maker, so effects described as "could" were not observed. Several items sit in code the project rules accept for now; the row says so where the fact does. Debt that was tied to the earlier frontend framework is gone with it and is not carried.
## Untested or unmeasured
| Item | Confidence | Fact |
|---|---|---|
| Coverage is not measured for backend, frontend or e2e | high | [F-0188][F-0303] |
| Backend holds 35 test files (root 1, controller 24, dto 1, model 2, service 6, testsupport 1); three of them (`Feature3HttpSupport`, `Feature4HttpSupport`, `Feature4Clock`) are shared helpers that the scan also counts | high | [F-0290][F-0291][F-0007] |
| The frontend has 7 test files and e2e has 5 specs; what the tests and specs assert was not read | medium | [F-0266][F-0231][F-0305] |
| Which backend modules the tests reach is mostly Unknown: the test files were not read for content in this refresh | medium | [F-0305] |
| Whether the backend tests pass, the frontend builds and its tests pass, and the e2e specs pass at this commit is Unknown; no command was run | high | [F-0300] |
| No backend test mentions CORS, so the CORS mapping is expected to be untested for every method | medium | [F-0227] |
| Response-time test (NFR-3) asserts 500 ms wall clock and may fail on a slow machine; not observed to fail in the one earlier run (commit 60f38fe, earlier frontend) | low | [F-0158][F-0218] |
## Concurrency and data handling
| Item | Confidence | Fact |
|---|---|---|
| Feature 1 booking checks then saves with no lock; two concurrent bookings could overlap | medium | [F-0189][F-0066] |
| Jobs list is a plain `ArrayList` used by several request threads | medium | [F-0190] |
| Feature 1 state is unguarded where the rule asks for one guarded component (the rule's example is Feature 2, so this may be accepted) | medium | [F-0067] |
| `changeJobStatus` writes `closedAt` and `status` under the Feature 2 lock, while booking and `SlaJobMapper.toView` do not take that lock; whether an unsafe interleaving can occur was not examined | medium | [F-0289][F-0286][F-0066] |
| Times have no time zone; SLA due times and states use the server's local time | high | [F-0100][F-0287] |
| Business hours (09:00 to 17:00, Monday to Friday) are hard-coded in `SlaCalculator`, with no holiday calendar and no setting | high | [F-0330] |
| Memory grows with every booking; no cap or rate limit seen | medium | [F-0174] |
## Capabilities not built yet (gaps, not defects)
| Item | Confidence | Fact |
|---|---|---|
| A job leaves SCHEDULED only through `PATCH /api/jobs/{jobId}/status`, in the main code by a text search of `setStatus`; there is no way back, because a job that is not SCHEDULED is rejected with 409 | medium | [F-0213][F-0289] |
| Cancelling a job does not release its reserved parts: `changeJobStatus` does not touch parts or reservations, and no code releases a reservation | medium | [F-0289][F-0312] |
| No frontend code calls the PATCH endpoint, so no screen completes or cancels a job | medium | [F-0253][F-0254] |
| A failed technician list or jobs load shows nothing on screen | medium | [F-0249] |
## Differences between rules and code
| Item | Confidence | Fact |
|---|---|---|
| 405, 415 and unknown routes are expected to lack an `ApiError` body. `WrongContentTypeIsKnownGapTest` exists by name; what it asserts is Unknown | medium | [F-0059][F-0326][F-0305] |
| Two failures on the reservation path have no handler | medium | [F-0132][F-0061] |
| Two error styles coexist: controller-local in Feature 1, handler-based in Feature 2 and in the PATCH controller (the rule says leave Feature 1 as is) | high | [F-0063][F-0062][F-0288] |
| CORS allows GET, POST, PUT, DELETE and OPTIONS but not PATCH, although `PATCH /api/jobs/{jobId}/status` exists. What a browser would receive is Unknown. It is held as bug-005 (a change request, status Deferred, option B: deferred into the frontend feature that first calls the PATCH); it is recorded here as a risk and is not fixed in this run | high | [F-0216][F-0308][F-0229][F-0253] |
| `exception` package missing from the package list in `stack-conventions.md` | high | [F-0068] |
| Rule documents link to folders that do not exist under `sdlc-docs/knowledge` | medium | [F-0070] |
| Code comments cite `pipeline/` paths that no longer exist | high | [F-0292][F-0071] |
| A comment in `TechnicianController` calls the technician jobs endpoint a "paged job list", but the method takes only the path id and returns every job of the technician | high | [F-0208][F-0209] |
| The comment on the CORS property names the old frontend framework | high | [F-0299] |
## Code quality
| Item | Confidence | Fact |
|---|---|---|
| A COMPLETED or CANCELLED job still blocks its time slot, because the conflict check ignores status; bug-004 (Deferred) said this could not occur while no endpoint changed a status, and the PATCH endpoint now makes it reachable | high | [F-0334] |
| `JobController` maps every `IllegalArgumentException` to 404; no wrong mapping exists today, and `api-error-contract.md` leaves the local 404 and 409 mappings unchanged | medium | [F-0191] |
| Four production classes keep a second one-argument constructor "for existing tests" that builds the system clock | high | [F-0318] |
## Duplication and unused code
| Item | Confidence | Fact |
|---|---|---|
| The same request checks appear in DTOs, the service and the store | medium | [F-0192] |
| `canReserve` in `lib/jobs.ts` repeats the backend rule that only SCHEDULED jobs can be reserved | medium | [F-0271][F-0055] |
| Three of the eight endpoints have no frontend caller: `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` | medium | [F-0253][F-0254] |
| `serviceforge.cors.allowed-origin` defined and never read | high | [F-0044] |
| CORS allows PUT and DELETE, and no endpoint uses either; the eight endpoints are five GET, two POST and one PATCH | medium | [F-0308][F-0215] |
| `playwright.config.ts` keeps an option to start another frontend (`FRONTEND`, `ANGULAR_DIR`) | medium | [F-0240] |
## Configuration and build
| Item | Confidence | Fact |
|---|---|---|
| The frontend API address defaults to localhost and is set at build time with `VITE_API_BASE_URL`; the CORS origin is fixed in code | medium | [F-0262][F-0311][F-0263] |
| `npm test` in `e2e/` is the npm placeholder and fails; the specs need `npx playwright test` and a built backend jar | high | [F-0323][F-0324] |
| The e2e support code (restart helper and global teardown) works only on Windows and force-stops whatever listens on port 18080 | high | [F-0320] |
| No CI, Dockerfile, wrapper or `.nvmrc`; tool versions unknown | medium | [F-0134][F-0304] |
| Where `vite build` writes its files, and how they would be served, is not stated; hosting and release process unknown | low | [F-0325][F-0165] |
## Documentation
| Item | Confidence | Fact |
|---|---|---|
| README says nothing exists beyond Feature 1 and lists three of the eight endpoints | medium | [F-0015][F-0014][F-0215] |
| The page line still reads "Feature 1 - Technician Availability Calendar" although the page also has the stock view and the SLA display | medium | [F-0245] |
## Unknowns and gaps in discovery (not debt)
| Item | Confidence | Fact |
|---|---|---|
| The README lists work orders, a portal and dispatch that the code does not have; whether they are planned is Unknown | medium | [F-0273] |
| Owners of packages and components are unknown | low | [F-0042] |
| Support status of the current framework and tool versions is Unknown | low | [F-0306] |
## Markers and deprecated API use
A text search found no TODO, FIXME, XXX or HACK marker in `backend/src` [F-0223] or `frontend/src` [F-0224], and no `Deprecated`, `deprecat` or `SuppressWarnings` text in either [F-0225][F-0226]. These are absence claims from a search of the working tree. They do not show whether the code calls a deprecated framework API: no compiler output exists for this commit [F-0300].
