<!-- discovery: discovery-004 -->
# Coding standards (as practised in the code)
The rules belong to people: [`stack-conventions.md`](stack-conventions.md), [`api-error-contract.md`](api-error-contract.md), [`booking-conflicts.md`](booking-conflicts.md), [`data-model-conventions.md`](data-model-conventions.md) and `AGENTS.md`. This file records what the code does and where it differs. It does not restate the rules.
## Backend
- Package by layer; `ClockConfig` and `ServiceForgeApplication` sit in the root package [F-0020][F-0287].
- Constructor injection; no field injection. `@Autowired` appears only on constructors. Four classes keep a one-argument constructor "for existing tests" that uses the system clock [F-0277][F-0318].
- Every endpoint returns `ResponseEntity`; the ones that return either a body or an `ApiError` use `ResponseEntity<?>` [F-0278].
- Request DTOs use Jakarta bean validation and the POST bodies are `@Valid` [F-0074]. The reservation `quantity` is read strictly as a whole number, by a deserializer written for Jackson 3 [F-0075][F-0242].
- Two request fields are checked by hand because they are held as untyped `Object`: `status` of the status request and `priority` of the booking request. The controller accepts only exact texts and does not echo the value [F-0288][F-0276][F-0316].
- Feature 2 and Feature 3 signal 404 and 409 with `NotFoundException` and `ConflictException`, mapped by `ApiExceptionHandler`; Feature 1 (`JobController`) keeps the local mapping the rule says to leave [F-0063][F-0062][F-0077][F-0029][F-0310].
- Feature 3 (`JobStatusController`) catches no exception and leaves 404 and 409 to `ApiExceptionHandler`; it returns `ResponseEntity<Job>` with the job view [F-0288][F-0289].
- Models are immutable where Feature 2 added them; `Job.status` and `Job.closedAt` are mutable (volatile) and `Technician` fields are mutable [F-0279]. `changeJobStatus` is the only code that changes a stored job after booking [F-0213][F-0312].
- SLA rules are in one pure class (`SlaCalculator`), the clock is one injected bean, and the job view is built in one place (`SlaJobMapper`) [F-0284][F-0285][F-0287][F-0286].
- Comments cite requirement and ADR IDs in Feature 2 code [F-0078]. Comments cite `pipeline/` paths that do not exist [F-0071][F-0292]. One comment in `TechnicianController` ("paged job list") does not match the code [F-0208][F-0209].
- No database, no persistence annotations [F-0090][F-0091].
- Tests: JUnit 5 in 34 of 35 files; 32 file names end in `Test` and three support classes do not [F-0313][F-0290][F-0291]. What the tests assert was not read in this run, so style is Unknown for all of them except that the diff of four files since the last baseline shows only Jackson and Spring Boot 4 import changes and one `asText` to `asString` call [F-0305].
## Frontend
- Services are plain exported functions that call one `request()` helper; there is no class or injection. The base URL comes from `config.ts` [F-0248][F-0251][F-0252][F-0246].
- Components and hooks use the services, never `fetch` [F-0250].
- Errors are shown with `errorMessageOf(err, fallback)`; a failed technician or jobs load shows nothing [F-0249].
- Type interfaces use the backend field names (inferred) [F-0256][F-0307].
- State and actions of the calendar are in the `useTechnicianCalendar` hook; the hook drops a jobs answer that arrives after another technician was selected [F-0268][F-0319].
- 7 test files run by vitest; what they assert was not read [F-0266][F-0257][F-0305].
## Where code and rules differ
| Rule | Code |
|---|---|
| Every 4xx carries an `ApiError` (`api-error-contract.md`) | 405, 415 and unknown routes have no handler [F-0059] |
| Package list in `stack-conventions.md` | extra `exception` package [F-0068] |
| Concurrent state goes through one guarded component (`stack-conventions.md`, which gives ADR-001 for Feature 2 as its example) | Possible difference: Feature 1 job state is unguarded, which the rule may accept [F-0067][F-0066] |
| No business logic in components (`AGENTS.md`, `stack-conventions.md`) | Agrees: the form logic is in the hook and `lib/jobs.ts`; the component only calls `canReserve` [F-0271] |
| Frontend test setup (`stack-conventions.md`) | Agrees: Vitest with Testing Library, Playwright in `e2e/` [F-0314][F-0315] |
| Rule links to `../decisions/adr/`, `../bugs/` | targets not under `sdlc-docs/knowledge` [F-0070] |
| `application.properties` comment names the old frontend framework's dev server | the frontend is React; the property is unused [F-0299][F-0044] |
The three Feature 2 models are not listed as a difference: `data-model-conventions.md` covers "any model added later" [F-0069].
Booking-conflict code matches `booking-conflicts.md` [F-0064].
