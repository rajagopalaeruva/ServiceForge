<!-- discovery: discovery-004 -->
# Module inventory
## Backend (`com.serviceforge`, package by layer [F-0020])
| Package | Contents |
|---|---|
| root | `ServiceForgeApplication`: Spring Boot entry point with the CORS mapping [F-0016][F-0017]; `ClockConfig`: the one `Clock` bean [F-0287] |
| `controller` | `TechnicianController`, `JobController`, `PartsController`, `JobStatusController`, `ApiExceptionHandler` [F-0212][F-0288] |
| `service` | `TechnicianAvailabilityService` (booking, 45-minute travel buffer, priority), `PartsReservationService` (one `ReentrantLock`; `changeJobStatus` runs under the same lock), `SlaJobMapper` (job view with SLA state) [F-0281][F-0289][F-0286] |
| `data` | `MockDataStore` [F-0105] |
| `model` | `Technician`, `Job`, `JobView`, `JobStatus`, `Priority`, `SlaState`, `SlaCalculator`, `Part`, `Reservation`, `ReservationResult` [F-0282] |
| `dto` | `ApiError`, `BookJobRequest`, `JobStatusRequest`, `ReserveRequest`, `ReservationLineRequest`, `StrictIntegerDeserializer` [F-0211] |
| `exception` | `NotFoundException`, `ConflictException`, `InvalidRequestException` [F-0108] |
Dependencies run one way: controller, service, data, model. Services also import the DTOs and exceptions [F-0085][F-0109].
Entry points are the eight HTTP endpoints listed in [api-inventory.md](api-inventory.md) and the startup seeding in `MockDataStore`; a text search of the main code found no scheduler, async or messaging annotation and no HTTP client use [F-0215][F-0123][F-0124].
Tests are under `src/test/java/com/serviceforge`: 35 files in the root (1), `controller` (24), `dto` (1), `model` (2), `service` (6) and `testsupport` (1); `Feature3HttpSupport`, `Feature4HttpSupport` and `Feature4Clock` are shared helpers [F-0290][F-0291].
## Frontend (React with Vite [F-0243][F-0257])
| Unit | Role |
|---|---|
| `main.tsx`, `App` | start the app; `App` renders the two screens and the reload counter [F-0243][F-0244] |
| `components/TechnicianCalendar` | technician list, job table with SLA badge, booking form with priority, reservation form [F-0267] |
| `components/ReserveForm` | the line-by-line reservation form with a review step [F-0267][F-0268] |
| `components/StockView` | parts list with available quantities [F-0269] |
| `components/SlaBadge` | priority and SLA state of a job [F-0270] |
| `hooks/useTechnicianCalendar`, `hooks/useStock` | state and actions [F-0268][F-0269] |
| `lib/jobs.ts` | job sort, `canReserve`, label and due time text [F-0271] |
| `services/http.ts`, `technicianService.ts`, `partsService.ts` | all HTTP calls [F-0248][F-0251][F-0252] |
| `types.ts` | shared types [F-0256] |
| `config.ts` | `apiBaseUrl` [F-0246] |
Routing is not used [F-0247]. The frontend has 7 test files [F-0266]. It has no code for the status endpoint, for GET `/api/technicians/{id}` or for GET `/api/jobs/{jobId}/reservations` [F-0253]. Layout as a whole: [F-0255].
## e2e
`e2e/` is a separate Playwright package with five specs and support files [F-0238][F-0239].
## Differences from the rules
- `stack-conventions.md` omits the `exception` package [F-0068].
- Rule and code agree on business logic in components and on the frontend test setup [F-0271][F-0315].
## Unknown
- Owners of each package and component [F-0042].
- Build, packaging and deployment [F-0043].
- Test contents [F-0305].
- README areas work orders, customer portal and mobile dispatch have no code [F-0273].
