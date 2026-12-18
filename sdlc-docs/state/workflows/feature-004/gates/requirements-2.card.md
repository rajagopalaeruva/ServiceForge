GATE CARD  feature-004  stage requirements  attempt 1  version v2 (fefb0d66)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 8 resolved (not listed)
Changed since last gate (v1): spec.md +28 -21
    --- v1/spec.md
    +++ now/spec.md
    @@ -8,5 +8,5 @@
     | **Depends on** | Feature 1 job model (`Job`, `JobStatus`, booking `POST /api/jobs`, `GET /api/technicians/{id}/jobs`); Feature 3 `PATCH /api/jobs/{jobId}/status` and its rules (`sdlc-docs/state/workflows/feature-003/spec.md`, ADR-016 status change under the existing service lock, ADR-017 hand validation that names the field); ADR-004 (every 400 is an `ApiError`, mapped in one place); `sdlc-docs/knowledge/development/api-error-contract.md`. See section 3. |
    -| **In scope** | Optional `priority` (P1, P2, P3) on booking, default P3, fixed after booking. `createdAt` (booking time from an injectable clock). `slaDueAt` for each priority (P1 around the clock, P2 business hours, P3 business days). `slaState` (MET, BREACHED, AT_RISK, ON_TRACK, NOT_APPLICABLE) computed when the job is read. `closedAt` stored when a job is closed. The new fields in the booking response, the technician job listing and the status-change response. Mock jobs get `priority` P3 and `createdAt`. Calendar badge, due time, and a priority select in the booking form. Backend and frontend tests. |
    +| **In scope** | Optional `priority` (P1, P2, P3) on booking, default P3, fixed after booking. `createdAt` (booking time, from a time source that tests can fix). `slaDueAt` for each priority (P1 around the clock, P2 business hours, P3 business days). `slaState` (MET, BREACHED, AT_RISK, ON_TRACK, NOT_APPLICABLE) computed when the job is read. `closedAt` stored when a job is closed. The new fields in the booking response, the technician job listing and the status-change response. Mock jobs get `priority` P3 and `createdAt`. Calendar badge, due time, and a priority select in the booking form. Backend and frontend tests. |
     | **Out of scope** | **SLA reports and notifications** (the next obvious feature). Also out: holidays, time zones, pausing or stopping the clock, changing the priority after booking, a new page, persistence beyond the in-memory data, changing the Feature 3 status rules. |
    -| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-32) passes by automated test; every `Must` edge case behaves as specified; the Feature 1, 2 and 3 backend and frontend test suites pass unchanged except the Feature 3 assertions that name the exact response body, which are updated for the new fields (AC-28); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |
    +| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-32) passes by automated test; every `Must` edge case behaves as specified; the Feature 1, 2 and 3 backend and frontend test suites pass unchanged except an assertion that compares the whole job body of a booking, listing or status-change response, which is updated for the new fields (AC-28); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |
     
    @@ -26,3 +26,3 @@
     | Closed job | A job whose status is `COMPLETED` or `CANCELLED`. |
    -| Now | The time given by the injectable clock when a job is read. |
    +| Now | The server time, from the same fixable time source, when a job is read. |
     
    @@ -34,3 +34,3 @@
     | A-4 | Boundaries: exactly 25 percent left is ON_TRACK; `now` equal to `slaDueAt` for a `SCHEDULED` job is AT_RISK; a job closed exactly at `slaDueAt` is MET (Q-4). | Confirmed |
    -| A-5 | A 400 for an invalid `priority` is reported like any other body validation failure: before a 404 or 409, and no job is created. When another body field is also invalid, the existing field error is reported first (AC-31). | Proposed (RV-1) |
    +| A-5 | A 400 for an invalid `priority` is reported like any other body validation failure: before a 404 or 409, and no job is created. When another body field is also invalid, the existing field error is reported first (AC-31). | Confirmed (owner, RV-1) |
     
    @@ -59,5 +59,5 @@
     | FR-1 | The system shall accept an optional `priority` on `POST /api/jobs` with the text `P1`, `P2` or `P3`, store it with the job, and use `P3` when the key is missing. | US-1 | Must | Confirmed |
    -| FR-2 | The system shall reject any other `priority` value (including `null`, wrong case, non-text, empty text) with HTTP 400 and an `ApiError` whose message names the field `priority` and does not repeat the value; no job is created. | US-1 | Must | Confirmed |
    +| FR-2 | The system shall reject any other `priority` value (including `null`, wrong case, non-text, empty text) with HTTP 400 and an `ApiError` whose message is exactly `priority must be P1, P2 or P3` (it names the field and never repeats the sent value); no job is created. | US-1 | Must | Confirmed |
     | FR-3 | The system shall keep a job's priority unchanged after booking: no endpoint changes it, and a `priority` field in a status-change body is ignored. | US-1 | Must | Confirmed |
    -| FR-4 | The system shall set `createdAt` to the booking time taken from the injectable clock, independent of the job's `startTime`. | US-2 | Must | Confirmed |
    +| FR-4 | The system shall set `createdAt` to the booking time taken from a time source that tests can fix, independent of the job's `startTime`. | US-2 | Must | Confirmed |
     | FR-5 | The system shall compute `slaDueAt` for P1 as `createdAt` plus 4 hours, around the clock. | US-2 | Must | Confirmed |
    @@ -66,3 +66,3 @@
     | FR-8 | The system shall give each job a `slaState`: `MET` (COMPLETED and `closedAt` at or before `slaDueAt`); `BREACHED` (COMPLETED after `slaDueAt`, or SCHEDULED and now after `slaDueAt`); `AT_RISK` (SCHEDULED, not breached, and less than 25 percent of the SLA window is left); `ON_TRACK` (SCHEDULED and not AT_RISK); `NOT_APPLICABLE` (CANCELLED). | US-3 | Must | Confirmed |
    ... full diff: gates/requirements-2.diff
Waivers needing owner sign-off: none
