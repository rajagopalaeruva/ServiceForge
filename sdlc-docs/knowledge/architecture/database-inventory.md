<!-- discovery: discovery-004 -->
# Database inventory
## There is no database
The backend has no database: its pom declares only the webmvc, validation and test starters [F-0234][F-0009], `application.properties` has no datasource or JPA property [F-0090], and no model class carries a persistence annotation [F-0091]. All data is in memory in `MockDataStore` and resets on restart [F-0024]. The human-written rule is [`data-model-conventions.md`](../development/data-model-conventions.md) ("There is no database").
## In-memory store
`MockDataStore` (a Spring `@Component`, `data` package [F-0105]) holds [F-0092]:
| Collection | Type | Holds |
|---|---|---|
| `technicians` | `ArrayList` | `Technician` objects [F-0094] |
| `jobs` | `ArrayList` | `Job` objects [F-0280] |
| `jobIdSequence` | `AtomicLong` from 1 | next job id; seed uses 1 to 3, first booked job gets 4 [F-0093] |
| `partNames`, `partAvailable` | `TreeMap` by part id | the part catalogue, exposed as `Part` snapshots [F-0096] |
| `reservedByJob` | `HashMap` job id to `TreeMap` part id to quantity | reserved totals per job [F-0088][F-0097] |
## Models
- `Technician`: `id`, `name`, `region` [F-0094].
- `Job`: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`, `priority`, `createdAt`, `slaDueAt`, `closedAt` [F-0280]. Times are `LocalDateTime` with no time zone [F-0100]. `JobStatus` is `SCHEDULED`, `COMPLETED` or `CANCELLED`; `Priority` is `P1`, `P2` or `P3` [F-0280]. The short constructor gives the seeded jobs P3, a `createdAt` one day before the start and `closedAt` equal to the end for a closed job [F-0280].
- `JobView` extends `Job` and adds `slaState` (`MET`, `BREACHED`, `AT_RISK`, `ON_TRACK`, `NOT_APPLICABLE`); it is built when a job is returned and is not stored [F-0279][F-0282][F-0286][F-0285].
- `Part`: `id`, `name`, `available`, an immutable snapshot [F-0096][F-0279].
- `Reservation` (`partId`, `quantity`) and `ReservationResult` (`jobId`, `reserved`) are response shapes; stored state is the `reservedByJob` map [F-0097].
## Relations
Relations are by id only (`Job.technicianId` to technician, `reservedByJob` key to job, part ids to parts). `bookJob` and `reserve` check them. The store enforces part existence only: `applyReservation` throws `IllegalStateException` for an unknown part id before changing anything. It does not check technician ids (`save` is a bare `jobs.add`) or job ids (`reservedByJob.computeIfAbsent`) [F-0203].
## Seed data
`seed()` runs at startup and adds three technicians and three jobs dated on the start day [F-0025][F-0100]. `seedParts` adds five parts, ids 1 to 5 [F-0026]. Reservations start empty [F-0069].
## Changes after startup
Part stock only goes down, through `applyReservation`, which re-checks before it changes anything [F-0089][F-0312]. Only `bookJob` adds jobs, and the only code that changes a stored job afterwards is `changeJobStatus`: it sets `closedAt` from the clock and then `COMPLETED` or `CANCELLED` on a `SCHEDULED` job, under the same lock, and touches no parts or reservations [F-0312][F-0289][F-0213]. Nothing found edits technicians or the catalogue, and nothing releases a reservation [F-0312].
## Concurrency
Feature 2 state is reached only through `PartsReservationService`, which holds one lock [F-0027][F-0087]. Booking (`bookJob`, which adds to `jobs`) has no lock, and the two services use `jobs` under different locking [F-0066][F-0067]. `changeJobStatus` writes `Job.status` and `Job.closedAt`, a Feature 1 entity in `jobs`, under the shared Feature 2 lock [F-0289]. `SlaJobMapper` reads without a lock [F-0286]. Whether a read and a write can interleave unsafely was not examined (nothing was run).
## Rule versus code
- No difference found in the model list: `data-model-conventions.md` names `Technician`, `Job` and `JobStatus` "and any model added later", which covers the models added since [F-0069].
- Possible difference: `stack-conventions.md` says concurrently changed state goes through one guarded component and gives ADR-001 (Feature 2) as its example. Feature 1 job state has no guard, which the rule may accept [F-0067].
## Unknown
- Who owns the data model [F-0042].
- Test contents that may pin the store behaviour [F-0305].
