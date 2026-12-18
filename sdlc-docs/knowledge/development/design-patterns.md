<!-- discovery: discovery-003 -->
# Design patterns in the code

Refresh at commit 1434933c (branch final/discovery-003) of baseline v2 (commit 67395df); read statically.

## Backend
- **Layered flow.** Controller calls service, service calls `MockDataStore`; controllers never touch the store [F-0085][F-0046][F-0047][F-0296].
- **Central error mapping.** One `@RestControllerAdvice` maps request errors and the typed 404 and 409 exceptions to `ApiError` [F-0029]. `JobController` and `TechnicianController` still map 404 and 409 themselves, so two styles coexist [F-0262][F-0063]. Decision: ADR-004 (cited in [F-0029]).
- **One lock for stock and job closing.** `PartsReservationService` runs every stock operation and `changeJobStatus` under one private `ReentrantLock`; the store's collections are never handed out (ADR-001) [F-0027][F-0313]. Feature 1 bookings have no equivalent [F-0066][F-0319].
- **Manual check of one field.** `BookJobRequest.priority` and `JobStatusRequest.status` are untyped `Object` fields checked by hand in the controller (`parsePriority`, `parseTarget`) [F-0318][F-0279][F-0312].
- **Missing key versus JSON null.** `BookJobRequest` records whether the `priority` key was sent (`prioritySent`, set by the setter, hidden from JSON) so a missing key gives `P3` and a null is rejected [F-0318][F-0279].
- **One-way job closing.** `changeJobStatus` accepts only a `SCHEDULED` job and sets `closedAt`, then `status`, once; a closed job is rejected with a conflict, so there is no way back [F-0313][F-0314].
- **Derived view for SLA.** `SlaJobMapper` is the one place a stored `Job` becomes a `JobView` with `slaState`; the state is computed at read time from the clock, and the due time is stored at booking [F-0284][F-0285][F-0319].
- **Pure calculator.** `SlaCalculator` holds the due-time and state rules as static methods and the system clock constant [F-0282][F-0283][F-0286].
- **Injected clock.** One `Clock` bean read by the booking service, the status change and the mapper; short constructors keep the system clock for tests [F-0321][F-0306].
- **Validate, then apply.** `reserve` runs its checks in a fixed order and changes state once at the end; the store re-checks before it changes anything (ADR-002) [F-0086][F-0089].
- **Snapshots and immutable models.** Feature 2 reads return copies of immutable objects (ADR-003) [F-0087][F-0308].
- **Reservations kept apart from jobs.** A separate map keyed by job id; `Job` is not changed by a reservation [F-0088].
- **Seed at startup.** `@PostConstruct` seeding of technicians, jobs and parts; seeded jobs take the SLA defaults of the six-argument `Job` constructor [F-0025][F-0026][F-0323].
- **Per-field strict parsing.** A custom deserializer on one field instead of a global Jackson setting [F-0075][F-0322].
- **Interval check with a buffer.** A booking reserves `[start, end + 45 min)` [F-0064][F-0319].
- **Layering note.** Services import the request DTOs [F-0109].

## Frontend
- React function components with hooks; `App` composes `TechnicianCalendar` and `StockView` [F-0242][F-0243][F-0253][F-0254].
- Parent and child talk through a counter and a callback: a granted reservation calls `onReserved`, `App` raises `stockReload`, and `StockView` reloads [F-0243].
- One HTTP function (`request`) and two thin service modules [F-0247][F-0249].
- Presentational `SlaBadge` and pure helpers in `lib/jobs.ts` [F-0256][F-0257].
- No routing [F-0245].

## Gaps
- Defensive `IllegalArgumentException` in `reserve` has no mapping [F-0061].
- A class comment in `TechnicianController` says "paged job list", but the jobs endpoint returns the whole list [F-0280][F-0281].
- Job fields are written under the lock but read for responses and extended by `bookJob` without it; not examined further [F-0313][F-0284][F-0319].
