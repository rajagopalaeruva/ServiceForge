<!-- discovery: discovery-004 -->
# API inventory
Eight HTTP endpoints, in four controllers [F-0215][F-0212]. Error rules are human-written in [`api-error-contract.md`](../development/api-error-contract.md); this file records what the code does. Refresh at commit e38fa37, read statically, nothing run [F-0302][F-0300]. Compared with the previous pass (commit 79d4ec08) the booking and status endpoints now return a job view with SLA fields, and the booking endpoint takes an optional priority [F-0275][F-0288].
## Endpoints
| Method and path | Controller method | Request | Success response | Error responses |
|---|---|---|---|---|
| GET `/api/technicians` | `TechnicianController.getAllTechnicians` | none | 200 `List<Technician>` [F-0049] | none of its own [F-0049] |
| GET `/api/technicians/{id}` | `TechnicianController.getTechnician` | path `id` (Long) | 200 `Technician` [F-0050] | 404 `ApiError` "No technician with id {id}", built in the controller [F-0050]; non-numeric id gives 400 from `ApiExceptionHandler` [F-0029] |
| GET `/api/technicians/{id}/jobs` | `TechnicianController.getJobsForTechnician` | path `id` (Long) | 200 list of jobs with SLA fields, through `SlaJobMapper` [F-0274][F-0317] | 404 `ApiError`, built in the controller [F-0274]; non-numeric id gives 400 [F-0029]. Returns every job in one list, with no paging, although the class comment says "paged job list" [F-0209][F-0208] |
| POST `/api/jobs` | `JobController.bookJob` | `@Valid BookJobRequest`: `technicianId`, `customerName`, `startTime`, `endTime`, optional `priority` [F-0275][F-0074][F-0316] | 201 job with `slaState` [F-0275] | 400 for a `priority` other than the text `P1`, `P2` or `P3` (a missing key gives P3), for failed validation, an unreadable body or end not after start; 404 unknown technician (caught `IllegalArgumentException`); 409 booking conflict (caught `IllegalStateException`) [F-0275][F-0276][F-0064][F-0065] |
| GET `/api/parts` | `PartsController.listParts` | none | 200 `List<Part>` (`id`, `name`, `available`), ascending id [F-0053] | none of its own [F-0053] |
| POST `/api/jobs/{jobId}/reservations` | `PartsController.reserve` | path `jobId`; `@Valid ReserveRequest` with `lines[]` of `partId`, `quantity` [F-0054][F-0074] | 201 `ReservationResult` (`jobId`, `reserved[]`) [F-0054] | see below [F-0055] |
| GET `/api/jobs/{jobId}/reservations` | `PartsController.getJobReservations` | path `jobId` | 200 `List<Reservation>` (`partId`, `quantity`), ascending part id, empty if none [F-0056] | 404 unknown job; non-numeric id gives 400 [F-0056] |
| PATCH `/api/jobs/{jobId}/status` | `JobStatusController.changeStatus` | path `jobId`; body `JobStatusRequest` with `status`, accepted only as the text `COMPLETED` or `CANCELLED` [F-0288][F-0211] | 200 job with the new status, `closedAt` and `slaState` [F-0288][F-0289] | 400 `status must be COMPLETED or CANCELLED` for any other value; 404 unknown job; 409 job not `SCHEDULED`, also when the target equals its status. Also 400 for a non-numeric `jobId` and for an unreadable body [F-0058]. The controller catches nothing; `ApiExceptionHandler` maps the errors [F-0288][F-0289]. Order: see below |
The fields of a job in a response are `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`, `priority`, `createdAt`, `slaDueAt`, `closedAt` and `slaState` (inferred from the getters) [F-0317][F-0280].
### Booking: how the SLA fields are set [F-0293][F-0284]
`createdAt` is the clock's time when the job is booked; `slaDueAt` is P1 four hours later, P2 eight business hours (09:00 to 17:00, Monday to Friday) later, P3 three business days later at the same time of day (a weekend booking counts from 09:00 on the next business day) [F-0284]. `slaState` is derived on every read, not stored [F-0285][F-0286].
### Status endpoint errors, in the order the code checks them [F-0288][F-0289]
1. 400: non-numeric `jobId`, or an unreadable body [F-0058]. Whether a missing body reaches the handler is Spring behaviour, not run.
2. 400: `status` value other than `COMPLETED` or `CANCELLED`. `parseTarget` runs before `changeJobStatus`, so a bad value on an unknown job gives 400, not 404 [F-0288].
3. 404: unknown job.
4. 409: job not `SCHEDULED`.
### Reserve endpoint errors, in the order the service checks them [F-0055][F-0086]
1. 400: validation, unreadable body, or a quantity that is not a whole number (strict integer reading) [F-0055][F-0075].
2. 404: unknown job, then unknown part (lowest id first).
3. 409: job not `SCHEDULED`, then insufficient stock (first short part by ascending id).
All error bodies are `ApiError` with one `message` field [F-0211][F-0029].
## Access control
No authentication or authorization was found on any of the eight endpoints, including the three that change data (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`). There is no security dependency, annotation, filter or interceptor [F-0283][F-0228]. The CORS mapping for `http://localhost:4200` limits browsers only [F-0017].
## CORS
The mapping for `/api/**` allows GET, POST, PUT, DELETE and OPTIONS and no PATCH, although no endpoint handles PUT or DELETE [F-0308][F-0216]. What a browser gets for a preflight of the PATCH endpoint is Unknown [F-0229].
## Shared error mapping
`ApiExceptionHandler` maps six exception types to 400, 404 or 409 with an `ApiError` body [F-0029][F-0058]. It has no handler for `IllegalArgumentException`, `IllegalStateException`, 405, 415 or a generic `Exception` [F-0058].
## Where the code and the rules differ
- The rule says every 4xx response carries an `ApiError`. Wrong method (405), unsupported media type (415) and unknown routes have no handler, so they are expected to return Spring's default body. Inferred, not run [F-0059].
- The defensive `IllegalArgumentException` in `reserve` has no mapping, and its Javadoc says it is a 400. It is unlikely to be reached because bean validation rejects the same inputs first [F-0060][F-0061].
- The rule keeps the controller-local 404 and 409 handling in `JobController` and `TechnicianController` until a later decision; the code still does that, so rule and code agree here [F-0062][F-0063].
- `POST /api/jobs` returns 404, not 400, for an unknown technician with an invalid time range, because the technician is checked first [F-0065].
- Booking conflicts: the interval and 45-minute buffer match [`booking-conflicts.md`](../development/booking-conflicts.md) [F-0064]. Bookings are not made atomic under concurrency, which the rule leaves out of scope [F-0066].
## Callers
The frontend calls five of the eight endpoints from its services; `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` have no caller [F-0254][F-0253][F-0251][F-0252]. The README lists only three of the endpoints [F-0014][F-0015].
## Unknown
- Real response bodies for unhandled failures [F-0302].
- Who owns each endpoint [F-0042].
- What a browser receives for the PATCH preflight [F-0229].
- The exact 400 body for a malformed status request was not run.
