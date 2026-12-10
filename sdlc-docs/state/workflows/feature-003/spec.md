# Feature 3 — Job status change

| Field | Value |
|---|---|
| **Status** | Verified   |
| **Version** | 1.1 |
| **One-line intent** | Let a dispatcher move a `SCHEDULED` job to `COMPLETED` or `CANCELLED` through the API. |
| **Depends on** | Feature 1 job model (`Job`, `JobStatus`) and Feature 1 *Decision: only SCHEDULED jobs occupy a technician's calendar slot (policy decided, not yet implemented)* in `sdlc-docs/state/workflows/feature-001/decisions.md`. Feature 2 *FR-4* and *FR-12* (reservations accepted only for `SCHEDULED` jobs; error order 400, 404, 409) in `sdlc-docs/state/workflows/feature-002/spec.md`. Error contract in `sdlc-docs/knowledge/development/api-error-contract.md`. See section 3. |
| **In scope** | One new endpoint, `PATCH /api/jobs/{jobId}/status`, with body `{"status": "COMPLETED"}` or `{"status": "CANCELLED"}`. Allowed move: `SCHEDULED` to `COMPLETED` or `CANCELLED`. Rejections: 400 (invalid request), 404 (unknown job), 409 (current status is not `SCHEDULED`). Response: the updated job. Automated tests for each allowed move, each rejection, and a regression test that `POST /api/jobs/{jobId}/reservations` still rejects a job that is not `SCHEDULED`. |
| **Out of scope** | **Releasing reserved parts when a job is cancelled** (the next obvious feature; discovery finding F-0193). A cancelled job keeps its reservations and its parts stay reserved. Also out: access control for the endpoint (F-0172 is Unknown); any frontend change; moving a job back to `SCHEDULED` or between `COMPLETED` and `CANCELLED`; rescheduling, editing or deleting jobs; changing which jobs block a technician's calendar slot (Feature 1 decision from BUG-004). **After this feature, a cancelled or completed job keeps blocking its calendar slot** until a separate Feature 1 change request is built (G-4, D-4, decided at Q-4); persistent storage. |
| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-31) passes by automated test; every `Must` edge case behaves as specified or is marked not tested with a reason (EC-12); the existing Feature 1 and Feature 2 test suites pass unchanged (AC-16); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |

## 1. Business context

**Problem.** No code moves a job out of `SCHEDULED` (discovery findings F-0101 and F-0193). A job that has been done or called off stays `SCHEDULED` for good, so the data cannot describe what happened, and the Feature 2 rule "reservations only for `SCHEDULED` jobs" never has a non-`SCHEDULED` job to reject except in tests. Baseline approval question 2 asks how job status should change. **Goal.** Give the dispatcher one controlled way to close a job as completed or cancelled. **Personas.** *Dispatcher* (primary: changes the status, reads the error). *Technician* (secondary: the person whose job is closed; does not call the API). **Why now.** Feature 1's decision log (BUG-004) and Feature 2's follow-ups both wait for a status-changing capability.

*Source note.* The findings F-0101, F-0193 and F-0172 and baseline approval question 2 are cited as given in the intent. The BA did not find the discovery files in the paths it read, so the references were not independently checked by an agent. The human confirmed they are as the intent describes (A-7).

## 2. Glossary, assumptions and constraints

| Term | Meaning |
|---|---|
| Job | A booked visit with an id, technician, customer name, start time, end time and status (Feature 1) |
| Status change request | One `PATCH` call naming one job and one target status |
| Target status | The `status` value in the request body |
| Current status | The job's status before the request |
| Updated job | The job as stored after a successful change, in the same JSON shape as a job in the technician calendar listing |
| Rejection | A response with status 400, 404 or 409 |

| ID | Assumption | Status |
|---|---|---|
| A-1 | `JobStatus` has exactly three values: `SCHEDULED`, `COMPLETED`, `CANCELLED`. | Confirmed (Feature 2 DEP-4; `JobStatus` in `backend/src/main/java/com/serviceforge/model/JobStatus.java` is the source) |
| A-2 | The application runs as a single instance. | Confirmed (AGENTS.md; Feature 2 A-2) |
| A-3 | Users are internal dispatchers; there is no login. | Confirmed (Feature 2 A-3) |
| A-4 | Status is held in memory and returns to the seed at every application start. | Confirmed (AGENTS.md) |
| A-5 | The seed data has three jobs, ids 1 to 3, all `SCHEDULED`, so a tester has a deterministic job to move. Tests that need more jobs create them. | Confirmed (`MockDataStore.seed()`) |
| A-6 | A repeated request with the same target for a job that already has that status is a rejection (409), not a no-op success. | Confirmed (intent: "any other current state returns 409") |
| A-7 | Discovery findings F-0101, F-0193, F-0172 and baseline approval question 2 are as the intent describes them. | Confirmed by the human in the reply "accept all suggestions" (recorded by the BA agent on the human's instruction; not confirmed by an agent). Resolves RV-6. |

**Constraints (from `AGENTS.md` and the error contract).** No real database or external service. Backend: constructor injection, `ResponseEntity<T>`, errors as `ApiError`. Every 4xx response carries an `ApiError` body, including a non-numeric `jobId` and an unreadable body. New 404 and 409 outcomes use their own exception types mapped centrally (ADR-004). Messages name the field or parameter and contain no class names or stack traces.

## 3. Dependencies

| ID | Upstream artifact | Feature 3 relies on | Feature 3 must not change |
|---|---|---|---|
| DEP-1 | `sdlc-docs/state/workflows/feature-001/decisions.md` — *Decision: only SCHEDULED jobs occupy a technician's calendar slot (policy decided, not yet implemented)* | The decision says the Feature 1 spec and the `booking-conflicts` rule are revised under change control "when a status-changing capability (cancel or complete) is planned". This feature is that capability, so the revision is now due. The human decided (Q-4) that the revision is a separate Feature 1 change request and not part of this feature. The decision is policy only; today every stored job blocks bookings, and that stays true after this feature. | The buffered interval `[start, end + 45 minutes)`, `TRAVEL_BUFFER_MINUTES = 45`, the exact-boundary rule, the 409 / `ApiError` booking contract, and which jobs block a slot (see G-4, Q-4) |
| DEP-2 | `sdlc-docs/state/workflows/feature-001/decisions.md` — *Decision: buffered interval detection*, and `sdlc-docs/knowledge/development/booking-conflicts.md` | Nothing new is read from these. Listed because a status change must not move, shorten or extend a job's start or end time. | Booking-conflict detection and its tests |
| DEP-3 | Feature 1 job model: `Job` (fields id, technicianId, customerName, startTime, endTime, status) and `JobStatus` | A job has a mutable `status` and the three values in A-1. The response reuses the job's existing fields. | The other five job fields, the job listing `GET /api/technicians/{id}/jobs`, and the `POST /api/jobs` contract |
| DEP-4 | `sdlc-docs/state/workflows/feature-002/spec.md` — *FR-4* (reservation only for a `SCHEDULED` job), *FR-12* (error order 400, 404, 409) and *FR-13* (a reservation never changes a job); `sdlc-docs/state/workflows/feature-002/decisions.md` — *Decision: all parts state is reached through one service, under one private lock* | A job that is not `SCHEDULED` is rejected by `POST /api/jobs/{jobId}/reservations` with 409 and an `ApiError`. Feature 2's spec does not require the message text. (Feature 2's code currently words it "Job N is STATUS and cannot take reservations"; this feature does not rely on that wording.) This feature produces such jobs through the API for the first time. Feature 2's error order is the model for FR-9. | Reservation rules, stock quantities, the reservation endpoints, their messages and their tests. Existing reservations are not released (G-1). |
| DEP-5 | `sdlc-docs/knowledge/development/api-error-contract.md` and the existing `ApiError` shape | A consistent `ApiError` body for 400, 404 and 409, with 400 mapping shared for unreadable bodies and type mismatches | The shape and the shared 400 mapping |
| DEP-6 | `sdlc-docs/state/workflows/feature-002/decisions.md` — *Follow-ups accepted at the T-11 review*, item RV-46 | The job list is read without the parts lock, so a booking and a reservation at the same moment can fail with a server error. A status change is a new writer of job state. | The stock invariant (available + reserved = seeded). RV-46 is not fixed here (G-6). |

*Dependency note (BA).* The intent names F-0101 and F-0193 as the reason for the feature. The real upstream dependencies are the job model and the Feature 2 `SCHEDULED` rule above. The one decision that is directly triggered by this feature is the Feature 1 slot-occupancy policy (DEP-1). The intent does not cover it, so it was raised as Q-4. The human chose "known gap, separate change request".

## 4. User stories

| ID | Story | Priority |
|---|---|---|
| US-1 | As a dispatcher, I want to mark a scheduled job as completed, so that the job record shows the work is done. | Must |
| US-2 | As a dispatcher, I want to cancel a scheduled job, so that the job record shows the visit will not happen. | Must |
| US-3 | As a dispatcher, I want a clear, specific error when the job, the status value or the job's current state does not allow the change, and I want nothing to change when that happens, so that I can correct the request without cleaning up. | Must |
| US-4 | As a dispatcher, I want a job that has left `SCHEDULED` to be refused new parts reservations, so that parts are not set aside for a visit that is closed. | Must |
| US-5 | As a dispatcher, I want a status change to leave the job's times, technician, other jobs and parts stock untouched, so that closing a job never disturbs the schedule or the stock. | Must |

## 5. Functional requirements

| ID | Requirement | Story | Priority | Status |
|---|---|---|---|---|
| FR-1 | The system shall accept a status change request that names one job by numeric id and carries a body with a `status` field whose value is `COMPLETED` or `CANCELLED`. | US-1, US-2 | Must | Confirmed |
| FR-2 | When the job exists, its current status is `SCHEDULED` and the target status is `COMPLETED` or `CANCELLED`, the system shall set the job's status to the target status and respond with HTTP 200 and the updated job (id, technicianId, customerName, startTime, endTime, status). | US-1, US-2 | Must | Confirmed (Q-2: 200, by the human) |
| FR-3 | The system shall change only the `status` of the named job and shall not change any other field of that job, any other job, the number of jobs, any part's available quantity or any reservation. | US-5 | Must | Confirmed |
| FR-4 | The system shall reject a status change request for a job whose current status is `COMPLETED` or `CANCELLED` with HTTP 409 and an `ApiError` body that names the job and its current status, including when the target equals the current status. | US-3 | Must | Confirmed |
| FR-5 | The system shall reject a status change request for a job id that no job has with HTTP 404 and an `ApiError` body that names the job id. | US-3 | Must | Confirmed |
| FR-6 | The system shall reject with HTTP 400 and an `ApiError` body any request whose body is missing, empty, not readable JSON (malformed), the literal `null`, or readable JSON that is not a JSON object (for example `[]`, `"x"` or `5`). That `ApiError` carries the shared "Malformed request body" message and does not name a field. Only a JSON object body is checked for its `status` field: the system shall reject with HTTP 400 and an `ApiError` body naming the `status` field any request whose body is a JSON object and whose `status` is missing, is `null`, is not text, is not exactly `COMPLETED` or `CANCELLED` in upper case, or is `SCHEDULED`. | US-3 | Must | Confirmed (Q-3: upper case only, by the human); clarified at 1.0 (Q-D, ADR-017) and 1.1 (ADR-017 DR-8, DR-9), re-approval required |
| FR-7 | The system shall reject with HTTP 400 and an `ApiError` body naming the `jobId` parameter any request whose `jobId` is not a whole number that fits the job id type. | US-3 | Must | Confirmed |
| FR-8 | The system shall leave all state unchanged when it rejects a status change request, whatever the status code. | US-3, US-5 | Must | Confirmed |
| FR-9 | When a request has more than one problem, the system shall report the first applicable problem in this order: invalid `jobId` (400), invalid body (400), unknown job (404), job not `SCHEDULED` (409). Body validity is checked before job state, so a `SCHEDULED` target for a job that is already `COMPLETED` or `CANCELLED` returns 400, not 409. | US-3 | Must | Confirmed (Q-1: option A, by the human) |
| FR-10 | After the response that reports a job's status change to `COMPLETED` or `CANCELLED` (HTTP 200) has been returned, the system shall reject `POST /api/jobs/{jobId}/reservations` for that job with HTTP 409 and an `ApiError` body, as Feature 2 FR-4 already requires. The message text is not specified by this feature. Race boundary: a reservation that completes before the status change commits is allowed and is kept (FR-11); a reservation request that starts after the status change has returned 200 is rejected with 409; for a reservation and a status change for the same job at the same moment, the outcome is one of two: the reservation completes first and is kept, or the status change completes first and the reservation gets 409 (ADR-016, proposed, serialises both under the parts-service lock). Not testing that simultaneous pair is the only remaining gap (G-5). | US-4 | Must | Confirmed |
| FR-11 | The system shall keep the reservations recorded against a job, and the stock they took, unchanged when that job's status changes to `COMPLETED` or `CANCELLED`. | US-5 | Must | Confirmed |
| FR-12 | When two status change requests for the same `SCHEDULED` job are processed concurrently, the system shall grant exactly one with HTTP 200 and reject the other with HTTP 409, and the job shall end with the status of the granted request. | US-3 | Must | Confirmed (Q-5: option A, by the human) |
| FR-13 | The system shall leave the behaviour of every Feature 1 and Feature 2 endpoint unchanged for requests that do not involve a changed status, including the 45-minute buffered booking rule and the reservation stock rules. A job in `COMPLETED` or `CANCELLED` status continues to block its calendar slot for new bookings (G-4). | US-5 | Must | Confirmed |

## 6. Acceptance criteria

Seed data is from A-5: jobs 1, 2 and 3 are `SCHEDULED`. Tests that need a job in another status create it (Feature 2's tests already set a status directly) or reach it by an earlier successful status change. Every rejection also means "no job, stock or reservation changes" (FR-8). Every 4xx body from this endpoint is an `ApiError` with a non-empty `message` that contains no class name, stack trace or package name (NFR-1). Each criterion below is one scenario with one test. IDs AC-1 to AC-17 are kept from version 0.1; criteria split out of bundled ones (RV-14) and new ones are AC-18 to AC-31.

| ID | Scenario | Verifies | Priority |
|---|---|---|---|
| AC-1 | **Given** a `SCHEDULED` job J, **when** `PATCH /api/jobs/J/status` is sent with `{"status": "COMPLETED"}`, **then** the response is HTTP 200 with the job J whose `status` is `COMPLETED` and whose id, technicianId, customerName, startTime and endTime equal their values before the request, and the technician's job listing shows J as `COMPLETED`. | FR-1, FR-2, FR-3 | Must |
| AC-2 | **Given** a `SCHEDULED` job J, **when** the request body is `{"status": "CANCELLED"}`, **then** the response is HTTP 200 with the job J whose `status` is `CANCELLED` and whose other five fields are unchanged, and the technician's job listing shows J as `CANCELLED`. | FR-1, FR-2, FR-3 | Must |
| AC-3 | **Given** a job whose status is `COMPLETED`, **when** the request body is `{"status": "CANCELLED"}`, **then** the response is HTTP 409 with an `ApiError` whose message names the job and `COMPLETED`, and the job is still `COMPLETED`. | FR-4, FR-8 | Must |
| AC-4 | **Given** a job whose status is `CANCELLED`, **when** the request body is `{"status": "COMPLETED"}`, **then** the response is HTTP 409 with an `ApiError` whose message names the job and `CANCELLED`, and the job is still `CANCELLED`. | FR-4, FR-8 | Must |
| AC-5 | **Given** a job whose status is `COMPLETED`, **when** the request body is `{"status": "COMPLETED"}`, **then** the response is HTTP 409 with an `ApiError`, and the job's status is still `COMPLETED`. | FR-4, FR-8 | Must |
| AC-6 | **Given** no job has id 9999, **when** `PATCH /api/jobs/9999/status` is sent with `{"status": "COMPLETED"}`, **then** the response is HTTP 404 with an `ApiError` whose message names job 9999, and the number of jobs is unchanged. | FR-5, FR-8 | Must |
| AC-7 | **Given** `SCHEDULED` job J, **when** the request body is `{"status": "SCHEDULED"}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-8 | **Given** `SCHEDULED` job J, **when** the body is `{}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-9 | **Given** `SCHEDULED` job J, **when** the request has no body, an empty body, a malformed body such as `{"status":`, the literal `null`, or readable JSON that is not an object (`[]`, `"x"`, `5`), **then** each response is HTTP 400 with an `ApiError` whose message is the shared "Malformed request body" message and does not name a field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-10 | **When** `PATCH /api/jobs/abc/status`, `PATCH /api/jobs/1.5/status` and `PATCH /api/jobs/99999999999999999999/status` are each sent with `{"status": "COMPLETED"}`, **then** each response is HTTP 400 with an `ApiError` whose message names the `jobId` parameter, and no job changes. | FR-7, FR-8 | Must |
| AC-11 | **Given** a `SCHEDULED` job J with a reservation of 2 of part 1 (part 1 shows 10 available), **when** J is moved to `CANCELLED`, **then** `GET /api/jobs/J/reservations` still returns 2 of part 1, part 1 still shows 10 available, and no other part's quantities change. **And given** a second `SCHEDULED` job K with a reservation of 3 of part 2, **when** K is moved to `COMPLETED`, **then** `GET /api/jobs/K/reservations` still returns 3 of part 2, and part 2's available quantity read from the stock view before the change is the same after it. (K's quantities: part 2, quantity 3, as above; the available quantity of part 2 is read by the test before the change.) This also covers the allowed side of the race boundary in FR-10: a reservation made before the status change is kept. | FR-3, FR-10, FR-11 | Must |
| AC-12 | **Given** no job has id 9999, **when** `PATCH /api/jobs/9999/status` is sent with the invalid body `{"status": "DONE"}`, **then** the response is HTTP 400 naming the `status` field (not 404), and no job changes. | FR-9 | Must |
| AC-13 | **Given** a `SCHEDULED` job J moved to `COMPLETED` (HTTP 200 returned), **when** `POST /api/jobs/J/reservations` is sent with one valid line, **then** the response is HTTP 409 with an `ApiError` (the message text is not asserted), and stock and reservations are unchanged. | FR-10, FR-8 | Must |
| AC-14 | **Given** a `SCHEDULED` job J, **when** two requests, one with `COMPLETED` and one with `CANCELLED`, are submitted concurrently (repeated for 20 distinct jobs), **then** for every job exactly one response is HTTP 200 and one is HTTP 409, and the job's status equals the target of the HTTP 200 response. | FR-12 | Must |
| AC-15 | **Given** jobs J1 and J2 for the same technician with J1 `SCHEDULED`, **when** J1 is moved to `COMPLETED`, **then** J2 is unchanged and the total number of jobs is unchanged. | FR-3 | Must |
| AC-16 | **Given** the existing Feature 1 and Feature 2 test suites, **when** they are run after this feature is added, **then** all pass unchanged, including overlap rejection with HTTP 409, exactly 45 minutes between jobs allowed, and reservation of a non-`SCHEDULED` job rejected with HTTP 409. | FR-13 | Must |
| AC-17 | **Given** a `SCHEDULED` job J and a client that sends the same valid request twice in a row, **when** the first request returns HTTP 200, **then** the second returns HTTP 409 with an `ApiError` naming the job's new status, and the job's status is unchanged by the second request. | FR-4, FR-8 | Must |
| AC-18 | **Given** a job whose status is `CANCELLED`, **when** the request body is `{"status": "CANCELLED"}`, **then** the response is HTTP 409 with an `ApiError`, and the job's status is still `CANCELLED`. | FR-4, FR-8 | Must |
| AC-19 | **Given** `SCHEDULED` job J, **when** the body is `{"status": null}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-20 | **Given** `SCHEDULED` job J, **when** the body is `{"status": ""}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-21 | **Given** `SCHEDULED` job J, **when** the body is `{"status": "DONE"}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-22 | **Given** `SCHEDULED` job J, **when** the body is `{"status": 5}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-23 | **Given** `SCHEDULED` job J, **when** the body is `{"status": true}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-24 | **Given** `SCHEDULED` job J, **when** the body is `{"status": "completed"}` (lower case), **then** the response is HTTP 400 with an `ApiError` whose message names the `status` field, and J is still `SCHEDULED`. | FR-6, FR-8 | Must |
| AC-25 | **Given** a job whose status is `COMPLETED`, **when** the request body is `{"status": "SCHEDULED"}`, **then** the response is HTTP 400 naming the `status` field (not 409), and the job is still `COMPLETED`. | FR-9, FR-6, FR-8 | Must |
| AC-26 | **When** `PATCH /api/jobs/abc/status` is sent with the invalid body `{"status": "DONE"}`, **then** the response is HTTP 400 with an `ApiError` whose message names the `jobId` parameter, and no job changes. | FR-9, FR-7 | Must |
| AC-27 | **Given** a `SCHEDULED` job J moved to `CANCELLED` (HTTP 200 returned), **when** `POST /api/jobs/J/reservations` is sent with one valid line, **then** the response is HTTP 409 with an `ApiError` (the message text is not asserted), and stock and reservations are unchanged. | FR-10, FR-8 | Must |
| AC-28 | **When** `PATCH /api/jobs/0/status` and `PATCH /api/jobs/-1/status` are each sent with `{"status": "COMPLETED"}` and no job has that id, **then** each response is HTTP 404 with an `ApiError` naming the job id (not 400), and no job changes. | FR-5, FR-8 | Must |
| AC-29 | **Given** a `SCHEDULED` job J, **when** the body is `{"status": "COMPLETED", "note": "x"}`, **then** the response is HTTP 200 as in AC-1, only J's `status` changes, and the extra field is not stored or returned. | FR-1, FR-2, FR-3 | Must |
| AC-30 | **Given** a `SCHEDULED` job J whose end time is in the past, **when** the request body is `{"status": "COMPLETED"}`, **then** the response is HTTP 200 with J `COMPLETED`; the dates play no part in eligibility. | FR-2 | Must |
| AC-31 | **Given** a `SCHEDULED` job J moved to `CANCELLED`, **when** `POST /api/jobs` requests a booking for the same technician that overlaps J's buffered interval, **then** the response is HTTP 409 as in Feature 1, because J still blocks its slot (known gap G-4). This documents the behaviour left unchanged; it is replaced when the Feature 1 change request (D-4) is built. | FR-13 | Must |

## 7. Edge cases and error handling

| ID | Scenario | Expected outcome | Linked |
|---|---|---|---|
| EC-1 | Job id is 0 or negative and no such job exists | HTTP 404 (the id is a valid number); no change | AC-28, FR-5 |
| EC-2 | Job id is non-numeric, decimal, or too large to be a job id | HTTP 400 naming `jobId`; no change | AC-10, FR-7 |
| EC-3 | Body is missing, empty, malformed JSON, the literal `null`, or readable JSON that is not an object (`[]`, `"x"`, `5`) | HTTP 400 `ApiError` with the shared "Malformed request body" message (no field named); no change | AC-9, FR-6 |
| EC-4 | `status` is missing, `null`, an empty string, a number, a boolean, an unknown word, or the wrong letter case | HTTP 400 naming `status`; no change | AC-8, AC-19 to AC-24, FR-6 |
| EC-5 | `status` is `SCHEDULED` for a `SCHEDULED` job | HTTP 400 (invalid target), not 409; no change | AC-7, FR-6 |
| EC-6 | `status` is `SCHEDULED` for a `COMPLETED` or `CANCELLED` job | HTTP 400 (invalid body is checked before job state); no change | AC-25, FR-9 |
| EC-7 | Job is `COMPLETED` or `CANCELLED` and the target is any of the allowed values, including the same value | HTTP 409 naming the job and its current status; no change | AC-3, AC-4, AC-5, AC-18, FR-4 |
| EC-8 | Same valid request sent twice in a row | First 200, second 409 | AC-17, FR-4 |
| EC-9 | Two requests for the same job at the same moment | Exactly one 200 and one 409 | AC-14, FR-12 |
| EC-10 | Body contains extra fields besides a valid `status` (for example `{"status": "COMPLETED", "note": "x"}`) | The extra field is ignored; the response is as for the valid request; only `status` changes | AC-29, FR-2, FR-3 (see note below) |
| EC-11 | Job to be cancelled holds reservations | Status becomes `CANCELLED`; reservations and stock stay as they were (known gap G-1) | AC-11, FR-11 |
| EC-12 | A reservation request and a status change for the same job at the same moment | Either the reservation completes first and is kept, or the status change completes first and the reservation gets 409 (FR-10, ADR-016 proposed); stock stays within the seeded total. **Not tested** (known gap G-5): a deterministic test of a truly simultaneous pair is not planned. The two sides of the boundary are tested: reservation before the change is kept (AC-11), reservation after the 200 is rejected (AC-13, AC-27). | G-5, FR-10 |
| EC-13 | Job cancelled or completed, then a booking is requested in its time slot | Unchanged from Feature 1: the job still blocks the slot until the Feature 1 change request is built (known gap G-4) | AC-31, FR-13 |
| EC-14 | Request for a job on a technician's calendar after the job's end time has passed | Allowed; eligibility depends only on current status, not on dates | AC-30, FR-2 |

*Note on EC-10.* Ignoring unknown body fields is the framework's current behaviour and is stated here so the Tester asserts it. It is low-risk and was not raised as a question.

## 8. Non-functional requirements

| ID | Requirement | ISO 25010 characteristic | How verified |
|---|---|---|---|
| NFR-1 | The system shall return an `ApiError` body with a non-empty `message` for every 4xx response of this endpoint, and no message shall contain a Java class name, a stack trace or an internal package name. | Reliability, Security | AC-3 to AC-10, AC-12, AC-17 to AC-26, AC-28: assert status and message through the full Spring context so the shared handler runs |
| NFR-2 | Dropped at version 0.2 (RV-12, human decision). The 500 ms timing target had no business source. The ID is not reused. | n/a | n/a |
| NFR-3 | The system shall keep every part's available quantity plus reserved quantity equal to its seeded quantity before and after any status change request. | Reliability | AC-11, AC-14 plus a stock-invariant assertion in the concurrency test |
| NFR-4 | The system shall keep the 4xx and 2xx contracts of the Feature 1 and Feature 2 endpoints byte-for-byte equal in status code and JSON field names. | Compatibility | AC-16, existing regression tests |

## 9. Success metrics

**Delivery and quality metrics (measurable in this build).**

| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must acceptance criteria passing | Count of Must AC (AC-1 to AC-31) with a passing automated test | 31 of 31 | Test run output mapped in section 11 |
| M-2 | Prior suites unchanged | Failures in the existing Feature 1 and Feature 2 tests after this feature | 0 failures, 0 edited or deleted tests | Full backend test run and `git diff --stat` on existing test files |
| M-3 | Rejection coverage | Rejection kinds (400 status value, 400 body, 400 job id, 404, 409) with a test that asserts status and `ApiError` message | 5 of 5 | Test names mapped in section 11 |
| M-4 | Concurrency check | Jobs in AC-14 that end with exactly one 200 and one 409 | 20 of 20 | AC-14 test output |

**Outcome KPIs (business value; not measurable in the mock build).**

| ID | KPI | Definition | Target | How measured later |
|---|---|---|---|---|
| K-1 | Closed jobs recorded | Share of finished or called-off jobs that are no longer `SCHEDULED` | To be set by the business | Production data once a real store exists |

## 10. Risks and open questions

### Known gaps (recorded, not built)

| ID | Gap | Source |
|---|---|---|
| G-1 | A cancelled job keeps its reservations. The reserved parts stay out of stock until the application restarts. | Intent; F-0193; Feature 2 A-6, D-1, D-2 |
| G-2 | The endpoint has no access control. Any caller can change any job. | Intent; F-0172 (Unknown) |
| G-3 | No frontend change. The Angular UI does not offer a complete or cancel action. Feature 2 AC-18 (the non-`SCHEDULED` half) stays unwalked in the UI. | Intent; `feature-002/decisions.md` follow-ups |
| G-4 | **A `CANCELLED` or `COMPLETED` job keeps blocking new bookings in its slot after this feature**, because Feature 1's slot-occupancy policy (BUG-004) is not implemented here. A separate Feature 1 change request (D-4) will address it. Decided by the human at Q-4. | `feature-001/decisions.md` (BUG-004 entry); Q-4 |
| G-5 | A status change and a reservation for the same job at the same moment have a defined outcome under ADR-016 (proposed), which serialises both under the parts-service lock (FR-10): either the reservation completes first and is kept, or the status change completes first and the reservation gets 409. Stock stays within the seeded total. The gap that remains is that this simultaneous case (EC-12) is not tested and no acceptance criterion covers it. | `feature-002/decisions.md` RV-46; ADR-016 (proposed); design review (ADR-016 DR-7) |
| G-6 | A status change running at the same moment as a booking (`POST /api/jobs`) can still fail with HTTP 500, because the job list is unguarded (RV-46). This is the remaining unguarded-job-list risk with bookings. Deferred; tied to D-5. Not covered by an acceptance criterion. Decided by the human at design review. | `feature-002/decisions.md` RV-46; D-5; design review |
| G-7 | A request with a body and a wrong or missing `Content-Type` gets the framework's default HTTP 415 body, not an `ApiError`, as on the existing `POST` endpoints. A request with no body gets 400 per AC-9. Not fixed here. Not covered by an acceptance criterion. Decided by the human at design review. | `api-error-contract.md`; existing `POST` endpoints; design review |

### Risks

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | Cancelled jobs keep parts reserved (G-1). | Parts are unavailable to other jobs until restart. | Recorded as G-1 and D-1; the release feature is the next one. |
| R-2 | A cancelled job keeps blocking its calendar slot (G-4). | Dispatchers cannot rebook a cancelled slot. | Decided at Q-4: separate Feature 1 change request (D-4). Tested as current behaviour in AC-31. |
| R-3 | No access control (G-2). | Any caller can close any job. | Acceptable for the training build (A-3); D-2. |
| R-4 | The job list is read without the parts lock (RV-46). A status change and a reservation for the same job are serialised under the parts-service lock (ADR-016, proposed), so that race has a defined outcome (FR-10, G-5). | A server error is still possible when a booking and a status change run at the same moment (G-6). | The reservation race is covered by ADR-016 and FR-10; EC-12 stays untested (G-5). The booking race is accepted as known gap G-6, outside the acceptance criteria. This spec states only observable outcomes (FR-10, FR-12). |

### Open questions

Full wording and the human's answers are in `sdlc-docs/state/workflows/feature-003/planning/requirements-questions.md`. The human replied "accept all suggestions", so option A applies to each. No item remains open. NFR-2 was dropped (RV-12) and A-7 was confirmed by the human (RV-6, RV-10), so neither needs an owner or default.

| ID | Question | Answer (default accepted) | Owner | Status |
|---|---|---|---|---|
| Q-1 | Which problem is reported first when a request has several (FR-9)? | 400 jobId, 400 body, 404, 409; same order as Feature 2 FR-12. A `SCHEDULED` target on a closed job returns 400 (RV-11). | Rajagopal Aeruva | Resolved |
| Q-2 | Does a successful change return 200 or 201 (FR-2)? | 200 OK | Rajagopal Aeruva | Resolved |
| Q-3 | Is the `status` value case-sensitive (FR-6)? | Yes; only upper-case `COMPLETED` or `CANCELLED` | Rajagopal Aeruva | Resolved |
| Q-4 | Does this feature release the calendar slot of a closed job (BUG-004), or is it a known gap with a separate Feature 1 change request (G-4)? | Known gap; separate Feature 1 change request (D-4). A cancelled or completed job keeps blocking its slot after this feature. | Rajagopal Aeruva | Resolved |
| Q-5 | Is the concurrent same-job rule (FR-12) required? | Yes: exactly one 200 and one 409 | Rajagopal Aeruva | Resolved |

### Deferred decisions

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | Release reserved parts when a job is cancelled (F-0193) | Excluded by the intent; touches Feature 2 stock rules and its lock | The next feature after this one | New feature through the feature workflow; it goes through `PartsReservationService` (Feature 2 decision log) |
| D-2 | Access control for the endpoint (F-0172) | Finding is Unknown; no authentication exists | When authentication is planned | New feature or ADR; applies to all job endpoints together |
| D-3 | Frontend actions to complete or cancel a job | Excluded by the intent | After the API is approved | New feature; then walk Feature 2 AC-18 in the UI |
| D-4 | Revise Feature 1 and `booking-conflicts` so only `SCHEDULED` jobs block a slot (BUG-004) | Outside the stated scope; change control needed. Human decided at Q-4. | After this feature is built | Feature 1 change request: new version, change-log row, human re-approval; tests listed in the BUG-004 entry. AC-31 is replaced then. |
| D-5 | Guard the job list against a status change racing a booking (G-6, RV-46). The reservation race is handled by ADR-016 (proposed). | Needs a design decision on locking | When job writes are next changed | ADR on one lock or a thread-safe job list |

## 11. Traceability matrix

| Story | Requirement | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1, FR-2, FR-3, FR-13 | AC-1, AC-15, AC-16, AC-29, AC-30; EC-10, EC-14 | Feature3StatusChangeValidationHttpTest (AC-1, AC-29, AC-30, EC-10, EC-14); Feature3StatusChangeStateHttpTest (AC-15); Feature3CompatibilityHttpTest (AC-16) | pending |
| US-2 | FR-1, FR-2, FR-3, FR-11 | AC-2, AC-11, AC-15; EC-11 | Feature3StatusChangeValidationHttpTest (AC-2); Feature3StatusChangeStateHttpTest (AC-11, AC-15, EC-11) | pending |
| US-3 | FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-12 | AC-3 to AC-10, AC-12, AC-14, AC-17 to AC-26, AC-28; EC-1 to EC-9 | Feature3StatusChangeStateHttpTest (AC-3 to AC-6, AC-14, AC-17, AC-18, EC-7 to EC-9); Feature3StatusChangeValidationHttpTest (AC-7 to AC-10, AC-12, AC-19 to AC-25, AC-28, EC-1 to EC-6); PatchStatusErrorOrderTest (AC-26) | pending |
| US-4 | FR-10 | AC-11, AC-13, AC-16, AC-27; EC-12 | Feature3StatusChangeStateHttpTest (AC-11, AC-13, AC-27); Feature3CompatibilityHttpTest (AC-16); EC-12 not tested (G-5, waived) | pending |
| US-5 | FR-3, FR-8, FR-11, FR-13 | AC-11, AC-15, AC-16, AC-31; EC-11, EC-12, EC-13 | Feature3StatusChangeStateHttpTest (AC-11, AC-15, AC-31, EC-11, EC-13); Feature3CompatibilityHttpTest (AC-16); EC-12 not tested (G-5, waived) | pending |

| NFR | Verified by |
|---|---|
| NFR-1 | AC-3 to AC-10, AC-12, AC-17 to AC-26, AC-28; test F3_NFR_1_ in Feature3StatusChangeValidationHttpTest |
| NFR-3 | AC-11, AC-14; test F3_NFR_3_ in Feature3StatusChangeStateHttpTest |
| NFR-4 | AC-16; test F3_NFR_4_ in Feature3CompatibilityHttpTest |

Every `Must` edge case has a linked AC, except EC-12, which is marked not tested with a reason in section 7.

## 12. Review and approval

| ID | Section/ID | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|
| RV-1 | Q-1 / FR-9 | Confirm the error order 400 jobId, 400 body, 404, 409. | BA-agent | Confirmed by the human (option A, "accept all suggestions"). FR-9 is Confirmed in 0.2. | Resolved |
| RV-2 | Q-2 / FR-2 | Confirm HTTP 200 (not 201) for a successful change. | BA-agent | Confirmed by the human (option A). FR-2 is Confirmed in 0.2. | Resolved |
| RV-3 | Q-3 / FR-6 | Confirm status values are case-sensitive upper case. | BA-agent | Confirmed by the human (option A). FR-6 is Confirmed in 0.2. AC-24 asserts lower case returns 400. | Resolved |
| RV-4 | Q-4 / DEP-1 / G-4 | Decide whether the BUG-004 slot-release revision is part of this feature or a separate Feature 1 change request. | BA-agent | Decided by the human (option A): separate Feature 1 change request (D-4). G-4 stays a known gap. The spec states that a cancelled or completed job keeps blocking its slot after this feature (Out of scope, G-4, FR-13, AC-31). | Resolved |
| RV-5 | Q-5 / FR-12 / NFR-2 | Confirm the concurrent same-job rule, and confirm or drop the 500 ms target in NFR-2 (copied from Feature 2, no business source). | BA-agent | FR-12 and AC-14 confirmed by the human (option A). NFR-2 dropped (see RV-12). | Resolved |
| RV-6 | A-7 / section 1 | Confirm that F-0101, F-0193, F-0172 and baseline approval question 2 are as the intent describes. The BA could not open the discovery files. | BA-agent | A-7 confirmed by the human in the reply "accept all suggestions" (recorded by the BA agent on the human's instruction, not confirmed by an agent). A-7 and the section 1 source note updated. | Resolved |
| RV-7 | AC-13 / FR-10 | Major (reviewer-agent, requirements). AC-13 requires the 409 message to name the status `COMPLETED` or `CANCELLED`, but FR-10 only requires 409 with an `ApiError`, and Feature 2 FR-11 and AC-13 also require only 409 with an `ApiError` (Feature 2 AC-14 says "stating the job status problem", not the status name). The AC adds an obligation the FR lacks and may require changing Feature 2's message, which conflicts with FR-13, NFR-4 and "Feature 3 must not change" in DEP-4. Either state the message content in FR-10 after confirming the current Feature 2 message, or relax AC-13 to status plus `ApiError`. | reviewer-agent (requirements) | Relaxed, as accepted by the human. FR-10 and the reservation criteria (AC-13, AC-27) assert HTTP 409 with an `ApiError` only; the message need not name the status. DEP-4 notes that Feature 2's code words it "Job N is STATUS and cannot take reservations" but its spec does not require that. | Resolved |
| RV-8 | FR-10 / G-5 / R-4 | Major (reviewer-agent, requirements). FR-10 says reservations are rejected "after a job's status has changed", yet G-5 allows a reservation to be granted for a job that is being cancelled, and R-4 allows a server error when a booking and a status change coincide. The api-error-contract requires an `ApiError` for 4xx only, so a 5xx outcome is not covered. State the boundary in FR-10 (for example, a reservation request that starts after the status change response is returned), and say whether a server error in that race is accepted or out of scope. | reviewer-agent (requirements) | Boundary defined in FR-10 and G-5: a reservation that completes before the status change commits is allowed and kept; a request that starts after the status change returns 200 is rejected with 409; a truly simultaneous pair is the known gap G-5. A server error in that race is accepted as part of G-5 and is outside the acceptance criteria (R-4 updated). | Resolved |
| RV-9 | EC-1, EC-10, EC-12, EC-13, EC-14 | Major (reviewer-agent, requirements). The Definition of Done says every `Must` edge case behaves as specified, but these ECs link to ACs that do not exercise them. EC-1 (id 0 or negative gives 404) links to AC-6, which uses only 9999. EC-10 (extra body field ignored) links to AC-1, whose body has no extra field. EC-14 (job past its end time) links to AC-1 and AC-2, which state no dates. EC-13 (closed job still blocks its slot) links to AC-16, which runs existing tests that do not cover it. EC-12 links only to G-5. Add a verifying AC for each, or mark the EC as not tested and say why. | reviewer-agent (requirements) | New criteria added: EC-1 to AC-28, EC-10 to AC-29, EC-14 to AC-30, EC-13 to AC-31. EC-12 is marked not tested in section 7, with the reason (a truly simultaneous pair has no required outcome; both sides of the boundary are tested in AC-11, AC-13 and AC-27). Definition of Done updated. | Resolved |
| RV-10 | Section 10 Open questions / A-7 / NFR-2 / requirements-questions.md | Major (reviewer-agent, requirements). NFR-2 (`Proposed`, no business source) and A-7 (`Proposed`) have no proposed default or owner in the Open questions table, and neither appears in `planning/requirements-questions.md`, which holds only Q-1 to Q-5. RV-5 and RV-6 therefore have no question for the human to answer. Add questions with defaults and an owner, or drop NFR-2. | reviewer-agent (requirements) | NFR-2 dropped (RV-12). A-7 confirmed by the human (RV-6). No item remains open, so no further question, default or owner is needed. | Resolved |
| RV-11 | Q-1 / FR-9 / EC-6 / requirements-questions.md Question 1 | Question (reviewer-agent, requirements). The intent gives "SCHEDULED target gives 400" and "any other current state gives 409" but does not say which wins for a `SCHEDULED` target on a `COMPLETED` or `CANCELLED` job. EC-6 and AC-12 choose 400, but Question 1 never names that case, so the owner may approve without seeing it. Question 1 also lists three tiers (400, 404, 409), whereas FR-9 has four (`jobId` 400, body 400, 404, 409). Decision needed: confirm 400 for that combination, and align the wording of Question 1 with FR-9. | reviewer-agent (requirements) | Confirmed by the human with Q-1 option A: 400 for a `SCHEDULED` target on a closed job, because body validity is checked before job state. Question 1 now lists four steps and names that case. FR-9 states it; the criterion is now AC-25 (AC-12 covers invalid body for an unknown job). | Resolved |
| RV-12 | Intent vs. spec scope: FR-12, AC-14, NFR-2, EC-10, EC-14, G-4, G-5 | Question (reviewer-agent, requirements). The intent lists three out-of-scope gaps (parts release F-0193, access control F-0172, frontend). The spec adds a `Must` concurrency requirement (FR-12, AC-14), a timed NFR (NFR-2), the slot-release gap G-4 and the lock gap G-5. Each is tied to a question or review row, but the owner has not accepted them as scope. Decision needed: confirm these additions are in scope, or remove them. This also bears on RV-4: the Feature 1 decision log (BUG-004, Q-3) says the slot-occupancy revision is due "when a status-changing capability is planned", and this feature meets that condition. Until it is answered, the Feature 1 and `booking-conflicts` revision is neither planned nor refused. | reviewer-agent (requirements) | Accepted by the human: NFR-2 (500 ms) dropped together with its references; FR-12, AC-14, G-4 and G-5 stay. The Feature 1 revision is planned as a separate change request (D-4, RV-4). | Resolved |
| RV-13 | AC-11 | Minor (reviewer-agent, requirements). "K's quantities" is not defined, so the test oracle is open. Give K's reservation lines and expected quantities, as AC-11 does for J. | reviewer-agent (requirements) | AC-11 now defines K: a `SCHEDULED` job with a reservation of 3 of part 2, still 3 of part 2 after the move to `COMPLETED`, with part 2's available quantity equal before and after. | Resolved |
| RV-14 | AC-5, AC-8, AC-12, AC-13 | Minor (reviewer-agent, requirements). Each bundles several scenarios (two states, seven bodies, five precedence cases, two statuses), so "17 of 17 passing" in M-1 can hide a failing sub-case. Name one test per sub-case in section 11, or split the AC. | reviewer-agent (requirements) | Split into single-scenario criteria. AC-1 to AC-17 keep their IDs. The first scenario of each bundle stays in its original ID (AC-5, AC-8, AC-12, AC-13); the rest are AC-18 (CANCELLED to CANCELLED), AC-19 to AC-24 (the other six bodies), AC-25 and AC-26 (precedence cases not already covered by AC-3 and AC-6), AC-27 (reservation after CANCELLED). FR, EC, traceability, NFR-1, the Definition of Done and M-1 (31 of 31) updated. | Resolved |
| RV-15 | FR-7 | Minor (reviewer-agent, requirements). "Range of a 64-bit signed integer" states an implementation type. Say what the caller sees: a `jobId` that is not a whole number, or too large to be a job id, returns 400. | reviewer-agent (requirements) | FR-7 now says "not a whole number that fits the job id type". EC-2 reworded to "too large to be a job id". | Resolved |
| RV-16 | Section 6 intro / AC-9, AC-10, AC-11, AC-28 | Minor (reviewer-agent, requirements, re-review of 0.2). The section 6 intro says "Each criterion below is one scenario with one test", but AC-9 (no body, empty body, malformed body), AC-10 (three job ids), AC-11 (job J and job K) and AC-28 (ids 0 and -1) each still hold several scenarios. This is the problem RV-14 raised, so a failing sub-case can still hide inside M-1 "31 of 31". Either split these, or change the sentence and name one test per sub-case in section 11. | reviewer-agent (requirements) | | Open |
| RV-17 | FR-7 / EC-2 / AC-10 | Minor (reviewer-agent, requirements, re-review of 0.2). After the RV-15 rewording, "too large to be a job id" has no stated boundary. AC-10 tests only a 20-digit value. A value such as 3000000000 is not covered, and a reader cannot tell whether it should give 400 or 404. State the boundary in caller terms, or say that only values with more digits than any supported id are tested. | reviewer-agent (requirements) | | Open |
| RV-18 | FR-4 / FR-9 / EC-7 | Minor (reviewer-agent, requirements, re-review of 0.2). FR-4 says a job that is `COMPLETED` or `CANCELLED` is rejected with 409 "including when the target equals the current status", with no condition on the body. FR-9 and AC-25 say a `SCHEDULED` target on the same job returns 400. FR-9 resolves it by order, but FR-4 read alone contradicts it. Add "for a request with a valid body" to FR-4, or refer to FR-9 in FR-4. | reviewer-agent (requirements) | | Open |
| RV-19 | Section 11 / NFR-3 / AC-14 / Out of scope | Minor (reviewer-agent, requirements, re-review of 0.2). (a) The US-1 traceability row lists FR-13, but FR-13 is assigned to US-5 in section 5. (b) NFR-3 is verified by "a stock-invariant assertion in the concurrency test", but AC-14 states no stock assertion, so the check is not part of any criterion. Add it to AC-14, or verify NFR-3 by AC-11 only. (c) The Out of scope cell ends "(G-4, D-4, decided at Q-4); persistent storage." The item "persistent storage" is detached from the bold sentence and reads as part of it. | reviewer-agent (requirements) | | Open |
| RV-20 | FR-4 / AC-5 / AC-18 | Minor (reviewer-agent, requirements, re-review of 0.2). FR-4 requires the 409 message to name the job and its current status. AC-3 and AC-4 assert that, and AC-17 asserts the new status. AC-5 and AC-18 assert only an `ApiError`, so the same-status case is not checked against FR-4. Add the naming assertion, or limit FR-4 to the cases AC-3 and AC-4 test. | reviewer-agent (requirements) | | Open |

| RV-21 | FR-6 / AC-9 / EC-3 / section 10 | Question Q-D raised against ADR-017 at design review: FR-6 said an unreadable body is rejected with a 400 naming `status`, while AC-9 and the shared 400 mapping give a message that names no field. Also two known gaps to record. | design review (ADR-017) | Decided by the human at design review. FR-6 split: missing, empty or malformed body gives 400 with the shared "Malformed request body" `ApiError` (no field named); a readable body with a bad `status` gives 400 naming `status`. AC-9 and EC-3 aligned. G-6 (status change vs booking, 500, RV-46, D-5) and G-7 (wrong or missing Content-Type gives default 415) added. Re-approval required. | Resolved |
| RV-22 | FR-6 / AC-9 / EC-3 / G-5 / G-7 / R-4 | Design review findings ADR-017 DR-8 and DR-9, and ADR-016 DR-7. | design review (ADR-017, ADR-016) | Decided by the human. (1) FR-6, AC-9 and EC-3: a body that is `null` or readable JSON but not an object (`[]`, `"x"`, `5`) is treated as malformed: 400 with the shared "Malformed request body" `ApiError`, no field named; only a JSON object body is checked for `status`. No new AC; the cases are added to AC-9, so counts stay at 31 AC. (2) G-7 reworded to a request with a body and a wrong or missing Content-Type; a request with no body gets 400 per AC-9. (3) G-5, R-4, FR-10, EC-12, D-5 and DEP-6 aligned with G-6 and ADR-016 (proposed): status change and reservation are serialised under the parts-service lock, so the race has a defined outcome; G-5 remains only because EC-12 is not tested; the unguarded job list with bookings is G-6. Re-approval required. | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | Rajagopal | Approved (1.1) | 2026-12-10 |
| Reviewer | | | |

## 13. Change log

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | 2026-12-10 | BA-agent | First draft from the intent. Status `In Review`. Five questions open (Q-1 to Q-5), six review rows open. Lint was run by the orchestrator on 0.1: OK, 13 FR, 17 AC. |
| 0.2 | 2026-12-10 | BA-agent | Revision from the human's reply "accept all suggestions" (recorded by the BA agent on the human's instruction). Q-1 to Q-5 resolved with option A; FR-2, FR-6, FR-9 and FR-12 now Confirmed. FR-9 and Question 1 name the `SCHEDULED` target on a closed job (400). FR-7 drops the integer width. FR-10 softened (409 with `ApiError`, message not specified) and given a race boundary; G-5 and R-4 aligned. FR-13 and G-4 state that a closed job keeps blocking its slot. NFR-2 dropped. A-7 confirmed by the human. AC-11 defines K. Bundled criteria split; AC-1 to AC-17 keep their IDs and AC-18 to AC-31 are added (AC-28 to AC-31 cover EC-1, EC-10, EC-14 and EC-13; EC-12 marked not tested). Traceability, Definition of Done and M-1 (31 of 31) updated. RV-1 to RV-15 resolved. Status stays `In Review`; sign-off table blank. Lint must be re-run on 0.2 by the orchestrator (not run by the BA). |
| 0.2 | 2026-12-10 | Orchestrator | Approval recorded, no content change. Human (Rajagopal Aeruva) approved the requirements stage (`state approve`); Status set to `Approved` by the orchestrator on the human's instruction; Product owner sign-off recorded by the human in section 12. Reviewer sign-off row left blank. Lint re-run by the orchestrator on 0.2: OK, 13 FR, 31 AC. |
| 1.0 | 2026-12-10 | BA-agent | Change request on the approved spec, decided by the human at design review (Q-D, ADR-017). FR-6 clarified: a missing, empty or malformed body gets 400 with the shared "Malformed request body" `ApiError` (no field named); a readable body with a missing, null, non-text, invalid or `SCHEDULED` `status` gets 400 naming `status`. AC-9 and EC-3 aligned. Known gaps G-6 (status change racing a booking can give 500; RV-46; D-5) and G-7 (wrong or missing Content-Type gives default 415, not `ApiError`) added. RV-21 added. All other IDs unchanged. Status set to `In Review`. **Re-approval required:** the Product owner row in section 12 records approval of 0.2 only and is left as it was; the human must re-approve 1.0. Lint not run (BA cannot run scripts); orchestrator to run `lint_spec.py`. |
| 1.1 | 2026-12-10 | BA-agent | Change within the unapproved 1.0 revision, decided by the human at design review (ADR-017 DR-8, DR-9; ADR-016 DR-7). FR-6, AC-9 and EC-3: a `null` body or readable JSON that is not an object (`[]`, `"x"`, `5`) gets 400 with the shared "Malformed request body" `ApiError`, no field named; only a JSON object body is checked for `status`. No new AC (31 AC; Definition of Done, traceability and M-1 unchanged). G-7 reworded (body present with wrong or missing Content-Type gets 415; no body gets 400 per AC-9). G-5, R-4, FR-10, EC-12, D-5 and DEP-6 aligned with G-6 and ADR-016 (proposed). RV-22 added. Status stays `In Review`; sign-off table untouched. Lint not run; orchestrator to run `lint_spec.py`. |
| 1.1 | 2026-12-10 | Orchestrator | Approval recorded, no content change. Human (Rajagopal Aeruva) re-approved spec 1.1 at design review: Status set to `Approved` and Product owner sign-off "Approved (1.1)" recorded by the human in section 12. Reviewer sign-off row left blank. Lint re-run by the orchestrator on 1.1: OK, 13 FR, 31 AC. |

## 14. Test evidence

Recorded by the Tester agent in task T-7. Not approved. The human approves it at the test gate.

| Field | Content |
|---|---|
| Command | From `backend/`: `mvn -B test-compile` (BUILD SUCCESS), then `mvn -B test` (full suite). From the repo root: `python ai-sdlc/scripts/pipeline.py traceability --feature 3 --waive EC-12` and `git diff --name-only --diff-filter=MDRT 81a1d1e -- backend/src/test` |
| Code state | Commit 81a1d1e plus the uncommitted working tree (the Feature 3 code and tests are not committed) |
| Totals | Run 286, failed 0, errors 0, skipped 0. BUILD SUCCESS. 25 test files scanned |
| Traceability | `Spec: spec.md. IDs: 45. With a tagged test: 44. Test files scanned: 25. WAIVED: EC-12. TRACEABILITY OK.` |
| Existing tests unchanged (AC-16, M-2) | The `git diff` command printed nothing. The 13 Feature 1 and Feature 2 classes ran and passed, including `BookingOverlapRegressionTest` (14 run), `Feature2PartsHttpPart1Test` (72, holds `F2_AC_13`), `PartsReservationAtomicityHttpTest` (13, holds `F2_EC_7`) and `PartsReservationServiceTest` (26, holds `F2U_AC_13`) |

**Per ID.** No test failed, so each ID below passes.

| IDs | Result | Test class |
|---|---|---|
| AC-1, AC-2, AC-7 to AC-10, AC-12, AC-19 to AC-25, AC-28 to AC-30; EC-1 to EC-6, EC-10, EC-14; NFR-1 | Pass | `Feature3StatusChangeValidationHttpTest` (41 run) |
| AC-3 to AC-6, AC-11, AC-13 to AC-15, AC-17, AC-18, AC-27, AC-31; EC-7 to EC-9, EC-11, EC-13; NFR-3 | Pass | `Feature3StatusChangeStateHttpTest` (22 run); AC-14 is a race of 20 jobs (M-4) |
| AC-26 | Pass | `PatchStatusErrorOrderTest` (2 run) |
| AC-16 (a reservation for a job created as COMPLETED and for one created as CANCELLED gives 409 with an `ApiError`; stock and reservations unchanged); NFR-4 (Feature 1 `POST /api/jobs` and `GET /api/technicians/{id}/jobs` keep status codes and field names) | Pass | `Feature3CompatibilityHttpTest` (3 run, written by the Tester in T-6) |
| ADR-016 Confirmation | Pass | `ReserveReadsStatusUnderLockTest`, `JobStatusVolatileTest`, `StatusChangeAndReserveSerialisedTest` (1 run each) |
| ADR-017 Confirmation | Pass | `Adr017JacksonPremiseTest` (7), `PatchStatusErrorOrderTest` (2), `WrongContentTypeIsKnownGapTest` (1) |
| EC-12 | Not tested, waived (G-5) | The spec marks it not tested |

**T-v3 observation (G-7).** An empty body with `application/x-www-form-urlencoded` gave 415 in the earlier MockMvc probe and again on the live server (row 9 below). A form-encoded body `status=COMPLETED` also gave 415 (row 8). Under RV-9 this is part of known gap G-7. It goes to the human at the gate.

**Live check.** Port 8089, started from `backend/` with `mvn.cmd -q spring-boot:run`. The server answered `GET /api/technicians` with 200 before the requests. Error bodies were read with `curl.exe`; rows 9 and 11c took their status from `Invoke-WebRequest` or `curl.exe` as noted.

| # | Request | Status | Body (shortened) | Expected |
|---|---|---|---|---|
| 1 | PATCH /api/jobs/1/status `{"status":"COMPLETED"}` | 200 | job 1, `"status":"COMPLETED"` | match |
| 2 | Same request again | 409 | `Job 1 is COMPLETED and its status cannot be changed` | match |
| 3 | PATCH /api/jobs/9999/status | 404 | `Job 9999 not found` | match |
| 4 | PATCH /api/jobs/abc/status | 400 | `Invalid value for parameter 'jobId'` | match |
| 5 | PATCH /api/jobs/2/status `{"status":"DONE"}` | 400 | `status must be COMPLETED or CANCELLED` | match |
| 6 | PATCH /api/jobs/2/status `{"status":` | 400 | `Malformed request body` | match |
| 7 | PATCH /api/jobs/2/status, no body, no Content-Type | 400 | `Malformed request body` | match |
| 8 | PATCH /api/jobs/2/status, body `status=COMPLETED`, form Content-Type | 415 | Spring default error body, not an `ApiError` | match (G-7) |
| 9 | PATCH /api/jobs/2/status, empty body, form Content-Type | 415 | not captured | observed (T-v3) |
| 10 | POST /api/jobs/1/reservations, one valid line | 409 | `Job 1 is COMPLETED and cannot take reservations` | match |
| 11a | GET /api/technicians/2/jobs | 200 | job 3, 10:00 to 12:00 today | n/a |
| 11b | PATCH /api/jobs/3/status `{"status":"CANCELLED"}` | 200 | job 3, `CANCELLED` | match |
| 11c | POST /api/jobs, technician 2, job 3's exact interval, customer `Live check` | 409 | `Booking conflicts with an existing job for technician Priya Nair, including the 45-minute travel buffer` | match (G-4) |

Server stopped: yes. The Maven process (PID 53076) was stopped with `taskkill /T /F`. The listening JVM (PID 37720) had already exited with it. Afterwards nothing on port 8089 was in the Listen state; only closing TimeWait entries remained.

**Not verified.**
- EC-12: not tested by the spec's decision (G-5); waived in traceability.
- Frontend: not touched, so no UI criteria and no `npm` step (G-3).
- Plan section 4 rows T-v6 (RI-1 to RI-4 source reads) and the T-8 item (g) belong to the Reviewer and were not run here.
- Known gaps G-1, G-4, G-6 and G-7 are not built. G-4 and G-7 are observed as current behaviour (AC-31; live rows 8, 9 and 11c).
- Live row 9's response body was not captured.

**Recommendation on Status.** Every `Must` AC (1 to 31) and every `Must` edge case except the waived EC-12 passes, and nothing required is unverified. The Tester recommends the human approve this evidence and the G-7 observation, then set `Verified`. The Tester has not changed the Status.

**Human sign-off.** Test evidence approved and Status set to Verified by Rajagopal Aeruva, 2026-12-10. EC-12 waiver accepted (not tested by the spec's decision, G-5). G-7 observation accepted (415 for a form-encoded or empty form-typed body).

## Artifacts this feature touches

To be filled in later by the Developer and Tester agents.
