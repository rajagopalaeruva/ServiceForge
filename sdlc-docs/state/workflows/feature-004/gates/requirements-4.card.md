GATE CARD  feature-004  stage requirements  attempt 2  version v4 (1b5527d5)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: STALE, the artifact changed after v2 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 10 resolved (not listed)
Changed since last gate (v3): spec.md +11 -10
    --- v3/spec.md
    +++ now/spec.md
    @@ -4,4 +4,4 @@
     |---|---|
    -| **Status** | In Review |
    -| **Version** | 1.0 |
    +| **Status** | Approved |
    +| **Version** | 1.1 |
     | **One-line intent** | Give every job a priority and a resolution due time, and show whether it is on track, in the API and in the technician calendar. |
    @@ -32,4 +32,4 @@
     | A-2 | `priority` accepts exactly the upper-case text `P1`, `P2`, `P3` (Q-2). `null`, other case, spaces, numbers, arrays, objects and empty text are invalid (Q-1, Q-2). | Confirmed |
    -| A-3 | The AT_RISK threshold is 25 percent of the SLA window, measured against the window from `createdAt` even when counting starts at a later opening (Q-3). | Confirmed |
    -| A-4 | Boundaries: exactly 25 percent left is ON_TRACK; `now` equal to `slaDueAt` for a `SCHEDULED` job is AT_RISK; a job closed exactly at `slaDueAt` is MET (Q-4). | Confirmed |
    +| A-3 | The AT_RISK threshold is 50 percent of the SLA window, measured against the window from `createdAt` even when counting starts at a later opening (Q-3). | Confirmed |
    +| A-4 | Boundaries: exactly 50 percent left is ON_TRACK; `now` equal to `slaDueAt` for a `SCHEDULED` job is AT_RISK; a job closed exactly at `slaDueAt` is MET (Q-4). | Confirmed |
     | A-5 | A 400 for an invalid `priority` is reported like any other body validation failure: before a 404 or 409, and no job is created. When another body field is also invalid, the existing field error is reported first (AC-31). | Confirmed (owner, RV-1) |
    @@ -65,3 +65,3 @@
     | FR-7 | The system shall compute `slaDueAt` for P3 as 3 business days after `createdAt` at the same time of day, skipping Saturday and Sunday; a job created on a weekend counts from Monday 09:00 (so its due time is Thursday 09:00). | US-2 | Must | Confirmed |
    -| FR-8 | The system shall give each job a `slaState`: `MET` (COMPLETED and `closedAt` at or before `slaDueAt`); `BREACHED` (COMPLETED after `slaDueAt`, or SCHEDULED and now after `slaDueAt`); `AT_RISK` (SCHEDULED, not breached, and less than 25 percent of the SLA window is left); `ON_TRACK` (SCHEDULED and not AT_RISK); `NOT_APPLICABLE` (CANCELLED). | US-3 | Must | Confirmed |
    +| FR-8 | The system shall give each job a `slaState`: `MET` (COMPLETED and `closedAt` at or before `slaDueAt`); `BREACHED` (COMPLETED after `slaDueAt`, or SCHEDULED and now after `slaDueAt`); `AT_RISK` (SCHEDULED, not breached, and less than 50 percent of the SLA window is left); `ON_TRACK` (SCHEDULED and not AT_RISK); `NOT_APPLICABLE` (CANCELLED). | US-3 | Must | Confirmed |
     | FR-9 | The system shall compute `slaState` each time a job is read, from now, `slaDueAt`, `status` and `closedAt`, so the value always reflects the time of reading, whatever was true at the last write. | US-3 | Must | Confirmed |
    @@ -92,3 +92,3 @@
     | AC-11 | **Given** a P3 job created Saturday 2026-12-19T12:00 or Sunday 2026-12-20T12:00, **then** `slaDueAt` is Thursday 2026-12-24T09:00. | FR-7 | Must |
    -| AC-12 | **Given** a SCHEDULED P1 job created 10:00 with `slaDueAt` 14:00 (window 4 hours), **when** now is 12:59, **then** `slaState` is `ON_TRACK`; at 13:00 (exactly 25 percent left) `ON_TRACK`; at 13:01 `AT_RISK`; at 14:00 `AT_RISK`; at 14:01 `BREACHED`. | FR-8, FR-9 | Must |
    +| AC-12 | **Given** a SCHEDULED P1 job created 10:00 with `slaDueAt` 14:00 (window 4 hours), **when** now is 11:59, **then** `slaState` is `ON_TRACK`; at 12:00 (exactly 50 percent left) `ON_TRACK`; at 12:01 `AT_RISK`; at 14:00 `AT_RISK`; at 14:01 `BREACHED`. | FR-8, FR-9 | Must |
     | AC-13 | **Given** a P1 job created 10:00 (due 14:00) and completed at 13:00 (or exactly 14:00), **then** `slaState` is `MET`, whatever now is later. | FR-8, FR-10 | Must |
    @@ -112,3 +112,3 @@
     | AC-31 | **Given** a booking with a blank `customerName` and `"priority": "P4"`, **then** HTTP 400 with the existing `customerName` validation message (not the priority message), and no job is created. | FR-2 | Must |
    -| AC-33 | **Given** a SCHEDULED P2 job created Friday 2026-12-18T18:00 (counting starts Monday 09:00; `slaDueAt` Monday 2026-12-21T17:00; window about 71 hours), **when** now is Sunday 2026-12-20T23:15, **then** `slaState` is `ON_TRACK` (exactly 25 percent left); at Sunday 23:16 it is `AT_RISK`. | FR-8 | Must |
    +| AC-33 | **Given** a SCHEDULED P2 job created Friday 2026-12-18T18:00 (counting starts Monday 09:00; `slaDueAt` Monday 2026-12-21T17:00; window about 71 hours), **when** now is Sunday 2026-12-20T05:30, **then** `slaState` is `ON_TRACK` (exactly 50 percent left); at Sunday 05:31 it is `AT_RISK`. | FR-8 | Must |
    ... full diff: gates/requirements-4.diff
Waivers needing owner sign-off: none
