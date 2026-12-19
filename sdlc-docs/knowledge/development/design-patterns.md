<!-- discovery: discovery-004 -->
# Design patterns in the code
## Backend
- **Layered flow.** Controller calls service, service calls `MockDataStore`; controllers never touch the store [F-0085][F-0046][F-0047].
- **Central error mapping.** One `@RestControllerAdvice` maps request errors and the typed 404 and 409 exceptions to `ApiError` [F-0029]. Feature 1 still maps 404 and 409 in its controller, so two styles coexist [F-0063][F-0310]. Decision: ADR-004 (cited in [F-0029]).
- **One lock for stock.** `PartsReservationService` runs every stock operation under one private `ReentrantLock`; the store's collections are never handed out (ADR-001) [F-0027]. The job status change takes the same lock, so a status change and a reservation for one job are ordered [F-0289]. Feature 1 bookings have no equivalent [F-0066].
- **Manual check of one field.** `JobStatusRequest.status` and `BookJobRequest.priority` are untyped `Object` values that the controller checks by hand against fixed texts, and the error message names the field, not the value [F-0211][F-0288][F-0276][F-0316].
- **One-way job closing.** `changeJobStatus` accepts only a `SCHEDULED` job, writes `closedAt` from the clock and then `status`; a closed job is rejected with a conflict, so there is no way back [F-0289][F-0213].
- **State derived on read.** A job's SLA state is not stored. `SlaJobMapper` computes it from status, due time and the clock each time a job is returned, reading the clock once per job [F-0286][F-0285].
- **Pure rule class.** `SlaCalculator` has no Spring, no I/O and no lock; due time by priority and the state rules are static functions [F-0284][F-0285].
- **One injected clock.** One `Clock` bean (server local time) is passed to the services and the mapper; the two services and the two controllers also keep a one-argument constructor on the system clock for existing tests [F-0287][F-0318].
- **Validate, then apply.** `reserve` runs its checks in a fixed order and changes state once at the end; the store re-checks before it changes anything (ADR-002) [F-0086][F-0089].
- **Snapshots and immutable models.** Feature 2 reads return copies of immutable objects (ADR-003) [F-0087][F-0279].
- **Reservations kept apart from jobs.** A separate map keyed by job id; reserving does not change the job [F-0088].
- **Seed at startup.** `@PostConstruct` seeding of technicians, jobs and parts [F-0025][F-0026].
- **Per-field strict parsing.** A custom deserializer on one field instead of a global Jackson setting [F-0075][F-0242].
- **Interval check with a buffer.** A booking reserves `[start, end + 45 min)` [F-0064].
- **Layering note.** Services import the request DTOs [F-0109].
## Frontend
- One page, two screens, no router; the parent increments a counter and the stock view reloads when it changes [F-0244][F-0247].
- State and actions in custom hooks (`useTechnicianCalendar`, `useStock`); components render [F-0268][F-0269][F-0271].
- All HTTP in two service modules over one `request()` helper [F-0248][F-0250][F-0251][F-0252].
- A stale answer is ignored with a ref that holds the latest selected technician [F-0319].
- The SLA badge shows priority and state as text plus a symbol, so it reads without colour [F-0270].
## Gaps
- Defensive `IllegalArgumentException` in `reserve` has no mapping [F-0061].
- A class comment in `TechnicianController` says "paged job list", but the jobs endpoint returns the whole list with no paging [F-0208][F-0209].
- Comments cite `pipeline/` paths that do not exist [F-0292].
