# Requirements questions — Feature 3, Job status change

Workflow: `feature-003`. Spec: `sdlc-docs/state/workflows/feature-003/spec.md` (status `In Review`, v0.2).

All five questions are answered. The human replied "accept all suggestions", so the recommended option (A) applies to every question. The answers were recorded by the BA agent on the human's instruction. Answers are not an approval of the spec: the sign-off table in the spec stays blank.

## Question 1
A request can have more than one problem (for example an invalid body for a job that does not exist, or a non-SCHEDULED job with a bad status value). Which problem is reported first? (Spec: FR-9, AC-12, AC-25, AC-26, Q-1.)

The order has four steps: invalid `jobId` (400), invalid body (400), unknown job (404), job not SCHEDULED (409). One case needs stating: a request with the target `SCHEDULED` for a job that is already COMPLETED or CANCELLED returns 400, not 409, because the body is checked before the job's state (RV-11).

A) Invalid jobId 400, invalid body 400, unknown job 404, job not SCHEDULED 409. Recommended. Matches the order Feature 2 fixed in its FR-12, so the two endpoints behave alike. A `SCHEDULED` target on a closed job returns 400.
B) Unknown job (404) first, then invalid request (400), then job not SCHEDULED (409). A client learns the job does not exist before it learns the body is wrong.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (human reply "accept all suggestions"). FR-9 is Confirmed.

## Question 2
Which HTTP status does a successful status change return? The intent says only "the updated job". (Spec: FR-2, AC-1, AC-2, Q-2.)

A) 200 OK with the updated job. Recommended. The request changes an existing job and creates nothing.
B) 201 Created with the updated job. Mirrors `POST /api/jobs` and the reservation endpoint, but no new resource is created.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (human reply "accept all suggestions"). FR-2 is Confirmed.

## Question 3
How exactly must the `status` value be written? (Spec: FR-6, AC-24, EC-4, Q-3.)

A) Exactly `COMPLETED` or `CANCELLED` in upper case. Any other spelling, such as `completed` or `Completed`, returns 400. Recommended. It is the stored enum name and avoids a second accepted spelling.
B) Case-insensitive: `completed` and `Cancelled` are accepted.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (human reply "accept all suggestions"). FR-6 is Confirmed.

## Question 4
Feature 1's decision log (BUG-004, "only SCHEDULED jobs occupy a technician's calendar slot") says the Feature 1 spec and the `booking-conflicts` rule are revised under change control when a status-changing capability is planned. This feature is that capability. Today a CANCELLED or COMPLETED job still blocks new bookings for its slot. What does this feature do about it? (Spec: DEP-1, G-4, D-4, AC-31, Q-4.)

A) Leave the booking behaviour unchanged here and record it as a known gap. Raise a separate Feature 1 change request (new version, human re-approval) for BUG-004. Recommended. It keeps this feature to the scope you gave. The effect: after this feature ships, a cancelled or completed job still blocks its slot until that change request is built.
B) Add the slot release to this feature: a CANCELLED or COMPLETED job stops blocking bookings, and the Feature 1 spec and `booking-conflicts` rule are revised in the same change. The effect: the scope grows to touch Feature 1's booking rules and its tests.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (human reply "accept all suggestions"). G-4 stays a known gap and D-4 stays a separate Feature 1 change request. The spec states that a cancelled or completed job keeps blocking its calendar slot after this feature.

## Question 5
Two status-change requests for the same SCHEDULED job arrive at the same moment (for example one COMPLETED and one CANCELLED). Which behaviour does the spec require? (Spec: FR-12, AC-14, EC-9, Q-5.)

A) Exactly one request succeeds with 200 and the other gets 409; the job ends in the status of the successful request. Recommended. It follows from "SCHEDULED to COMPLETED or CANCELLED only" and is testable with a concurrent test.
B) Not specified in this build. Concurrent use is listed as a known gap. The risk: a job could appear to be moved twice.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (human reply "accept all suggestions"). FR-12 is Confirmed.

## Review rows settled by the same reply

| Row | Decision recorded |
|---|---|
| RV-12 | Drop NFR-2 (500 ms target). Keep G-5. FR-12, AC-14, G-4 and G-5 stay in scope. |
| RV-7 | AC-13 and FR-10 assert HTTP 409 with an `ApiError` only; the message need not name the status. |
| RV-8 | Race boundary: a reservation that completes before the status change commits is allowed and kept. A reservation request that starts after the status change returns 200 is rejected with 409. A truly simultaneous pair is a known gap (G-5). |
| RV-9 | Every Must edge case has a linked AC, or is marked not tested with a reason. |
| RV-10, A-7, RV-6 | A-7 is confirmed by the human in this reply. No open item remains. |
| RV-13, RV-14, RV-15 | AC-11 defines K; bundled ACs are split; FR-7 no longer names an integer width. |
