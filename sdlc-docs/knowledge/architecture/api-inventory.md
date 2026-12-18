<!-- discovery: discovery-002 -->
# API inventory

Eight HTTP endpoints, in four controllers [F-0049][F-0050][F-0051][F-0052][F-0053][F-0054][F-0056][F-0206][F-0212]. Error rules are human-written in [`api-error-contract.md`](../development/api-error-contract.md); this file records what the code does. Rescan at commit 79d4ec08, read statically, nothing run [F-0102]. The first pass described commit 526aa8dd and listed seven endpoints; the eighth (`PATCH /api/jobs/{jobId}/status`, Feature 3) is in the code at 79d4ec08 [F-0206]. The orchestrator reported, from `git show 79d4ec0`, that the commit adds one comment line to `TechnicianController.java` and changes nothing else; I ran no git command. The code beyond that line is described from reading the working tree [F-0208].

## Endpoints

| Method and path | Controller method | Request | Success response | Error responses |
|---|---|---|---|---|
| GET `/api/technicians` | `TechnicianController.getAllTechnicians` | none | 200 `List<Technician>` [F-0049] | none of its own [F-0049] |
| GET `/api/technicians/{id}` | `TechnicianController.getTechnician` | path `id` (Long) | 200 `Technician` [F-0050] | 404 `ApiError` "No technician with id {id}", built in the controller [F-0050]; non-numeric id gives 400 from `ApiExceptionHandler` [F-0029] |
| GET `/api/technicians/{id}/jobs` | `TechnicianController.getJobsForTechnician` | path `id` (Long) | 200 `List<Job>` [F-0051] | 404 `ApiError`, built in the controller [F-0051]; non-numeric id gives 400 [F-0029]. Returns every job in one list, with no paging, although the class comment says "paged job list" [F-0209][F-0208] |
| POST `/api/jobs` | `JobController.bookJob` | `@Valid BookJobRequest`: `technicianId`, `customerName`, `startTime`, `endTime` [F-0052][F-0074] | 201 `Job` [F-0052] | 404 unknown technician (caught `IllegalArgumentException`); 409 booking conflict (caught `IllegalStateException`); 400 from the shared handler for failed validation, unreadable body or end not after start [F-0052][F-0064][F-0065] |
| GET `/api/parts` | `PartsController.listParts` | none | 200 `List<Part>` (`id`, `name`, `available`), ascending id [F-0053] | none of its own [F-0053] |
| POST `/api/jobs/{jobId}/reservations` | `PartsController.reserve` | path `jobId`; `@Valid ReserveRequest` with `lines[]` of `partId`, `quantity` [F-0054][F-0074] | 201 `ReservationResult` (`jobId`, `reserved[]`) [F-0054] | see below [F-0055] |
| GET `/api/jobs/{jobId}/reservations` | `PartsController.getJobReservations` | path `jobId` | 200 `List<Reservation>` (`partId`, `quantity`), ascending part id, empty if none [F-0056] | 404 unknown job; non-numeric id gives 400 [F-0056] |
| PATCH `/api/jobs/{jobId}/status` | `JobStatusController.changeStatus` | path `jobId`; body `JobStatusRequest` with `status`, accepted only as the text `COMPLETED` or `CANCELLED` [F-0206][F-0211] | 200 `Job` with the new status [F-0206][F-0210] | 400 `status must be COMPLETED or CANCELLED` for any other value; 404 unknown job; 409 job not `SCHEDULED`, also when the target equals its status. Also 400 for a non-numeric `jobId` (`MethodArgumentTypeMismatchException`) and, by the handler's mapping, for an unreadable body (`HttpMessageNotReadableException`) [F-0058]. The controller catches nothing; `ApiExceptionHandler` maps the errors [F-0206][F-0210]. Order: see below |

### Status endpoint errors, in the order the code checks them [F-0206][F-0210]
1. 400: non-numeric `jobId`, or an unreadable body [F-0058]. Whether a missing body reaches the handler is Spring behaviour, not run.
2. 400: `status` value other than `COMPLETED` or `CANCELLED`. `parseTarget` runs before `changeJobStatus`, so a bad value on an unknown job gives 400, not 404 [F-0206].
3. 404: unknown job.
4. 409: job not `SCHEDULED`.

### Reserve endpoint errors, in the order the service checks them [F-0055][F-0086]
1. 400: validation, unreadable body, or a quantity that is not a whole number (strict integer reading) [F-0055][F-0075].
2. 404: unknown job, then unknown part (lowest id first).
3. 409: job not `SCHEDULED`, then insufficient stock (first short part by ascending id).

All error bodies are `ApiError` with one `message` field [F-0107].

## Access control
No authentication or authorization was found on any of the first seven endpoints, including the two that change data (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`). There is no security dependency, annotation, filter or interceptor. The new `PATCH /api/jobs/{jobId}/status` also changes data; `JobStatusController` carries no security annotation [F-0206], but the dependency, filter and interceptor check was not re-run for it. The CORS mapping for `http://localhost:4200` limits browsers only. Absence check on the controllers, the application class and the pom; not run [F-0114][F-0017].

## Shared error mapping
`ApiExceptionHandler` maps six exception types to 400, 404 or 409 with an `ApiError` body [F-0029][F-0058]. It has no handler for `IllegalArgumentException`, `IllegalStateException`, 405, 415 or a generic `Exception` [F-0058].

## Where the code and the rules differ
- The rule says every 4xx response carries an `ApiError`. Wrong method (405), unsupported media type (415) and unknown routes have no handler, so they are expected to return Spring's default body. Inferred, not run [F-0059].
- The defensive `IllegalArgumentException` in `reserve` has no mapping, and its Javadoc says it is a 400. It is unlikely to be reached because bean validation rejects the same inputs first [F-0060][F-0061].
- The rule keeps the controller-local 404 and 409 handling in `JobController` and `TechnicianController` until a later decision; the code still does that, so rule and code agree here [F-0062][F-0063].
- `POST /api/jobs` returns 404, not 400, for an unknown technician with an invalid time range, because the technician is checked first [F-0065].
- Booking conflicts: the interval and 45-minute buffer match [`booking-conflicts.md`](../development/booking-conflicts.md) [F-0064]. Bookings are not made atomic under concurrency, which the rule leaves out of scope [F-0066].

## Callers
The frontend calls five of the eight endpoints from its services; `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` have no caller, and `PartsService.getJobReservations` is not used by any component [F-0217][F-0034][F-0035][F-0057][F-0214]. The README lists only three of the endpoints [F-0014][F-0015].

## Unknown
- Real response bodies for unhandled failures [F-0102].
- Who owns each endpoint [F-0042].
- Whether the README lists the new endpoint (the earlier finding counted three listed [F-0014][F-0015]) and the exact 400 body for a malformed status request were not re-checked.
