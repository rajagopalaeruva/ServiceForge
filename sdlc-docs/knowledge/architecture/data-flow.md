<!-- discovery: discovery-001 -->
# Data flow

Commit 3bf67833920f2ee4e84bfb3364ef7b932590b89c. Flows are traced from code reading only; nothing was run (Inferred) [F-0128].

## Startup
```mermaid
flowchart LR
  A["ServiceForgeApplication starts"] --> B["MockDataStore created"]
  %% [F-0016][F-0024]
  B --> C["seed(): seedParts() (5 parts) first, then 3 technicians and 3 jobs"]
  %% [F-0121][F-0025][F-0026]
```
Data is rebuilt on each start; seeded job times use the start date [F-0121][F-0100]. Job ids continue from 4 [F-0093]. Reservations start empty [F-0121][F-0088].

## Book a job (POST /api/jobs)
```mermaid
sequenceDiagram
  participant U as TechnicianCalendarComponent
  participant T as TechnicianService
  participant C as JobController
  participant S as TechnicianAvailabilityService
  participant D as MockDataStore
  U->>T: bookJob
  %% [F-0110]
  T->>C: POST /api/jobs
  %% [F-0034][F-0052]
  C->>S: bookJob
  %% [F-0046]
  S->>S: technician exists, then time range, then conflict (+45 min)
  %% [F-0065][F-0064]
  S->>D: save
  %% [F-0046]
  C-->>T: 201 Job, or ApiError 400 / 404 / 409
  %% [F-0052][F-0118]
```
Booking is not guarded by a lock [F-0066].

## Reserve parts (POST /api/jobs/{jobId}/reservations)
```mermaid
sequenceDiagram
  participant U as TechnicianCalendarComponent
  participant P as PartsService
  participant C as PartsController
  participant S as PartsReservationService
  participant D as MockDataStore
  participant A as AppComponent
  participant K as StockViewComponent
  U->>P: getParts (startReserve, fills the part dropdown)
  %% [F-0110][F-0130]
  P->>C: GET /api/parts
  %% [F-0053][F-0130]
  U->>P: confirmReservation
  %% [F-0110][F-0119]
  P->>C: POST /api/jobs/{jobId}/reservations
  %% [F-0035][F-0054]
  C->>S: reserve
  %% [F-0047]
  S->>S: take lock, validate in fixed order
  %% [F-0027][F-0086]
  S->>D: applyReservation (once)
  %% [F-0089][F-0088]
  C-->>P: 201 ReservationResult, or ApiError 400 / 404 / 409
  %% [F-0054][F-0055]
  U->>A: reserved event
  %% [F-0039]
  A->>K: loadParts
  %% [F-0039]
  K->>P: GET /api/parts
  %% [F-0111][F-0053]
```

## Read flows
| Flow | Path | Facts |
|---|---|---|
| Technicians | TechnicianCalendarComponent, TechnicianService, GET /api/technicians, TechnicianController, TechnicianAvailabilityService, MockDataStore | [F-0049][F-0130] |
| A technician's jobs | same chain, GET /api/technicians/{id}/jobs | [F-0051][F-0130] |
| Parts stock (stock view) | StockViewComponent, PartsService, GET /api/parts, PartsReservationService.listStock, a copy of store data | [F-0053][F-0087][F-0130] |
| Parts list for the reserve form | TechnicianCalendarComponent.startReserve, PartsService.getParts, GET /api/parts, same chain as above | [F-0110][F-0130] |
| No frontend caller | GET /api/technicians/{id}, GET /api/jobs/{jobId}/reservations | [F-0057] |

## Errors
Services throw NotFoundException, ConflictException or InvalidRequestException; ApiExceptionHandler maps them to 404, 409 and 400 with an ApiError. Feature 1 controllers map some 404 and 409 themselves [F-0122][F-0063]. The components show `err.error.message` [F-0081]. For 405, 415 and unknown routes the body is Unknown [F-0102][F-0059]. Two more failures have no handler: the defensive IllegalArgumentException in `PartsReservationService.reserve` and the IllegalStateException from `MockDataStore.applyReservation`. By the code read their response is not an ApiError; the actual body is Unknown, and both are expected to be unreachable after validation passes [F-0132][F-0061][F-0089][F-0102].

## Data at rest
All data stays in process memory: technicians and jobs in lists, parts in two maps, reservations in a map keyed by job id [F-0092]. Nothing is written elsewhere [F-0124]. Stored relations are by id. Service code checks them; the store itself checks only that each reserved part exists, and does not check technician or job ids [F-0203]. Which code, if any, changes a job status is Unknown [F-0101].
