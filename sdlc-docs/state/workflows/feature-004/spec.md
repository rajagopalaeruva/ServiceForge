# Feature 4 — SLA Tracking

| Field | Value |
|---|---|
| **Status** | Approved |
| **Version** | 3.0 |
| **One-line intent** | SLA tracking: a work order shows its SLA deadline and a breached flag. |
| **Depends on** | Feature 1 model facts (`Job` fields `startTime`, `endTime`, `status`; `MockDataStore.seed()`); Feature 3, *Decision: a status change runs under the existing parts-service lock* (the only way `Job.status` changes, so `COMPLETED`/`CANCELLED` are reachable); `data-model-conventions.md` (additive change); `api-error-contract.md` (unchanged, no new rejection). |
| **In scope** | Every job returned by an existing endpoint carries two additional read-only values: an SLA deadline (`startTime` + 4 hours) and a breached flag (true only when the current time is after the deadline and the status is `SCHEDULED`). The TypeScript `Job` model gains the matching two fields. |
| **Out of scope** | Any screen change (the technician calendar shows neither value). Per-job or per-customer SLA windows, an SLA input on booking, SLA policies or priorities. Recording a completion time. Breach notifications, alerts, escalation, SLA reports or dashboards, and filtering or sorting by breach. A new endpoint. Changing booking-conflict, parts-reservation or status-change behaviour. The next tempting feature is SLA alerts/escalation for breached jobs; it is not part of this build. |
| **Definition of Done** | Every Must AC passes, every job in the three existing job responses carries both new values, and the Feature 1, 2 and 3 regression suites pass, unchanged except for the one narrow exception in AC-14 (four assertion sites in three test methods in two files, against baseline commit `faa45f6`). |

## 1. Business context
Dispatchers cannot tell from a job record whether it is at risk of missing, or has missed, its service-level commitment. The intent is to expose, on the job itself, when its SLA deadline is and whether it has been breached.

Personas: dispatcher (reads job data), client developer (consumes the job JSON and the TypeScript `Job` model).

Intent analysis: type = new feature (enhancement of an existing model); scope = backend `Job` JSON and the TypeScript `Job` model; complexity = simple. "Work order" means `Job` (owner decision, recorded in `planning/requirements-questions.md`). There is no creation time, completion time or SLA field today, so the deadline is derived from `startTime` (Q1 A) and the breach from the current time and status (Q3 A).

## 2. Glossary, assumptions and constraints

| Term | Meaning |
|---|---|
| Work order | A `Job`. |
| SLA window | Fixed duration of 4 hours (Q2 A), the same for every job. |
| SLA deadline | The job's `startTime` plus the SLA window. |
| Breached | The current time is strictly after the SLA deadline and the job status is `SCHEDULED`. |
| Current time | The date-time at the moment the response is produced, read in the JVM default time zone (A-8), on the same zone-less local date-time basis as `startTime`. |

| ID | Assumption | Status |
|---|---|---|
| A-1 | "Work order" = `Job` (owner answer). | Confirmed |
| A-2 | The deadline is `startTime` + 4 hours for every job (Q1 A, Q2 A). | Confirmed |
| A-3 | Breached only when now > deadline and status is `SCHEDULED`; `COMPLETED` and `CANCELLED` are never breached (Q3 A). | Confirmed |
| A-4 | Values appear in job JSON from existing endpoints and the TypeScript `Job` model only; no screen change (Q4 A). | Confirmed |
| A-5 | The existing endpoints that return a `Job` are three, checked in `backend/src/main/java/com/serviceforge/controller/`: `POST /api/jobs` (`JobController`, 201), `PATCH /api/jobs/{jobId}/status` (`JobStatusController`, 200) and `GET /api/technicians/{id}/jobs` (`TechnicianController`, 200; the frontend calls it through `TechnicianService.getJobsForTechnician`). Stated exclusions, because their bodies do not embed a `Job`: `GET /api/technicians` and `GET /api/technicians/{id}` return `Technician` (id, name, region); `GET /api/parts` returns `Part`; `POST` and `GET /api/jobs/{jobId}/reservations` return `ReservationResult` (`jobId`, list of `Reservation`) and a list of `Reservation` (`partId`, `quantity`). Those carry only a job id, never a job. | Confirmed from source (the Developer re-verifies at build time) |
| A-6 | JSON names are `slaDeadline` (ISO local date-time string, same format as `startTime`) and `slaBreached` (boolean). | Confirmed (owner decision, Q-5; recorded by the assistant on the owner's instruction) |
| A-7 | The two values are derived at response time, not stored, so no completion time and no change to Feature 3 behaviour is needed. | Confirmed (owner approval 2026-12-11) |
| A-8 | "Current time" is the JVM default time zone's local date-time, the same basis as the zone-less `startTime`. A client in another zone may read the flag differently (R-2, D-2). | Confirmed (owner approval 2026-12-11) |
| A-9 | Every backend suite run uses `mvn -B test -Dserver.port=0`, because `Feature2RestartHttpTest` binds port 8080. That binding is recorded as a candidate bug and is not in scope here. | Confirmed (owner approval 2026-12-11, change F1-6) |

The boundary rule (a deadline exactly equal to now is not breached) is not an assumption. It is part of FR-2 and is tested by AC-4 (EC-1).

Constraints: no database (AGENTS.md); additive data-model change per `data-model-conventions.md`: no existing `Job` field is removed, renamed or retyped; every seeded job gets both values (see FR-5); the TypeScript model under `frontend/src/app/models/` is updated in the same change; consumers are located with the consumer roots in `consumer-roots.txt`.

**Clock (testability).** The breach decision depends only on the job's status, its deadline and the current time. A test must be able to set the current time to a chosen value, with no wall-clock wait and no `sleep` (FR-6, AC-10). How that is achieved is left to the ADR.

## 3. Dependencies

| ID | Upstream artifact | What this feature relies on | What this feature must not change |
|---|---|---|---|
| DEP-1 | Feature 1 model (`Job.java`, `MockDataStore.seed()`) | `Job` has `startTime` (LocalDateTime) and `status` (`SCHEDULED`, `COMPLETED`, `CANCELLED`). Seeded jobs exist at startup. | Existing field names, types and values; booking-conflict rule (a booked job occupies `[start, end + 45 min)`); the 201/404/409 booking responses. |
| DEP-2 | Feature 3 `decisions.md`, *Decision: a status change runs under the existing parts-service lock* | `Job.status` changes only through `changeJobStatus`; a job moves only from `SCHEDULED` to `COMPLETED` or `CANCELLED`, so a status change makes `slaBreached` false on the next read. | The lock, the 404/409/400 behaviour and precedence of `PATCH /api/jobs/{jobId}/status`; `Job.status` stays `volatile`. |
| DEP-3 | `sdlc-docs/knowledge/development/data-model-conventions.md` | Additive-field procedure: model field, seed, TypeScript model, consumers. | Nothing removed or renamed in this step. |
| DEP-4 | `sdlc-docs/knowledge/development/api-error-contract.md` | Every 4xx carries an `ApiError`. | This feature adds no request input and no new 4xx. |
| DEP-5 | Feature 3 spec, EC-10 and AC-29 (extra body fields on `PATCH /api/jobs/{jobId}/status` are ignored); `JobStatusRequest` states that unknown properties are ignored by the shared Jackson settings | Unknown JSON properties in a request body are ignored, not rejected. | The shared Jackson settings. |

## 4. User stories

| ID | Story | Priority |
|---|---|---|
| US-1 | As a dispatcher I want each work order to show its SLA deadline so that I know when it must be done. | Must |
| US-2 | As a dispatcher I want each work order to show a breached flag so that I can see which open work orders are past their deadline. | Must |
| US-3 | As a client developer I want the new values in the TypeScript `Job` model so that the frontend can read them without casts. | Must |
| US-4 | As a test author I want to set the current time to a chosen value so that breach results are deterministic. | Must |

## 5. Functional requirements

| ID | Requirement | Story | Priority | Status |
|---|---|---|---|---|
| FR-1 | The system shall include in every job returned by an existing endpoint an SLA deadline equal to the job's `startTime` plus 4 hours. | US-1 | Must | Confirmed |
| FR-2 | The system shall include in every job returned by an existing endpoint a breached flag that is true when the current time is strictly after the SLA deadline and the job status is `SCHEDULED`, and false otherwise. | US-2 | Must | Confirmed |
| FR-3 | The system shall set the breached flag to false for every job whose status is `COMPLETED` or `CANCELLED`, regardless of the current time. FR-3 is kept on purpose as the explicit negative case of FR-2, so that completed and cancelled jobs have their own acceptance criteria (AC-5, AC-6). | US-2 | Must | Confirmed |
| FR-4 | The system shall compute the breached flag at the time each response is produced, so a status change to `COMPLETED` or `CANCELLED` is reflected in the next response. | US-2 | Must | Confirmed |
| FR-5 | The system shall return both values for every job present at startup (seeded jobs) and for every job created through `POST /api/jobs`. | US-1, US-2 | Must | Confirmed |
| FR-6 | The system shall decide the breached flag only from the job's status, its SLA deadline and a current time that a test can set to a chosen value without waiting. | US-4 | Must | Confirmed |
| FR-7 | The system shall keep every existing job field, its name, type and value, unchanged in the job JSON. | US-1, US-3 | Must | Confirmed |
| FR-8 | The system shall add the SLA deadline and the breached flag to the TypeScript `Job` model. | US-3 | Must | Confirmed |
| FR-9 | The system shall ignore an SLA deadline or breached value sent in the body of `POST /api/jobs`, so that the stored job and the response carry the derived values only. | US-1, US-2 | Should | Confirmed (code check; test pending). Q-6: `POST /api/jobs` binds to `BookJobRequest`, which has no SLA property, and unknown properties are ignored. The AC-13 test is not yet written or run. |
| FR-10 | The system shall make no change to the status code, error body or error precedence of any existing endpoint. | US-1, US-2 | Must | Confirmed |
| FR-11 | The system shall make no change to any frontend screen (no component or template file is changed). | US-3 | Must | Confirmed |

## 6. Acceptance criteria

| ID | Given / When / Then | Verifies | Priority |
|---|---|---|---|
| AC-1 | Given a job with `startTime` 2026-07-10T09:00:00, When it is returned by any existing job endpoint, Then `slaDeadline` is 2026-07-10T13:00:00. | FR-1 | Must |
| AC-2 | Given a `SCHEDULED` job with deadline D and the current time set to D + 1 second, When the job is returned, Then `slaBreached` is true. | FR-2 | Must |
| AC-3 | Given a `SCHEDULED` job with deadline D and the current time set to D - 1 second, When the job is returned, Then `slaBreached` is false. | FR-2 | Must |
| AC-4 | Given a `SCHEDULED` job with deadline D and the current time set exactly to D, When the job is returned, Then `slaBreached` is false. | FR-2 | Must |
| AC-5 | Given a `COMPLETED` job whose deadline is 30 days before the current time set by the test, When the job is returned, Then `slaBreached` is false. | FR-3 | Must |
| AC-6 | Given a `CANCELLED` job whose deadline is 30 days before the current time set by the test, When the job is returned, Then `slaBreached` is false. | FR-3 | Must |
| AC-7 | Given a `SCHEDULED` job whose `slaBreached` is true, When `PATCH /api/jobs/{jobId}/status` sets it to `COMPLETED`, Then the 200 response has `slaBreached` false, and a later `GET /api/technicians/{id}/jobs` read also shows false. | FR-4, FR-10 | Must |
| AC-8 | Given a valid booking, When `POST /api/jobs` returns 201, Then the body contains `slaDeadline` equal to `startTime` + 4 hours and `slaBreached` consistent with FR-2 for the current time set by the test. | FR-5, FR-1, FR-2 | Must |
| AC-9 | Given the application has just started, When `GET /api/technicians/{id}/jobs` returns each seeded job, Then every job has non-null `slaDeadline` and a boolean `slaBreached`. | FR-5 | Must |
| AC-10 | Given a `SCHEDULED` job with deadline D, When a test sets the current time T1 = D - 1 hour and reads the job, then sets the current time T2 = D + 1 second and reads the same job again, with no status change and no wait between the two reads, Then the first read has `slaBreached` false and the second read has `slaBreached` true. | FR-6, FR-2 | Must |
| AC-11 | Given the fixed list of six existing job fields (`id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`), When a job is returned by each of the three existing job endpoints, Then each of the six fields is present with its existing name, type and value, and the only other fields are `slaDeadline` and `slaBreached`. | FR-7 | Must |
| AC-12 | Given the frontend sources, When they are compiled, Then the `Job` interface declares `slaDeadline: string` and `slaBreached: boolean` and the frontend build succeeds. | FR-8 | Must |
| AC-13 | Given a `POST /api/jobs` body that also contains `slaDeadline` and `slaBreached`, When the booking succeeds, Then the response has `slaDeadline` = `startTime` + 4 hours and `slaBreached` computed by FR-2, not the sent values. | FR-9 | Should |
| AC-14 | Given the Feature 1, 2 and 3 test suites, When they run with `mvn -B test -Dserver.port=0` after this change, Then every test passes, and each existing rejection (400/404/409) keeps its status and `ApiError` message. No existing test assertion is edited, with one narrow exception, and the line numbers refer to baseline commit `faa45f6`. The exception adds `slaDeadline` and `slaBreached` to the expected job field set at these edit sites only: (a) `Feature2RegressionHttpTest.java` lines 131-132, the `keys(...)` set in `F2_NFR_8_featureOneTechnicianEndpointsKeepTheirContracts`; (b) `Feature2RegressionHttpTest.java` line 152, the `keys(...)` set in `F2_NFR_8_featureOneBookingEndpointKeepsItsContractAfterAReservation`; (c) `Feature3CompatibilityHttpTest.java` lines 107-108, the declaration of the set `fields` in `F3_NFR_4_featureOneBookingAndListingKeepStatusCodesAndFieldNames`. One edit at (c) covers both assertions at lines 116 and 136, which only use `fields` and stay unchanged. The Feature 2 and Feature 3 edits are limited to these expected-set lines. Nothing else changes: no other assertion, status code, message, import or helper is edited, and no other existing test file is edited, renamed or deleted. New test files are allowed. Mechanical check: `git diff --name-status faa45f6 -- backend/src/test` lists exactly two `M` lines (`Feature2RegressionHttpTest.java` and `Feature3CompatibilityHttpTest.java`), plus `A` lines for new test files only, and no `D` or `R` line; and the diff hunks in those two files change only by adding the names `slaDeadline` and `slaBreached` (no import, helper or other assertion change). | FR-10 | Must |
| AC-15 | Given the current time set to a fixed value and no status change, When the same job is read twice, Then both responses have the same `slaDeadline` and the same `slaBreached`. | FR-6 | Must |
| AC-16 | Given the change set for this feature, When the changed files are listed, Then no file under `frontend/` other than files under `frontend/src/app/models/` is among them. | FR-11 | Must |

## 7. Edge cases and error handling

| ID | Scenario | Expected outcome | Linked |
|---|---|---|---|
| EC-1 | Current time exactly equals the deadline (`SCHEDULED`). | Not breached (strictly after is required). | AC-4 |
| EC-2 | Current time one second after the deadline (`SCHEDULED`). | Breached. | AC-2 |
| EC-3 | `startTime` in the future, `SCHEDULED`. | Deadline in the future, not breached. | AC-3 |
| EC-4 | `COMPLETED` job far past its deadline. | Not breached. | AC-5 |
| EC-5 | `CANCELLED` job far past its deadline. | Not breached. | AC-6 |
| EC-6 | A breached `SCHEDULED` job is cancelled or completed. | Next read shows not breached. | AC-7 |
| EC-7 | Job whose `startTime` + 4 hours crosses midnight or a month/year end. | Deadline is the correct next-day date-time (for example 2026-12-31T22:00:00 gives 2027-01-01T02:00:00). | AC-1 |
| EC-8 | Job with a duration longer than 4 hours (`endTime` after the deadline). | The deadline still equals `startTime` + 4 hours; `endTime` is not used. | AC-1 |
| EC-9 | Requests sent for an unknown job, an invalid status or a malformed body. | Unchanged status codes and `ApiError` bodies; no job JSON, so no SLA values. | AC-14 |
| EC-10 | Two reads of the same job a moment apart, with a real clock crossing the deadline between them. | The first may be false and the second true. This is allowed and not tested against the wall clock; the deterministic version is tested with a set time. | AC-10, AC-15 |
| EC-11 | Client sends `slaDeadline` or `slaBreached` in a booking body. | Ignored (FR-9); no 400. | AC-13 |
| EC-12 | Status change at the same moment as a read (concurrent). | Intended outcome: each response is one consistent snapshot, so `slaBreached` is false whenever the `status` in that response is `COMPLETED` or `CANCELLED`. **Not tested** (known gap G-1): no deterministic test of a truly simultaneous pair is planned. The sequential cases are tested by AC-7. | G-1, AC-7 |

Error precedence and state: this feature adds no input and no rejection, so there is no new error precedence. No existing rejection changes state, and this feature adds no state.

## 8. Non-functional requirements

| ID | Requirement | ISO 25010 | How verified |
|---|---|---|---|
| NFR-1 | The system shall add no more than two fields to the job JSON and shall remove or rename none. The only edit to an existing test is the field-set addition allowed by AC-14. | Compatibility | AC-11 test, AC-14 diff review |
| NFR-2 | The system shall not require a database, a scheduler or a stored timestamp for SLA values. | Maintainability | Code review against AGENTS.md |
| NFR-3 | The system shall produce the same SLA values for the same job, status and set current time on every read. | Reliability | AC-15 test |
| NFR-4 | The system shall add no new dependency to `pom.xml` or `package.json`. | Maintainability | Diff review |

## 9. Success metrics

Delivery/quality metrics:

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must AC pass rate | Must ACs passing / Must ACs | 100% (15 of 15) | Test run |
| M-2 | Regression | Feature 1, 2 and 3 tests failing after the change, with only the AC-14 field-set edit made | 0 | `mvn -B test -Dserver.port=0` |
| M-3 | Job responses carrying both values | Existing job-returning endpoints (3, listed in A-5) that include both fields | 3 of 3 | AC-8, AC-9, AC-7 tests |

Outcome KPIs (not measurable in the mock build): reduction in dispatcher time to find overdue work orders; fewer missed SLAs.

## 10. Risks and open questions

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | With seed data of past dates, many seeded `SCHEDULED` jobs will show breached on a real clock. | Dispatcher sees many breached jobs; tests on the real clock are unstable. | Tests set the current time (FR-6). Seed dates are not changed by this feature. |
| R-2 | `startTime` has no time zone, so "now" is read in the JVM default zone (A-8). | A client in another zone may misread the flag. | Accepted for the mock build (see D-2). |
| R-3 | Derived values mean a client cannot tell when a job was completed. | Cannot report on completed-late jobs. | Deferred (D-1). |

Known gaps (recorded, not built):

| ID | Gap | Source |
|---|---|---|
| G-1 | A concurrent status change and read is not tested for snapshot consistency (EC-12). Reason: a deterministic test of a truly simultaneous pair is not planned, as for Feature 3's G-5. The intended outcome stays written in EC-12. | RV-6; Feature 3 EC-12, G-5 |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 | Deadline basis | A: `startTime` + fixed window | Owner | Answered A |
| Q-2 | Window length | A: 4 hours | Owner | Answered A |
| Q-3 | Breach rule | A: now > deadline and `SCHEDULED` | Owner | Answered A |
| Q-4 | Where shown | A: job JSON and TypeScript model only | Owner | Answered A |
| Q-5 | JSON field names | `slaDeadline` and `slaBreached` | Owner | Closed: owner keeps both names (recorded by the assistant on the owner's instruction) |
| Q-6 | Should a client-sent value for either field be ignored (FR-9, AC-13) rather than rejected with 400? | Ignored | Owner | Closed by BA code check (evidence is a code read; the AC-13 test is pending): `JobController.bookJob` binds the body to `BookJobRequest` (technicianId, customerName, startTime, endTime only), not to `Job`; `application.properties` has no Jackson override and `JobStatusRequest` documents that unknown properties are ignored. FR-9 kept. |

Q-1 to Q-4 correspond to Question 1 to 4 in `planning/requirements-questions.md`.

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | Record completion time and flag jobs completed after the deadline | Needs a stored value and changes Feature 3 (Q3 option C) | Reporting on late completions is requested | New feature or change request to Feature 3 |
| D-2 | Time-zone-aware deadline | `startTime` is zone-less | Multi-region dispatch | Change request that also changes the time model |
| D-3 | Per-job or configurable SLA window | Q1 option C rejected | Different customer tiers | New feature with a booking-request change |
| D-4 | Show deadline and breached flag on the calendar screen | Q4 option B rejected | A UI request | New frontend feature |

## 11. Traceability matrix

| US | FR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1, FR-5, FR-9 | AC-1, AC-8, AC-9, AC-13, EC-7, EC-8, EC-11 | pass: F4_AC_1, F4_AC_8, F4_AC_9, F4_AC_13, F4_EC_7, F4_EC_8, F4_EC_11 (plan section 4, T-10; 348 run, 0 failed) | pending |
| US-2 | FR-2, FR-3, FR-4, FR-5, FR-9 | AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-13, EC-1 to EC-6, EC-11, EC-12 (gap G-1) | pass: F4_AC_2 to F4_AC_9, F4_AC_13, F4_EC_1 to F4_EC_6, F4_EC_11; EC-12 not tested (G-1, waived) | pending |
| US-3 | FR-7, FR-8, FR-11 | AC-11, AC-12, AC-16 | AC-11 pass: three F4_AC_11_ methods (POST, PATCH, list; name, type, value); AC-12 shown by `npm run build` exit 0 (waived, no UI test runner); AC-16 path list is only `frontend/src/app/models/job.model.ts` (waived) | pending |
| US-4 | FR-6 | AC-10, AC-15, EC-10 | pass: F4_AC_10, F4_AC_15, F4_NFR_3; ADR018_DR3_ and ADR018_DR16_ wiring tests; EC-10 covered by AC-10 and AC-15 (waived) | pending |
| US-1, US-2 | FR-10 | AC-14, EC-9 | pass: F4_AC_14_existingRejectionsKeepStatusAndApiErrorMessage, F4_EC_9; name-status shows the two allowed `M` files, hunks add only the two names; full suite 348 run, 0 failed | pending |

## 12. Review and approval

| ID | Section/ID | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|
| RV-1 | Q-5 / A-6 / FR-9 | Confirm the JSON field names `slaDeadline` and `slaBreached`. | BA-agent | Owner decision: keep both names. Q-5 closed, A-6 now Confirmed (recorded by the assistant on the owner's instruction). | Resolved |
| RV-2 | Q-6 / FR-9 / AC-13 | Confirm that a client-sent SLA value is ignored, not rejected. FR-9 is Proposed. | BA-agent | Owner asked for a code check. `JobController.bookJob` takes `BookJobRequest` (four fields, no SLA property), and unknown properties are ignored by the shared Jackson settings (see RV-11). FR-9 kept as Should and now Confirmed; AC-13 stays. | Resolved |
| RV-3 | A-7 | Confirm that the values are derived at read time and that a deadline equal to now is not breached. | BA-agent | The boundary rule is removed from A-7 (see RV-10); it stays in FR-2, AC-4 and EC-1. A-7 now holds only "derived at response time, not stored" and stays Proposed for the owner. The owner confirmed A-7 on 2026-12-11 (see RV-12). | Resolved |
| RV-4 | Q-5 / A-6 / FR-9 / Q-6 | Question: Q-5 and Q-6 are Open and sit outside the owner's accepted defaults (`requirements-questions.md` covers Q-1 to Q-4 only). The JSON names `slaDeadline`/`slaBreached` appear in AC-1, AC-8, AC-12 and AC-13 and cannot be tested until confirmed. The owner needs to answer both, or record that the proposed defaults are accepted, before approval. Same decision as RV-1 and RV-2; close those together. | reviewer-agent (requirements) | Q-5 answered by the owner (names kept). Q-6 closed by the code check recorded in section 10. Both are closed together with RV-1 and RV-2. | Resolved |
| RV-5 | FR-6, Clock handling (section 2), AC-10, US-4 | Major: FR-6 states a design choice ("one time source that a test can replace"), not observable behaviour. Reword as a requirement on outcome (the breach decision depends only on the status, the deadline and a current time that tests can fix), and leave the mechanism to the ADR. Also AC-10 does not verify FR-6: reading the same job twice under a fixed time proves nothing about replaceability. Give an AC that fixes time T1, reads, fixes time T2 past the deadline, reads, and shows the flag changed with no wall-clock wait. | reviewer-agent (requirements) | FR-6 now states the outcome and names no mechanism. The "Clock" paragraph in section 2 and US-4 are reworded the same way. AC-10 is rewritten as the T1 = D - 1 hour, T2 = D + 1 second test with no wait. The old twice-read check is kept as AC-15 (FR-6, NFR-3). | Resolved |
| RV-6 | EC-12, AC-7, FR-4 | Major: EC-12 promises a consistent snapshot under a concurrent status change, but it links to AC-7, which is sequential and cannot show it. No AC covers EC-12. Either add an AC (a response never shows `status` `COMPLETED`/`CANCELLED` with `slaBreached` true) or record EC-12 as a known gap with a reason, as Feature 3 did for its EC-12 (G-5). State which. | reviewer-agent (requirements) | Stated: EC-12 is recorded as a known gap, new G-1 in section 10, with the reason (no deterministic test of a simultaneous pair is planned), as Feature 3 did for G-5. EC-12 now says "intended outcome" and "Not tested", and links G-1 and AC-7 for the sequential cases. No AC is added. | Resolved |
| RV-7 | FR-3, FR-2 | Minor: FR-2 already limits "true" to `SCHEDULED`, so FR-3 repeats it. Keep FR-3 only if it is meant as the explicit negative case, and say so; otherwise merge it into FR-2 (AC-5 and AC-6 stay). | reviewer-agent (requirements) | FR-3 kept as the explicit negative case of FR-2, and the FR-3 text now says so. FR-2 also now says "and false otherwise". AC-5 and AC-6 stay. | Resolved |
| RV-8 | FR-8, AC-12 | Minor: FR-8 holds two obligations (add two model fields; change no screen). Split them, one per FR. AC-12 also bakes in the TypeScript types `string` and `boolean`; that is acceptable only if A-6 is confirmed (see RV-4). | reviewer-agent (requirements) | FR-8 now covers only the model fields. The no-screen-change obligation is new FR-11 (US-3) with new AC-16. AC-12 now checks only the interface and build. A-6 is confirmed, so the `string` and `boolean` types in AC-12 stand. | Resolved |
| RV-9 | A-5, FR-1, FR-2, FR-5, AC-7, AC-8, AC-9, M-3 | Major: "every job returned by an existing endpoint" is fixed at three, but the only endpoints I confirmed in `controller/` that return a `Job` are `POST /api/jobs` (`JobController`), `PATCH /api/jobs/{jobId}/status` (`JobStatusController`) and `GET /api/technicians/{id}/jobs` (`TechnicianController`). Name the backend listing endpoint in A-5 (it currently cites only the frontend method `TechnicianService.getJobsForTechnician`) and say whether `ReservationResult`/`Reservation` bodies from `PartsController` embed a `Job`. If they do, FR-1, M-3 and AC-9 miss them. If they do not, add that to A-5 as a stated exclusion. | reviewer-agent (requirements) | A-5 now names `GET /api/technicians/{id}/jobs`. Checked the source: `ReservationResult` holds `jobId` and a list of `Reservation`; `Reservation` holds `partId` and `quantity`. Neither embeds a `Job`. `Technician` and `Part` bodies do not either. Stated in A-5 as exclusions. FR-1, M-3 and the three-endpoint count stand. AC-7 and AC-9 now name the listing endpoint. | Resolved |
| RV-10 | A-7, Glossary "Current time", R-2 | Minor: "server's local date-time" does not say which zone or whether it is the JVM default. Say "the JVM default zone" or state it as an assumption with an owner, so the AC-2 to AC-4 boundaries are unambiguous. A-7 also mixes an assumption (derived, not stored) with a boundary rule that is already FR-2, AC-4 and EC-1; the boundary needs no confirmation. | reviewer-agent (requirements) | Glossary "Current time" and R-2 now say the JVM default time zone. New A-8 states it as an assumption for the owner to confirm. The boundary sentence is taken out of A-7 and a note under the assumptions table points to FR-2, AC-4 and EC-1. The owner confirmed A-8 on 2026-12-11 (see RV-12). | Resolved |
| RV-11 | FR-9, AC-13, EC-11, Q-6 | Question: FR-9 is Should and describes the outcome of Jackson's unknown-property handling, which Feature 3 notes (`Adr017JacksonPremiseTest`) is a tested premise there. Does `POST /api/jobs` bind to a request DTO or to `Job`? If it can bind to `Job`, a sent value may be accepted and AC-13 may fail. The owner decides: keep as Should (ignored), or drop FR-9 and AC-13 as out of scope. Also note FR-9 is traced to US-1, which it does not serve; map it to US-2 or add a story. | reviewer-agent (requirements) | Checked the controller: `bookJob(@Valid @RequestBody BookJobRequest request)` binds to the DTO, not to `Job`, so a sent `slaDeadline` or `slaBreached` has no property to bind to. No Jackson override is in `application.properties`, and `JobStatusRequest` documents that unknown properties are ignored by the shared Jackson settings. So the code supports FR-9, and FR-9, AC-13 and EC-11 are kept as Should. FR-9 is narrowed to the body of `POST /api/jobs` (the only job-creating request; the PATCH body is covered by Feature 3 AC-29) and is mapped to US-1 and US-2 in sections 5 and 11. DEP-5 records the premise. I read no `Adr017JacksonPremiseTest` file; the Developer's AC-13 test is the confirmation. | Resolved |
| RV-12 | A-7, A-8, RV-3, RV-10 | Question: A-7 and A-8 are still `Proposed`. FR-4, FR-6, NFR-2 and EC-6 depend on A-7 (derived at read time, not stored), and AC-2 to AC-4 depend on A-8 (JVM default zone). The BA has no authority to close them. The owner needs to confirm both, or record that the proposed defaults are accepted, before approval. RV-3 and RV-10 are resolved in content (boundary rule moved to FR-2/AC-4/EC-1; zone stated), and stay open only for this confirmation. | reviewer-agent (requirements) | Owner confirmed A-7 and A-8 on 2026-12-11 (sign-off row, recorded by the assistant on the owner's instruction). Both are Confirmed. | Resolved |
| RV-13 | FR-9, Q-6, section 12 status column | Minor: FR-9 is marked `Confirmed` and Q-6 `Closed`, but the evidence is a code read (`BookJobRequest` has four fields; `application.properties` has no Jackson override; I confirmed both) and the AC-13 test is pending. Q-6's owner column is "Owner", and the closure is by the BA's code check. Say that the owner accepted the code-check result, or mark FR-9 `Confirmed (code check; test pending)`. Also the Status cells on RV-1 to RV-11 use "Addressed in 0.2", which is not one of Open, Resolved or Rejected. The reviewer's confirmation of each is in the report; the BA or owner may normalise the cells. | reviewer-agent (requirements) | Status cells of RV-1 to RV-11 now say Resolved (RV-12 is also Resolved). FR-9 now reads `Confirmed (code check; test pending)`, and Q-6 states that its evidence is a BA code check with the AC-13 test pending. No owner acceptance of the code check is claimed. | Resolved |
| RV-14 | FR-11, AC-16, AC-12 | Minor: AC-16 says "no file under a frontend component or template path" but does not define the paths. FR-8 changes `frontend/src/app/models/`, so the boundary matters. Name the paths (for example `frontend/src/app/**/*.component.ts`, `*.component.html`, `*.component.css`) or state that only `models/` may change under `frontend/`. | reviewer-agent (requirements) | Owner decision 2026-12-11: AC-16 now states the narrow rule. No file under `frontend/` other than files under `frontend/src/app/models/` may be among the changed files. FR-11 trace and Must priority kept. | Resolved |
| RV-15 | AC-11, FR-7 | Minor: AC-11 compares the JSON "before and after this change" but no baseline is named, and the pre-change build will not exist at test time. State the baseline (for example a fixed expected-field list or a stored fixture of the Feature 1 job JSON) so the Tester can run it. | reviewer-agent (requirements) | AC-11 now uses a fixed list of six existing fields (`id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`) as the baseline, with `slaDeadline` and `slaBreached` as the only additions. No stored fixture of the old build is needed. | Resolved |
| RV-16 | FR-11, AC-16 | Minor (requirements, v2.0 delta): AC-16 now forbids any changed file under `frontend/` outside `frontend/src/app/models/`, which is stricter than FR-11 ("no component or template file is changed"). AC-16 therefore also fails on a changed frontend test file or lockfile that FR-11 allows. Plan 2.2 states this narrowing and the owner decided it, but the spec does not say it in FR-11 or AC-16. Either word FR-11 to the same narrow rule, or add a one-line note that AC-16 is deliberately stricter than FR-11. | reviewer-agent (requirements) | | Open |
| RV-17 | AC-16, AC-11 | Minor (requirements, v2.0 delta): AC-16 "the changed files are listed" names no baseline, so the list is not reproducible (plan T-v2 records the commit id, the spec does not refer to it). AC-11 says each field keeps its "existing ... value", but the fixed list gives names only; the spec does not say what the expected value is (for example the value sent in the booking request). Both are testable from plan 2.1, T-4 and T-7, so this is clarity only. State "since the baseline commit" in AC-16 and "equal to the value stored for the job" in AC-11, or leave as is and record that the plan holds the detail. | reviewer-agent (requirements) | | Open |
| RV-18 | Review scope, v2.0 | Question (requirements, v2.0 delta): this review had no shell. `lint_spec.py` and `git diff` against v0.2 were not run, so "lint OK" and "no accidental change elsewhere" are not confirmed mechanically. The ID set was compared with the lists in plan.md 2.5 and the spec text read directly (11 FR, 16 AC, EC-1 to EC-12, NFR-1 to NFR-4, A-1 to A-8, G-1: no addition, drop or renumber found). The orchestrator should run the lint and `git diff` of spec.md for v0.2 to v2.0 and attach the output. | reviewer-agent (requirements) | | Open |
| RV-19 | AC-14, A-9, NFR-1, M-2, Definition of Done | Spec change F1-6 (v3.0): AC-14 forbade editing existing tests, but three existing tests pin the job JSON to six fields, so FR-1, FR-5 and AC-8 break them. | Owner Rajagopal Aeruva, 2026-12-11 (recorded by the assistant on the owner's instruction) | AC-14 now allows one narrow exception (add `slaDeadline` and `slaBreached` to the expected field set at the four named lines in two files; nothing else). A-9 added for `-Dserver.port=0`. NFR-1, M-2 and the Definition of Done aligned. RV-16 to RV-18 not touched and stay Open. | Resolved |
| RV-20 | AC-14 | Major (requirements, v3.0 delta): the last sentence says "no other assertion, status code, message or test file" changes. Read literally it also forbids adding test files, but plan T-4, T-5 and T-v3 to T-v5 add new test classes and AC-1 to AC-13 cannot be tested without them. Reword to "no other existing test file is edited, renamed or deleted; new test files are allowed", so the exception is narrow and does not contradict the rest of the build. | reviewer-agent (requirements) | AC-14 now says no other existing test file is edited, renamed or deleted, and new test files are allowed. | Resolved |
| RV-21 | AC-14, `Feature3CompatibilityHttpTest` lines 116 and 136 | Major (requirements, v3.0 delta): I read the file. Lines 116 and 136 are `assertEquals(fields, fieldNames(...))` calls. They only use the set `fields`, which is declared once at lines 107-108 (`new TreeSet<>(List.of("id", ... "status"))`). "Add the two names to the expected field set at lines 116 and 136" cannot be done by touching only those lines, and the one natural edit (lines 107-108) is not among the named lines. State the edit exactly (for example "add the two names to the set declared at lines 107-108; lines 116 and 136 are unchanged"), so a reviewer can tell an allowed edit from a forbidden one. The Feature 2 lines are true as written: 131-132 is one `assertEquals(keys(...), fieldNames(j), "job fields")` and 152 is `assertEquals(keys(...), fieldNames(job))`. | reviewer-agent (requirements) | AC-14 now names the edit sites: the `fields` declaration at Feature3 lines 107-108 (one edit; lines 116 and 136 unchanged) and the Feature2 expected sets at lines 131-132 and 152. Line numbers re-read and confirmed against the files. | Resolved |
| RV-22 | AC-14, NFR-1, M-2 | Major (requirements, v3.0 delta): "nothing else changes" has no stated check. NFR-1 says "AC-14 diff review" but no diff condition is given, so a human cannot pass or fail it mechanically. Name it, for example: against the baseline commit, `git diff` of `backend/src/test` shows no deleted or renamed file, exactly two modified files, and in those files the only changed lines are the additions of `slaDeadline` and `slaBreached` to the expected field sets. Say also that other edits (imports, helpers, constructors, `@Import`) are forbidden, since "assertion" alone does not cover them. | reviewer-agent (requirements) | AC-14 now gives the check against `faa45f6`: `git diff --name-status` of `backend/src/test` shows two `M` lines plus `A` lines for new test files, no `D` or `R`, and the two files change only by adding the two names. Other edits are forbidden. NFR-1 and M-2 already point to AC-14. | Resolved |
| RV-23 | AC-14, plan v0.5 sections 2 and 2.2 (T-1 to T-3, T-7) | Question (requirements, v3.0 delta; consequence for the plan, not a spec defect): the approved plan v0.5 was written against spec v2.0. It says "no existing test file is edited" and T-7 requires `git diff --name-only --diff-filter=MDRT faa45f6 -- backend/src/test` to print nothing. Under v3.0 that diff lists the two edited files, so T-7 fails by design and T-1 to T-3 done checks conflict. Who revises the plan, and does plan approval need to be redone? The 2.4 and 2.5 statements "no ID added" still hold, but A-9 and the new baseline for the two edits are not in the plan. | reviewer-agent (requirements) | | Open |
| RV-24 | A-9 | Minor (requirements, v3.0 delta): A-9 says `Feature2RestartHttpTest` binds port 8080. By reading, that is plausible: the test passes `server.port=0` through `SpringApplicationBuilder.properties(...)` (default properties, lowest precedence), and `application.properties` has `server.port=8080`, which wins. But the test Javadoc says "port 8080 is never used", so the file contradicts A-9 on its face, and I did not run it. A-9 also says the binding is "recorded as a candidate bug" without naming a record (no `bug-NNN` cited). Cite the bug record or the place it is recorded, and note that A-9 was derived by reading, not by a run. | reviewer-agent (requirements) | | Open |
| RV-25 | Definition of Done, M-2, AC-14 | Minor (requirements, v3.0 delta): the Definition of Done says "the one narrow test edit". The exception is four assertion sites in three test methods in two files. Say "one narrow exception" or list the sites. Line numbers also drift with any later edit, so name the baseline commit they refer to (plan fixes `faa45f6`; spec RV-17 asks for this). Method names in AC-14 are correct: `F2_NFR_8_featureOneTechnicianEndpointsKeepTheirContracts` (131-132), `F2_NFR_8_featureOneBookingEndpointKeepsItsContractAfterAReservation` (152), `F3_NFR_4_featureOneBookingAndListingKeepStatusCodesAndFieldNames` (116, 136). | reviewer-agent (requirements) | The Definition of Done now says "one narrow exception in AC-14 (four assertion sites in three test methods in two files, against baseline commit `faa45f6`)". AC-14 also names the baseline. | Resolved |
| RV-26 | Section 11, RV-19, section 12 | Minor (requirements, v3.0 delta): (a) the matrix maps AC-14 only to FR-10, but the exception exists because FR-1, FR-5 and AC-8 change the job JSON (FR-7 and NFR-1 are the compatibility rows); add FR-7 or NFR-1 to the AC-14 row or note why not. (b) RV-19 is a maker change record, not a review finding. Its Raised-by cell holds the owner and its Status is `Resolved` with no reviewer confirmation. I confirm the content of RV-19 against the spec text (AC-14, A-9, NFR-1, M-2 and the Definition of Done agree; no ID dropped or renumbered), but I did not see the owner's approval itself. Section 12 has no v3.0 sign-off row, which is correct while approval is pending. | reviewer-agent (requirements) | | Open |
| RV-27 | AC-14, scope of the exception | Question (requirements, v3.0 delta): I confirmed the three tests, and the Restart test does not assert job fields. I had no shell, so I did not search the rest of `backend/src/test` (for example `JobStatusControllerTest`, `BookingOverlapRegressionTest`, `Feature3HttpSupport`, the Feature 2 and 3 HTTP tests) for other assertions that pin the job field set or count. If another test pins it, AC-14 forbids the edit it needs and the build would fail. Orchestrator: please run a search for `fieldNames(`, `keys(`, `.size()` on a job node and `hasSize` over `backend/src/test`, and attach the hits. Plan T-v1(a) covers constructors and slices, not field-set pins. RV-18 (ID set, lint) is partly answered: lint was supplied (11 FR, 16 AC, OK) and I read the IDs directly (FR-1 to FR-11, AC-1 to AC-16, EC-1 to EC-12, NFR-1 to NFR-4, A-1 to A-9, Q-1 to Q-6, G-1, D-1 to D-4, DEP-1 to DEP-5, M-1 to M-3: intact). A `git diff` of v2.0 to v3.0 was not supplied, so RV-18 stays open for the maker. | reviewer-agent (requirements) | Orchestrator searched `backend/src/test` for `fieldNames(`, `keys(`, `size()`, `hasSize` and `"endTime", "status"` and found no other test that pins the job field set. Only the three known methods do, so the AC-14 exception covers all of them. | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Owner | Rajagopal Aeruva | v0.2: Approved, including A-7 and A-8 (recorded by the assistant on the owner's instruction in chat). v2.0: Approved in chat 2026-12-11, RV-16 to RV-18 carried as Minor/answered (recorded by the assistant on the owner's instruction). v3.0: Approved in chat 2026-12-11 (rework cycle 2 of cap 2); RV-23, RV-24, RV-26 carried open (recorded by the assistant on the owner's instruction). | 2026-12-11 |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | not recorded | BA-agent | First draft from the intent and the owner's answers to Q1 to Q4 ("accept defaults"). |
| 0.2 | not recorded | BA-agent | Revision after the requirements review (RV-1 to RV-11) on the owner's decisions. Q-5 closed (names kept, A-6 confirmed); Q-6 closed by code check (FR-9 kept, narrowed to `POST /api/jobs`, mapped to US-1 and US-2, DEP-5 added). FR-6 reworded as an outcome; AC-10 rewritten as a T1/T2 test; old check kept as AC-15. FR-8 split into FR-8 and FR-11; AC-16 added. FR-3 kept as the explicit negative case. A-5 names the listing endpoint and states exclusions. A-7 split; A-8 added (JVM default zone). EC-12 recorded as known gap G-1. M-1 now 15 of 15. Review rows answered, none deleted. |
| 2.0 | 2026-12-11 | BA-agent | Spec change (rework cycle 1 of the requirements stage), requested by the owner Rajagopal Aeruva on 2026-12-11. AC-16 reworded to the narrow rule (no changed file under `frontend/` other than files under `frontend/src/app/models/`; FR-11 trace and Must kept). AC-11 reworded to the fixed six-field list (RV-15). FR-9 and Q-6 evidence wording corrected (RV-13). Status cells of RV-1 to RV-12 normalised to Resolved; RV-13 to RV-15 closed. No ID added, renumbered or dropped; no other requirement changed. Status In Review; owner approval pending. |
| 3.0 | 2026-12-11 | BA-agent | Spec change F1-6 (rework cycle 2 of cap 2), owner-approved by Rajagopal Aeruva on 2026-12-11. AC-14 now allows one narrow exception: add `slaDeadline` and `slaBreached` to the expected field set in `Feature2RegressionHttpTest` (lines 131-132, 152) and, in `Feature3CompatibilityHttpTest`, to the `fields` declaration at lines 107-108 (lines 116 and 136 unchanged), against baseline `faa45f6`. No other existing test file is edited, renamed or deleted; new test files are allowed. AC-14 adds a `git diff --name-status faa45f6 -- backend/src/test` check (RV-20, RV-21, RV-22). Definition of Done reworded (RV-25). RV-27 answered. Suites run with `mvn -B test -Dserver.port=0`. New A-9 and RV-19 added. NFR-1, M-2 and the Definition of Done aligned. No ID added, renumbered or dropped. Status In Review; owner approval of v3.0 pending. |

## Artifacts this feature touches
Filled in later by the Developer and Tester.
