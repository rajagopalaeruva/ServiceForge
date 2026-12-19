<!-- discovery: discovery-004 -->
# Repository structure

Commit `e38fa3757a51ace0d4140bd1720fafbbd1ad818c`. Discovery roots: `backend`, `frontend`, `e2e`, `README.md`; 110 tracked files [F-0006]. Generated output (`backend/target`, `frontend/dist`, `frontend/node_modules`) is not counted: the counts cover tracked files only [F-0006] [F-0007] [F-0008].

## Top level
| Path | Content | Fact |
|---|---|---|
| `backend/` | Spring Boot service, 67 files (65 Java), 35 of them tests | [F-0007] |
| `frontend/` | React app, 31 files (13 `.ts`, 11 `.tsx`, 3 `.css`, 3 `.json`, 1 `.html`), 7 of them tests | [F-0008] |
| `e2e/` | Playwright package, 11 files (9 `.ts`, 2 `.json`), 5 of them tests | [F-0231] [F-0239] |
| `README.md` | Overview and run commands; its feature and endpoint lists are out of date | [F-0011] [F-0233] [F-0015] |

## Backend layout
* `backend/pom.xml`: Maven build [F-0009] [F-0236].
* `backend/src/main/resources/application.properties`: application name, port and CORS origin property [F-0018] [F-0019].
* `backend/src/main/java/com/serviceforge/`: `ServiceForgeApplication`, `ClockConfig`, and packages split by layer: `controller`, `data`, `dto`, `exception`, `model`, `service` [F-0016] [F-0020] [F-0287].
* `backend/src/test/java/com/serviceforge/`: 35 test files in the root (1), `controller` (24), `dto` (1), `model` (2), `service` (6) and `testsupport` (1) [F-0290].

### Backend components
| Component | Role | Fact |
|---|---|---|
| `TechnicianController` | `/api/technicians` read endpoints; the jobs list goes through `SlaJobMapper` | [F-0021] [F-0274] |
| `JobController` | `POST /api/jobs` with an optional priority; 201 with a job view, 400, 404, 409 | [F-0275] [F-0276] |
| `PartsController` | `/api/parts` and `/api/jobs/{jobId}/reservations` | [F-0023] |
| `JobStatusController` | `PATCH /api/jobs/{jobId}/status`: closes a job as COMPLETED or CANCELLED through `PartsReservationService`; catches no exception itself | [F-0288] |
| `ApiExceptionHandler` | Global `@RestControllerAdvice`: bean-validation failures, unreadable bodies, parameter type mismatches and `InvalidRequestException` map to 400; `NotFoundException` to 404; `ConflictException` to 409; all with an `ApiError` body | [F-0029] |
| `TechnicianAvailabilityService` | Used by `TechnicianController` and `JobController`; books with the 45-minute travel buffer and a priority; reads and writes through `MockDataStore` | [F-0046] [F-0064] [F-0293] |
| `PartsReservationService` | Used by `PartsController` and `JobStatusController`; changes parts state and job status through `MockDataStore` under a private lock | [F-0047] [F-0027] [F-0289] |
| `SlaJobMapper` | Builds the job view with the derived SLA state; no lock, no writes | [F-0286] |
| `SlaCalculator` (model) | Pure SLA rules: due time per priority and SLA state | [F-0284] [F-0285] |
| `MockDataStore` | In-memory store, seeded at startup with 3 technicians, 3 jobs and 5 parts | [F-0024] [F-0025] [F-0026] |

The service package holds three classes and the model package ten types [F-0281] [F-0282]. The controller package holds five classes and the dto package six types [F-0212] [F-0211]. `MockDataStore` carries a comment that the parts state is not thread-safe and is reached only through `PartsReservationService`, which holds a private `ReentrantLock` around its operations [F-0027].

## Frontend layout
* `frontend/package.json`, `frontend/vite.config.ts`, `frontend/index.html`: package, Vite and test configuration [F-0257] [F-0260] [F-0243].
* `frontend/src/main.tsx`: starts the app [F-0243]. `frontend/src/App.tsx`: the page; it reloads the stock view after a reservation through a counter [F-0244].
* `frontend/src/components/`: `TechnicianCalendar`, `ReserveForm`, `StockView`, `SlaBadge`, with stylesheets and tests [F-0255] [F-0267] [F-0269] [F-0270].
* `frontend/src/hooks/`: `useTechnicianCalendar` (state and actions of the calendar), `useStock` [F-0268] [F-0269].
* `frontend/src/lib/jobs.ts`: job helpers (sort, `canReserve`, labels, due time text) [F-0271].
* `frontend/src/services/`: `http.ts`, `technicianService.ts`, `partsService.ts` [F-0248] [F-0251] [F-0252].
* `frontend/src/types.ts` and `frontend/src/config.ts`: shared types and the API base URL [F-0256] [F-0246] [F-0307].
* The layout as a whole: [F-0255].

## e2e layout
* `e2e/playwright.config.ts`: web servers for the backend jar (18080) and the frontend (4200) [F-0238].
* `e2e/*.spec.ts` (booking, control, load, reserve, stock) and `e2e/support/` [F-0239].

## Data flow
The React hooks call the services, which call the REST API at the address in `config.ts` [F-0246] [F-0251] [F-0252]. Controllers delegate to services [F-0046] [F-0047], and the services read and write the in-memory `MockDataStore` [F-0024]. Booking flow and read flows: [F-0293] [F-0294]. The two features meet only in `MockDataStore` [F-0295].

## Not covered by discovery
* Owners of modules [F-0042].
* Deployment and CI files outside the discovery roots [F-0043].
* Test contents [F-0305].
