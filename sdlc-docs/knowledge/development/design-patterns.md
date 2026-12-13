<!-- discovery: discovery-002 -->
# Design patterns in the code

## Backend
- **Layered flow.** Controller calls service, service calls `MockDataStore`; controllers never touch the store [F-0085][F-0046][F-0047].
- **Central error mapping.** One `@RestControllerAdvice` maps request errors and the typed 404 and 409 exceptions to `ApiError` [F-0029]. Feature 1 still maps 404 and 409 in its controllers, so two styles coexist [F-0063]. Decision: ADR-004 (cited in [F-0029]).
- **One lock for stock.** `PartsReservationService` runs every stock operation under one private `ReentrantLock`; the store's collections are never handed out (ADR-001) [F-0027]. The Feature 3 job status change takes the same lock, so a status change and a reservation for one job are ordered [F-0210]. Feature 1 bookings have no equivalent [F-0066].
- **Manual check of one field.** `JobStatusRequest.status` is an untyped `Object` that `JobStatusController.parseTarget` checks by hand against `COMPLETED` and `CANCELLED` [F-0211][F-0206].
- **One-way job closing.** `changeJobStatus` accepts only a `SCHEDULED` job and sets `Job.status` once; a closed job is rejected with a conflict, so there is no way back [F-0210][F-0213].
- **Validate, then apply.** `reserve` runs its checks in a fixed order and changes state once at the end; the store re-checks before it changes anything (ADR-002) [F-0086][F-0089].
- **Snapshots and immutable models.** Feature 2 reads return copies of immutable objects (ADR-003) [F-0087][F-0076].
- **Reservations kept apart from jobs.** A separate map keyed by job id; `Job` is not changed [F-0088].
- **Seed at startup.** `@PostConstruct` seeding of technicians, jobs and parts [F-0025][F-0026].
- **Per-field strict parsing.** A custom deserializer on one field instead of a global Jackson setting [F-0075].
- **Interval check with a buffer.** A booking reserves `[start, end + 45 min)` [F-0064].
- **Layering note.** Services import the request DTOs [F-0109].

## Frontend
- NgModule application with three components in one module [F-0030][F-0031].
- Parent and child talk through `@ViewChild` and `@Output`: a reservation event makes the parent reload the stock view [F-0039][F-0110].
- All HTTP in services [F-0080][F-0082].

## Gaps
- Defensive `IllegalArgumentException` in `reserve` has no mapping [F-0061].
- Component holds some business logic [F-0083].
- A class comment in `TechnicianController` says "paged job list", but the jobs endpoint returns the whole list with no paging [F-0208][F-0209].
