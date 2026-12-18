<!-- discovery: discovery-003 -->
# API inventory

Eight HTTP endpoints, in four controllers [F-0307][F-0306]. Error rules are human-written in [`api-error-contract.md`](../development/api-error-contract.md); this file records what the code does. Refresh at commit 1434933c (branch final/discovery-003) of baseline v2 (commit 67395df). Checked against the controller code, read statically, nothing run. The earlier documents counted seven and then eight endpoints; the count is still eight, but three of them changed with feature 4 (SLA): the three job endpoints now return SLA fields, and `POST /api/jobs` takes a `priority` [F-0279][F-0280][F-0312].

## Endpoints

| Method and path | Controller method | Request | Success response | Error responses |
|---|---|---|---|---|
| GET `/api/technicians` | `TechnicianController.getAllTechnicians` | none | 200 `List<Technician>` [F-0316] | none of its own [F-0316] |
| GET `/api/technicians/{id}` | `TechnicianController.getTechnician` | path `id` (Long) | 200 `Technician` [F-0317] | 404 `ApiError` "No technician with id {id}", built in the controller [F-0317]; non-numeric id gives 400 from `ApiExceptionHandler` [F-0029] |
| GET `/api/technicians/{id}/jobs` | `TechnicianController.getJobsForTechnician` | path `id` (Long) | 200 `List<Job>`, every job of the technician, each passed through `SlaJobMapper.toView`, so each carries `slaState` [F-0280][F-0285] | 404 `ApiError`, built in the controller [F-0280]; non-numeric id gives 400 [F-0029]. No paging, although the class comment says "paged job list" [F-0280][F-0281] |
| POST `/api/jobs` | `JobController.bookJob` | `@Valid BookJobRequest`: `technicianId`, `customerName`, `startTime`, `endTime`, and optional `priority` [F-0279][F-0318] | 201 job as a `JobView` with `slaState` [F-0279][F-0284] | see below |
| GET `/api/parts` | `PartsController.listParts` | none | 200 `List<Part>` (`id`, `name`, `available`), ascending id [F-0053] | none of its own [F-0053] |
| POST `/api/jobs/{jobId}/reservations` | `PartsController.reserve` | path `jobId`; `@Valid ReserveRequest` with `lines[]` of `partId`, `quantity` [F-0054][F-0074] | 201 `ReservationResult` (`jobId`, `reserved[]`) [F-0054] | see below |
| GET `/api/jobs/{jobId}/reservations` | `PartsController.getJobReservations` | path `jobId` | 200 `List<Reservation>` (`partId`, `quantity`), ascending part id, empty if none [F-0056] | 404 unknown job; non-numeric id gives 400 [F-0056] |
| PATCH `/api/jobs/{jobId}/status` | `JobStatusController.changeStatus` | path `jobId`; body `JobStatusRequest` with `status`, accepted only as the text `COMPLETED` or `CANCELLED` [F-0312][F-0211] | 200 job as a `JobView` with `slaState` and the new `closedAt` [F-0312][F-0313] | see below |

The declared return type of `changeStatus` is `ResponseEntity<Job>`, while the body is a `JobView` [F-0307][F-0312].

### Job fields in responses (feature 4)
A job carries `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`, `priority`, `createdAt`, `slaDueAt` and `closedAt`; the three job endpoints add `slaState`. The names follow the getters; no response was captured [F-0320][F-0309].
- `status`: `SCHEDULED`, `COMPLETED` or `CANCELLED` [F-0309].
- `priority`: `P1`, `P2` or `P3` [F-0309].
- `slaState`: `MET`, `BREACHED`, `AT_RISK`, `ON_TRACK` or `NOT_APPLICABLE` [F-0255]. The backend rules: `NOT_APPLICABLE` for a `CANCELLED` job; for a `COMPLETED` job `BREACHED` when it closed after the due time, otherwise `MET`; for a `SCHEDULED` job `BREACHED` after the due time, `AT_RISK` at the due time or when less than 50 percent of the window is left, otherwise `ON_TRACK` [F-0283].
- `slaDueAt`: P1 is created plus 4 hours; P2 is 8 business hours (09:00 to 17:00, Monday to Friday); P3 is 3 business days later at the same time of day, and a P3 job booked on a Saturday or Sunday counts from the next business day at 09:00. Public holidays are not considered [F-0282].
- `createdAt` comes from the clock at booking; `closedAt` is null for a new job and is set to the clock time by the status change [F-0319][F-0313]. Time is server local time [F-0286].
- Jobs seeded at startup have priority `P3`, `createdAt` one day before the start and `closedAt` null [F-0323].
- The JSON text of the date-time fields is Unknown [F-0324].

### POST /api/jobs errors, in the order the code checks them
1. 400: failed bean validation or an unreadable body [F-0029][F-0058].
2. 400: `priority` sent but not exactly the text `P1`, `P2` or `P3` (message `priority must be P1, P2 or P3`). A missing key gives `P3`; a JSON null counts as sent and is rejected [F-0279][F-0318]. This runs before the service, so a bad priority on an unknown technician gives 400 [F-0279].
3. 404: unknown technician (caught `IllegalArgumentException`) [F-0279][F-0319].
4. 400: `endTime` not after `startTime`, from `InvalidRequestException` via the shared handler; it is checked after the technician, so an unknown technician with a bad range gives 404 [F-0319][F-0029].
5. 409: conflict with an existing job of the technician, including the 45-minute travel buffer (caught `IllegalStateException`) [F-0279][F-0319][F-0064].

### PATCH status errors, in the order the code checks them
1. 400: non-numeric `jobId` or an unreadable body [F-0058].
2. 400: `status` other than `COMPLETED` or `CANCELLED`. `parseTarget` runs before `changeJobStatus`, so a bad value on an unknown job gives 400, not 404 [F-0312].
3. 404: unknown job [F-0313].
4. 409: job not `SCHEDULED`, also when the target equals its status [F-0313].
The controller catches nothing; `ApiExceptionHandler` maps the errors [F-0312]. Whether a missing body reaches the handler is Spring behaviour, not run.

### Reserve endpoint errors, in the order the service checks them [F-0055][F-0086]
1. 400: validation, unreadable body, or a quantity that is not a whole number (strict integer reading, now written against Jackson 3 packages) [F-0055][F-0075][F-0322].
2. 404: unknown job, then unknown part (lowest id first).
3. 409: job not `SCHEDULED`, then insufficient stock (first short part by ascending id).

All error bodies are `ApiError` with one `message` field [F-0211].

## Access control
No authentication or authorization was found on any of the eight endpoints: no security dependency, annotation, filter or interceptor in `backend/src/main`. Three of them change data: `POST /api/jobs`, `POST /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status`. The CORS mapping for `http://localhost:4200` limits browsers only [F-0292][F-0293][F-0017]. This is an absence check; nothing was run.

## Shared error mapping
`ApiExceptionHandler` maps six exception types to 400, 404 or 409 with an `ApiError` body [F-0029][F-0058]. It has no handler for `IllegalArgumentException`, `IllegalStateException`, 405, 415 or a generic `Exception` [F-0058]. `JobController` and `TechnicianController` still build their own 404 and 409 [F-0262].

## Where the code and the rules differ
- The rule says every 4xx response carries an `ApiError`. Wrong method (405), unsupported media type (415) and unknown routes have no handler, so they are expected to return Spring's default body. Inferred, not run [F-0059].
- The defensive `IllegalArgumentException` in `reserve` has no mapping, and its Javadoc says it is a 400. It is unlikely to be reached because bean validation rejects the same inputs first [F-0060][F-0061].
- The rule keeps the controller-local 404 and 409 handling in `JobController` and `TechnicianController` until a later decision; the code still does that [F-0062][F-0063].
- Booking conflicts: the interval and 45-minute buffer match [`booking-conflicts.md`](../development/booking-conflicts.md) [F-0064][F-0319]. Bookings are not made atomic under concurrency, which the rule leaves out of scope [F-0066].

## Callers
The frontend calls five of the eight endpoints: `GET /api/technicians`, `GET /api/technicians/{id}/jobs`, `POST /api/jobs`, `GET /api/parts` and `POST /api/jobs/{jobId}/reservations`. `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` have no frontend caller [F-0252][F-0261][F-0250][F-0251]. The README lists three endpoints (the two technician reads and `POST /api/jobs`) and its `POST` example has no `priority` [F-0014][F-0015].

## Unknown
- Real response bodies for unhandled failures [F-0102].
- The JSON text of the date-time fields [F-0324].
- Who owns each endpoint [F-0042].
