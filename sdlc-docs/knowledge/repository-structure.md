<!-- discovery: discovery-002 -->
# Repository structure

Commit `79d4ec08c53aad517333c698db7573699118e639`. Discovery roots: `backend`, `frontend`, `README.md`; 76 tracked files [F-0006]. Generated output (`backend/target`, `frontend/dist`, `frontend/node_modules`, `frontend/.angular`) is not counted: the counts cover tracked files only, and the file-type breakdowns contain no build output [F-0006] [F-0007] [F-0008].

## Top level
| Path | Content | Fact |
|---|---|---|
| `backend/` | Spring Boot service, 51 files (49 Java), 25 of them tests | [F-0007] |
| `frontend/` | Angular app, 24 files (11 `.ts`, 5 `.json`, 4 `.css`, 4 `.html`), no tests | [F-0008] |
| `README.md` | Overview and run commands; out of date on endpoints | [F-0011] [F-0013] [F-0015] |

## Backend layout
* `backend/pom.xml`: Maven build [F-0009].
* `backend/src/main/resources/application.properties`: application name, port and CORS origin property [F-0018] [F-0019].
* `backend/src/main/java/com/serviceforge/`: `ServiceForgeApplication` plus packages split by layer: `controller`, `data`, `dto`, `exception`, `model`, `service` [F-0016] [F-0020].
* `backend/src/test/java/com/serviceforge/`: tests in `controller` (18), `service` (5), `model` (1) and `dto` (1) [F-0207].

### Backend components
| Component | Role | Fact |
|---|---|---|
| `TechnicianController` | `/api/technicians` read endpoints | [F-0021] |
| `JobController` | `POST /api/jobs`, maps `IllegalArgumentException` to 404 and `IllegalStateException` to 409 | [F-0022] |
| `PartsController` | `/api/parts` and `/api/jobs/{jobId}/reservations` | [F-0023] |
| `JobStatusController` | `PATCH /api/jobs/{jobId}/status`: closes a job as COMPLETED or CANCELLED through `PartsReservationService`; catches no exception itself | [F-0206] |
| `ApiExceptionHandler` | Global `@RestControllerAdvice` for all controllers: bean-validation failures, unreadable bodies, parameter type mismatches and `InvalidRequestException` map to 400; `NotFoundException` to 404; `ConflictException` to 409; all with an `ApiError` body | [F-0029] |
| `TechnicianAvailabilityService` | Used by `TechnicianController` and `JobController`; reads and writes through `MockDataStore` | [F-0046] |
| `PartsReservationService` | Used by `PartsController` and `JobStatusController`; reads and changes parts state through `MockDataStore` under a private lock | [F-0047] [F-0027] [F-0206] |
| `MockDataStore` | In-memory store, seeded at startup with 3 technicians, 3 jobs and 5 parts | [F-0024] [F-0025] [F-0026] |

`MockDataStore` carries a comment that the parts state is not thread-safe and is reached only through `PartsReservationService`; that service holds a private `ReentrantLock` around its operations [F-0027].

## Frontend layout
* `frontend/package.json`, `frontend/angular.json`: package and Angular CLI configuration [F-0010] [F-0036].
* `frontend/src/main.ts`: bootstraps `AppModule` [F-0030].
* `frontend/src/app/`: root component, `technician-calendar/`, `stock-view/`, `services/`, `models/` [F-0038].
* `frontend/src/app/app.module.ts`: declares the three components [F-0031].
* `frontend/src/app/services/`: `TechnicianService` [F-0034] and `PartsService` [F-0035].
* `frontend/src/environments/environment.ts`: API base URL [F-0033].
* `AppComponent` refreshes the stock view after a reservation: it binds the calendar's `reserved` event to `onReserved`, which reloads the stock view [F-0039].

## Data flow
Angular services call the REST API at `http://localhost:8080/api` [F-0033] [F-0034] [F-0035]. Controllers delegate to services [F-0046] [F-0047], and the services read and write the in-memory `MockDataStore` [F-0024] [F-0046] [F-0047].

## Not covered by discovery
* Owners of modules [F-0042].
* Deployment and CI files outside the discovery roots [F-0043].
