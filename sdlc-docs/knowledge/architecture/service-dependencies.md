<!-- discovery: discovery-001 -->
# Service dependencies

Commit 3bf67833920f2ee4e84bfb3364ef7b932590b89c. The system has no separate services; the two "services" below are Spring beans in one process [F-0116]. Dependencies are taken through constructors [F-0072].

## Backend class dependencies
| Component | Depends on | Facts |
|---|---|---|
| TechnicianController | TechnicianAvailabilityService | [F-0046] |
| JobController | TechnicianAvailabilityService | [F-0046] |
| PartsController | PartsReservationService | [F-0047] |
| TechnicianAvailabilityService | MockDataStore | [F-0046] |
| PartsReservationService | MockDataStore (including `findJob` on jobs written by Feature 1) | [F-0047][F-0126] |
| ApiExceptionHandler | exception types, ApiError | [F-0029][F-0077] |
| MockDataStore | model types only | [F-0109] |

## Package direction (Inferred, no tool run)
controller uses service, dto, model, exception; service uses data, dto, model, exception; data uses model; model uses nothing in the project [F-0109]. PartsReservationService imports the request DTOs [F-0109], so the service layer depends on the controller-facing DTOs.

## Frontend dependencies
| Component | Depends on | Facts |
|---|---|---|
| AppComponent | TechnicianCalendarComponent (event), StockViewComponent (method call) | [F-0039] |
| TechnicianCalendarComponent | TechnicianService, PartsService | [F-0082][F-0110] |
| StockViewComponent | PartsService | [F-0082][F-0111] |
| TechnicianService, PartsService | HttpClient, `environment.apiBaseUrl` | [F-0080] |

## Cross-process
Frontend services depend on the backend REST API at a fixed address [F-0033][F-0115]. The backend does not call the frontend.

## External libraries
Backend: spring-boot-starter-web, -validation, -test on Spring Boot parent 3.2.5, Java 17 [F-0009]. Frontend: Angular 17.3, rxjs 7.8, zone.js, TypeScript 5.4 [F-0010][F-0037]. `@angular/router` is declared but appears unused [F-0032].

## Coupling worth a human look
* Reservation depends on jobs created by booking; the two paths use different locking (lock versus none) over the same store [F-0067][F-0126].
* The service layer imports DTOs [F-0109].

## Unknown
Third-party dependency versions beyond the declared ones, and known vulnerabilities, were not examined [F-0009][F-0010].
