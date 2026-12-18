<!-- discovery: discovery-003 -->
# Service dependencies

As built at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Dependencies come from imports, constructors and configuration. Each row is **Inferred** (from the listed facts) unless it says **Discovered**. No code was run.

## Runtime dependencies between processes
| From | To | How | Facts |
|---|---|---|---|
| Browser page (React app) | Backend on port 8080 | `fetch` on `apiBaseUrl`, default `http://localhost:8080/api`, overridable with `VITE_API_BASE_URL`; cross-origin, no proxy | [F-0246][F-0247][F-0264] |
| Backend | Frontend origin | Allows only `http://localhost:4200` for GET, POST, PUT, DELETE, OPTIONS on `/api/**` (PATCH not listed) | [F-0017][F-0216] |
| Playwright e2e | Backend jar and frontend dev server | Starts both; backend on port 18080, frontend with `VITE_API_BASE_URL=http://localhost:18080/api` | [F-0273] |
| Backend | Database, queue, cache, outbound HTTP | None found | [F-0235][F-0294][F-0295] |

## Backend package dependencies
Controller uses service, dto, model and exception; service uses data, dto, model and exception; data uses model only; model uses no other project package; the root package (`ClockConfig`) uses model [F-0109][F-0328]. No cycle was seen; no tool was run [F-0109].

## Backend class dependencies
| Class | Depends on | Facts |
|---|---|---|
| `TechnicianController` | `TechnicianAvailabilityService`, `SlaJobMapper` | [F-0046][F-0285] |
| `JobController` | `TechnicianAvailabilityService`, `SlaJobMapper`, `SlaCalculator` (default clock for its short constructor) | [F-0046][F-0285][F-0306] |
| `JobStatusController` | `PartsReservationService`, `SlaJobMapper` | [F-0312] |
| `PartsController` | `PartsReservationService` | [F-0047] |
| `TechnicianAvailabilityService` | `MockDataStore`, `Clock`, `SlaCalculator` | [F-0046][F-0319][F-0321] |
| `PartsReservationService` | `MockDataStore`, `Clock`; request DTOs | [F-0047][F-0313][F-0321][F-0109] |
| `SlaJobMapper` | `Clock`, `SlaCalculator` | [F-0284][F-0321] |
| `ClockConfig` | `SlaCalculator.SYSTEM_CLOCK` | [F-0286][F-0328] |
| `ApiExceptionHandler` | `ApiError`, the three exception types | [F-0029] |
| Backend services | each other: none | [F-0298] |

No controller touches `MockDataStore` [F-0085].

## Frontend dependencies (by import)
`App` uses `TechnicianCalendar` and `StockView`; `TechnicianCalendar` uses `useTechnicianCalendar`, `ReserveForm` and `SlaBadge`; `StockView` uses `useStock`; `useTechnicianCalendar` uses `lib/jobs`, `partsService`, `technicianService` and `services/http`; `useStock` uses `partsService` and `services/http`; both services use `services/http`, which uses `config` [F-0258]. Runtime packages: `react` and `react-dom` only [F-0241]. `ReserveForm` imports were not read [F-0258].

## Third-party dependencies (Discovered)
* Backend: `spring-boot-starter-webmvc`, `spring-boot-starter-validation`, and test starters `spring-boot-starter-test` and `spring-boot-starter-webmvc-test`; parent `spring-boot-starter-parent` 4.0.10, Java 21 [F-0009][F-0237][F-0238].
* Frontend: React 19, Vite 8, TypeScript 7, Vitest 5, Testing Library [F-0241].
* e2e: `@playwright/test` [F-0275].
* Support status and end-of-life of these versions is Unknown [F-0272].
