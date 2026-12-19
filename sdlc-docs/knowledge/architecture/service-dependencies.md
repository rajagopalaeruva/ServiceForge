<!-- discovery: discovery-004 -->
# Service dependencies
Commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c (refresh; the previous pass was at 79d4ec08). The system has no separate services; the "services" below are Spring beans in one process [F-0297]. Dependencies are taken through constructors [F-0277].
## Backend class dependencies
| Component | Depends on | Facts |
|---|---|---|
| TechnicianController | TechnicianAvailabilityService, SlaJobMapper | [F-0046][F-0274] |
| JobController | TechnicianAvailabilityService, SlaJobMapper | [F-0046][F-0275] |
| PartsController | PartsReservationService | [F-0047] |
| JobStatusController | PartsReservationService (`changeJobStatus`), SlaJobMapper | [F-0213][F-0288] |
| TechnicianAvailabilityService | MockDataStore, Clock, SlaCalculator | [F-0046][F-0287][F-0293] |
| PartsReservationService | MockDataStore (`findJob` on jobs written by booking), Job (`setStatus` and `setClosedAt` in `changeJobStatus`), Clock, SlaCalculator (`now`) | [F-0047][F-0295][F-0289][F-0312] |
| SlaJobMapper | Clock, SlaCalculator | [F-0286] |
| ClockConfig | SlaCalculator (`SYSTEM_CLOCK`) | [F-0287] |
| ApiExceptionHandler | exception types, ApiError | [F-0029][F-0077] |
| MockDataStore | model types only | [F-0109] |
## Package direction (Inferred, no tool run)
controller uses service, dto, model, exception; service uses data, dto, model, exception; data uses model; model uses no other project package [F-0109]. PartsReservationService imports the request DTOs [F-0109], so the service layer depends on the controller-facing DTOs. `ClockConfig` in the root package uses the model's `SlaCalculator`; `ServiceForgeApplication` does not [F-0287].
## Frontend dependencies
| Component | Depends on | Facts |
|---|---|---|
| App | TechnicianCalendar, StockView (a reload counter passed down, a callback passed up) | [F-0244] |
| TechnicianCalendar | useTechnicianCalendar, ReserveForm, SlaBadge, lib/jobs | [F-0272] |
| useTechnicianCalendar | technicianService, partsService, lib/jobs | [F-0272] |
| StockView | useStock, which uses partsService | [F-0272] |
| technicianService, partsService | `request()` in http.ts, which uses `apiBaseUrl` from config.ts | [F-0248][F-0250][F-0246] |
## Cross-process
Frontend services depend on the backend REST API at an address set by `VITE_API_BASE_URL` or the default `http://localhost:8080/api` [F-0246][F-0296]. The backend does not call the frontend.
## External libraries
Backend: spring-boot-starter-webmvc and -validation, plus -test and -webmvc-test in test scope, on Spring Boot parent 4.0.10, Java 21; Jackson 3 package names [F-0009][F-0234][F-0237][F-0242]. Frontend: react and react-dom ^19.3.1; dev tooling is Vite, vitest, jsdom, Testing Library and TypeScript [F-0257][F-0258]. The frontend declares no router [F-0247]. e2e: one devDependency and a Playwright config [F-0232][F-0238][F-0239].
## Coupling worth a human look
* Reservation and the status change depend on jobs created by booking; the booking path and these two use different locking (none versus one lock) over the same store [F-0067][F-0295][F-0289].
* The status change lives in `PartsReservationService`, not in the Feature 1 service that owns job booking, so job state is written by both services [F-0213][F-0312].
* The service layer imports DTOs [F-0109].
* The job view is built outside the lock from a job that `changeJobStatus` may be writing [F-0286][F-0289]; whether this can show an inconsistent state was not examined.
## Unknown
Third-party dependency versions beyond the declared ones, and known vulnerabilities, were not examined [F-0306][F-0178].
