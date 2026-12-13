---
status: accepted
date: 2026-12-13
decision-makers: Rajagopal Aeruva (recorded by the assistant on the owner's instruction, 2026-12-13)
feature: 6
drivers: [FR-5, FR-6, FR-14, FR-18, FR-19, NFR-1, NFR-3, AC-12, AC-17, AC-18, AC-25, AC-30, EC-18, EC-21]
supersedes:
---

# ADR-022: Sort and slice a copy of the technician's jobs in the service at read time, with no lock

Spec: `sdlc-docs/state/workflows/feature-006/spec.md` · Related: ADR-001 and ADR-016 (`sdlc-docs/knowledge/architecture/decisions/ADR-016-change-job-status-under-the-existing-service-lock.md`, service lock around writes), feature-003 decisions ("a status change runs under the existing parts-service lock"), ADR-020. Gap G-6: in `sdlc-docs/state/workflows/feature-003/spec.md` (version 1.1, section on known gaps, also deferred item D-5 and RV-46 from `feature-002/decisions.md`), the job list in `MockDataStore` is an unguarded `ArrayList`, so a status change running at the same moment as a booking can fail with HTTP 500. It is accepted and deferred there. G-6 is not defined in the Feature 6 spec.

## Context and Problem Statement

The page must be a slice of all of the technician's jobs ordered by `startTime` ascending then `id` ascending (FR-18, NFR-3), `totalItems` counts every status (FR-5, AC-30), and a page past the end is 200 with empty items (FR-14). The store keeps jobs in an unsorted `ArrayList` in insertion order, and `getJobsForTechnician` filters it; the Feature 1 booking path (`MockDataStore.save`) is the only writer that changes the list itself. The Feature 3 status change (ADR-016, which holds the parts-service lock and made `Job.status` volatile) only sets the `status` field of an existing `Job` and does not change the list. Deciding where the order is applied and whether a read takes a lock is open. The spec accepts that pages may be inconsistent with each other when data changes between requests (EC-18, R-2 of the Feature 6 spec). It does not say what happens when a write races the read itself; that case is decided in this ADR (see Consequences).

## Decision Drivers

* FR-18, AC-17, AC-18: total order on two keys, equal start times broken by `id`, across all pages.
* EC-21, AC-25: `page=2147483647` with `size=100` must give 200 and empty items; `page * size` must not overflow.
* EC-18, R-2: no locking added by this feature.
* FR-19, AC-19: a read never changes stored data.
* NFR-1: at most 100 items in a response.
* NFR-4: no database, so no query-level paging.

## Considered Options

* Option A: in `TechnicianAvailabilityService`, add a new paging method that copies the technician's jobs, sorts by (`startTime`, `id`), computes the offset in `long`, and returns the slice and the totals from that same copy. No lock. The existing `getJobsForTechnician(Long)` keeps its `List<Job>` return and its order, because the booking conflict check reads it (DEP-1, FR-23).
* Option B: keep the store's list permanently sorted on insert.
* Option C: the same as A, but take the parts-service lock during the read.

## Decision Outcome

Chosen option: "Option A: sort a copy and slice in the service, no lock", because it satisfies FR-18 without touching the Feature 1 write path and adds no locking that EC-18 says this feature does not add. `totalItems` and the slice are taken from the same copy, so one response is consistent with itself.

Owner decision (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction): a read that races a booking may fail with HTTP 500. This is accepted like G-6 and no lock is added. Reason (EC-18): this feature adds no locking, the unguarded list is an existing gap that Feature 3 already accepted and deferred (G-6, D-5), and a lock would not close it anyway because booking does not take the parts-service lock (Option C). The 500 is outside NFR-2 (400 and 404 only) and has no acceptance criterion.

### Consequences

* Good: booking and status-change code stay unchanged (DEP-1, FR-23); AC-18 holds because the sort is explicit, so even jobs inserted straight into the store are ordered.
* Good: a read cannot change data (the sort works on a copy).
* Bad: each request sorts the technician's whole list, O(n log n). Accepted for in-memory data: A-15 says no response-time target is set. R-4 covers the calendar's request count, not the sort cost, so it does not justify this. Not measured; if it matters, measure first.
* Bad: a read concurrent with a booking works on the unguarded `ArrayList` that ADR-016 already records as a known gap (G-6). This ADR does not widen or close it. Accepted outcome (owner decision above): a booking running at the same moment as a read can make the read fail with a 500 whose body is not an `ApiError` (for example a `ConcurrentModificationException` while the list is copied), or can skew a page (EC-18). The 500 is not covered by an acceptance criterion and is not tested. Taking the parts-service lock (Option C) would not fix this, because booking does not take that lock.
* Rules out: any guarantee of cross-page consistency (cursor paging is D-4).
* Neutral / follow-up: offsets use `long` (or an equivalent overflow-safe form) and an offset at or past the total yields an empty slice; `totalPages` is `ceil(totalItems / size)` and 0 when there are no jobs (FR-6).

### Confirmation

AC-17 (45 ids distinct and ordered over three pages), AC-18 (equal start times, lower id first), AC-12 and AC-25 (page beyond last, `2147483647`), AC-30 (all statuses counted), AC-19 (snapshot equal), NFR-1 through AC-5 and AC-6 (at most 100 items). Review items: the service does not sort or modify the store's own list; the new paging method is separate and `getJobsForTechnician(Long)` is unchanged; `totalItems` and the slice come from the same copy. The race 500 is not tested (accepted gap).

## Pros and Cons of the Options

### Option A: sort a copy at read time, no lock

* Good, because it meets FR-18 and EC-21 with no change to writers.
* Bad, because every read repeats the sort, and it inherits the unguarded list (G-6).

### Option B: keep the store sorted

* Good, because a read needs no sort.
* Bad, because it changes the Feature 1 save path (outside scope, DEP-1).

### Option C: take the parts-service lock on read

* Good, because it serialises reads with status changes.
* Bad, because it blocks every read behind part reservations, contradicts EC-18, and does not cover the booking writer, so it gives false assurance.

## More Information

* Revisit when: the job list is guarded or replaced (the G-6 / D-5 fix, which would also remove the read 500), when the application runs as more than one instance, or when a caller needs cross-page consistency (D-4).
* Open questions: None.

## Design review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Consequences, "a concurrent write can still make a read fail" vs spec EC-18 and NFR-2 | Major | EC-18 says each response is internally consistent for the data at the time of the request, and R-2 accepts only "minor inconsistency across pages". The ADR says a read can fail. `MockDataStore.getJobsForTechnician` streams an unsynchronised `ArrayList`, so a concurrent booking can raise `ConcurrentModificationException`, which would be a 500 with a non-`ApiError` body. Neither the spec nor NFR-2 (400 and 404 only) covers that. Question for the owner: accept a possible 500 under a race (proposed default, as G-6 is accepted for Feature 3), or take a snapshot in a way that cannot fail. Record the answer here and in the Consequences. | reviewer-agent (design) | Owner decision 2026-12-13 (Rajagopal Aeruva): accept a possible 500 under a booking race, like G-6; no lock (EC-18). Recorded in Decision Outcome and Consequences, with the reason, the fact that it is outside NFR-2 and untested, and the revisit trigger. The Feature 6 spec does not list this gap; that is a note for the BA, not changed here. | Resolved |
| DR-2 | Context, Consequences and index row, references to G-6, RV-46, D-5 | Minor | G-6, RV-46 and D-5 are Feature 3 labels. They are not defined in `feature-006/spec.md` (no match for G-6 there) and the ADR does not give their location. Cite `feature-003` spec 1.1 and ADR-016 by path, or restate the gap in one sentence. `A-15` (no response-time target) and `R-4` (calendar request count) are cited for the cost of the sort; say that R-4 does not cover it. | reviewer-agent (design) | Context now restates G-6 in one sentence and cites the Feature 3 spec 1.1, `feature-002/decisions.md` (RV-46), D-5 and ADR-016 by path, and says G-6 is not defined in the Feature 6 spec. The sort-cost bullet cites A-15 and says R-4 does not cover it. The index row is aligned. | Resolved |
| DR-3 | Decision Outcome, "in the service" | Minor | The class is not named, and the existing `getJobsForTechnician(Long)` is also used by the booking conflict check (`TechnicianAvailabilityService`, DEP-1). State that the paging method is new and the existing method keeps its list return and order. A change to the shared method would alter Feature 1 behaviour (FR-23). | reviewer-agent (design) | Option A names `TechnicianAvailabilityService`, says the paging method is new, and says `getJobsForTechnician(Long)` keeps its list return and order. A review item in Confirmation checks it. | Resolved |
| DR-4 | Decision Outcome and Confirmation | Minor | Say that `totalItems` and the slice come from the same copy, so one response is consistent with itself. Add NFR-1 (AC-5, AC-6: at most 100 items) to Confirmation, since it is a listed driver. Option B's disadvantage "the sort key can change if times could be edited later" is speculative; the real one (changes the Feature 1 save path) is stated first and is enough. | reviewer-agent (design) | Decision Outcome says `totalItems` and the slice come from the same copy; Confirmation adds NFR-1 (AC-5, AC-6) and a review item for it. The speculative clause in Option B is removed. | Resolved |
| DR-5 | Checks that passed (ADR-022) | n/a | Checked: the cited IDs FR-5, FR-6, FR-14, FR-18, FR-19, NFR-1, NFR-3, AC-12, AC-17, AC-18, AC-25, AC-30, EC-18, EC-21 exist in spec v0.8; the claim that the store keeps jobs in an `ArrayList` is correct (`MockDataStore`); the claim that the parts lock is a private `ReentrantLock` in `PartsReservationService` is correct, and no `synchronized` or lock appears in `TechnicianAvailabilityService`, so Option C would not cover booking; three options with disadvantages, none conflicts with ADR-001, ADR-016, ADR-020 or `AGENTS.md`; overflow-safe offset and empty slice past the end are stated (EC-21); revisit triggers are observable; no open question. | reviewer-agent (design) | | Resolved |
| DR-6 | Re-check 1 of DR-1 to DR-4 (Decision Outcome, Consequences, Option A, Confirmation; `MockDataStore`; feature-003 spec G-6, D-5, DEP-6) | n/a | Confirmed. DR-1: the owner decision (accept a 500 under a booking race, no lock) is recorded with its reason, its status outside NFR-2, "not tested", and a revisit trigger. DR-2: G-6, RV-46 and D-5 exist in `feature-003/spec.md` (G-6 and D-5 rows, DEP-6) and the ADR cites them by path. DR-3 and DR-4: Option A names the class and the new method, keeps `getJobsForTechnician(Long)` unchanged, and Confirmation covers NFR-1 and the same-copy rule. The 500 mechanism is real: `MockDataStore.getJobsForTechnician` streams the unguarded `ArrayList` that `save` appends to. | reviewer-agent (design) | | Resolved |
| DR-7 | Approved spec v0.8, EC-18, R-2, NFR-2 against the accepted 500 | Question | The owner accepted a possible 500 on a read that races a booking. Spec v0.8 (Approved) says in EC-18 that each response is internally consistent and does not list the 500, and NFR-2 covers 400 and 404 only. The ADR notes this as "a note for the BA" but nothing records it where a later reader of the spec will look. Owner: should the BA add a gap row to the spec (as Feature 3 did with G-6), or is the ADR text enough? Proposed default: ADR text is enough, and the 500 is listed in the code review and test stages as a known, untested gap. | reviewer-agent (design) | Q-6 answer: ADR text is enough, no spec change. The 500 stays recorded in this ADR and is listed in the code review and test stages as a known, untested gap. Recorded by the assistant on the owner's instruction (Rajagopal Aeruva, 2026-12-13), Feature 6 plan task T-0 (c). | Carried |
| DR-8 | Context, "the Feature 3 status change ... write to it" | Minor | The status change sets the volatile `Job.status` field of an existing `Job`; only booking (`MockDataStore.save`) adds to the list. So only a booking can cause the copy to fail. Say that the race is read against booking, so a reader does not think a status change can also produce the 500. | reviewer-agent (design) | Context now says a status change only sets the volatile `status` field and that only booking (`MockDataStore.save`) changes the list. The Consequences already name a booking as the cause of the 500. | Resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-13 | Proposed | Architect agent |
| 2026-12-13 | Revised for design review DR-1 to DR-4 (owner decision 2026-12-13, Rajagopal Aeruva: accept a 500 under a booking race, no lock); still proposed | Architect agent |
| 2026-12-13 | Revised for DR-8 (status change sets only the volatile status; only booking changes the list; owner decision 2026-12-13, Rajagopal Aeruva); DR-7 left open for the owner; still proposed | Architect agent |
