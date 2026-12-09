# BUG-004 — Completed and cancelled jobs still block a technician's calendar

| Field | Value |
|---|---|
| **Status** | Deferred (policy settled 2026-12-08; implementation deferred until a cancel or complete feature is planned) |
| **Type** | Requirement gap |
| **Severity / reason** | S3 Minor today — latent: no endpoint can currently change a job's status, so it cannot occur through the API. It becomes S2 once a cancel or complete capability exists |
| **Priority / reason** | P3 — decide before any feature that changes job status (for example Feature 2's deferred release, D-2) |
| **Affected feature** | [Feature 1](../features/feature-1-technician-availability.md) |
| **Violated requirement** | None — the requirement is silent. [`booking-conflicts`](../rules/booking-conflicts.md) says nothing about job status, and BUG-001 listed "job-status policy changes" as out of scope |
| **Reported by / date** | Bug agent, found while reviewing BUG-001 — 2026-11-12 |
| **Found in** | Commit `cfbcdcf` |
| **Implementation approval** | Not yet approved. The human approved the policy only (2026-12-08), not implementation |
| **Related records** | [Decision: only SCHEDULED jobs occupy a slot](../decisions/feature-1-decisions.md); [BUG-001](bug-001-booking-overlap.md); [Feature 2](../features/feature-2-parts-reservation.md) (EC-7, A-6, D-1, D-2) |

## 1. Summary
The overlap check in `TechnicianAvailabilityService.bookJob(...)` treats every stored job as occupying its slot, whatever its status (`SCHEDULED`, `COMPLETED`, `CANCELLED`). A cancelled job would keep blocking its technician's time.

## 2. Expected and actual behaviour
- **Expected:** not defined. The BA and human must say whether jobs that are not `SCHEDULED` still hold their slot.
- **Actual (by inspection):** all statuses block.

## 3. Reproduction and evidence
**Inspected only.** The overlap predicate in `bookJob(...)` has no status filter. `JobStatus` defines `COMPLETED` and `CANCELLED`, but `JobController` exposes only `POST /api/jobs` (always creates `SCHEDULED`) and `TechnicianController` exposes only reads. There is no way to produce a non-`SCHEDULED` job through the API, so no executed reproduction is possible and none was attempted. Seed data contains only `SCHEDULED` jobs.

## 4. Root cause analysis
- **Symptom:** (latent) a non-`SCHEDULED` job would block new bookings.
- **Why chain:** the predicate ignores status → Feature 1 never specified status behaviour → BUG-001 deliberately preserved it as out of scope → the model carries statuses with no behaviour attached.
- **Root cause:** a missing requirement, not a coding error.
- **Confidence:** Likely (inspection only).

## 5. Impact and sweep
- **Blast radius:** Feature 2 requires `SCHEDULED` jobs for reservations (FR-4) and records a completed or cancelled job's reservations as staying put (EC-7); a status-aware calendar interacts with those rules and with deferred decision D-2 (release).
- **Similar-defect sweep:** searched `backend/src` for uses of `JobStatus`; the only consumers are the model, seed data and the `SCHEDULED` assignment in `bookJob`. Result: no other status-dependent logic.
- **Data impact:** none (in-memory).
- **Security / safety impact:** none identified.

## 6. Escape analysis
- **Phase introduced:** Requirements (silent).
- **Phase detected:** Review.
- **Why it escaped:** the status enum exists without any feature that changes it, so nothing forced the question.

## 7. Findings
| ID | Statement | Evidence | Confidence | Severity |
|---|---|---|---|---|
| F-1 | The conflict check ignores job status | Inspected | Likely | S3 (latent) |
| F-2 | There is no way to change a job's status, so the behaviour is untestable through the API today | Inspected | Confirmed | — |

## 8. Policy answers, fix options and recommendation

### 8.1 Human decision (2026-12-08, "accept all defaults")
Decided by Rajagopal Aeruva; recorded by the BA in [feature-1-decisions](../decisions/feature-1-decisions.md) ("only SCHEDULED jobs occupy a technician's calendar slot").

| Q | Question | Answer |
|---|---|---|
| Q-1 | Do `CANCELLED` jobs release their slot? | **Yes** |
| Q-2 | Do `COMPLETED` jobs still block? | **No.** Only `SCHEDULED` jobs occupy a slot, including inside the 45-minute buffered window |
| Q-3 | Feature 1 revision now, or with a future status feature? | **No revision now.** Revise Feature 1 under change control (new version, change-log row, re-approval) only when a status-changing capability is planned; until then the decision entry is the record |

[`booking-conflicts`](../rules/booking-conflicts.md) is intentionally unchanged: it describes enforced behaviour and the code does not yet comply. The BA amends it with the Feature 1 revision (pending rule change).

### 8.2 Fix options
| Option | Description | Risk | Effort | Compatibility | Rollback | Does not fix |
|---|---|---|---|---|---|---|
| **A (recommended)** | Filter the overlap predicate in `TechnicianAvailabilityService.bookJob(...)` to jobs with status `SCHEDULED` | Low: one predicate; risk is forgetting the buffered comparison also needs the filter, and interaction with Feature 2 (EC-7, D-2) | Small (about one predicate and tests) | No API change; identical results today because only `SCHEDULED` jobs can exist | Revert the one change | Does not add a status-changing endpoint; does not release Feature 2 reservations (D-2) |
| B | Keep all statuses blocking | None technically | None | Contradicts the decided policy (Q-1, Q-2) | n/a | Cancelled and completed jobs would block time permanently |
| C | Block `SCHEDULED` and `COMPLETED` only | Low | Small | Contradicts Q-2 | Revert | Completed jobs would still block, including within buffers |

**Recommendation:** A, because it is the only option that matches the settled policy and is the smallest change. B and C are retained as superseded alternatives.

- **In scope (when triggered):** the conflict predicate (both direct overlap and buffer comparison) considers only `SCHEDULED` jobs.
- **Out of scope:** the status-changing feature itself, Feature 2 reservation release (D-2), changes to the 45-minute buffer length or boundary comparison, API shapes and error codes (the existing conflict response is unchanged).
- **Boundary semantics:** unchanged from `booking-conflicts` for `SCHEDULED` jobs; non-`SCHEDULED` jobs are ignored entirely, with no buffer.

**Deferral:** this is not approved for implementation and no code changes now. Trigger: a cancel or complete feature is planned. At that point the BA revises Feature 1 and the rule, the human re-approves, and this record returns to `Fix Proposed`, then `Approved` by the human.

## 9. Acceptance criteria
Draft, to be implemented and confirmed with the future status feature.

- **AC-1** A `SCHEDULED` job in the requested window (or its buffer) rejects the booking, as today.
- **AC-2** The same slot held by a `CANCELLED` job is accepted.
- **AC-3** The same slot held by a `COMPLETED` job is accepted.
- **AC-4** A `CANCELLED` or `COMPLETED` job inside the 45-minute buffer of the requested window does not cause rejection.
- **AC-5** The exact buffer boundary behaves as in `booking-conflicts` for `SCHEDULED` jobs and is tested for both booking orders (new before and after existing).
- **AC-6** A technician with a mix of statuses is rejected only because of a `SCHEDULED` job.
- **AC-7** Existing Feature 1 and BUG-001 regression tests still pass unchanged.

## 10. Regression and verification evidence
Not run.

## 11. Preventive actions (CAPA)
Pending: when the policy is settled, amend `pipeline/rules/booking-conflicts.md` through the BA, and add tests for each status.

## 12. Artifacts and resolution
None yet.

## 13. Lessons learned and metrics
Pending.

## 14. Status history
| Date | From | To | By | Reason |
|---|---|---|---|---|
| 2026-11-12 | New | Triaged | Bug agent | Found in BUG-001 review; classified as requirement gap |
| 2026-11-12 | Triaged | Routed to BA | Bug agent | Requirement is silent; fix would require guessing policy |
| 2026-12-08 | Routed to BA | Deferred | Bug agent | Human decided Q-1 to Q-3 ("accept all defaults"); BA recorded the policy in feature-1-decisions. Options A/B/C assessed, A recommended, draft ACs written. Not approved for implementation; no code change. Trigger: a cancel or complete feature is planned |
