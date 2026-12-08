# BUG-002 — Job accepted with end time at or before start time

| Field | Value |
|---|---|
| **Status** | Closed (2026-12-08; see section 14) |
| **Type** | Defect (the requirement is implicit — BA to confirm, see Q below) |
| **Severity / reason** | S2 Major — an invalid job is accepted and stored, and it can silently stop blocking later bookings; no server-side workaround |
| **Priority / reason** | P2 — fix in the current milestone; it does not block Feature 2 |
| **Affected feature** | [Feature 1 — Technician Availability Calendar](../features/feature-1-technician-availability.md) |
| **Violated requirement** | Feature 1 In scope: "Booking a technician to a job **slot**". Feature 1 has no explicit criterion for a valid time range, so this is an implicit requirement; the BA should state it (see section 8) |
| **Reported by / date** | Bug agent, found while reviewing BUG-001 — 2026-11-12 |
| **Found in** | Commit `cfbcdcf`, local run of the backend on `localhost:8080` |
| **Implementation approval** | Approved by Rajagopal Aeruva on 2026-12-08, in chat: "Bug-002, go with recommended. yes, go with B". Scope: Option B (validate in the service; 400 with `ApiError` body, using BUG-003's shared handling). Requirement confirmed by the human: a valid slot has positive duration (`endTime` after `startTime`); a violation returns 400 and nothing is saved. Approval covers the in-scope items in section 8 only. |
| **Related records** | [BUG-001](bug-001-booking-overlap.md) (explicitly left input validation out of scope); [BUG-003](bug-003-validation-error-contract.md) (the 400 error shape this fix depends on) |

## 1. Summary
A booking whose end time is earlier than, or equal to, its start time is accepted and saved with HTTP 201.

## 2. Expected and actual behaviour
- **Expected:** a job slot has a positive duration; a request with `endTime` not after `startTime` is rejected with HTTP 400 and an `ApiError` body, and nothing is saved.
- **Actual:** the request returns 201 and the job is stored.

## 3. Reproduction and evidence
**Executed** on 2026-11-12. The backend was started with `mvn -q spring-boot:run` from `backend/`, requests were sent with PowerShell `Invoke-WebRequest`, and the process was then stopped. State is in-memory, so nothing persists.

| Request body (technician 3) | Result |
|---|---|
| `startTime 2030-03-01T12:00:00`, `endTime 2030-03-01T10:00:00` | HTTP 201, `{"id":5,"technicianId":3,…,"startTime":"2030-03-01T12:00:00","endTime":"2030-03-01T10:00:00","status":"SCHEDULED"}` |
| `startTime 2030-03-02T12:00:00`, `endTime 2030-03-02T12:00:00` | HTTP 201, `{"id":6,…,"startTime":"2030-03-02T12:00:00","endTime":"2030-03-02T12:00:00","status":"SCHEDULED"}` |

**Inspected:** `BookJobRequest` has only `@NotNull` on both times, and `TechnicianAvailabilityService.bookJob(...)` has no start-before-end check.

## 4. Root cause analysis
- **Symptom:** a job with zero or negative duration is stored.
- **Why chain:** (1) the request is accepted → (2) `BookJobRequest` validates presence only → (3) `bookJob(...)` assumes a valid interval and goes straight to the overlap predicate → (4) no requirement or test ever stated that a slot must have positive duration → (5) BUG-001 explicitly scoped "general input-validation redesign" out.
- **Root cause:** no check that `endTime` is after `startTime` anywhere on the booking path (`BookJobRequest` and `TechnicianAvailabilityService.bookJob`).
- **Confidence:** Confirmed (executed).

## 5. Impact and sweep
- **Blast radius:** `bookJob` is the only write path for jobs. Stored inverted jobs are read by the overlap predicate and by `GET /api/technicians/{id}/jobs`. By inspection, an inverted stored job has a buffered end that falls before or near its start, so it may fail to block bookings that fall inside its stated window (Inspected, not executed). Feature 2 reads jobs but is not changed by this.
- **Similar-defect sweep:** searched `backend/src` for `isAfter`, `isBefore` and other time validation. The only time comparison is the overlap predicate. No other booking path exists. Result: no other instance.
- **Data impact:** state is in-memory and resets on restart; no persisted bad data.
- **Security / safety impact:** none identified.

## 6. Escape analysis
- **Phase introduced:** Requirements and Code (no stated rule, no check).
- **Phase detected:** Review of BUG-001 (post-release).
- **Why it escaped:** Feature 1's Definition of Done and tests covered overlaps only; BUG-001 deliberately excluded validation.

## 7. Findings
| ID | Statement | Evidence | Confidence | Severity |
|---|---|---|---|---|
| F-1 | `end == start` and `end < start` are accepted | Executed, two requests above | Confirmed | S2 |
| F-2 | A stored inverted job may not block later bookings | Inspected | Likely | S2 |
| F-3 | `bookJob` signals bad input by throwing `IllegalArgumentException`, which `JobController` maps to **404**, so a naive service-level check would return the wrong status | Inspected (`JobController.bookJob`) | Confirmed | — (constraint on the fix) |

## 8. Fix options and recommendation
| Option | Description | Risk | Effort | Compatibility | Rollback | Does not fix |
|---|---|---|---|---|---|---|
| A | Bean-validation constraint on `BookJobRequest` (end after start) | Low; but the 400 body is only an `ApiError` if BUG-003 is fixed first | S | No change for valid requests | Remove the constraint | The error shape (BUG-003) |
| B | Check in `bookJob(...)` with a dedicated exception type mapped to 400 `ApiError` | Low; must not reuse `IllegalArgumentException` (404 mapping, F-3) | S | No change for valid requests | Revert the check | Other malformed input |
| C | Accept and document | Invalid data stays | — | — | — | The defect |

**Recommendation: Option B**, delivered together with the shared error handling from BUG-003 so the 400 body is an `ApiError`. It keeps the rule in the service where all callers are covered.

- **In scope:** reject `endTime` not strictly after `startTime`; HTTP 400 + `ApiError`; no job saved; unchanged behaviour otherwise.
- **Out of scope:** minimum or maximum duration, past-date rules, status policy (BUG-004), concurrency.
- **Boundary semantics:** `endTime` equal to `startTime` is rejected; one minute after is accepted; jobs spanning midnight are valid; the overlap rules from BUG-001 are unchanged.
- **Question for the BA/human:** confirm this as a requirement (valid slot = positive duration, 400 on violation). If Feature 1's spec should be amended, the BA records it under change control.
- **Decision (2026-12-08, Rajagopal Aeruva):** Option B approved. The requirement is confirmed as stated above. The Feature 1 spec amendment is still a BA task under change control and is not done here. The fix depends on BUG-003's shared 400 `ApiError` handling, so the Developer must deliver or build on that handling; the 400 must not come from reusing `IllegalArgumentException` (F-3).

## 9. Acceptance criteria
| ID | Case | Expected |
|---|---|---|
| AC-1 | `endTime` before `startTime` | HTTP 400, `ApiError.message` names the time range, job count unchanged |
| AC-2 | `endTime` equal to `startTime` | HTTP 400, `ApiError`, job count unchanged |
| AC-3 | `endTime` one minute after `startTime`, no conflict | HTTP 201 |
| AC-4 | Valid job crossing midnight (23:30 to 00:30 next day) | HTTP 201 |
| AC-5 | Existing BUG-001 regression suite and service tests | All pass unchanged |

Criteria AC-1 to AC-5 are unchanged and are the approved acceptance criteria. Each must be a named, permanent test. AC-1 and AC-2 must assert the HTTP status, the `ApiError` body, and that the job count is unchanged (nothing saved).

## 10. Regression and verification evidence
**Executed** on 2026-12-08, pre-fix (unfixed application code), by the Tester.

| Field | Content |
|---|---|
| Command | `mvn -q test "-Dtest=JobTimeRangeRegressionTest"` from `backend/` (no server started; MockMvc in a full `@SpringBootTest` context) |
| Code state | Commit `fa26bd9` and uncommitted changes (the new test file `JobTimeRangeRegressionTest.java`, left uncommitted until the fix is ready; no application code changed) |
| Totals | Run 4, failed 2, errors 0, skipped 0 |

| ID | Test | Result | Failure |
|---|---|---|---|
| AC-1 | `BUG002_AC1_endBeforeStartReturns400ApiErrorNamingTimeRangeAndSavesNothing` | **FAIL** (reproduced) | `Status expected:<400> but was:<201>`; body `{"id":6,"technicianId":3,…,"startTime":"2031-03-01T12:00:00","endTime":"2031-03-01T10:00:00","status":"SCHEDULED"}` |
| AC-2 | `BUG002_AC2_endEqualToStartReturns400ApiErrorNamingTimeRangeAndSavesNothing` | **FAIL** (reproduced) | `Status expected:<400> but was:<201>`; body `{"id":7,"technicianId":3,…,"startTime":"2031-03-02T12:00:00","endTime":"2031-03-02T12:00:00","status":"SCHEDULED"}` |
| AC-3 | `BUG002_AC3_endOneMinuteAfterStartReturns201` | Pass (guard; passes before and after) | — |
| AC-4 | `BUG002_AC4_jobCrossingMidnightReturns201` | Pass (guard; passes before and after) | — |
| AC-5 | Existing BUG-001 suite and service tests | Not run in this step | Run after the fix |

AC-1 and AC-2 assert the HTTP 400, `ApiError.message` containing "time range", and an unchanged job count (`MockDataStore.getAllJobs().size()`). They fail on the status assertion, the reason the record names, not on a setup error. Post-fix evidence: pending.

**Executed** on 2026-12-08, post-fix, by the Developer (implemented, not yet verified by the Tester).

| Field | Content |
|---|---|
| Command | `mvn test` from `backend/` (full suite) |
| Totals | Run 185, failed 0, errors 0, skipped 0; BUILD SUCCESS |
| AC-1 to AC-4 | `JobTimeRangeRegressionTest` run 4, all pass (AC-1 and AC-2 now return 400 with an `ApiError` containing "time range", job count unchanged) |
| AC-5 | `BookingOverlapRegressionTest` (14), `TechnicianAvailabilityServiceTest` (3) and all other existing tests pass unchanged |

The regression test was not modified. Independent verification and closure remain with the Tester.

**Executed** on 2026-12-08, post-fix, independently by the Tester (no application code changed by the Tester).

| Field | Content |
|---|---|
| Commands | `mvn test "-Dtest=JobTimeRangeRegressionTest,BookingOverlapRegressionTest,TechnicianAvailabilityServiceTest"` and `mvn test` (full suite), both from `backend/`; no server started |
| Totals | Targeted: run 21, failed 0, errors 0, skipped 0. Full suite: run 185, failed 0, errors 0, skipped 0; BUILD SUCCESS |

| ID | Result | Evidence |
|---|---|---|
| AC-1 | **Pass** | `BUG002_AC1_...`: 400, `$.message` contains "time range", job count unchanged |
| AC-2 | **Pass** | `BUG002_AC2_...`: 400, `$.message` contains "time range", job count unchanged |
| AC-3 | **Pass** | `BUG002_AC3_...`: 201, job saved |
| AC-4 | **Pass** | `BUG002_AC4_...`: 23:30 to 00:30 next day, 201, job saved |
| AC-5 | **Pass** | `BookingOverlapRegressionTest` run 14 and `TechnicianAvailabilityServiceTest` run 3 pass unchanged; `ValidationErrorContractRegressionTest` (BUG-003) run 11 passes |

The 400 body is `ApiError`, asserted via `$.message` through the shared `ApiExceptionHandler`. Not verified: the test asserts the `message` field only, not every `ApiError` field, and no live-server check was run (MockMvc in a full Spring context). The Feature 1 spec amendment (BA) and CAPA remain open for the Bug agent.

## 11. Preventive actions (CAPA)
Reviewed by the Bug agent on 2026-12-08.

| # | Preventive action | Owner | State |
|---|---|---|---|
| 1 | Permanent regression tests AC-1 to AC-4 in `JobTimeRangeRegressionTest`; AC-5 guarded by the BUG-001 suite | Tester / Developer | **Done** (Executed, section 10). Satisfies the "at least one preventive action" rule. |
| 2 | Shared 400 `ApiError` mechanism (`InvalidRequestException` handled in `ApiExceptionHandler`, from BUG-003, ADR-004) so business input-rule violations return the contract error and not the 404 path (F-3) | Developer | **Done** (section 12) |
| 3 | Add the valid-time-range criterion (`endTime` strictly after `startTime`; 400 `ApiError`; nothing saved) to the Feature 1 spec under change control | BA | **Done** 2026-12-08. Spec v1.2 holds F1-TR-1 to F1-TR-5 (F1-TR-5 = error precedence 404, 400, 409), approved by Rajagopal Aeruva (RV-1, RV-2 resolved). Inspected by the Bug agent. |
| 4 | Link this resolution from the Feature 1 "Known issue" section | BA (spec owner) | **Done** 2026-12-08. The Known issue section links BUG-002 and F1-TR-1 to F1-TR-5 (Inspected). |
| 4a | Precedence tests for F1-TR-5 (unknown technician beats invalid range; invalid range beats overlap; valid overlap still 409; nothing saved) | Tester | **Done** 2026-12-08. Four `F1_TR_5_*` tests added to `JobTimeRangeRegressionTest` (8 tests in the class, Inspected). Per the Tester, the full suite passes; the Bug agent did not re-run it. |
| 5 | Review-checklist item "input ranges validated" in the Developer's evaluation criteria | Developer | **Open**; no evidence it was added. Not required for closure. |

No new file under `pipeline/rules/` was added by this fix; whether `api-error-contract.md` or `booking-conflicts.md` should state the positive-duration invariant is a question for the Developer/BA (item 3).

### Verification gaps (minor, accepted, not defects)
- The tests assert the `ApiError` `$.message` field (contains "time range") only, not every `ApiError` field.
- No live-server check was run; evidence is MockMvc in a full `@SpringBootTest` context. Section 3 reproduction was live (pre-fix) only.
- F-2 (a stored inverted job may not block later bookings) was never reproduced. It is covered only by making the state unreachable: inverted jobs can no longer be saved. No test exercises the overlap predicate with inverted data, and pre-existing inverted jobs would behave as before (none persist; state is in-memory).
- No direct service-level unit test of `bookJob` for the new check; coverage is through the controller (MockMvc) only, so a future caller of the service is covered by the code but not by a test.

## 12. Artifacts and resolution
**Resolution:** Implemented 2026-12-08 (Option B) and verified by the Tester on 2026-12-08. `bookJob` now rejects `endTime` not strictly after `startTime` with HTTP 400 and an `ApiError`, saving nothing. The original failing behaviour (201 for inverted and zero-length jobs, section 3 and 10) and the rejected alternatives (Option A, Option C; a naive `IllegalArgumentException`, which maps to 404, F-3) are preserved above.

| File | Change |
|---|---|
| `backend/.../exception/InvalidRequestException.java` | New; signals a business input-rule violation, mapped to 400 |
| `backend/.../service/TechnicianAvailabilityService.java` | `bookJob` throws `InvalidRequestException("Invalid time range: endTime must be after startTime")` when `endTime` is not after `startTime`, after the technician lookup and before the overlap check and any save |
| `backend/.../controller/ApiExceptionHandler.java` | New handler maps `InvalidRequestException` to 400 `ApiError` (BUG-003 shared mechanism, ADR-004) |
| `backend/src/test/.../JobTimeRangeRegressionTest.java` | Tester's regression, unchanged |

`JobController` is unchanged: `InvalidRequestException` is not an `IllegalArgumentException`, so the 404 mapping (F-3) is not hit. Out of scope and untouched: duration limits, past dates, BUG-004 status policy, concurrency. The Feature 1 spec amendment remains a BA task.

## 13. Lessons learned and metrics
| Metric | Value |
|---|---|
| Report to triage | Same day (2026-11-12) |
| Reproducible | Y (Executed live, then by regression test) |
| Phase introduced vs detected | Requirements and Code vs review of BUG-001 (post-release) |
| Report to approval / to verified | 2026-11-12 to 2026-12-08 (26 days, mostly awaiting the human decision) |
| Reopens | 0 |
| Regression tests added | 4 (AC-1 to AC-4); AC-5 uses 17 existing tests; full suite 185 pass |
| Rule or decision added | None in this record; reused ADR-004 / BUG-003 handler |

**Lessons learned**
- A feature with only overlap criteria leaves basic input invariants unstated; the BA should ask "what makes one input valid?" for every field, not only for conflicts.
- A new business error needs its own exception type; reusing `IllegalArgumentException` would have returned 404 (F-3). Fix order mattered: BUG-003's shared handler first.
- Scoping a defect out (BUG-001) and logging it separately worked; it was found, fixed and verified without widening either record.

**Closure (2026-12-08):** the prior blocker (spec amendment and Known-issue link) is cleared. See section 14. Item 5 (review-checklist entry) stays open as a non-blocking suggestion. The F1-TR-5 precedence gap noted in the spec is now covered by tests (item 4a). Regression tests now total 8 in `JobTimeRangeRegressionTest` (4 AC + 4 precedence).

## 14. Status history
| Date | From | To | By | Reason |
|---|---|---|---|---|
| 2026-11-12 | New | Triaged | Bug agent | Found in BUG-001 review; severity and priority set |
| 2026-11-12 | Triaged | Reproduced | Bug agent | Executed on a local run, two requests |
| 2026-11-12 | Reproduced | Analysed | Bug agent | Root cause, impact, escape recorded |
| 2026-11-12 | Analysed | Fix Proposed | Bug agent | Options and recommendation recorded; awaiting human decision |
| 2026-12-08 | Fix Proposed | Approved | Rajagopal Aeruva (human), recorded by Bug agent | Human approved Option B in chat ("go with recommended. yes, go with B") and confirmed the positive-duration requirement. Next: Tester writes the failing regression (Regression Reproduced), then the Developer implements |
| 2026-12-08 | Approved | Regression Reproduced | Tester agent | `JobTimeRangeRegressionTest` added; AC-1 and AC-2 fail with 201 instead of 400 on unfixed code; AC-3 and AC-4 pass as guards. Next: Developer implements Option B |
| 2026-12-08 | Regression Reproduced | Implemented | Developer agent | Option B implemented in `bookJob` with `InvalidRequestException` mapped to 400 `ApiError`; full suite 185 run, 0 failures, incl. AC-1 to AC-4 and the BUG-001 suite (AC-5). Next: Tester verification |
| 2026-12-08 | Implemented | Verified | Tester agent | Independent rerun: targeted 21 and full suite 185, 0 failures; AC-1 to AC-5 pass, 400 body is `ApiError`, BUG-001 and BUG-003 suites pass. Next: Bug agent confirms CAPA and closes |
| 2026-12-08 | Verified | Closed | Bug agent | Spec v1.2 (F1-TR-1 to F1-TR-5, human-approved) exists and Known issue links BUG-002 (Inspected); CAPA 3, 4 and 4a done; preventive actions and lessons recorded. CAPA 5 left open, non-blocking. |

**Superseded blocker note, 2026-12-08 (Bug agent; no status change; resolved by the Closed row above):** `Closed` not set. Orchestration step 9 requires the resolution to be linked from the feature's Known issue, and the approved requirement is to be recorded in the Feature 1 spec under BA change control. The Feature 1 spec has no BUG-002 reference and this agent writes only under `pipeline/bugs/`. To close: BA amends the spec (CAPA items 3 and 4) and the Bug agent then sets `Closed` with a history row. Sections 11, 12 and 13 are complete.
