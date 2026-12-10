# Feature 3 - Decision Log and Change Summary

Facts discovered or fixed while building Feature 3 (job status change) that a later feature may need, and the change summary for the code review (task T-10). Design choices are in ADR-016 and ADR-017. Baseline for the diff is commit 81a1d1e. This summary was written by the Developer agent on 2026-12-10 and approves nothing.

## Change summary

### Application code (`backend/src/main`)

Changed (from `git diff --stat 81a1d1e -- backend`: 2 files, 27 insertions, 1 deletion):

- `backend/src/main/java/com/serviceforge/model/Job.java`: the `status` field is now `volatile`.
- `backend/src/main/java/com/serviceforge/service/PartsReservationService.java`: new method `changeJobStatus(Long jobId, JobStatus target)` (26 lines added).

Added (untracked):

- `backend/src/main/java/com/serviceforge/controller/JobStatusController.java`
- `backend/src/main/java/com/serviceforge/dto/JobStatusRequest.java`

Not changed: `ApiExceptionHandler`, Jackson settings, CORS, `MockDataStore`, booking-conflict code, `pom.xml`, `frontend/`.

### Tests added (`backend/src/test`, all untracked)

- `controller/Adr017JacksonPremiseTest.java`
- `controller/Feature3CompatibilityHttpTest.java`
- `controller/Feature3HttpSupport.java`
- `controller/Feature3StatusChangeStateHttpTest.java`
- `controller/Feature3StatusChangeValidationHttpTest.java`
- `controller/JobStatusControllerTest.java`
- `controller/PatchStatusErrorOrderTest.java`
- `controller/WrongContentTypeIsKnownGapTest.java`
- `model/` (new directory; its test files are listed by `git status --short` as one untracked entry)
- `service/PartsReservationServiceStatusChangeTest.java`
- `service/ReserveReadsStatusUnderLockTest.java`
- `service/StatusChangeAndReserveSerialisedTest.java`

### Project documents (outside application code)

- `sdlc-docs/state/workflows/feature-003/` (spec, plan, this file).
- ADR-016 and ADR-017 (new files), and the ADR index (modified).

Seen in `git status --short` and not made by this task: the untracked file `sdlc-docs/memory/memory_store.extracted.json.53836.1796900224810.tmp`. It looks like a temporary file from the memory tooling. Decide whether to delete it or ignore it before the merge.

## Tests run (evidence from T-7, spec section 14)

- `mvn -B test`: 286 run, 0 failures, 0 errors, 0 skipped.
- Traceability: OK, with EC-12 waived (the simultaneous status change and reservation case has no test; see G-5).
- Not re-run for this summary. The figures are copied from the spec.

## Decision: a status change runs under the existing parts-service lock

**What was decided:** `PartsReservationService.changeJobStatus` takes the same private `ReentrantLock` as `reserve`, so a status change and a reservation for one job are ordered (ADR-016). It changes only `Job.status`; parts and reservations are untouched. It throws `NotFoundException` (404) for an unknown job and `ConflictException` (409) when the job is not `SCHEDULED`, including when the target equals the current status.

**Why it matters beyond Feature 3:** any later code that changes `Job.status` must go through this operation. A direct `setStatus(` call outside the lock reintroduces the race that ADR-016 closes. The code review checks that `changeJobStatus` is the only caller of `setStatus(` in `backend/src/main`.

**`Job.status` is `volatile`:** `reserve` reads the status under the lock, but job reads by other paths (for example `GET` of a technician's jobs and the booking-conflict check) do not take the lock. `volatile` makes a completed change visible to them.

**Where it lives in code:** `PartsReservationService.java`, `Job.java`.

## Decision: the request body is checked by hand in the controller

**What was decided:** `JobStatusController` validates the `PATCH` body itself before calling the service (ADR-017). It builds no `ApiError`; every 4xx goes through the central mapping in `ApiExceptionHandler` (ADR-004), which is unchanged. 4xx messages name the field or parameter and do not echo the rejected value.

**Why it matters beyond Feature 3:** the hand check exists because of how Jackson treats the body (the premise is tested in `Adr017JacksonPremiseTest`). A later feature that changes application-wide Jackson settings should re-run that test and the `PatchStatusErrorOrderTest`, which fixes the order in which errors are reported.

**Where it lives in code:** `controller/JobStatusController.java`, `dto/JobStatusRequest.java`.

## Observed behaviour: 415 for a form-typed body (G-7)

A request with a body and a wrong or missing `Content-Type` (for example a form type) gets HTTP 415 with the framework's default body, not an `ApiError`. This is the same as the existing `POST` endpoints. It was observed and is pinned by `WrongContentTypeIsKnownGapTest` so that a change is noticed. A request with no body gets 400 (AC-9). Do not read the 415 body as a contract.

## Known gaps, not built

Decided by the human at Q-4 and at design review. None of these was built; the code review checks this (plan T-8, item d and g).

- **G-1:** a cancelled job keeps its reservations. Reserved parts stay out of stock until the application restarts.
- **G-2:** the endpoint has no access control. Any caller can change any job.
- **G-3:** no frontend change. The Angular UI offers no complete or cancel action, so Feature 2 AC-18 (the non-`SCHEDULED` half) is still not walked in the UI.
- **G-4:** a `CANCELLED` or `COMPLETED` job keeps blocking new bookings in its slot, because Feature 1's slot-occupancy policy (BUG-004) is not implemented here. A separate Feature 1 change request (D-4) covers it.
- **G-5:** a status change and a reservation for the same job at the same moment have a defined outcome under ADR-016 (one completes first; the reservation either is kept or gets 409; stock stays within the seeded total). That case (EC-12) is not tested and no acceptance criterion covers it.
- **G-6:** a status change at the same moment as a booking (`POST /api/jobs`) can still fail with HTTP 500, because the job list is an unguarded `ArrayList` (RV-46 in the Feature 2 log; tied to D-5). No test covers it. The check is that the gap stays recorded in the spec.
- **G-7:** the 415 behaviour described above.
