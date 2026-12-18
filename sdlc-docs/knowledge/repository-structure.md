<!-- discovery: discovery-003 -->
# Repository structure

Commit `1434933c2f331fafdbbf54d05ca6c1669e0e2894`. Discovery roots: `backend`, `frontend`, `e2e`, `README.md`; 110 tracked files [F-0006]. The counts cover tracked files only, so generated output (`backend/target`, `frontend/node_modules`, `frontend/dist`) is not included [F-0006] [F-0007] [F-0010].

## Top level
| Path | Content | Fact |
|---|---|---|
| `backend/` | Spring Boot service, 67 files (65 Java), 35 of them tests | [F-0007] [F-0289] |
| `frontend/` | React app (Vite, TypeScript), 31 files, seven of them tests | [F-0305] [F-0299] |
| `e2e/` | Playwright suite, 11 files, five spec files | [F-0231] [F-0276] |
| `README.md` | Overview and run commands; out of date on endpoints and on what is built | [F-0011] [F-0233] [F-0015] |

## Backend layout
* `backend/pom.xml`: Maven build, Java 21, Spring Boot parent 4.0.10 [F-0009].
* `backend/src/main/resources/application.properties`: application name, port and the unused CORS origin property [F-0018] [F-0019] [F-0044].
* `backend/src/main/java/com/serviceforge/`: `ServiceForgeApplication`, `ClockConfig`, and packages split by layer: `controller`, `data`, `dto`, `exception`, `model`, `service` [F-0016] [F-0020] [F-0286].
* `backend/src/test/java/com/serviceforge/`: 35 test files in `controller` (24), `service` (6), `model` (2), `dto` (1), the root package (1) and `testsupport` (1) [F-0289].

### Backend components
| Component | Role | Fact |
|---|---|---|
| `TechnicianController` | `/api/technicians` read endpoints; the jobs endpoint returns jobs with their SLA state and has no paging although a comment says "paged job list" | [F-0021] [F-0280] [F-0281] |
| `JobController` | `POST /api/jobs` with an optional priority; maps `IllegalArgumentException` to 404 and `IllegalStateException` to 409 | [F-0022] [F-0279] |
| `PartsController` | `/api/parts` and `/api/jobs/{jobId}/reservations` | [F-0023] |
| `JobStatusController` | `PATCH /api/jobs/{jobId}/status`: closes a job as COMPLETED or CANCELLED through `PartsReservationService`; catches no exception itself | [F-0312] |
| `ApiExceptionHandler` | Global `@RestControllerAdvice`: bean-validation failures, unreadable bodies, parameter type mismatches and `InvalidRequestException` map to 400; `NotFoundException` to 404; `ConflictException` to 409; all with an `ApiError` body | [F-0029] |
| `TechnicianAvailabilityService` | Booking and job reads; reads and writes through `MockDataStore` | [F-0046] |
| `PartsReservationService` | Parts reservations and job status change; changes state through `MockDataStore` under a private lock | [F-0047] [F-0027] [F-0313] |
| `SlaJobMapper` | Turns a stored `Job` into a `JobView` with `slaState`; used by `JobController` and `TechnicianController` | [F-0284] [F-0285] |
| `SlaCalculator` (model package) | Pure SLA rules: due time by priority (P1 four hours, P2 eight business hours, P3 three business days) and the state rule | [F-0282] [F-0283] |
| `ClockConfig` | The one `Clock` bean, server local time | [F-0286] |
| `MockDataStore` | In-memory store, seeded at startup with technicians, jobs and parts (seed counts carried forward from the baseline, not re-read) | [F-0024] [F-0025] [F-0026] |

Package contents: `model` holds ten types [F-0287]; `service` holds three public classes [F-0288]; `controller` holds five classes [F-0212]; `dto` holds six types [F-0211]; `data` holds one class [F-0105]; `exception` holds three types [F-0108].

`MockDataStore` carries a comment that the parts state is not thread-safe and is reached only through `PartsReservationService`, which holds a private `ReentrantLock` around its operations [F-0027].

## Frontend layout
* `frontend/package.json`, `frontend/vite.config.ts`: package, scripts and Vite/Vitest configuration [F-0239] [F-0240] [F-0241].
* `frontend/src/main.tsx`: mounts `App` [F-0242].
* `frontend/src/App.tsx`: root component; renders `TechnicianCalendar` and `StockView`, and reloads the stock view after a reservation through a counter [F-0243].
* `frontend/src/components/`: `TechnicianCalendar`, `ReserveForm`, `StockView`, `SlaBadge`, with CSS and test files [F-0305] [F-0256].
* `frontend/src/hooks/`: `useTechnicianCalendar` (booking and reservation state and actions) and `useStock` [F-0253] [F-0254].
* `frontend/src/services/`: `http.ts` (the only `fetch` call), `technicianService.ts`, `partsService.ts` [F-0247] [F-0249] [F-0250] [F-0251].
* `frontend/src/lib/jobs.ts`: small helpers `sortJobsByStart`, `canReserve`, `jobLabel`, `formatDue` [F-0257].
* `frontend/src/types.ts` and `frontend/src/config.ts`: shared types and the API base URL [F-0255] [F-0246].
* Dependencies between these files, by import: [F-0258].

## e2e layout
* `e2e/playwright.config.ts`: starts the backend jar on port 18080 and the frontend dev server, with `workers: 1`; Windows/PowerShell only [F-0273] [F-0274].
* `e2e/package.json`: `@playwright/test` only [F-0275].
* Spec files: `booking`, `control`, `load`, `reserve`, `stock` [F-0276].

## Data flow
The frontend services call the REST API at `http://localhost:8080/api` unless `VITE_API_BASE_URL` is set [F-0246] [F-0250] [F-0251]. Controllers delegate to services [F-0046] [F-0047], and the services read and write the in-memory `MockDataStore` [F-0024]. Job responses pass through `SlaJobMapper` [F-0285]. Flows in detail: booking [F-0259], reservation [F-0260], reads [F-0261], errors [F-0262].

## Not covered by discovery
* Owners of modules [F-0042].
* Deployment and CI files outside the discovery roots [F-0043].
* Backend facts carried forward from the baseline were not re-read in this refresh. Where a row above cites one (for example `MockDataStore` seed contents), it may be out of date.
