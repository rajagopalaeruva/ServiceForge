# Feature 1 — Technician Availability Calendar

| Field | Value |
|---|---|
| **Status** | Pre-baked — already built through the pipeline described in `pipeline/orchestration.md`; this is the worked reference, not something you build |
| **One-line intent** | Let a technician's job commitments be scheduled and checked for conflicts |
| **Depends on** | None — this is the root of the feature chain |
| **In scope** | Booking a technician to a job slot; listing a technician's jobs; rejecting bookings that overlap an existing one for the same technician |
| **Out of scope** | Parts, inventory, or stock of any kind — that starts with Feature 2 |
| **Definition of Done** | A technician can be booked for a job; a technician's jobs can be listed; overlapping bookings for the same technician are rejected with a clear conflict error |

## Requirement: valid job time range (added v1.1, change request from BUG-002; F1-TR-5 added v1.2)

Source: requirement confirmed by the human (Rajagopal Aeruva) on 2026-12-08 in [BUG-002](../bugs/bug-002-job-time-range-validation.md). It makes explicit the rule that was implicit in "Booking a technician to a job slot".

| ID | Requirement | Acceptance criterion (pass/fail) |
|---|---|---|
| F1-TR-1 | A job slot must have positive duration: `endTime` must be strictly after `startTime`. | `endTime` one minute after `startTime`, no conflict: `POST /api/jobs` returns 201 and the job is saved (BUG-002 AC-3). |
| F1-TR-2 | A request whose `endTime` is before `startTime` is rejected with HTTP 400 and an `ApiError` body whose `message` names the time range. Nothing is saved. | `endTime` before `startTime`: 400, `ApiError`, job count unchanged (BUG-002 AC-1). |
| F1-TR-3 | A request whose `endTime` equals `startTime` is rejected the same way (400, `ApiError`, nothing saved). | `endTime` equal to `startTime`: 400, `ApiError`, job count unchanged (BUG-002 AC-2). |
| F1-TR-4 | A slot that crosses midnight is valid when `endTime` is after `startTime`. | 23:30 to 00:30 next day: 201, job saved (BUG-002 AC-4). |
| F1-TR-5 | Error precedence (clarification, added v1.2, from RV-2): when a `POST /api/jobs` request has more than one problem, the first failing check in this order decides the response: (1) unknown technician, 404; (2) invalid time range (`endTime` not after `startTime`), 400; (3) overlap with an existing booking, 409. Whichever error is returned, nothing is saved. | Unknown technician and `endTime` before `startTime`: 404, not 400, job count unchanged. Known technician, invalid time range and an overlap with an existing job: 400, not 409, job count unchanged. Valid time range that overlaps: 409 as before (BUG-001). |

Boundaries and constraints:
- The 400 body follows the shared contract in `pipeline/rules/api-error-contract.md` (BUG-003).
- The overlap and 45-minute travel-buffer rules (BUG-001, `pipeline/rules/booking-conflicts.md`) are unchanged; BUG-002 AC-5 requires the existing overlap tests to pass unchanged.
- Out of scope: minimum or maximum duration, past-date rules, job status policy (BUG-004), concurrency.

## Review log (this amendment)

| ID | Item | Raised by | Status |
|---|---|---|---|
| RV-1 | Human to approve the v1.1 amendment (F1-TR-1 to F1-TR-4) under change control. | BA-agent | Resolved: approved by Rajagopal Aeruva on 2026-12-08 (chat: "yes RV-1 and RV-2") |
| RV-2 | Q-1: when a request has an invalid time range and also an unknown technician (404) or an overlap (409), which error is returned? Proposed default: 404, then 400, then 409. | BA-agent | Resolved: default accepted by Rajagopal Aeruva on 2026-12-08 (same chat message); now requirement F1-TR-5 (v1.2) |

Sign-off:

| Reviewer | Decision | Date | Scope |
|---|---|---|---|
| Rajagopal Aeruva | Approved (RV-1); accepted (RV-2) | 2026-12-08 | v1.1 amendment F1-TR-1 to F1-TR-4 and the error precedence in F1-TR-5, recorded as v1.2. Source: chat, "yes RV-1 and RV-2". |

Note: this records approval of the specification amendment only. It is not implementation or verification approval. F1-TR-5 (precedence) has no test in the BUG-002 record; the Tester must confirm whether existing tests cover it.

## Change log

| Version | Date | Change | Author | Approval |
|---|---|---|---|---|
| 1.0 | — | Original short-format spec (grandfathered, no version recorded) | — | — |
| 1.1 | 2026-12-08 | Added F1-TR-1 to F1-TR-4 (valid job time range) per the human-confirmed requirement in BUG-002; added review log and this change log. | BA-agent | Approved by Rajagopal Aeruva, 2026-12-08 (RV-1) |
| 1.2 | 2026-12-08 | Added F1-TR-5 (error precedence 404, then 400, then 409) resolving RV-2; resolved RV-1 and RV-2; completed sign-off; linked the BUG-002 fix in Known issue. | BA-agent | Approved by Rajagopal Aeruva, 2026-12-08 (RV-1, RV-2; chat: "yes RV-1 and RV-2") |

## What's implemented

- `GET /api/technicians` — list all technicians (mock, seeded at startup)
- `GET /api/technicians/{id}/jobs` — a technician's booked jobs
- `POST /api/jobs` — book a new job for a technician

## Known issue

The original boilerplate intentionally shipped with an equality-only start-time check that did not satisfy the overlap-rejection Definition of Done. That defect was the first agent-native training exercise. Its fix preserves the travel-buffer policy in `pipeline/decisions/feature-1-decisions.md`.

Related defect: [BUG-002](../bugs/bug-002-job-time-range-validation.md) (job accepted with end time at or before start time). Fixed 2026-12-08 by validating the time range in the service and returning 400 with `ApiError` through the shared handling from BUG-003 (Option B); Tester-verified per the bug record, which holds the pre-fix failure and post-fix passing evidence (`JobTimeRangeRegressionTest`). Its requirement is recorded in "Requirement: valid job time range" above (F1-TR-1 to F1-TR-5, v1.2, approved 2026-12-08).

Related defect: [BUG-003](../bugs/bug-003-validation-error-contract.md) (request validation, malformed-body and bad-path-value errors returned Spring's default 400 body instead of `ApiError`), fixed and closed 2026-11-17 by a shared handler. The rule is in `pipeline/rules/api-error-contract.md`.

Resolved and verified on 2026-11-11 as [BUG-001 - Booking overlap detection](../bugs/bug-001-booking-overlap.md). Jobs now reserve `[start, end + 45 minutes)`; exactly 45 minutes between jobs is allowed. The linked record preserves pre-fix failure evidence and passing regression results.

## Artifacts this feature touches

- `backend/.../service/TechnicianAvailabilityService.java`
- `backend/.../controller/TechnicianController.java`, `JobController.java`
- `backend/.../model/Technician.java`, `Job.java`, `JobStatus.java`
- `backend/.../data/MockDataStore.java`
- `pipeline/bugs/bug-001-booking-overlap.md`
- `pipeline/rules/booking-conflicts.md`
- `backend/src/test/java/com/serviceforge/controller/BookingOverlapRegressionTest.java`
- `backend/src/test/java/com/serviceforge/service/TechnicianAvailabilityServiceTest.java`
