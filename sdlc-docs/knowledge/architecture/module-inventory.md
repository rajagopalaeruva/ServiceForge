<!-- discovery: discovery-002 -->
# Module inventory

## Backend (`com.serviceforge`, package by layer [F-0020])
| Package | Contents |
|---|---|
| root | `ServiceForgeApplication`: Spring Boot entry point with the CORS mapping [F-0016][F-0017] |
| `controller` | `TechnicianController`, `JobController`, `PartsController`, `JobStatusController` (Feature 3), `ApiExceptionHandler` [F-0212][F-0206] |
| `service` | `TechnicianAvailabilityService` (Feature 1, 45-minute travel buffer), `PartsReservationService` (Feature 2, one `ReentrantLock`; Feature 3 `changeJobStatus` runs under the same lock) [F-0104][F-0210] |
| `data` | `MockDataStore` [F-0105] |
| `model` | `Technician`, `Job`, `JobStatus`, `Part`, `Reservation`, `ReservationResult` [F-0106] |
| `dto` | `ApiError`, `BookJobRequest`, `JobStatusRequest`, `ReserveRequest`, `ReservationLineRequest`, `StrictIntegerDeserializer` [F-0211] |
| `exception` | `NotFoundException`, `ConflictException`, `InvalidRequestException` [F-0108] |

Dependencies run one way: controller, service, data, model. Services also import the DTOs and exceptions [F-0085][F-0109].

Entry points are the eight HTTP endpoints listed in [api-inventory.md](api-inventory.md) [F-0206]. No message handler, event listener or scheduled job was found in the first pass; the only non-HTTP entry is the startup seeding in `MockDataStore`. This is an absence check, not a proof, and it was not repeated for the Feature 3 files [F-0113].

Tests are under `src/test/java/com/serviceforge`: `controller` 18 files, `service` 5, `model` 1, `dto` 1, 25 in all; one controller file, `Feature3HttpSupport`, is a shared helper [F-0207].

## Frontend (Angular, NgModule style [F-0030][F-0031])
| Unit | Role |
|---|---|
| `AppModule` | declares the three components, imports `HttpClientModule` and `FormsModule` [F-0031] |
| `AppComponent` | root; refreshes the stock view when a reservation is made [F-0039] |
| `TechnicianCalendarComponent` | technician list, job list, booking form, reservation form [F-0110] |
| `StockViewComponent` | parts list with available quantities [F-0111] |
| `services/TechnicianService`, `services/PartsService` | all HTTP calls [F-0034][F-0035][F-0080] |
| `models/` | three TypeScript model files [F-0112] |
| `environments/environment.ts` | `apiBaseUrl` [F-0033] |

Routing is not used (inferred) [F-0032]. The frontend has no test files [F-0008][F-0037]. It has no code for the Feature 3 status endpoint [F-0214].

## Differences from the rules
- `stack-conventions.md` omits the `exception` package [F-0068].
- `AGENTS.md` says components hold no business logic; `TechnicianCalendarComponent` holds form state and a status check [F-0083].

## Unknown
- Owners of each package and component [F-0042].
- Build, packaging and deployment [F-0043].
- README areas (work orders, customer portal, SLA, dispatch) have no code [F-0048].
