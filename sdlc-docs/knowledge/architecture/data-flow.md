<!-- discovery: discovery-002 -->
# Data flow

Commit 79d4ec08c53aad517333c698db7573699118e639 (rescan; first pass at 3bf67833, flows other than the status change are carried over). Flows are traced from code reading only; nothing was run (Inferred) [F-0128].

Citations: in the three sequence diagrams the participants are covered by the cited messages that name them; each flowchart node is covered by the comment under its edge.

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

## Change a job's status (PATCH /api/jobs/{jobId}/status)
```mermaid
sequenceDiagram
  participant X as Any HTTP client (no frontend caller)
  participant C as JobStatusController
  participant S as PartsReservationService
  participant D as MockDataStore
  X->>C: PATCH /api/jobs/{jobId}/status
  %% [F-0206][F-0214]
  C->>C: parseTarget: only the text COMPLETED or CANCELLED, else 400
  %% [F-0206]
  C->>S: changeJobStatus(jobId, target)
  %% [F-0213]
  S->>S: take lock, job must exist (404), job must be SCHEDULED (409)
  %% [F-0210]
  S->>D: findJob
  %% [F-0210]
  S->>S: Job.setStatus(target) on the found Job object
  %% [F-0210][F-0213]
  C-->>X: 200 Job, or ApiError 400 / 404 / 409 from ApiExceptionHandler
  %% [F-0206]
```
In the backend main code, by a text search of `setStatus`, a job leaves `SCHEDULED` only through this call; seeding was not re-read (see Data at rest) [F-0213]. It cannot return to `SCHEDULED`, because a job that is not `SCHEDULED` is rejected with 409. Parts and reservations are not touched [F-0210][F-0213]. A non-numeric `jobId` or an unreadable body gives 400 first, before `parseTarget` runs [F-0058]. Then the status value is checked before the job is looked up, so a bad value on an unknown job gives 400 [F-0206]. No frontend source calls the endpoint [F-0214]. The CORS method list omits PATCH, so what a browser at `http://localhost:4200` would get is Unknown; nothing was run [F-0216].

## Read flows
| Flow | Path | Facts |
|---|---|---|
| Technicians | TechnicianCalendarComponent, TechnicianService, GET /api/technicians, TechnicianController, TechnicianAvailabilityService, MockDataStore | [F-0049][F-0130] |
| A technician's jobs | same chain, GET /api/technicians/{id}/jobs | [F-0051][F-0130] |
| Parts stock (stock view) | StockViewComponent, PartsService, GET /api/parts, PartsReservationService.listStock, a copy of store data | [F-0053][F-0087][F-0130] |
| Parts list for the reserve form | TechnicianCalendarComponent.startReserve, PartsService.getParts, GET /api/parts, same chain as above | [F-0110][F-0130] |
| No frontend caller | GET /api/technicians/{id}, GET /api/jobs/{jobId}/reservations | [F-0057] |

## Errors
Services throw NotFoundException, ConflictException or InvalidRequestException; ApiExceptionHandler maps them to 404, 409 and 400 with an ApiError. `JobStatusController` catches nothing and relies on this mapping [F-0206]. Feature 1 controllers map some 404 and 409 themselves [F-0122][F-0063]. The components show `err.error.message` [F-0081]. For 405, 415 and unknown routes the body is Unknown [F-0102][F-0059]. Two more failures have no handler: the defensive IllegalArgumentException in `PartsReservationService.reserve` and the IllegalStateException from `MockDataStore.applyReservation`. By the code read their response is not an ApiError; the actual body is Unknown, and both are expected to be unreachable after validation passes [F-0132][F-0061][F-0089][F-0102].

## Data at rest
All data stays in process memory: technicians and jobs in lists, parts in two maps, reservations in a map keyed by job id [F-0092]. Nothing is written elsewhere [F-0124]. Stored relations are by id. Service code checks them; the store itself checks only that each reserved part exists, and does not check technician or job ids [F-0203]. A job's status does change after booking: `changeJobStatus` sets `COMPLETED` or `CANCELLED` on a `SCHEDULED` job [F-0210][F-0213]; this answers the first pass's unknown F-0101. Whether seeding sets any other status was not re-read [F-0213].
