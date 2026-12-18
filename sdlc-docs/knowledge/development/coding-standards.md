<!-- discovery: discovery-003 -->
# Coding standards (as practised in the code)

The rules belong to people: [`stack-conventions.md`](stack-conventions.md), [`api-error-contract.md`](api-error-contract.md), [`booking-conflicts.md`](booking-conflicts.md), [`data-model-conventions.md`](data-model-conventions.md) and `AGENTS.md`. This file records what the code does and where it differs. It does not restate the rules. Refresh at commit 1434933c (branch final/discovery-003) of baseline v2 (commit 67395df); read statically, nothing run.

## Backend (Java 21, Spring Boot 4.0.10 [F-0009])
- Package by layer [F-0296].
- Constructor injection, no field injection. `JobController`, `JobStatusController`, `TechnicianAvailabilityService` and `PartsReservationService` each keep a short constructor for existing tests next to one `@Autowired` constructor; `TechnicianController` and `PartsController` have one [F-0306].
- Every endpoint returns `ResponseEntity`; the ones that return either a body or an `ApiError` use `ResponseEntity<?>`, the others a typed `ResponseEntity<T>` [F-0307].
- Request DTOs use Jakarta bean validation and the POST bodies are `@Valid` [F-0074]. `BookJobRequest.priority` and `JobStatusRequest.status` are untyped `Object` fields that the controller checks by hand and rejects with `InvalidRequestException`, so the message names the field and not the value [F-0318][F-0279][F-0312]. The reservation `quantity` is read strictly as a whole number [F-0075]; the deserializer now uses Jackson 3 packages (`tools.jackson`) [F-0322].
- Errors: `PartsController` and `JobStatusController` catch nothing and leave 404 and 409 to `ApiExceptionHandler`; `JobController` and `TechnicianController` still build their own 404 and 409, which the rule says to leave [F-0262][F-0063][F-0062][F-0077][F-0029].
- Models: `Part`, `Reservation` and `ReservationResult` are immutable; `Technician` has mutable name and region; `Job` has final fields except `status` and `closedAt`, which are `volatile` with setters; `JobView` adds a final `slaState` [F-0308].
- Time comes from an injected `Clock` (one bean in `ClockConfig`), read through `SlaCalculator.now(clock)`; `createdAt`, `closedAt` and the SLA state use it [F-0286][F-0321].
- Comments cite requirement and ADR IDs next to the code (Feature 2 first [F-0078], and the Feature 3 and 4 classes [F-0326]). Some comments cite `pipeline/` paths that do not exist in the working tree [F-0311][F-0071]. The `TechnicianController` comment "paged job list" does not match the code [F-0281].
- No database, no persistence annotations [F-0090][F-0325].
- No `TODO`, `FIXME`, `XXX` or `HACK` marker, and no `Deprecated` or `SuppressWarnings`, in `backend/src` (text searches) [F-0301][F-0303].
- Tests: JUnit 5 with Spring Boot test starters, including `spring-boot-starter-webmvc-test` [F-0238]. 35 test files: controller 24, service 6, model 2, dto 1, root package 1, `testsupport` 1 [F-0289]. Eight files were read in content, mostly in part; they fit unit tests, standalone MockMvc tests, full-context tests and `@JsonTest` slice tests; 27 files were not read for style [F-0315][F-0290]. 32 file names end in `Test` [F-0310].

## Frontend (React 19, Vite, TypeScript [F-0241])
- All HTTP goes through `request` in `services/http.ts`; `technicianService` and `partsService` call it; no component calls `fetch` [F-0247][F-0249].
- The base URL comes from `config.ts`: `VITE_API_BASE_URL`, otherwise `http://localhost:8080/api` [F-0246].
- Hooks load data and hold the booking and reservation flow; they show `errorMessageOf(err, fallback)`, which uses the `ApiError` message when there is one [F-0253][F-0254][F-0248]. A failed jobs load or technician load shows nothing [F-0262].
- UI types use the backend field names, including the optional SLA fields; not checked against a response [F-0255].
- Small pure helpers sit in `lib/jobs.ts` [F-0257].
- No `dangerouslySetInnerHTML`, `innerHTML`, `eval(` or `document.write` in `frontend/src` (text search) [F-0266]. No `TODO`-style marker [F-0302].
- Tests: Vitest with Testing Library, seven test files [F-0299][F-0300][F-0240].

## End-to-end tests
Playwright tests in `e2e/`, to run against a backend on a port other than 8080 [F-0300][F-0273]. The suite is Windows and PowerShell only [F-0274].

## Where code and rules differ
| Rule | Code |
|---|---|
| Every 4xx carries an `ApiError` (`api-error-contract.md`) | 405, 415 and unknown routes have no handler [F-0059] |
| Package list in `stack-conventions.md` | extra `exception` package [F-0068] |
| Concurrent state goes through one guarded component (`stack-conventions.md`, which gives ADR-001 for Feature 2 as its example) | Possible difference: Feature 1 job state is unguarded, which the rule may accept [F-0067][F-0066] |
| No business logic in components (`AGENTS.md`) | `canReserve` is in `lib/jobs.ts` and the flow in a hook; `ReserveForm` was not read, so the components are not fully checked [F-0257][F-0253][F-0258] |
| Rule links to `../decisions/adr/`, `../bugs/` | targets not under `sdlc-docs/knowledge` [F-0070] |

The added Feature 2 and 4 models are not listed as a difference: `data-model-conventions.md` covers "any model added later" [F-0069].

Booking-conflict code matches `booking-conflicts.md` [F-0064][F-0319].
