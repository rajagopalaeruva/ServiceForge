<!-- discovery: discovery-003 -->
# Database inventory

Refresh at commit 1434933c (branch final/discovery-003) of baseline v2 (commit 67395df). Read statically; nothing was run. `MockDataStore` itself is unchanged since the baseline; the data model changed in `Job` and the new types `JobView`, `Priority`, `SlaState` and `SlaCalculator` [F-0287][F-0309].

## There is no database
The backend pom declares only the webmvc and validation starters and two test starters [F-0235][F-0009], `application.properties` has no datasource or JPA property [F-0090], and no class in the `model` package carries an annotation (a text search of `model/*.java` found no line starting with `@`, and no `jakarta` or `javax` import) [F-0091]. All data is in memory in `MockDataStore` and resets on restart [F-0024]. The human-written rule is [`data-model-conventions.md`](../development/data-model-conventions.md) ("There is no database").

## In-memory store
`MockDataStore` (a Spring `@Component`, `data` package [F-0105]) holds [F-0092]:

| Collection | Type | Holds |
|---|---|---|
| `technicians` | `ArrayList` | `Technician` objects [F-0094] |
| `jobs` | `ArrayList` | `Job` objects, now with SLA fields [F-0309] |
| `jobIdSequence` | `AtomicLong` from 1 | next job id; seed uses 1 to 3, first booked job gets 4 [F-0093] |
| `partNames`, `partAvailable` | `TreeMap` by part id | the part catalogue, exposed as `Part` snapshots [F-0096] |
| `reservedByJob` | `HashMap` job id to `TreeMap` part id to quantity | reserved totals per job [F-0088][F-0097] |

## Models
- `Technician`: `id`, `name`, `region` [F-0094].
- `Job`: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`, and the SLA fields `priority`, `createdAt`, `slaDueAt`, `closedAt` [F-0309]. All times are `LocalDateTime` with no time zone [F-0309][F-0100]. `status` is `JobStatus` (`SCHEDULED`, `COMPLETED`, `CANCELLED`); `priority` is `Priority` (`P1`, `P2`, `P3`) [F-0309].
  - Mutability: all fields are final except `status` and `closedAt`, which are `volatile` and have setters [F-0308].
  - The six-argument constructor, used by seeding, defaults `priority` to `P3`, `createdAt` to the start time minus one day (truncated to seconds), `slaDueAt` to the `P3` due time for that `createdAt`, and `closedAt` to the end time for a `COMPLETED` or `CANCELLED` job, otherwise null [F-0309].
  - The ten-argument constructor takes all of them; `bookJob` sets `createdAt` from the clock, `slaDueAt` from `SlaCalculator.dueAt(priority, createdAt)` and `closedAt` null [F-0319].
- `JobView` extends `Job` and adds a final `slaState` (`SlaState`: `MET`, `BREACHED`, `AT_RISK`, `ON_TRACK`, `NOT_APPLICABLE`). It is built per response by `SlaJobMapper` and is never stored: the store holds `Job` objects [F-0284][F-0308][F-0255].
- `Part`: `id`, `name`, `available`, an immutable snapshot [F-0096][F-0308].
- `Reservation` (`partId`, `quantity`) and `ReservationResult` (`jobId`, `reserved`) are response shapes; stored state is the `reservedByJob` map [F-0097][F-0308].

`slaDueAt` is stored when the job is created and is not recomputed; `slaState` is computed at each read from the clock [F-0319][F-0284][F-0321].

## Relations
Relations are by id only (`Job.technicianId` to technician, `reservedByJob` key to job, part ids to parts). `bookJob` and `reserve` check them. The store enforces part existence only: `applyReservation` throws `IllegalStateException` for an unknown part id before changing anything. It does not check technician ids (`save` is a bare `jobs.add`) or job ids (`reservedByJob.computeIfAbsent`) [F-0203][F-0319].

## Seed data
`seed()` runs at startup and adds three technicians and three jobs dated on the start day [F-0025][F-0323]. The three jobs are `SCHEDULED` and take the defaults above (priority `P3`, `closedAt` null) [F-0323]. `seedParts` adds five parts, ids 1 to 5 [F-0026]. Reservations start empty [F-0069].

## Changes after startup
- Part stock only goes down, through `applyReservation`, which re-checks before it changes anything [F-0089][F-0099].
- `bookJob` adds jobs [F-0319].
- `changeJobStatus` sets `closedAt` to the clock time and then `status` (`COMPLETED` or `CANCELLED`) on a `SCHEDULED` job, under the one lock, and touches no parts or reservations [F-0313].
- In backend main code, the only call to `Job.setStatus` is in `changeJobStatus` and the only call to `Job.setClosedAt` is the line before it; a job that is not `SCHEDULED` is rejected with 409, so there is no way back to `SCHEDULED` [F-0314]. This answers the earlier unknown (restated in [F-0314]).
- Nothing found edits technicians or the catalogue, and nothing releases a reservation [F-0099].

## Concurrency
Feature 2 state is reached only through `PartsReservationService`, which holds one lock [F-0027][F-0087]. `bookJob` adds to `jobs` with no lock [F-0319][F-0066][F-0067]. `changeJobStatus` writes `closedAt` and `status` of a stored `Job` under the Feature 2 lock [F-0313]. `SlaJobMapper.toView` takes no lock and reads `status`, then `closedAt` for a job that is not `SCHEDULED` [F-0284]. So job fields are written under the lock while jobs are added, and read for responses, without it. Whether these can interleave unsafely was not examined (nothing was run).

## Rule versus code
- No difference found in the model list: `data-model-conventions.md` names `Technician`, `Job` and `JobStatus` "and any model added later", which covers the added types [F-0069][F-0287].
- Possible difference: `stack-conventions.md` says concurrently changed state goes through one guarded component and gives ADR-001 (Feature 2) as its example. Feature 1 job state has no guard, which the rule may accept [F-0067].

## Unknown
- The JSON text of the date-time fields in responses [F-0324].
- Who owns the data model [F-0042].
