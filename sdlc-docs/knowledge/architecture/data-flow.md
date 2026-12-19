<!-- discovery: discovery-004 -->
# Data flow
Commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c (refresh; the previous pass was at 79d4ec08). Flows are traced from code reading only; nothing was run (Inferred) [F-0128][F-0300].
Citations: in the sequence diagrams the participants are covered by the cited messages that name them; each flowchart node is covered by the comment under its edge.
## Startup
```mermaid
flowchart LR
  A["ServiceForgeApplication starts"] --> B["MockDataStore created"]
  %% [F-0016][F-0024]
  B --> C["seed(): seedParts() (5 parts) first, then 3 technicians and 3 jobs"]
  %% [F-0121][F-0025][F-0026]
```
Data is rebuilt on each start; seeded job times use the start date [F-0121][F-0100]. Seeded jobs use the short Job constructor: priority P3, createdAt one day before the start [F-0280]. Job ids continue from 4 [F-0093]. Reservations start empty [F-0121][F-0088].
## Book a job (POST /api/jobs)
```mermaid
sequenceDiagram
  participant U as useTechnicianCalendar
  participant T as technicianService
  participant C as JobController
  participant S as TechnicianAvailabilityService
  participant M as SlaJobMapper
  participant D as MockDataStore
  U->>T: bookJob (with priority, default P3)
  %% [F-0293][F-0267]
  T->>C: POST /api/jobs
  %% [F-0251][F-0275]
  C->>C: parsePriority: missing key gives P3, only the text P1, P2 or P3 else 400
  %% [F-0276][F-0316]
  C->>S: bookJob
  %% [F-0046][F-0293]
  S->>S: technician exists, then time range, then conflict (+45 min)
  %% [F-0065][F-0064]
  S->>S: createdAt from the clock, due time from SlaCalculator.dueAt
  %% [F-0293][F-0284]
  S->>D: save
  %% [F-0046]
  C->>M: toView(job)
  %% [F-0286]
  C-->>T: 201 job with slaState, or ApiError 400 / 404 / 409
  %% [F-0275][F-0293]
```
Booking is not guarded by a lock [F-0066].
## Reserve parts (POST /api/jobs/{jobId}/reservations)
```mermaid
sequenceDiagram
  participant U as useTechnicianCalendar
  participant P as partsService
  participant C as PartsController
  participant S as PartsReservationService
  participant D as MockDataStore
  participant A as App
  participant K as StockView
  U->>P: getParts (startReserve, fills the part dropdown)
  %% [F-0268][F-0294]
  P->>C: GET /api/parts
  %% [F-0053][F-0252]
  U->>P: submitReserve, review then confirm
  %% [F-0309]
  P->>C: POST /api/jobs/{jobId}/reservations
  %% [F-0252][F-0054]
  C->>S: reserve
  %% [F-0047]
  S->>S: take lock, validate in fixed order
  %% [F-0027][F-0086]
  S->>D: applyReservation (once)
  %% [F-0089][F-0088]
  C-->>P: 201 ReservationResult, or ApiError 400 / 404 / 409
  %% [F-0054][F-0055]
  U->>A: onReserved
  %% [F-0309][F-0244]
  A->>K: stockReload counter changes
  %% [F-0244][F-0269]
  K->>P: GET /api/parts (useStock reloads)
  %% [F-0269][F-0053]
```
## Change a job's status (PATCH /api/jobs/{jobId}/status)
```mermaid
sequenceDiagram
  participant X as Any HTTP client (no frontend caller)
  participant C as JobStatusController
  participant S as PartsReservationService
  participant M as SlaJobMapper
  X->>C: PATCH /api/jobs/{jobId}/status
  %% [F-0288][F-0253]
  C->>C: parseTarget: only the text COMPLETED or CANCELLED, else 400
  %% [F-0288]
  C->>S: changeJobStatus(jobId, target)
  %% [F-0213][F-0321]
  S->>S: take lock, job must exist (404), job must be SCHEDULED (409)
  %% [F-0289]
  S->>S: closedAt from the clock, then Job.setStatus(target)
  %% [F-0289][F-0312]
  C->>M: toView(job)
  %% [F-0321][F-0286]
  C-->>X: 200 job with slaState, or ApiError 400 / 404 / 409 from ApiExceptionHandler
  %% [F-0288]
```
In the backend main code, by a text search of `setStatus`, a job leaves `SCHEDULED` only through this call [F-0213][F-0312]. It cannot return to `SCHEDULED`, because a job that is not `SCHEDULED` is rejected with 409. Parts and reservations are not touched [F-0289]. A non-numeric `jobId` or an unreadable body gives 400 first, before `parseTarget` runs [F-0058]. Then the status value is checked before the job is looked up, so a bad value on an unknown job gives 400 [F-0288]. No frontend source calls the endpoint [F-0253]. The CORS method list omits PATCH, so what a browser at `http://localhost:4200` would get is Unknown; nothing was run [F-0216][F-0229].
## SLA state on read
Every response that carries a job (booking, status change, a technician's jobs) goes through `SlaJobMapper.toView`: status once, then closedAt once, the clock once; `SlaCalculator.state` gives MET, BREACHED, AT_RISK, ON_TRACK or NOT_APPLICABLE; nothing is written [F-0286][F-0285][F-0284]. GET /api/technicians and GET /api/technicians/{id} do not carry jobs [F-0049][F-0050].
## Read flows
| Flow | Path | Facts |
|---|---|---|
| Technicians | useTechnicianCalendar, technicianService, GET /api/technicians, TechnicianController, TechnicianAvailabilityService, MockDataStore | [F-0049][F-0294] |
| A technician's jobs | same chain, GET /api/technicians/{id}/jobs, then SlaJobMapper | [F-0274][F-0294] |
| Parts stock (stock view) | StockView, useStock, partsService, GET /api/parts, PartsReservationService.listStock, a copy of store data | [F-0053][F-0087][F-0294] |
| Parts list for the reserve form | useTechnicianCalendar.startReserve, partsService.getParts, GET /api/parts, same chain as above | [F-0268][F-0294] |
| No frontend caller | GET /api/technicians/{id}, GET /api/jobs/{jobId}/reservations | [F-0253] |
## Errors
Services throw NotFoundException, ConflictException or InvalidRequestException; ApiExceptionHandler maps them to 404, 409 and 400 with an ApiError. `JobStatusController` catches nothing and relies on this mapping [F-0288]. `JobController` maps some 404 and 409 itself [F-0310][F-0063]. The frontend shows the ApiError message through `errorMessageOf` [F-0249]. For 405, 415 and unknown routes the body is Unknown [F-0302][F-0059]. Two more failures have no handler: the defensive IllegalArgumentException in `PartsReservationService.reserve` and the IllegalStateException from `MockDataStore.applyReservation`. By the code read their response is not an ApiError; the actual body is Unknown, and both are expected to be unreachable after validation passes [F-0132][F-0061][F-0089][F-0302].
## Data at rest
All data stays in process memory: technicians and jobs in lists, parts in two maps, reservations in a map keyed by job id [F-0092]. Nothing is written elsewhere [F-0124]. Stored relations are by id. Service code checks them; the store itself checks only that each reserved part exists, and does not check technician or job ids [F-0203]. A job's status does change after booking: `changeJobStatus` sets `COMPLETED` or `CANCELLED` on a `SCHEDULED` job and writes its closedAt [F-0289][F-0312]. The SLA state is derived and not at rest [F-0286].
