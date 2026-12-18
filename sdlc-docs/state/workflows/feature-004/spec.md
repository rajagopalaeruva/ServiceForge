# Feature 4 — SLA tracking for jobs

| Field | Value |
|---|---|
| **Status** | Approved |
| **Version** | 1.1 |
| **One-line intent** | Give every job a priority and a resolution due time, and show whether it is on track, in the API and in the technician calendar. |
| **Depends on** | Feature 1 job model (`Job`, `JobStatus`, booking `POST /api/jobs`, `GET /api/technicians/{id}/jobs`); Feature 3 `PATCH /api/jobs/{jobId}/status` and its rules (`sdlc-docs/state/workflows/feature-003/spec.md`, ADR-016 status change under the existing service lock, ADR-017 hand validation that names the field); ADR-004 (every 400 is an `ApiError`, mapped in one place); `sdlc-docs/knowledge/development/api-error-contract.md`. See section 3. |
| **In scope** | Optional `priority` (P1, P2, P3) on booking, default P3, fixed after booking. `createdAt` (booking time, from a time source that tests can fix). `slaDueAt` for each priority (P1 around the clock, P2 business hours, P3 business days). `slaState` (MET, BREACHED, AT_RISK, ON_TRACK, NOT_APPLICABLE) computed when the job is read. `closedAt` stored when a job is closed. The new fields in the booking response, the technician job listing and the status-change response. Mock jobs get `priority` P3 and `createdAt`. Calendar badge, due time, and a priority select in the booking form. Backend and frontend tests. |
| **Out of scope** | **SLA reports and notifications** (the next obvious feature). Also out: holidays, time zones, pausing or stopping the clock, changing the priority after booking, a new page, persistence beyond the in-memory data, changing the Feature 3 status rules. |
| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-33) passes by automated test; every `Must` edge case behaves as specified; the Feature 1, 2 and 3 backend and frontend test suites pass unchanged except an assertion that compares the whole job body of a booking, listing or status-change response, which is updated for the new fields (AC-28); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |

## 1. Business context
Dispatchers book jobs for technicians but cannot see which job must be resolved first, or which job is late. Each job gets a priority and a resolution due time so the dispatcher sees at a glance whether a job is on track, at risk or breached. Personas: dispatcher (books jobs, reads the calendar), technician (reads the calendar). Why now: Features 1 to 3 give a bookable job with a status; this is the first feature that measures time against that status.

Intent analysis: type new feature, scope multiple components (booking, status change, job reads, React calendar and form), complexity moderate, clarity mostly clear. Eight gaps were closed by the owner's answers in `planning/requirements-questions.md` (all option A).

## 2. Glossary, assumptions and constraints
| Term | Meaning |
|---|---|
| Booking time | The server time at which `POST /api/jobs` creates the job. Exposed as `createdAt`. Not the job's `startTime`. |
| Business hours | Monday to Friday, 09:00 to 17:00, server local time. |
| Business day | Monday to Friday. Saturday and Sunday are not business days. |
| Next opening | The next 09:00 on a business day that is at or after the given moment when the moment is outside business hours (a weekday before 09:00 gives 09:00 the same day; at or after 17:00, or on a weekend, gives 09:00 on the next business day). |
| SLA window | `slaDueAt` minus `createdAt`. |
| Closed job | A job whose status is `COMPLETED` or `CANCELLED`. |
| Now | The server time, from the same fixable time source, when a job is read. |

| ID | Assumption | Status |
|---|---|---|
| A-1 | All times are the server's local date and time, as the existing job times are. No holidays, no time zones. Hours are counted on the local clock; the effect of a daylight-saving change is out of scope (D-1). | Confirmed |
| A-2 | `priority` accepts exactly the upper-case text `P1`, `P2`, `P3` (Q-2). `null`, other case, spaces, numbers, arrays, objects and empty text are invalid (Q-1, Q-2). | Confirmed |
| A-3 | The AT_RISK threshold is 50 percent of the SLA window, measured against the window from `createdAt` even when counting starts at a later opening (Q-3). | Confirmed |
| A-4 | Boundaries: exactly 50 percent left is ON_TRACK; `now` equal to `slaDueAt` for a `SCHEDULED` job is AT_RISK; a job closed exactly at `slaDueAt` is MET (Q-4). | Confirmed |
| A-5 | A 400 for an invalid `priority` is reported like any other body validation failure: before a 404 or 409, and no job is created. When another body field is also invalid, the existing field error is reported first (AC-31). | Confirmed (owner, RV-1) |

Constraints (from `AGENTS.md`): in-memory data only, no database, no new dependency; the existing `ApiError` contract; tests must be able to fix the time used for the booking time and for "now", and both use the same time source.

## 3. Dependencies
| ID | Upstream artifact | What this feature relies on | What this feature must not change |
|---|---|---|---|
| DEP-1 | Feature 1 job model and `POST /api/jobs`, `GET /api/technicians/{id}/jobs` | The job fields (`id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`) and the booking and listing contracts | Existing field names, values and status codes; booking conflict and availability rules |
| DEP-2 | Feature 3 spec, `PATCH /api/jobs/{jobId}/status`; ADR-016 | The only writer of a job's status; the move `SCHEDULED` to `COMPLETED` or `CANCELLED`; one winner for concurrent changes | The allowed moves, error order (400, 404, 409), rejection changes nothing, the six existing response fields and their values. **This feature amends Feature 3 FR-2, FR-3 and AC-29 in one way:** the status change also sets `closedAt` and the response adds `priority`, `createdAt`, `slaDueAt`, `slaState` and `closedAt`. No other field changes (owner confirmation: RV-2) |
| DEP-3 | ADR-017 | A body field is checked by hand and the 400 message names the field, not the value | The `status` validation and its messages |
| DEP-4 | ADR-004 and `api-error-contract.md` | Every 400 is an `ApiError` with a `message` | The shared messages (for example "Malformed request body") |

## 4. User stories
| ID | Story | Priority |
|---|---|---|
| US-1 | As a dispatcher I want to give a job a priority when I book it so that urgent jobs are marked urgent. | Must |
| US-2 | As a dispatcher I want each job to carry a resolution due time so that I know when it must be resolved. | Must |
| US-3 | As a dispatcher I want each job to show whether it is on track so that I can act on late or nearly late jobs. | Must |
| US-4 | As a dispatcher or technician I want the calendar to show priority, state and due time so that I see them without another page. | Must |
| US-5 | As a dispatcher I want to choose the priority in the booking form so that I do not need the API. | Must |

## 5. Functional requirements
| ID | Requirement | Source | Priority | Status |
|---|---|---|---|---|
| FR-1 | The system shall accept an optional `priority` on `POST /api/jobs` with the text `P1`, `P2` or `P3`, store it with the job, and use `P3` when the key is missing. | US-1 | Must | Confirmed |
| FR-2 | The system shall reject any other `priority` value (including `null`, wrong case, non-text, empty text) with HTTP 400 and an `ApiError` whose message is exactly `priority must be P1, P2 or P3` (it names the field and never repeats the sent value); no job is created. | US-1 | Must | Confirmed |
| FR-3 | The system shall keep a job's priority unchanged after booking: no endpoint changes it, and a `priority` field in a status-change body is ignored. | US-1 | Must | Confirmed |
| FR-4 | The system shall set `createdAt` to the booking time taken from a time source that tests can fix, independent of the job's `startTime`. | US-2 | Must | Confirmed |
| FR-5 | The system shall compute `slaDueAt` for P1 as `createdAt` plus 4 hours, around the clock. | US-2 | Must | Confirmed |
| FR-6 | The system shall compute `slaDueAt` for P2 as `createdAt` plus 8 business hours: only time from Monday to Friday, 09:00 to 17:00 counts, and a job created outside business hours starts counting at the next opening. | US-2 | Must | Confirmed |
| FR-7 | The system shall compute `slaDueAt` for P3 as 3 business days after `createdAt` at the same time of day, skipping Saturday and Sunday; a job created on a weekend counts from Monday 09:00 (so its due time is Thursday 09:00). | US-2 | Must | Confirmed |
| FR-8 | The system shall give each job a `slaState`: `MET` (COMPLETED and `closedAt` at or before `slaDueAt`); `BREACHED` (COMPLETED after `slaDueAt`, or SCHEDULED and now after `slaDueAt`); `AT_RISK` (SCHEDULED, not breached, and less than 50 percent of the SLA window is left); `ON_TRACK` (SCHEDULED and not AT_RISK); `NOT_APPLICABLE` (CANCELLED). | US-3 | Must | Confirmed |
| FR-9 | The system shall compute `slaState` each time a job is read, from now, `slaDueAt`, `status` and `closedAt`, so the value always reflects the time of reading, whatever was true at the last write. | US-3 | Must | Confirmed |
| FR-10 | The system shall record `closedAt` (clock time) when a job moves to `COMPLETED` or `CANCELLED`, in the same step as the status change; the Feature 3 status rules do not change. A job that is not closed has `closedAt` null. | US-3 | Must | Confirmed |
| FR-11 | The system shall return `priority`, `createdAt`, `slaDueAt`, `slaState` and `closedAt` in the booking response (201), in each job of `GET /api/technicians/{id}/jobs`, and in the status-change response (200). | US-2, US-3 | Must | Confirmed |
| FR-12 | The system shall give every job in the mock data `priority` `P3`, `createdAt` equal to its `startTime` minus one day, and, for a mock job that is already `COMPLETED` or `CANCELLED`, `closedAt` equal to its `endTime`. | US-2 | Must | Confirmed |
| FR-13 | The technician calendar shall show, for each job, its priority and its `slaState` as a badge. | US-4 | Must | Confirmed |
| FR-14 | The technician calendar shall show the job's due time (`slaDueAt`) as the hover text (tooltip) of the job's badge, in local `YYYY-MM-DD HH:mm`. | US-4 | Must | Confirmed |
| FR-15 | The badge for `BREACHED` and for `AT_RISK` shall differ from the others and from each other by text and symbol, not by colour alone. | US-4 | Must | Confirmed |
| FR-16 | The booking form shall have a priority select with `P1`, `P2`, `P3`, `P3` preselected, and shall send the selected value as `priority`. | US-5 | Must | Confirmed |
| FR-17 | The existing fields and status codes of booking, listing and status change shall stay as they are (apart from the Feature 3 amendment in DEP-2); no new page is added. | US-1, US-2, US-3 | Must | Confirmed |

## 6. Acceptance criteria
All dates below are 2026 server local time. `createdAt`, `slaDueAt` and `closedAt` use the same JSON date-time format as the existing `startTime` and `endTime`, with the time truncated to whole seconds; a time written `HH:mm` below means `HH:mm:00`. 2026-12-17 is a Thursday; 2026-12-18 Friday, 12-19 Saturday, 12-20 Sunday, 12-21 Monday.

| ID | Criterion | Verifies | Priority |
|---|---|---|---|
| AC-1 | **Given** a booking body with `"priority": "P1"`, **when** `POST /api/jobs` is sent, **then** the response is 201 and `priority` is `P1`. The same for `P2` and `P3`. | FR-1 | Must |
| AC-2 | **Given** a booking body without `priority`, **when** it is sent, **then** 201 and `priority` is `P3`. | FR-1 | Must |
| AC-3 | **Given** a booking body with `"priority": "P4"`, `"p1"`, `" P1"`, `""`, `null`, `1`, `["P1"]` or `{}`, **when** it is sent, **then** HTTP 400, the body is an `ApiError` whose `message` is exactly `priority must be P1, P2 or P3`, and the technician's job list is unchanged. | FR-2 | Must |
| AC-4 | **Given** a booked job, **when** `PATCH /api/jobs/{id}/status` is sent with `{"status":"COMPLETED","priority":"P1"}`, **then** the response and later reads still show the original `priority`. | FR-3 | Must |
| AC-5 | **Given** the clock fixed at 2026-12-17T10:00 and a job with `startTime` 2026-12-30T09:00, **when** it is booked, **then** `createdAt` is 2026-12-17T10:00:00. | FR-4 | Must |
| AC-6 | **Given** a P1 job created at 2026-12-17T15:30, **then** `slaDueAt` is 2026-12-17T19:30. **Given** a P1 job created Friday 2026-12-18T22:00, **then** `slaDueAt` is Saturday 2026-12-19T02:00. | FR-5 | Must |
| AC-7 | **Given** a P2 job created Thursday 2026-12-17T10:00, **then** `slaDueAt` is Friday 2026-12-18T10:00 (7 hours on Thursday, 1 on Friday). | FR-6 | Must |
| AC-8 | **Given** a P2 job created Friday 2026-12-18T15:00, **then** `slaDueAt` is Monday 2026-12-21T15:00 (2 hours Friday, 6 hours Monday; the weekend does not count). | FR-6 | Must |
| AC-9 | **Given** a P2 job created Saturday 2026-12-19T12:00, **then** `slaDueAt` is Monday 2026-12-21T17:00. **Given** one created Thursday 2026-12-17T08:00, **then** Thursday 2026-12-17T17:00. **Given** one created Thursday 2026-12-17T17:00 or 20:00, **then** Friday 2026-12-18T17:00. | FR-6 | Must |
| AC-10 | **Given** a P3 job created Thursday 2026-12-17T10:00, **then** `slaDueAt` is Tuesday 2026-12-22T10:00. **Given** one created Friday 2026-12-18T14:00, **then** Wednesday 2026-12-23T14:00. | FR-7 | Must |
| AC-11 | **Given** a P3 job created Saturday 2026-12-19T12:00 or Sunday 2026-12-20T12:00, **then** `slaDueAt` is Thursday 2026-12-24T09:00. | FR-7 | Must |
| AC-12 | **Given** a SCHEDULED P1 job created 10:00 with `slaDueAt` 14:00 (window 4 hours), **when** now is 11:59, **then** `slaState` is `ON_TRACK`; at 12:00 (exactly 50 percent left) `ON_TRACK`; at 12:01 `AT_RISK`; at 14:00 `AT_RISK`; at 14:01 `BREACHED`. | FR-8, FR-9 | Must |
| AC-13 | **Given** a P1 job created 10:00 (due 14:00) and completed at 13:00 (or exactly 14:00), **then** `slaState` is `MET`, whatever now is later. | FR-8, FR-10 | Must |
| AC-14 | **Given** the same job completed at 14:01, **then** `slaState` is `BREACHED`, whatever now is later. | FR-8, FR-10 | Must |
| AC-15 | **Given** a SCHEDULED job that is cancelled, **then** `slaState` is `NOT_APPLICABLE` before and after its due time. | FR-8 | Must |
| AC-16 | **Given** a SCHEDULED job read at one clock time and again at a later clock time with no write in between, **then** `slaState` differs as the rules say (for example `ON_TRACK` then `BREACHED`). | FR-9 | Must |
| AC-17 | **Given** a SCHEDULED job, **when** it is moved to `COMPLETED` or `CANCELLED` with the clock at T, **then** the response and later reads show `closedAt` T; a still SCHEDULED job has `closedAt` null. | FR-10 | Must |
| AC-18 | **Given** a status change that is rejected (409 on a closed job, 404, 400), **then** `closedAt` of the job is unchanged. | FR-10 | Must |
| AC-19 | **Given** a successful booking, **then** the 201 body has `priority`, `createdAt`, `slaDueAt`, `slaState`, and `closedAt` null. | FR-11 | Must |
| AC-20 | **Given** booked jobs of several priorities and states, **when** `GET /api/technicians/{id}/jobs` is sent, **then** each job has the five fields with the values the rules give. | FR-11 | Must |
| AC-21 | **Given** a status change returns 200, **then** its body has the five fields, with `closedAt` set. | FR-11, FR-10 | Must |
| AC-22 | **Given** the mock data, **when** all technicians' jobs are read, **then** every job has `priority` `P3`, `createdAt` equal to `startTime` minus one day, and a COMPLETED or CANCELLED job has `closedAt` equal to `endTime`; no job fails to load. | FR-12 | Must |
| AC-23 | **Given** the calendar shows jobs, **then** each job shows its priority text (P1, P2 or P3) and its `slaState` text in a badge. | FR-13 | Must |
| AC-24 | **Given** a job with `slaDueAt` 2026-12-18T10:00, **then** the hover text of the job's badge contains `2026-12-18 10:00`. | FR-14 | Must |
| AC-25 | **Given** one job BREACHED and one AT_RISK, **then** their badges have different visible text and a different symbol from each other and from ON_TRACK, so a reader who sees no colour can tell them apart. | FR-15 | Must |
| AC-26 | **Given** the booking form, **then** it has a priority select with options P1, P2, P3 and P3 selected on first render. | FR-16 | Must |
| AC-27 | **Given** the form with P1 selected and valid fields, **when** it is submitted, **then** the request body contains `"priority":"P1"`. | FR-16 | Must |
| AC-28 | **Given** the Feature 1, 2 and 3 test suites (backend and frontend) as they were before this feature, **then** they pass unchanged, except an assertion that compares the whole job body of a booking, listing or status-change response, which is updated for the five new fields; the six existing fields, their values and all status codes are the same. | FR-17 | Must |
| AC-29 | **Given** an invalid `priority` and an unknown technician id in one booking, **then** the response is 400 (naming `priority`), not 404; with a valid priority and an unknown technician id it is still 404. **Given** an invalid `priority` and a slot that conflicts with an existing job, **then** 400 (naming `priority`), not 409, and no job is created. | FR-2 | Must |
| AC-30 | **Given** a booking whose slot conflicts with an existing job and a valid priority, **then** the Feature 1 conflict response is unchanged (409) and no job is created. | FR-17 | Must |
| AC-31 | **Given** a booking with a blank `customerName` and `"priority": "P4"`, **then** HTTP 400 with the existing `customerName` validation message (not the priority message), and no job is created. | FR-2 | Must |
| AC-33 | **Given** a SCHEDULED P2 job created Friday 2026-12-18T18:00 (counting starts Monday 09:00; `slaDueAt` Monday 2026-12-21T17:00; window about 71 hours), **when** now is Sunday 2026-12-20T05:30, **then** `slaState` is `ON_TRACK` (exactly 50 percent left); at Sunday 05:31 it is `AT_RISK`. | FR-8 | Must |
| AC-32 | **Given** a SCHEDULED job and two status-change requests sent at the same moment with the clock at T, **then** exactly one gets 200 and one gets 409, and the job's `closedAt` is T and its status is the winner's. | FR-10 | Must |

## 7. Edge cases and error handling
| ID | Scenario | Expected outcome | Verifies |
|---|---|---|---|
| EC-1 | P2 created exactly at 09:00 or exactly at 17:00 on a weekday | 09:00 counts from 09:00 (due 17:00 same day); 17:00 counts from next opening | AC-9 |
| EC-2 | P2 created on a Friday after 17:00 | Counting starts Monday 09:00; due Monday 17:00 | AC-9 |
| EC-3 | P3 created on a Friday | Due on the Wednesday at the same time | AC-10 |
| EC-4 | P3 created on a Saturday or a Sunday | Due Thursday 09:00 | AC-11 |
| EC-5 | P1 due time crosses midnight or a weekend | The 4 hours count around the clock, no skipping | AC-6 |
| EC-6 | `priority` is `null`, other case, padded, number, array or object | 400 naming `priority`, no echo of the value | AC-3 |
| EC-7 | A body that is malformed JSON | Existing 400 "Malformed request body" (unchanged) | AC-28 |
| EC-8 | `startTime` is before `createdAt` (a job booked in the past) | Allowed as today; `createdAt` is still the booking time | AC-5 |
| EC-9 | A SCHEDULED job read after `slaDueAt` and a COMPLETED job read after `slaDueAt` | BREACHED for the SCHEDULED job; MET or BREACHED for the COMPLETED job by `closedAt` | AC-12, AC-13 |
| EC-10 | Two concurrent status changes on one job | One 200 and one 409 as in Feature 3; `closedAt` is the clock time of the winner | AC-32 |

## 8. Non-functional requirements
| ID | Requirement | Characteristic | How verified |
|---|---|---|---|
| NFR-1 | The booking time and "now" shall use one time source whose value tests can fix; with a fixed time every response is the same on every run. | Testability | AC-5, AC-12, AC-16 |
| NFR-2 | An error message shall not contain a class name, stack trace or the rejected value (the priority message is the fixed text in FR-2). | Security | AC-3 |
| NFR-3 | The badge shall be readable without colour: it has text and a symbol. | Usability (accessibility) | AC-25 |
| NFR-4 | Reading a technician's jobs shall not write any job data. | Reliability | AC-16 |

## 9. Success metrics
| ID | Metric | Definition | Target | How measured |
|---|---|---|---|---|
| M-1 | Must criteria passing | Share of AC-1 to AC-33 with a passing automated test | 100 percent | `pipeline.py traceability --feature 4` and test totals |
| M-2 | Regression | Failures in the Feature 1 to 3 suites | 0 | `mvn -B test`, `npx vitest run` |
| M-3 | Outcome KPI (not measurable in the mock build) | Share of jobs resolved within SLA | Not set | Not measured in this build |

## 10. Risks and open questions
| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-1 | Mock jobs get `createdAt` one day before `startTime`, so old mock jobs will read as BREACHED against a real clock | Calendar shows many BREACHED badges | Stated by the owner; accepted for the mock data |
| R-2 | Business-hour arithmetic errors near 09:00, 17:00 and weekends | Wrong due time | Boundary cases in AC-7 to AC-11 and EC-1 to EC-5 |
| R-3 | The status change and `closedAt` must not diverge under concurrent changes | Wrong state | `closedAt` is set in the same step as the status (FR-10, ADR-016) |

| ID | Question | Proposed default | Owner | Status |
|---|---|---|---|---|
| Q-1 to Q-8 | See `planning/requirements-questions.md` | All answered A by the owner | Owner | Resolved |
| Q-9 | Order of an invalid `priority` against other errors (A-5) | 400 before 404 and 409; existing field errors first | Owner | Resolved (owner chose A, RV-1) |

| ID | Deferred item | Why deferred | Revisit when | How to handle it later |
|---|---|---|---|---|
| D-1 | Holidays, time zones and daylight saving | Out of scope by the owner | A customer outside one location | A calendar input to the due-time rule |
| D-2 | Pause or stop of the SLA clock | Out of scope | Waiting-for-customer states exist | A new status and rule |
| D-3 | SLA reports and notifications | Out of scope | Next feature | New endpoints on the derived state |

## 11. Traceability matrix
| US | FR | AC / EC | Test | Code |
|---|---|---|---|---|
| US-1 | FR-1, FR-2, FR-3, FR-17 | AC-1 to AC-4, AC-29, AC-31, EC-6 | pending | pending |
| US-2 | FR-4 to FR-7, FR-11, FR-12, FR-17 | AC-5 to AC-11, AC-19 to AC-22, EC-1 to EC-5, EC-8 | pending | pending |
| US-3 | FR-8, FR-9, FR-10, FR-11, FR-17 | AC-12 to AC-18, AC-28, AC-30, AC-32, AC-33, EC-7, EC-9, EC-10 | pending | pending |
| US-4 | FR-13, FR-14, FR-15 | AC-23 to AC-25 | pending | pending |
| US-5 | FR-16 | AC-26, AC-27 | pending | pending |

## 12. Review and approval
| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | A-5, Q-9 | Question | Order of an invalid `priority` against 404, 409 and other 400 errors is not in the owner's text. Proposed: 400 first, existing field errors first (AC-29, AC-31). | BA | Owner chose A (accept) in chat | Resolved |
| RV-2 | DEP-2, FR-10, FR-11, FR-17, AC-28 | Blocker | Feature 3 FR-2, FR-3 and AC-29 say a status change changes only `status` and the response has six fields. Feature 4 adds `closedAt` and five response fields. | Reviewer | DEP-2 now names the amendment; AC-28 allows updating whole-body assertions. Owner chose A (confirm the amendment) in chat | Resolved |
| RV-3 | A-5, AC-29, DoD | Blocker | A Must criterion rests on a Proposed assumption. Same issue as RV-1. | Reviewer | Resolved by the owner's decision on RV-1 | Resolved |
| RV-4 | A-5, AC-31 | Major | "Existing field error first" was not testable. | Reviewer | AC-31 added (blank `customerName` plus bad `priority`) | Resolved |
| RV-5 | EC-10, FR-10 | Major | No criterion for concurrent status changes. | Reviewer | AC-32 added; EC-10 now maps to it | Resolved |
| RV-6 | FR-4 to FR-7, section 6 | Major | JSON date-time format not stated. | Reviewer | Section 6 states the existing format, truncated to whole seconds | Resolved |
| RV-7 | FR-14, AC-24 | Major | "Hover or details" gave two pass paths. | Reviewer | Hover text of the badge only | Resolved |
| RV-8 | AC-3, A-2 | Minor | `" P1"` and `{}` missing from AC-3. | Reviewer | Added | Resolved |
| RV-9 | Section 2, NFR-1, FR-9 | Minor | Design wording (injectable clock, not stored). | Reviewer | Reworded as behaviour (time source tests can fix; computed at the time of reading). ADR-016 stays cited as a dependency. | Resolved |
| RV-10 | A-1, D-1 | Question | Daylight saving not covered. | Reviewer | Recorded out of scope in A-1 and D-1; owner chose A (accept) in chat | Resolved |
| RV-11 | FR-17, section 11 | Minor | FR-17 mapped only to US-1. | Reviewer | Mapped to US-1 to US-3 | Resolved |
| RV-12 | AC-3, FR-2, NFR-2 | Major | The no-echo check cannot be applied to inputs such as `" P1"` or `1` when the message lists the allowed values. | Reviewer (run 2) | The message is the fixed text `priority must be P1, P2 or P3` and AC-3 asserts it exactly | Resolved |
| RV-13 | DoD, AC-28 | Minor | Different wording of which assertions may change. | Reviewer (run 2) | One wording: whole-body assertions of booking, listing or status-change responses | Resolved |
| RV-14 | FR-4, FR-9, glossary | Minor | Design wording left over. | Reviewer (run 2) | Reworded as behaviour | Resolved |
| RV-15 | AC-29 | Minor | No invalid-priority-plus-conflict case. | Reviewer (run 2) | Case added to AC-29 | Resolved |
| RV-16 | Sections 6, 11 | Minor | AC-30 order and matrix mapping. | Reviewer (run 2) | AC-30 moved before AC-31; listed in the US-3 row (FR-17) | Resolved |
| RV-17 | Section 12 | Minor | No blank line before the sign-off table. | Reviewer (run 2) | Blank line added | Resolved |
| RV-18 | Section 11 | Minor | FR-17 and FR-11 not listed under every source story in the matrix. | Reviewer (run 3) | Matrix rows updated | Resolved |
| RV-19 | A-3, section 6 | Minor | The AT_RISK percent rule for a job created outside business hours had no criterion. | Reviewer (run 3) | AC-33 added | Resolved |

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner | Rajagopal Aeruva | Approved (1.1) | 2026-12-18 |
| Reviewer | Rajagopal Aeruva | Approved (1.1) | 2026-12-18 |

## 13. Change log
| Version | Date | Author | Summary |
|---|---|---|---|
| 1.0 | 2026-12-17 | BA (product session) | First version from the owner's text and the answers to Q-1 to Q-8, revised after the reviewer run (RV-1 to RV-19) and the owner's decisions on RV-1, RV-2 and RV-10, before approval. |
| 1.1 | 2026-12-18 | BA (product session) | Spec change 1.1 (owner, Rajagopal Aeruva): the AT_RISK threshold is now 50 percent of the SLA window. Changed A-3, A-4, FR-8, AC-12 (boundaries now 11:59, 12:00, 12:01) and AC-33 (boundaries now Sunday 05:30, 05:31). Nothing else changed. |

## Artifacts this feature touches
To be filled in by the developer and tester agents.
