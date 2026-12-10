---
status: accepted
date: 2026-12-10
decision-makers: Rajagopal Aeruva
feature: 3
drivers: [FR-12, FR-10, FR-4, FR-8, FR-11, NFR-3, AC-13, AC-14, AC-27, EC-9, EC-12, A-2, G-5, G-6, D-1, D-5]
supersedes:
---

# ADR-016: Change job status under the existing parts-service lock

Spec: `sdlc-docs/state/workflows/feature-003/spec.md` · Related: ADR-001 (accepted, not edited), ADR-003, `sdlc-docs/state/workflows/feature-002/decisions.md` (RV-46, RV-45, "all parts state is reached through one service"), spec G-5, D-1, D-5

## Context and Problem Statement

Feature 3 adds the first writer of `Job.status`. Two status changes for the same `SCHEDULED` job at the same moment must produce exactly one 200 and one 409, and the job must end with the status of the granted request (FR-12, AC-14, EC-9). A rejected request must change nothing (FR-8).

Today `Job.status` is a plain field with a setter, and `MockDataStore` keeps jobs in an unsynchronised `ArrayList`. The only lock in the application is the private `ReentrantLock` in `PartsReservationService` (ADR-001). That service reads `job.getStatus()` under its lock when it reserves parts. FR-10 requires that a reservation request that starts after a status change has returned 200 is rejected with 409. With a plain field, the reservation thread is not guaranteed to see the new status.

Spec 1.1 states the outcome for a status change and a reservation that run at the same moment as one of two results (FR-10, G-5) and leaves that simultaneous pair untested (EC-12). It defers the unguarded job list to a later decision (D-5, R-4, G-6). It also says a later feature will release a cancelled job's reserved parts (D-1, G-1), and the Feature 2 decision log says that work must go through `PartsReservationService`.

## Decision Drivers

* FR-12 / AC-14 / EC-9 (Must): concurrent changes to one job give exactly one 200 and one 409.
* FR-8: a rejected request changes nothing, so the "is it `SCHEDULED`" check and the write must be one step.
* FR-10 / AC-13 / AC-27: after the 200, a reservation for that job is rejected with 409. This needs the new status to be visible to the reservation thread.
* NFR-3: available plus reserved equals seeded before and after any status change.
* ADR-001: one lock, private to the service, no other class takes it; single instance (A-2).
* AGENTS.md: in-memory only, no database or new dependency.
* G-5 / D-5 (not Must): a status change and a reservation for one job should have a defined order, not an accidental one.
* D-1 (next feature, not Must): releasing parts on cancel must be able to run in the same step as the status change.

## Considered Options

* Option A: Add the status change as one more operation of `PartsReservationService`, run under its existing private lock.
* Option B: A new job-status service with its own private lock, separate from the parts lock.
* Option C: No service lock. Make `Job.status` volatile and change it with an atomic compare-and-set on the job (only `SCHEDULED` can move).
* Option D: Keep a plain field and a check-then-set with no guard.

## Decision Outcome

Chosen option: "A". Options B and C also meet the Must requirements: FR-12 among status changes, FR-8, and (with a volatile `Job.status`) FR-10, AC-13 and AC-27. The tests in this ADR cannot tell A from B or C on those. A wins on two drivers that are not Must requirements: it gives a status change and a reservation for one job a defined order (G-5, D-5), and it keeps the lock where the next feature's release-on-cancel (D-1) has to run. Only Option D fails a Must requirement (AC-14).

The operation validates in this order inside the lock: unknown job (404), then current status not `SCHEDULED` (409), then sets the status. It changes only `Job.status` (FR-3, FR-11). It does not touch parts or reservations.

Relation to ADR-001 (human reading, 2026-12-10): this ADR extends ADR-001's lock to guard `Job.status`. It is not a change to ADR-001, and no superseding ADR is needed. ADR-001's rules are unchanged: the lock stays private to the service, no other class takes it, and parts state is reached only through the service. Two ADR-001 statements become incomplete and are not edited: the scope sentence (the lock "does not protect any other state") and the migration note (one transaction around the reservation operation; a database move would also have to cover the status change).

### Consequences

* Good: FR-12 holds by construction, in the same way FR-14 holds in ADR-001.
* Good: a status change and a reservation for the same job are now serialised. Either the reservation completes first and is kept (AC-11), or the status change completes first and the reservation gets 409 (AC-13, AC-27). Spec 1.1 states these two outcomes (FR-10, G-5) and leaves the simultaneous pair untested (EC-12); this design is what makes that two-outcome result hold. The human accepted this on 2026-12-10 (Q-C).
* Good: D-1 can add the part release to this same operation, so a cancel and its release are one step.
* Bad: a class named for parts now writes job state. Cohesion is weaker than in Option B. The operation stays in that class because ADR-001 says no other class takes the lock.
* Bad: status changes and reservations wait for each other. Acceptable for one instance and three seeded jobs; not a high-contention design.
* Bad: single-instance only, as in ADR-001. A second instance would let two instances both see `SCHEDULED`.
* Known gap (deferred, tied to D-5): the RV-46 fix (guard the job list) is not done in Feature 3. `feature-002/decisions.md` says to fix it "when job writes are next changed", and this feature adds the first job write. The fix is deferred because it would change `MockDataStore.findJob` and `save`, which are Feature 1's booking path and outside the approved scope of Feature 3. Residual risk: `findJob` streams an unsynchronised `ArrayList` and `save` adds to it outside the lock, so a status change running at the same moment as a booking can return 500 (a `ConcurrentModificationException`), which is outside the `ApiError` contract. Spec 1.1 G-6 is the entry for this residual unguarded-job-list risk with bookings (tied to D-5, R-4, no acceptance criterion). G-5 is a different item: it gives the defined two-outcome result for a reservation and a status change for the same job, which this ADR provides, and its remaining gap is only that EC-12 is untested. This ADR does not close D-5 for the job list. Fix route: a later feature or bug that guards all job reads and writes (one lock or a thread-safe list) under its own decision.
* Neutral / follow-up: `Job.status` must become `volatile` so the lock-free readers (job listing, booking, AC-1 and AC-2 read-back) see the change. Only the new operation may call `setStatus` outside tests and seeding.

### Confirmation

* AC-14: 20 jobs, two concurrent requests each, exactly one 200 and one 409 per job and the final status equals the 200 target. Include the NFR-3 stock-invariant assertion after the run.
* AC-13 and AC-27: a reservation sent after the 200 gets 409, stock and reservations unchanged.
* AC-11: a reservation made before the change is kept (FR-11).
* AC-3 to AC-6, AC-17, AC-18: rejections change nothing (FR-8).
* Premise "reserve reads status under the lock": test `ReserveReadsStatusUnderLockTest`. It reads the private `lock` field by reflection, uses a `Job` subclass whose `getStatus()` records `lock.isHeldByCurrentThread()`, calls `reserve`, and asserts the recorded value is true. Review item RI-1 on the same plan task: `reserve` has no read of `Job.status` outside the lock.
* Volatile: test `JobStatusVolatileTest` asserts `Modifier.isVolatile` on the `Job.status` field. Review item RI-2: the field declaration.
* No stray writers: review item RI-3, a search for `setStatus(` in `backend/src/main` returns only the new operation and the seed code. Review item RI-4: no class other than `PartsReservationService` takes its lock.
* Serialisation outcome (EC-12 pair): test `StatusChangeAndReserveSerialisedTest`. A `Job` subclass blocks inside `reserve` at its status read, a status change for the same job is started on a second thread, and the test asserts the status change has not completed until `reserve` returns, then that the reservation was kept and the job is closed. EC-12 itself stays untested in the spec; this test checks the design claim.
* The tasks that own these tests and review items are set in the work plan (verification tasks `T-v…`, scheduled before the build tasks that rely on them).
* Residual 500 risk: no test. It is the known gap above and is recorded in spec 1.1 G-6; the check is that G-6 stays in the spec.

## Pros and Cons of the Options

### Option A: One more operation under the existing parts-service lock

* Good, because FR-12, FR-8 and FR-10 hold, and ADR-001's rules are kept.
* Good, because a status change and a reservation for one job have a defined order (G-5).
* Good, because D-1 can extend the same operation.
* Bad, because it ties job status to a parts class and serialises unrelated work.

### Option B: New job-status service with its own lock

* Good, because the class names match what they do.
* Good, because FR-12 and FR-8 hold for status changes among themselves, and FR-10 holds if `Job.status` is volatile.
* Bad, because two locks guard related state. The reservation check-then-apply can still interleave with a status change (G-5 stays as wide as the spec describes), and D-1 would need both locks or a lock order.
* Bad, because ADR-001 says no other class takes the parts lock, so a status service cannot join the reserve path without breaking that rule.

### Option C: Volatile status with compare-and-set on the job

* Good, because it needs no service lock and is cheap.
* Good, because FR-12 and FR-8 hold for status changes among themselves, and a volatile write is visible to `reserve`, so AC-13 and AC-27 pass.
* Bad, because `reserve` can read `SCHEDULED`, then lose the race to a cancel, then apply. The reservation is granted for a cancelled job. This concerns G-5 only; no Must requirement fails.
* Bad, because D-1 could not make a cancel and its release one step.

### Option D: Check-then-set with no guard

* Good, because it is the least code.
* Bad, because two threads can both read `SCHEDULED` and both succeed, which fails AC-14. Not viable.

## More Information

* Revisit when: the application runs as more than one instance (shared with ADR-001), a real database is introduced, jobs move to a thread-safe collection under its own decision (D-5, RV-46), or the release-on-cancel feature (D-1) needs a larger operation than one lock can serve.
* Q-C (closed 2026-12-10): answered yes by the human. A status change and a reservation for one job are serialised, and EC-12 stays untested. Also decided by the human: the ADR-001 reading above, and deferral of the RV-46 fix with the residual 500 risk recorded as a known gap. Because Q-C is yes, no fallback option is needed.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Decision Outcome and Consequences, last bullet; relation to ADR-001 | Major | Checked against ADR-001 (accepted). Reading: no rule of ADR-001 is broken. The lock stays private, no other class takes it, and the parts state is still reached only through the service (verified in `PartsReservationService`: `lock` is private, `listStock`, `reserve` and `getJobReservations` already share it). But the decision does widen what the lock protects. ADR-001 is titled "Serialise stock changes", says the lock "does not protect any other state", and its migration notes replace the lock with one transaction around "the same validate-then-apply operation" for reservations. After ADR-016 the lock also guards `Job.status`, so that Bad bullet is no longer true and the migration note no longer covers everything under the lock. The ADR says "ADR-001 unchanged" (also in `_index.md`) and "does not change ADR-001's rules"; that overstates it. I do not require a superseding ADR for this. Resolve one of two ways: (a) state plainly that this ADR extends the lock to job status, name which ADR-001 statements (scope sentence, migration note) are now incomplete, and have the human accept that reading in Q-C; or (b) propose a superseding ADR if the human reads it as a change. Do not edit ADR-001. | reviewer-agent (design) | Human decision 2026-12-10: this ADR extends ADR-001's lock to job status; it is not a change to ADR-001, so no superseding ADR. The "ADR-001 unchanged" wording is replaced with "extends ADR-001's lock to job status; ADR-001's rules unchanged" here and in `_index.md`. Decision Outcome now names the two ADR-001 statements that become incomplete (scope sentence, migration note). ADR-001 is not edited. | Closed |
| DR-2 | Decision Outcome, "the only option that makes the check-and-write atomic"; Options B and C | Major | The stated decisive reason is inaccurate. The ADR's own text says FR-12 holds for status changes among themselves under Option B and under Option C (compare-and-set on a volatile status). FR-8 is met the same way. For FR-10 as the spec writes it (a reservation that starts after the 200), a volatile write is already visible to `reserve`, so Option C also passes AC-13 and AC-27. The tests the ADR lists do not tell A from C. What A adds is the ordering of a status change against a reservation in flight (G-5, EC-12) and a cancel plus release in one step (D-1). The spec leaves the first unspecified and not tested, and D-1 is a later feature. Name the real drivers and say they are not Must requirements, or show which Must requirement Option C fails. Also correct the first Option C disadvantage: it concerns G-5 only. | reviewer-agent (design) | Decision Outcome rewritten: B and C also meet FR-12, FR-8 and (with volatile) FR-10, AC-13, AC-27. The decisive drivers are G-5/D-5 coordination and D-1, stated as not Must. Only D fails a Must requirement. Drivers list now marks G-5, D-5 and D-1 as not Must. The first Option C disadvantage now says it concerns G-5 only and that no Must requirement fails. The Option A and B pros were corrected to match. | Closed |
| DR-3 | Context, G-5 / RV-46; `_index.md` "Considered but not written (Feature 3)", row "Fixing the unguarded job list" | Major | `feature-002/decisions.md` (RV-46, accepted follow-up) says: "Fix when job writes are next changed: one lock, or a thread-safe list, for all job reads and writes." Feature 3 adds the first job write, and D-5 is worded the same way. ADR-016 and the index row decline to fix it and say it is "not required by any Feature 3 requirement". That may be right, but the ADR does not say why the stated trigger is not met. In `MockDataStore`, `findJob` streams an unsynchronised `ArrayList` and `save` adds to it outside the lock, so `PATCH` can return a 500 when a booking runs at the same moment (this is a new 5xx path on a new endpoint, outside the `ApiError` contract). Add the reason the trigger is deferred, or add a Considered Option for guarding job reads and writes (for example making `findJob`/`save` safe), and get the human to accept the residual 500 risk in Q-C. | reviewer-agent (design) | Human decision 2026-12-10: the RV-46 fix is deferred, not done in Feature 3, because it touches Feature 1's booking path (`MockDataStore.findJob` and `save`), outside the approved scope. The reason, the residual risk (a status change running alongside a booking can return 500) and the fix route are in Consequences as a known gap tied to D-5. The BA is adding it to the spec as a new G-n. `_index.md` row updated to match. | Closed |
| DR-4 | Confirmation, "Premise to check, not assume" | Minor | Verified in code: `reserve` reads `job.getStatus()` inside the lock (step 4), and `Job.status` is a plain field with `setStatus`. The Confirmation says "a test or review confirms" the first, with no named test or review item. Name the check (for example a code-review item on the plan task, or a unit test), and name the check for `volatile` and for "no caller of `setStatus` outside the new operation, tests and seed". The serialisation benefit in Consequences (EC-12) has no Confirmation item at all; say that it is verified by review only, or add a deterministic test. | reviewer-agent (design) | Confirmation now names: `ReserveReadsStatusUnderLockTest` and review item RI-1 (status read under the lock); `JobStatusVolatileTest` and RI-2 (volatile); RI-3 (search for `setStatus(` callers) and RI-4 (no other class takes the lock); `StatusChangeAndReserveSerialisedTest` (deterministic test for the serialisation outcome). The plan sets the owning `T-v…` tasks. | Closed |
| DR-5 | More Information, Q-C | Question | Q-C asks only whether serialisation of status changes and reservations is acceptable. The human should also decide: (1) the reading of ADR-001 in DR-1; (2) acceptance of the remaining 500 risk in DR-3; (3) which option applies if the answer to Q-C is no. Please widen Q-C, or add Q-E. Proposed defaults are acceptable, but the owner is a human decision. This ADR cannot be accepted while Q-C is open. | reviewer-agent (design) | Q-C answered yes by the human on 2026-12-10 (recorded by the Architect agent on the human's instruction): a status change and a reservation for one job are serialised. The human also decided (1) the ADR-001 reading (DR-1) and (2) the deferral and residual 500 risk (DR-3). Item (3) is moot because Q-C is yes. Q-C is closed here and in `_index.md`. | Closed |
| DR-6 | `_index.md` Feature 3 changes | Minor | The index row for ADR-016 says "ADR-001 unchanged" (see DR-1). The intro still reads "ADR-001 to ADR-005", and the "Developer gate" section names only Feature 2 and its plan. Add a Feature 3 gate line (ADR-016 and ADR-017 accepted, feature-003 plan Approved) so `pipeline.py gate` and readers have it. Row text for the "Where the SCHEDULED-only transition rule lives" entry should point to ADR-016, which does decide it (validation order inside the lock). | reviewer-agent (design) | `_index.md` updated: ADR-016 row uses "extends ADR-001's lock to job status; ADR-001's rules unchanged"; the intro mentions ADR-016 and ADR-017; a Feature 3 gate line was added under "Developer gate"; the transition-rule row points to ADR-016. | Closed |
| DR-7 | Consequences, "Known gap" bullet; spec 1.0 G-5, G-6, R-4 | Minor | Re-review check of the spec change against this ADR. Verified in code: `MockDataStore.findJob` streams the unsynchronised `jobs` list and `save` adds to it, so the residual 500 described here is real, and spec 1.0 G-6 records it (tied to D-5, not covered by an AC), as this ADR says. Two wording points. (a) This ADR says "The BA is adding the gap to the spec as a new G-n"; it is now G-6 in spec 1.0, so name G-6 and say it is done. (b) Spec G-5 still says a reservation and a status change "are not coordinated" and R-4 still points only to G-5, while this ADR serialises that pair; the spec is not edited here. Ask the BA to align G-5 and R-4 with G-6 and with this design at the next spec revision, or say the spec keeps them as written on purpose. | reviewer-agent (design) | (a) The Known gap bullet now cites spec 1.1 G-6 as the entry for the residual unguarded-job-list risk with bookings, and the "the BA is adding" wording is removed. The Confirmation bullet for the residual 500 risk now names G-6, and G-6 is added to the drivers. (b) Spec 1.1 G-5 now gives the defined two-outcome result for a reservation and a status change for one job (FR-10, ADR-016 proposed) and keeps only the untested EC-12 as the gap; R-4 points to G-6 for the booking race. The ADR says so, and the Context and first Good consequence no longer call the pair unspecified. Spec 1.1 is not edited here and is awaiting human re-approval. | Closed |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-10 | Proposed | Architect agent |
| 2026-12-10 | Revised after design review DR-1 to DR-6 and human decisions (ADR-001 reading, RV-46 deferral, Q-C yes). Still proposed. | Architect agent |
| 2026-12-10 | Revised after design review DR-7 (rework cycle 2, spec 1.1): cite G-6 for the residual unguarded-job-list risk and G-5 for the two-outcome result; removed "the BA is adding" wording. Still proposed. | Architect agent |
