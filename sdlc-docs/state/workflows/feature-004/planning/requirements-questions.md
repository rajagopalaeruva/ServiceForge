# Requirements questions: feature-004 (SLA tracking for jobs)

Intent analysis: new feature, multiple components (backend model, booking, status change, read endpoints, React calendar and form), moderate complexity, clarity: mostly clear. The questions below are gaps in the pasted text. Recommended answer is the first option in each. Fill the letter after each `[Answer]:` and tell me when done.

## Question 1
What does an explicit `"priority": null` (key present, value null) do on POST /api/jobs? (Missing key gives P3 per the spec. Any other bad value gives 400.)

A) 400, same message as any invalid value (recommended: same rule as ADR-017 for `status`)
B) Treated like a missing key, job is P3
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 2
Which priority texts are valid? The spec says "P1, P2 or P3".

A) Exactly upper-case P1, P2, P3; "p1", " P1", numbers, arrays and empty text give 400 (recommended)
B) Case-insensitive; "p1" is accepted and stored as P1
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 3
For a job created on a weekend (P3) or outside business hours (P2), the due time counts from the next opening. What is the "SLA window" used for the AT_RISK 25 percent rule?

A) slaDueAt minus createdAt (the booking time), as section 2 says the clock starts at booking (recommended)
B) slaDueAt minus the first opening (for example Monday 09:00)
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 4
Boundaries of the five states. Proposed: AT_RISK when time left is strictly less than 25 percent of the window (exactly 25 percent is ON_TRACK); a SCHEDULED job with now equal to slaDueAt is AT_RISK, not BREACHED (BREACHED only when now is after slaDueAt); a job closed exactly at slaDueAt is MET.

A) Accept these boundaries (recommended)
B) Exactly 25 percent left is AT_RISK
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 5
closedAt and CANCELLED jobs. The spec stores the closing time "when the status changes".

A) closedAt is set for both COMPLETED and CANCELLED; slaState of a CANCELLED job is NOT_APPLICABLE regardless (recommended)
B) closedAt is set only for COMPLETED
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 6
Mock-data jobs that are already COMPLETED or CANCELLED have no real closing time. What is their closedAt?

A) Their endTime (recommended; keeps the data valid and the state computable)
B) No closedAt; a COMPLETED mock job gets slaState MET
C) No closedAt; a COMPLETED mock job gets NOT_APPLICABLE
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 7
The status-change endpoint (PATCH /api/jobs/{jobId}/status, Feature 3) also returns a job. Section 5 lists only the booking response and GET /api/technicians/{id}/jobs.

A) The PATCH response carries the same new fields (priority, createdAt, slaDueAt, slaState, closedAt), since it returns the same job (recommended)
B) The PATCH response is unchanged
X) Other (please describe after [Answer]: tag below)

[Answer]: A
## Question 8
Format of the due time shown in the calendar (hover or job details) and of the badge text.

A) Local date and time as "YYYY-MM-DD HH:mm"; badge text is the state word (for example "AT_RISK") plus a symbol, so colour is not the only cue (recommended)
B) Use the format the calendar already uses for job times; badge as in A
X) Other (please describe after [Answer]: tag below)

[Answer]: A

