<!-- discovery: discovery-003 -->
# Module inventory

Refresh at commit 1434933c (branch final/discovery-003) of baseline v2 (commit 67395df). Read statically; nothing was run. The stack is Java 21 with Spring Boot 4.0.10 [F-0009] and React 19 with Vite and TypeScript [F-0010][F-0241]. The repository also holds an `e2e` folder [F-0231].

## Backend (`com.serviceforge`, package by layer [F-0296])
| Package | Contents |
|---|---|
| root | `ServiceForgeApplication`: Spring Boot entry point with the CORS mapping for `http://localhost:4200` [F-0016][F-0017]. `ClockConfig`: a `@Configuration` with one `Clock` bean, server local time [F-0286] |
| `controller` | Five classes: `TechnicianController`, `JobController`, `PartsController`, `JobStatusController` and `ApiExceptionHandler` [F-0306] |
| `service` | Three classes: `TechnicianAvailabilityService` (booking with the 45-minute travel buffer and SLA fields), `PartsReservationService` (stock, reservations and job status change under one `ReentrantLock`) and `SlaJobMapper` (adds `slaState` to a response) [F-0288][F-0319][F-0313][F-0284] |
| `data` | `MockDataStore` [F-0105] |
| `model` | Ten public types: `Technician`, `Job`, `JobStatus`, `JobView`, `Part`, `Priority`, `Reservation`, `ReservationResult`, `SlaCalculator`, `SlaState` [F-0287] |
| `dto` | `ApiError`, `BookJobRequest`, `JobStatusRequest`, `ReserveRequest`, `ReservationLineRequest`, `StrictIntegerDeserializer` [F-0211][F-0318][F-0322] |
| `exception` | `NotFoundException`, `ConflictException`, `InvalidRequestException` [F-0108] |

Dependencies run one way: controller, service, data, model; the services also import the DTOs and exceptions [F-0085][F-0109][F-0296].

### SLA modules (feature 4)
- `SlaCalculator` (model package) computes the due time from the priority and the booking time, and the SLA state from the job status, the due time and the close time [F-0282][F-0283].
- `SlaJobMapper` (service package) turns a stored `Job` into a `JobView`, a read-only copy with `slaState`; it takes no lock and writes nothing [F-0284].
- `JobController`, `JobStatusController` and `TechnicianController` return jobs through the mapper [F-0285][F-0312].
- The `Clock` bean feeds `createdAt` (booking), `closedAt` (status change) and the state calculation (mapper) [F-0321].
- Constructors: `JobController`, `JobStatusController`, `TechnicianAvailabilityService` and `PartsReservationService` each keep a short constructor for existing tests and have one `@Autowired` constructor; no field injection [F-0306].

### Entry points
Eight HTTP endpoints, listed in [api-inventory.md](api-inventory.md) [F-0307]. By a text search of `backend/src/main`, no scheduled job, cache, queue or file access was found [F-0294]. The only non-HTTP entry is the startup seeding in `MockDataStore` [F-0025][F-0323]. These are absence checks, not proofs.

### Backend tests
35 files under `src/test/java/com/serviceforge`: `controller` 24, `service` 6, `model` 2, `dto` 1, root package 1 and `testsupport` 1; three of them are shared helpers [F-0289]. 32 file names end in `Test`, which the default Surefire pattern is expected to pick up [F-0310]. The content of 27 of the 35 was not read [F-0290].

## Frontend (React, Vite [F-0240][F-0242])
`main.tsx` mounts `App` in `StrictMode` [F-0242]. Source layout under `frontend/src` [F-0305]:

| Unit | Role |
|---|---|
| `App.tsx` | Heading, `TechnicianCalendar` and `StockView`; a counter makes the stock view reload after a reservation [F-0243] |
| `components/TechnicianCalendar` | Technician list, jobs table (with the SLA column), booking form, reservation form; uses the hook `useTechnicianCalendar` and the components `ReserveForm` and `SlaBadge` [F-0258][F-0253] |
| `components/SlaBadge` | Shows priority, state symbol and state text of a job, with the due time as hover text; renders nothing without priority and state [F-0256] |
| `components/StockView` | Parts table, empty and error text, refresh button; uses the hook `useStock` [F-0254] |
| `hooks/useTechnicianCalendar`, `hooks/useStock` | Loading, booking and reservation flow, error text [F-0253][F-0254] |
| `services/http.ts`, `technicianService.ts`, `partsService.ts` | All HTTP calls go through `request` in `http.ts` [F-0247][F-0249][F-0250][F-0251] |
| `lib/jobs.ts` | `sortJobsByStart`, `canReserve`, `jobLabel`, `formatDue` [F-0257] |
| `types.ts`, `config.ts` | Shapes used by the UI, including the SLA fields; `apiBaseUrl` [F-0255][F-0246] |

There is no routing [F-0245]. The frontend has seven test files run by Vitest [F-0299]. It calls five of the eight endpoints; `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` have no frontend caller [F-0252][F-0261]. Whether the frontend field names equal the backend JSON was not checked against a response [F-0255].

## End-to-end tests (`e2e`)
A separate package with `@playwright/test` as its only dev dependency [F-0232][F-0275]. Five spec files: `booking`, `control`, `load`, `reserve`, `stock`; their content was not read [F-0276]. The Playwright config starts the backend jar on port 18080 and the frontend with `npm run dev`; the suite is Windows and PowerShell only [F-0273][F-0274]. The command that runs the suite is Unknown [F-0277].

## Differences from the rules
- `stack-conventions.md` omits the `exception` package [F-0068].
- `AGENTS.md` says components hold no business logic. In the React code, `canReserve` is in `lib/jobs.ts` and the booking and reservation flow is in a hook [F-0257][F-0253]. Whether `TechnicianCalendar` or `ReserveForm` holds logic was not checked in full (`ReserveForm.tsx` was not read) [F-0258].
- Javadoc cites `pipeline/` paths that do not exist in the working tree [F-0311].

## Unknown
- Owners of each package and component [F-0042].
- Build tool versions and deployment [F-0271][F-0278].
- The README names work orders, a customer portal and mobile dispatch; no code for them was found. SLA tracking now exists in code [F-0297].
