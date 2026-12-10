<!-- discovery: discovery-001 -->
# Technical debt inventory

Commit read: 9d20279710f09c16a78b1683868b22a0dee4685f. Each row is one fact, cited as [F-nnnn], with the fact's own confidence. Nothing was run, so effects described as "could" were not observed. Several items sit in code the project rules accept for now; the row says so where the fact does.

## Untested or unmeasured

| Item | Confidence | Fact |
|---|---|---|
| Frontend has no automated test; UI criteria are reported as not verified under the project rules | high | [F-0187], [F-0148] |
| Coverage is not measured for backend or frontend | high | [F-0188] |
| Response-time test (NFR-3) asserts 500 ms wall clock and may fail on a slow machine | low | [F-0158] |

## Concurrency and data handling

| Item | Confidence | Fact |
|---|---|---|
| Feature 1 booking checks then saves with no lock; two concurrent bookings could overlap | medium | [F-0189], [F-0066] |
| Jobs list is a plain `ArrayList` used by several request threads | medium | [F-0190] |
| Feature 1 state is unguarded where the rule asks for one guarded component (the rule's example is Feature 2, so this may be accepted) | medium | [F-0067] |
| Times have no time zone | high | [F-0100] |
| Memory grows with every booking; no cap or rate limit seen | medium | [F-0174] |

## Capabilities not built yet (gaps, not defects)

| Item | Confidence | Fact |
|---|---|---|
| No code changes a job's status; how it should change is Unknown | low | [F-0101] |
| No code releases a reservation. No cancelled job can exist today, so this matters only if job cancellation is added | medium | [F-0193], [F-0101] |

## Differences between rules and code

| Item | Confidence | Fact |
|---|---|---|
| 405, 415 and unknown routes are expected to lack an `ApiError` body | medium | [F-0059] |
| Two failures on the reservation path have no handler | medium | [F-0132], [F-0061] |
| Two error styles coexist: controller-local in Feature 1, handler-based in Feature 2 (the rule says leave Feature 1 as is) | high | [F-0063], [F-0062] |
| `exception` package missing from the package list in `stack-conventions.md` | high | [F-0068] |
| Reservation form logic and `canReserve` in a component, against "no business logic in components" | medium | [F-0083] |
| Rule documents link to folders that do not exist under `sdlc-docs/knowledge` | medium | [F-0070] |
| Javadoc cites `pipeline/` paths; the `pipeline/` folder in the working tree holds only `memory` and `validation` and is git-ignored, so the cited paths are probably dead | medium | [F-0071], [F-0202] |

## Code quality

| Item | Confidence | Fact |
|---|---|---|
| `JobController` maps every `IllegalArgumentException` to 404; no wrong mapping exists today, and `api-error-contract.md` leaves the local 404 and 409 mappings unchanged | medium | [F-0191] |

## Duplication and unused code

| Item | Confidence | Fact |
|---|---|---|
| The same request checks appear in DTOs, the service and the store | medium | [F-0192] |
| `canReserve` repeats the backend rule that only SCHEDULED jobs can be reserved | medium | [F-0083] |
| Two endpoints have no frontend caller | medium | [F-0057] |
| `@angular/router` and `@angular/animations` declared, appear unused | medium, low | [F-0185], [F-0186] |
| `serviceforge.cors.allowed-origin` defined and never read | high | [F-0044] |
| CORS allows PUT and DELETE with no such endpoint | medium | [F-0170] |

## Configuration and build

| Item | Confidence | Fact |
|---|---|---|
| API address and CORS origin fixed in code; one environment file | medium | [F-0195], [F-0162] |
| `npm run build` makes a development build; no production command is documented | medium | [F-0196], [F-0142] |
| No CI, Dockerfile, wrapper or `.nvmrc`; tool versions unknown | medium | [F-0134], [F-0164] |
| Hosting and release process unknown | low | [F-0165] |

## Documentation

| Item | Confidence | Fact |
|---|---|---|
| README says nothing exists beyond Feature 1 and lists only its endpoints | medium | [F-0015] |
| Root page heading names Feature 1 only and has a garbled dash | medium | [F-0194] |

## Unknowns and gaps in discovery (not debt)

| Item | Confidence | Fact |
|---|---|---|
| The README lists work orders, a portal, SLA tracking and dispatch that the code does not have; whether they are planned is Unknown | medium | [F-0048] |
| Owners of packages and components are unknown | low | [F-0042] |
| Five of 13 backend test files were not read, so test counts and results are unknown | low | [F-0166], [F-0143] |

## Not searched

TODO and FIXME markers [F-0197] and deprecated API use [F-0198] are Unknown; no search was done for them.
