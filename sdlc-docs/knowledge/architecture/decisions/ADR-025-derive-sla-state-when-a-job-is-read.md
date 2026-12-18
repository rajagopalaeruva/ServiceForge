---
status: accepted
date: 2026-12-18
decision-makers: Rajagopal Aeruva
feature: 4
drivers: [FR-5, FR-6, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, NFR-1, NFR-4, AC-12, AC-13, AC-14, AC-16, AC-17, AC-19, AC-20, AC-21, AC-22, AC-28, AC-33, AC-32, EC-9, A-3, A-4]
supersedes:
---

# ADR-025: Derive `slaState` from stored times each time a job is read

Spec: `sdlc-docs/state/workflows/feature-004/spec.md` · Related: ADR-016 (status change under the service lock), ADR-004, ADR-026 (the time source and the old-constructor rule), ADR-027 (the `priority` body field), `sdlc-docs/knowledge/development/stack-conventions.md`

## Context and Problem Statement

Each job must show one of five states (`MET`, `BREACHED`, `AT_RISK`, `ON_TRACK`, `NOT_APPLICABLE`, FR-8). Two of them depend on the current time: a `SCHEDULED` job turns `ON_TRACK`, `AT_RISK` and `BREACHED` with no write to the job in between (AC-12, AC-16). FR-9 says the value reflects the time of reading, and NFR-4 says reading a technician's jobs writes no job data. The design has to decide which values are stored on `Job`, which are computed, where the due-time arithmetic (FR-5 to FR-7, A-3) lives, and how the computed value reaches the JSON (FR-11).

Facts about the code today (checked by search of `backend/src`):

* `Job` has six final fields except `status`, which is `volatile` because the job list and booking read it without the lock (ADR-016). `PartsReservationService.changeJobStatus` holds one private `ReentrantLock` and is the only writer of `status`.
* `JobController.bookJob`, `TechnicianController.getJobsForTechnician` and `JobStatusController.changeStatus` return the `Job` entity itself to Jackson. `JobStatusController.changeStatus` returns `ResponseEntity<Job>`.
* Existing tests build `new Job(` with six arguments in 8 places (BookingOverlapRegressionTest, Feature2PartsHttpPart1Test, Feature2RegressionHttpTest, Feature3CompatibilityHttpTest, Feature3HttpSupport, PartsReservationAtomicityHttpTest x2, PartsReservationServiceTest). `JobStatusControllerTest` declares `ResponseEntity<Job> response = controller.changeStatus(...)`. `PartsReservationServiceStatusChangeTest` line 76 asserts `assertSame(job(jobId), result)` on the result of `changeJobStatus`, so the service must keep returning the stored `Job` object. `TechnicianAvailabilityServiceTest` calls the four-argument `bookJob`.
* `MockDataStore` (package `data`) builds the three mock jobs with the six-argument `Job` constructor in `@PostConstruct seed`. There is no database and no scheduler in the repo (`AGENTS.md`).

AC-28 and the Definition of Done allow the Feature 1 to 3 suites to change only in assertions that compare a whole job body. The design must therefore compile and pass against those tests unchanged.

## Decision Drivers

* FR-9 / AC-16: two reads at different clock times, with no write between, return different states.
* NFR-4: a read of the job list writes no job data.
* FR-8, A-4 / AC-12: exact boundaries (50 percent left is `ON_TRACK`; `now` equal to `slaDueAt` is `AT_RISK`; 14:01 is `BREACHED`), the same for every read path (booking 201, listing, status-change 200, FR-11).
* AC-13, AC-14, AC-17, AC-32 / EC-10: `closedAt` and `status` agree in every response, including when a read runs alongside a status change.
* FR-11, AC-19 to AC-21: all three paths return the five new fields.
* AC-28: existing tests compile and pass unchanged (except whole-body assertions).
* AC-6 to AC-11, AC-33 / R-2: the due-time rules are testable without the web layer, with a fixed time and no mock data.
* FR-12, AC-22: mock jobs carry the new fields too.
* Constraints: in-memory, no database, no new dependency, constructor injection, package-by-layer (`controller` > `service` > `data` > `model`; a lower layer never calls a higher one).

## Considered Options

Which values are stored (the first decision):

* Option A: Store `priority`, `createdAt`, `slaDueAt` and `closedAt` on `Job`; compute `slaState` on every read in one pure `SlaCalculator` that takes `now` as an argument.
* Option B: Store `slaState` on `Job` and update it only when the job is written (booking, status change).
* Option C: Store `slaState` and refresh it with a background scheduler.
* Option D: Store only `priority`, `createdAt` and `closedAt`; compute both `slaDueAt` and `slaState` on every read.

How `slaState` and the new fields reach the JSON (DR-1):

* Option J1: A response type that is not a `Job` (for example `JobResponse` in `dto`), returned by the three controllers.
* Option J2: A read-only subclass `JobView extends Job` in `model`, built from a stored `Job` and `now` by one mapper in `service`; the three controllers keep their return types (`ResponseEntity<Job>`, `List<Job>`) and return the view.
* Option J3: Put a `slaState` getter on `Job` that reads a clock held by the job, or a field that the service sets on the stored job at each read.
* Option J4: The service methods return the views (copy of the job) instead of the stored `Job`.

## Decision Outcome

Chosen: **Option A** for what is stored, and **Option J2** for how the fields reach the JSON.

Option A, because it is the only option that gives AC-16 and NFR-4 together without a scheduler, and `slaDueAt` is a fixed promise made at booking.

Option J2, because it is the only way to return a computed `slaState` without editing existing tests (see the comparison below).

The decision in detail (Developer-facing):

**What is stored**

* `slaDueAt` is computed once, at booking and at `Job` construction for mock jobs (FR-12), from `priority` and `createdAt`, and then never changes. `priority`, `createdAt` and `slaDueAt` are final on `Job`.
* `closedAt` is the only new mutable field. It is `volatile`, like `status`.
* `Job` gets getters for the four stored fields, so they appear in the JSON of a stored job. `Job` has no `slaState` field or getter.
* `Job` keeps its six-argument constructor, so the 8 test call sites compile unchanged (AC-28). It gives `priority` `P3`, `createdAt` equal to `startTime` minus one day, `slaDueAt` from the calculator for those two values, and `closedAt` equal to `endTime` when the given status is `COMPLETED` or `CANCELLED`, otherwise null. These are the FR-12 rules. `MockDataStore` keeps calling the six-argument form, so mock jobs get the FR-12 values and a `slaDueAt` with no change to `data` and no call from `data` to `service` (DR-5). A longer constructor takes all four values and is used by booking.
* `Job.setStatus` stays as it is.

**Where the arithmetic lives (DR-5)**

* `SlaCalculator` is a final class with static methods in package `model` (the lowest layer, no Spring, no I/O, no lock, no clock of its own). Both `Job` (default `slaDueAt`) and the services can call it without a layer inversion. It holds the three due-time rules (FR-5 to FR-7), the state rules (FR-8, A-3, A-4), and the helper `now(Clock)` described in ADR-026. Placing it in `service` was rejected because `MockDataStore` and `Job` would then call upward.

**Comparison arithmetic (DR-9)**

* Everything is compared in whole seconds with integer arithmetic. `now` is truncated to whole seconds inside the calculator's state method (and again by `now(Clock)`), so a direct call with a sub-second value gives the same result as a truncated one. `BREACHED` when `now` is after `slaDueAt`; `AT_RISK` when `now` equals `slaDueAt`; otherwise `ON_TRACK` when remaining seconds times 2 is greater than or equal to the window seconds (`slaDueAt` minus `createdAt`), and `AT_RISK` when it is less. No floating point. The window is counted from `createdAt` (A-3, AC-33).

**How the fields reach the JSON (DR-1)**

* One class `SlaJobMapper` in `service` (constructor takes a `Clock`) has one method that takes a stored `Job` and returns a `JobView`. `JobView` extends `Job`, copies the six original fields, the stored fields and the snapshot values below, and adds a final `slaState`.
* The three controllers (`JobController`, `TechnicianController`, `JobStatusController`) each get the mapper by constructor and return `mapper` output only: the 201 body, each element of the listing, and the 200 body. No controller or service computes a state anywhere else. The services keep returning stored `Job` objects, so `assertSame(job(jobId), result)` and every other service-level test pass unchanged.
* The controller return types stay `ResponseEntity<Job>` and `List<Job>`, since `JobView` is a `Job`. Old single-argument controller constructors stay (ADR-026).
* The mapper reads `now` once per job through ADR-026's helper. A listing maps each job with its own read of `now`; two jobs in one listing may therefore differ by a clock tick, which FR-9 allows. Reading `now` once per listing is not required.
* Effect on existing tests: tests that read single fields still pass. A MockMvc or HTTP test that compares a whole job body now sees five more properties; that is the only edit AC-28 allows.

**Write and read order (DR-2)**

* Writer, inside `changeJobStatus` under the existing lock (ADR-016): read the clock (ADR-026), write `closedAt`, then write `status` (volatile). A rejected change writes neither.
* Reader (the mapper, no lock): read `status` once into a local. If the local is `SCHEDULED`, the view's `closedAt` is null, whatever the stored `closedAt` holds. Otherwise read `closedAt` once into a second local. Because `closedAt` is written before the volatile `status`, a reader that sees a closed status also sees a non-null `closedAt`. The view's `status`, `closedAt` and `slaState` are all computed from these two locals, never from a second read of the job. A reader that read `SCHEDULED` just before the change gets the pre-change view (null `closedAt`); the next read gets the closed view.
* If a closed status is seen with a null `closedAt` (a test that calls `setStatus` on a stored job directly), the mapper uses `endTime` for `closedAt`, the FR-12 rule, and does not throw.
* The lock scope of ADR-016 is unchanged; reads take no lock.

### Consequences

* Good: AC-16 holds by construction; there is nothing to go stale. Listing writes nothing (NFR-4); the view is a copy and the stored job is not touched.
* Good: one place for the AT_RISK percent rule (50 percent since spec 1.1) (WR-2 in the workflow plan) and for the weekend and business-hour rules; boundary tests call the calculator directly with fixed values.
* Good: no existing test file needs an edit except whole-body assertions: the six-argument `Job`, the single-argument service and controller constructors, the four-argument `bookJob`, the `ResponseEntity<Job>` return type and the `assertSame` on the stored job all stay.
* Good: no change to ADR-016's lock scope.
* Bad: every read recomputes state for every job and allocates one `JobView` per job. The cost is one comparison per job once `slaDueAt` is stored; this is not measured, and with in-memory data it is expected to be negligible. Measure the listing time only if a listing size above the seeded data appears.
* Bad: `JobView` subclasses an entity, so `Job` and `JobView` are two types for one concept, and a stored `Job` serialised without the mapper would carry no `slaState`. The review item "controllers return only mapper output" guards this.
* Bad: the six-argument `Job` constructor and the single-argument constructors are kept for the old tests. They carry the owner-acceptance condition in ADR-026.
* Bad: a stored `slaDueAt` means a later change to the hours rule does not move the due time of existing jobs (see Revisit when).
* Bad: rules out filtering or sorting by state in a query without computing it first; the next feature (reports, notifications, D-3) must call the calculator, not read a stored value.
* Neutral / follow-up: the booking path also must not change `findJob` or `save` locking (known gap RV-46, D-5, ADR-016). This ADR does not fix it.
* Neutral / follow-up (spec, for the BA): R-1 says old mock jobs read as BREACHED. With FR-12 and FR-7 the three mock jobs read `ON_TRACK` at startup (DR-8; see More Information).

### Confirmation

* AC-12 (boundaries 11:59, 12:00, 12:01, 14:00, 14:01), AC-33 (window counted from `createdAt`, Sunday 05:30 and 05:31) and A-4: unit tests on the calculator with fixed times, including a sub-second `now` (for example 12:00:00.9 reads like 12:00:00) and the integer boundary (remaining x 2 equal to the window is `ON_TRACK`, one second less is `AT_RISK`).
* AC-5 to AC-11, EC-1 to EC-5, FR-5: unit tests on the due-time rules, P1, P2 and P3.
* AC-13, AC-14, AC-15, EC-9: state after close does not move with `now`.
* AC-16 and NFR-4: two reads at different fixed times, with the stored job's field values compared before and after (no write).
* AC-17, AC-18, AC-21, AC-32, EC-10: `closedAt` set with status in one locked step; unchanged on a rejected change; concurrent test.
* DR-2 check: a unit test sets `closedAt` on a stored `SCHEDULED` job and maps it; the view has `closedAt` null and a non-closed state. A concurrent test runs readers against a `changeJobStatus` loop and asserts no view has a `SCHEDULED` status with a non-null `closedAt`, and no closed view has a null `closedAt`.
* AC-19, AC-20, AC-21 (FR-11): an HTTP test of booking, listing and status change checks all five fields on each path.
* AC-28: the Feature 1 to 3 suites compile and pass with no edit except whole-body assertions; the Developer runs them before and after and lists every edited assertion.
* FR-12, AC-22: mock jobs have `priority` `P3`, `createdAt` equal to `startTime` minus one day, and `closedAt` as FR-12 says. Confirmation of the owner default (DR-6): each mock job also has `slaDueAt` equal to the calculator's value for `P3` and its `createdAt`, and a `slaState` at a fixed clock.
* Review items: `Job` has no `slaState`; controllers return only `SlaJobMapper` output; no code outside `SlaCalculator` compares a time with a due time; `closedAt` is written before `status`; `data` imports nothing from `service`; the calculator has no `LocalDateTime.now()` call.

## Pros and Cons of the Options

### Option A: Store inputs, derive state in one pure calculator

* Good, because it meets FR-9, AC-16 and NFR-4 with no extra moving part.
* Good, because rules are testable without the web layer.
* Bad, because every read recomputes (small, unmeasured), and the state cannot be indexed or queried without computing.

### Option B: Store `slaState`, update on write

* Good, because a read is a field read.
* Bad, because it fails AC-16 and FR-9: a `SCHEDULED` job stays `ON_TRACK` after its due time until something writes to it.

### Option C: Store `slaState`, refresh with a scheduler

* Good, because a read is a field read and states move without a write.
* Bad, because it fails FR-9 at the boundary: AC-12 needs 14:00 and 14:01 to differ exactly, which a periodic refresh cannot promise. It also writes job data from a thread other than a request (NFR-4's spirit), adds a thread to a lock design that has one lock (ADR-001, ADR-016), and makes tests wait or call the refresh by hand.

### Option D: Compute `slaDueAt` as well on every read

* Good, because `Job` holds only facts (`priority`, `createdAt`, `closedAt`) and a rule change applies to all jobs at once.
* Bad, because the due time promised at booking can move under an existing job, and the business-hour walk runs on every read of every job.

### Option J1: Separate response type

* Good, because the JSON shape is explicit and `Job` stays a plain entity.
* Bad, because `JobStatusController.changeStatus` would no longer return `ResponseEntity<Job>`, and `JobStatusControllerTest` (`ResponseEntity<Job> response = controller.changeStatus(...)`) would not compile. That breaks AC-28.

### Option J2: `JobView extends Job`, built by one mapper (chosen)

* Good, because controller signatures, service return types and the stored `Job` are unchanged, so no existing test needs an edit.
* Good, because one mapper is the only place state is attached (checkable by search).
* Bad, because of the two-types cost and one allocation per job read (see Consequences).

### Option J3: Getter or field on the stored `Job`

* Good, because there is no second type.
* Bad, because a stored job would need a clock (every `new Job(` in tests would change), or the service would write `slaState` onto the shared object on each read, which breaks NFR-4 and races with concurrent readers.

### Option J4: Services return views

* Good, because the controllers stay as they are.
* Bad, because `changeJobStatus` would return a copy and fail `assertSame(job(jobId), result)` in `PartsReservationServiceStatusChangeTest`, and the service constructors would need the mapper.

## More Information

* Revisit when: the application runs as more than one instance or persists jobs (ADR-001's revisit trigger); or a feature must query or sort jobs by state at a size where recomputing on every read is measured to be slow (measure the listing time first); or the hours rule changes for existing jobs (stored due times stay unless a later decision recomputes them).
* Expected mock states (DR-8, R-1): `MockDataStore` seeds the three jobs for today, so `createdAt` is yesterday and a `P3` `slaDueAt` is three business days after `createdAt` (FR-7). All three are `SCHEDULED`, so FR-12's `closedAt` rule applies to none. At startup they read `ON_TRACK`, not `BREACHED`. They read `AT_RISK` or `BREACHED` only after the application has run for days, or in a test with a clock set later. Frontend tests (WR-4) must fix the clock or use fixed JSON on purpose. Note for the BA: R-1 and its "many BREACHED badges" wording does not match FR-12 plus FR-7 at startup; this ADR does not edit the spec.
* Owner-given default (DR-6): mock jobs get `slaDueAt` by the same rules as booked jobs, from their `createdAt`. The owner replied "1", accepting this default. FR-12 does not list `slaDueAt` for mock jobs; the BA may add it at the next spec revision.
* Open questions: none for the owner in this ADR. The old-constructor acceptance is asked in ADR-026.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Decision Outcome, "slaState is not a field" | Major | The ADR does not say how `slaState` and the other four fields reach the JSON. Today `JobController.bookJob`, `TechnicianController.getJobsForTechnician` and `JobStatusController.changeStatus` return the `Job` entity itself, so a non-field `slaState` is never serialised. Decide the mechanism (for example a response type in `dto` built by one mapper that takes the job and `now`), which layer owns it, and that all three paths use it; otherwise the Confirmation item "no controller computes state outside the calculator" cannot be checked. Cite FR-11, AC-19 to AC-21. | reviewer-agent (design) | Decided: Option J2. `Job` gets getters for the four stored fields. A read-only `JobView extends Job` adds `slaState`, built by one `SlaJobMapper` in `service`; the three controllers return its output and keep their return types. Option J1 (a separate `JobResponse`) was rejected because `JobStatusControllerTest` declares `ResponseEntity<Job>` and would not compile (AC-28). Services keep returning the stored job (`assertSame` at PartsReservationServiceStatusChangeTest line 76). Confirmation adds the three-path HTTP check (AC-19 to AC-21) and the review item "controllers return only mapper output". | Resolved |
| DR-2 | Decision Outcome (write order) | Major | The `closedAt`-before-`status` order protects only a reader that reads `status` first and sees `COMPLETED`. A reader that reads `status` (SCHEDULED), then the writer runs, then the reader reads `closedAt` gets SCHEDULED with a non-null `closedAt`, against AC-17 ("a still SCHEDULED job has closedAt null"). Listing and booking read without the lock (ADR-016), and Jackson property order is not specified. State a snapshot rule (read `status` once, then `closedAt`, and return `closedAt` null when the status read is SCHEDULED) and add a Confirmation test for it, or explain why the race cannot occur. | reviewer-agent (design) | Snapshot rule written under "Write and read order": the writer sets `closedAt` then `status` under the lock; the mapper reads `status` once, returns `closedAt` null if that read is `SCHEDULED`, else reads `closedAt` once; the view is built from those two locals, so Jackson order does not matter. Confirmation adds a unit test (closedAt set on a SCHEDULED stored job, view shows null) and a concurrent reader test. | Resolved |
| DR-3 | Consequences, Neutral bullet on the Job constructor | Major | The ADR leaves the choice to the Developer ("keep the old six-argument form or the test helpers must absorb it"). That is a design decision with a spec constraint (AC-28, DoD: suites pass unchanged except whole-body assertions). Existing tests call `new Job(` with six arguments in at least 8 places (BookingOverlapRegressionTest, Feature2PartsHttpPart1Test, Feature2RegressionHttpTest, Feature3CompatibilityHttpTest, Feature3HttpSupport, PartsReservationAtomicityHttpTest x2, PartsReservationServiceTest). Choose: keep a six-argument constructor and say what `priority`, `createdAt` and `slaDueAt` it gives and that the calculator tolerates them, or propose a spec change for the owner. The same conflict is a Blocker in ADR-026 DR-1. | reviewer-agent (design) | Decided: keep the six-argument `Job` constructor. It gives `priority` P3, `createdAt` = `startTime` minus one day, `slaDueAt` from the calculator for those, and `closedAt` = `endTime` for a COMPLETED or CANCELLED status (the FR-12 rules). Searched: the six-argument form is called in `MockDataStore` (3), `TechnicianAvailabilityService` (1, will use the long form) and the 8 test sites listed. A longer constructor serves booking. The calculator needs no tolerance for missing values because the six-argument form always fills them. No spec change needed. Constructor-addition for tests on services and controllers is decided in ADR-026 DR-1 and needs owner acceptance. | Resolved |
| DR-4 | Index row "400 for an invalid priority", Context | Major | The index says invalid `priority` is settled by ADR-004 and ADR-017, but ADR-017 reads `status` as an untyped value where missing and `null` are both 400. FR-1 and FR-2 need the opposite: missing gives P3, `null` gives 400, and numbers, arrays and objects give 400 (AC-3). `BookJobRequest` is a typed bean under `@Valid` (no `priority` yet), and a plain `Object` field cannot tell absent from `null`. No ADR decides how the booking body carries `priority` or how A-5 and AC-31 order are kept. Add the decision (or a short ADR), or correct the index row. | reviewer-agent (design) | Separate decision, written as ADR-027 (untyped `priority` plus a "was present" flag on `BookJobRequest`, hand check in `JobController` after `@Valid`, before the service). The index row "400 for an invalid priority" is corrected to point to ADR-027 and ADR-004; ADR-027 is indexed. Not folded in here because it is a different choice with its own options (one decision per ADR). | Resolved |
| DR-5 | Decision Outcome, calculator in `service`; mock seeding | Minor | `MockDataStore` (`data` package, `@PostConstruct seed`) must call the calculator to give mock jobs a `slaDueAt` (FR-12, Open question 1), and the calculator is placed in `service`. That makes `data` depend on `service`, the reverse of the package-by-layer order in `stack-conventions.md`. Place the calculator so both can use it, or compute mock due times elsewhere, and say which. | reviewer-agent (design) | `SlaCalculator` is placed in `model` (static methods, no Spring). `Job`'s six-argument constructor calls it, and `MockDataStore` keeps calling that constructor, so `data` imports nothing from `service`. Review item added. | Resolved |
| DR-6 | More Information, Open question 1 (mock `slaDueAt`) | Question | Real gap, not a blocker. FR-12 lists three mock fields but FR-11 requires `slaDueAt` on each listed job and `slaState` cannot be computed without it, so the default "yes, same calculator" follows from FR-11 and FR-7. Owner (BA) should confirm; AC-22 does not assert it, so add a Confirmation test for mock `slaDueAt`. Re-check: the owner reply "1" is recorded only in this ADR and the index (Q-E); it is not in `audit.md`, `trace.log` or `state.md` of feature-004, so I could not confirm it. A human confirms at acceptance, or the orchestrator points to the record. The mock `slaDueAt` test is in Confirmation. | reviewer-agent (design) | Recorded as an owner-given default: the owner replied "1" accepting "yes: mock jobs get `slaDueAt` by the same rules as booked jobs, from their `createdAt`". Confirmation adds the mock `slaDueAt` and `slaState` test. The BA may add `slaDueAt` to FR-12 at the next spec revision. Design-review 2026-12-18: resolved by the owner decision in chat, recorded in audit.md stage adr 2026-12-18T07:35:01Z (Rajagopal Aeruva) : mock jobs get slaDueAt by the same rules as booked jobs, from createdAt = yes. Checked: Confirmation names the mock slaDueAt and slaState test (FR-12, AC-22 item). The audit entry holds only the terse text '1; 2; yes, yes, before'; the mapping to the three questions is the owner's statement in chat. FR-12 still omits slaDueAt: BA wording for the next spec revision, not edited here. | Resolved |
| DR-7 | More Information, Open question 2 (rule change recomputes due times) | Minor | Not a decision for this feature: no requirement or accepted ADR touches a changing hours rule, and the Consequences already record that stored due times stay. Move it to Revisit when (already listed) and drop it from the open questions so the index row Q-E has one real question. | reviewer-agent (design) | Question removed from More Information; the stored-due-time effect stays in Consequences and Revisit when. The hours-rule recompute is dropped from index row Q-E. | Resolved |
| DR-8 | Context, spec R-1 and workflow-plan WR-4 | Minor | Check of R-1: mock jobs start today (MockDataStore uses `LocalDateTime.now()`), so `createdAt` is yesterday and a P3 `slaDueAt` is three business days later. At startup they read ON_TRACK, not BREACHED, if due times follow FR-7; they read BREACHED only after a long run or if `slaDueAt` is missing. All three seeded jobs are SCHEDULED, so the FR-12 `closedAt` rule applies to none. Record the expected mock states so the frontend tests (WR-4) fix the clock deliberately. | reviewer-agent (design) | Recorded under More Information "Expected mock states": `ON_TRACK` at startup; `AT_RISK` or `BREACHED` only after days or with a later fixed clock; frontend tests must fix the clock or fixed JSON on purpose. Raised to the BA as a spec wording mismatch (R-1); spec not edited. | Resolved |
| DR-9 | Decision Outcome / Confirmation, AT_RISK percent rule | Minor | A-4 and AC-33 need exact boundaries (12:00 ON_TRACK, Sunday 05:30 ON_TRACK of a 71 hour window; values as of spec 1.1). Say the comparison uses whole seconds with integer arithmetic (for example remaining x 2 >= window), not floating point, and that `now` is truncated to seconds before comparing (ADR-026 only truncates stored or returned values). Add a sub-second boundary test. | reviewer-agent (design) | Written under "Comparison arithmetic": whole seconds, integer test remaining x 2 >= window, `now` truncated inside the calculator's state method as well as by ADR-026's helper. Confirmation adds a sub-second `now` case and the integer boundary pair. | Resolved |
| DR-10 | Front matter drivers and index row | Minor | The decision also covers FR-5 (P1 arithmetic), FR-12 and AC-22 (mock data), and the AC-28 constructor effect, but none is in `drivers` or in the index Drivers cell, and Confirmation has no AC-5/AC-6 to AC-22 test for mock jobs. Add them. Not a Blocker: the ADR does cite FR-5 and FR-12 in the text. | reviewer-agent (design) | Added FR-5, FR-12, AC-17, AC-19 to AC-22 and AC-28 to `drivers` and to the index Drivers cell. Confirmation now has the FR-5, AC-5 to AC-11, AC-19 to AC-22 and AC-28 items. | Resolved |
| DR-11 | Consequences, "Effect on existing tests"; Context list of tests | Major | The ADR says a test that compares a whole job body "now sees five more properties" but does not name the tests. Search of `backend/src/test` finds exact field-set assertions on the six fields in `Feature2RegressionHttpTest` (lines 131-132 listing, line 152 booking) and `Feature3CompatibilityHttpTest` (lines 107-108, 116 booking, 136 listing); they use sorted sets, so no test pins JSON property order, and no test pins the six fields of a status-change response. These assertions will fail once `JobView` adds five properties. List them in Consequences and say whether AC-28 ("an assertion that compares the whole job body") covers a field-name-set assertion, so the Developer may edit exactly those lines and no others; the Developer also lists each edit (already in Confirmation). Also say that property order of `JobView` is unspecified and not part of the contract. | reviewer-agent (design) | Design-review 2026-12-18: verified against backend/src/test: Feature2RegressionHttpTest lines 131-132 (listing) and 152 (booking), Feature3CompatibilityHttpTest lines 107-108, 116 (booking) and 136 (listing) compare the six-field set (sorted sets, no order pinned); no test pins the six fields of a status-change response; the ADR Consequences still does not name them. Carried (owner: carry open items to plan) to the plan test-update task and the Developer: edit only these assertions, list each edit, treat JobView property order as unspecified. The human must confirm that AC-28 covers a field-name-set assertion (see design/design-review.md). | Carried |
| DR-12 | Decision Outcome, `SlaCalculator` and `SYSTEM_CLOCK` in `model` | Minor | `stack-conventions.md` describes `model` as "plain data classes". A class with the three due-time rules, the state rules, `now(Clock)` and the `Clock.systemDefaultZone()` constant is business logic, and `JobView` (a view type) is also placed there by the options text. The rule "a lower layer never calls a higher one" is written in this ADR, not in `AGENTS.md` or `stack-conventions.md` (both only list the packages). State the departure from "plain data classes" and why (data must reach it), and either cite where the layering rule is written or add it to the follow-up for `stack-conventions.md`. Same point for the `Clock` constant in ADR-026. | reviewer-agent (design) | Design-review 2026-12-18: verified: stack-conventions.md line 7 says model is 'plain data classes'; AGENTS.md line 32 and stack-conventions.md list the packages only, and the rule that a lower layer never calls a higher one is written nowhere outside this ADR. Carried to the Developer and plan docs task: state the departure and add the layering rule to stack-conventions.md (or amend the ADR text). Applies to the Clock constant in ADR-026. | Carried |
| DR-13 | Front matter `drivers`, index Drivers cell | Minor | Confirmation cites AC-5 to AC-11, AC-15, AC-18 and EC-1 to EC-5, but `drivers` and the index cell list none of them (DR-10 added others). Add them, or say the due-time cases are covered through FR-5 to FR-7 only. All IDs that are listed do exist in the spec (checked). | reviewer-agent (design) | Design-review 2026-12-18: verified: front matter drivers and the index cell list none of AC-5 to AC-11, AC-15, AC-18, EC-1 to EC-5 (all exist in the spec). Carried to ADR text clean-up at acceptance; no effect on the build. | Carried |
| DR-14 | Consequences, DR-11 test list; spec AC-28 and Definition of Done | Question | AC-28 allows an update to 'an assertion that compares the whole job body'. Does that include the six-field name-set assertions listed in DR-11 (Feature2RegressionHttpTest 131-132, 152; Feature3CompatibilityHttpTest 107-108, 116, 136)? Proposed default: yes, they compare the shape of the whole job body, and the Developer edits exactly those lines. Owner: Rajagopal Aeruva (spec owner). | reviewer-agent (design) | | Open |
## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | Proposed | Architect agent |
| 2026-12-18 | Revised for DR-1 to DR-10: JSON mechanism (`JobView` and `SlaJobMapper`), snapshot read rule, six-argument `Job` constructor kept, `SlaCalculator` placed in `model`, integer-seconds arithmetic, mock states and owner default recorded, drivers extended, rule-change question removed; `priority` body decision moved to ADR-027. Status stays `proposed`. | Architect agent |
| 2026-12-18 | Accepted by the owner (design-review gate approved; recorded by the product session on the owner's instruction); carried: see Design review table and feature-004/design/design-review.md | Rajagopal Aeruva |
| 2026-12-18 | Edited in place for spec change 1.1 (owner, Rajagopal Aeruva): AT_RISK threshold is now 50 percent; integer test is remaining x 2 >= window; boundaries 12:00 / 12:01 (AC-12) and Sunday 05:30 / 05:31 (AC-33). Decision and status unchanged; no reviewer run. | Product session (architect duty) |
