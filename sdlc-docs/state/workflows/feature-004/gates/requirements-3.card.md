GATE CARD  feature-004  stage requirements  attempt 1  version v3 (41081791)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: STALE, the artifact changed after v2 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 10 resolved (not listed)
Changed since last gate (v2): spec.md +9 -6
    --- v2/spec.md
    +++ now/spec.md
    @@ -10,3 +10,3 @@
     | **Out of scope** | **SLA reports and notifications** (the next obvious feature). Also out: holidays, time zones, pausing or stopping the clock, changing the priority after booking, a new page, persistence beyond the in-memory data, changing the Feature 3 status rules. |
    -| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-32) passes by automated test; every `Must` edge case behaves as specified; the Feature 1, 2 and 3 backend and frontend test suites pass unchanged except an assertion that compares the whole job body of a booking, listing or status-change response, which is updated for the new fields (AC-28); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |
    +| **Definition of Done** | Every `Must` acceptance criterion (AC-1 to AC-33) passes by automated test; every `Must` edge case behaves as specified; the Feature 1, 2 and 3 backend and frontend test suites pass unchanged except an assertion that compares the whole job body of a booking, listing or status-change response, which is updated for the new fields (AC-28); no `Must` requirement remains `Proposed`; each criterion is traced to a test in section 11. |
     
    @@ -112,2 +112,3 @@
     | AC-31 | **Given** a booking with a blank `customerName` and `"priority": "P4"`, **then** HTTP 400 with the existing `customerName` validation message (not the priority message), and no job is created. | FR-2 | Must |
    +| AC-33 | **Given** a SCHEDULED P2 job created Friday 2026-12-18T18:00 (counting starts Monday 09:00; `slaDueAt` Monday 2026-12-21T17:00; window about 71 hours), **when** now is Sunday 2026-12-20T23:15, **then** `slaState` is `ON_TRACK` (exactly 25 percent left); at Sunday 23:16 it is `AT_RISK`. | FR-8 | Must |
     | AC-32 | **Given** a SCHEDULED job and two status-change requests sent at the same moment with the clock at T, **then** exactly one gets 200 and one gets 409, and the job's `closedAt` is T and its status is the winner's. | FR-10 | Must |
    @@ -139,3 +140,3 @@
     |---|---|---|---|---|
    -| M-1 | Must criteria passing | Share of AC-1 to AC-32 with a passing automated test | 100 percent | `pipeline.py traceability --feature 4` and test totals |
    +| M-1 | Must criteria passing | Share of AC-1 to AC-33 with a passing automated test | 100 percent | `pipeline.py traceability --feature 4` and test totals |
     | M-2 | Regression | Failures in the Feature 1 to 3 suites | 0 | `mvn -B test`, `npx vitest run` |
    @@ -164,5 +165,5 @@
     |---|---|---|---|---|
    -| US-1 | FR-1, FR-2, FR-3 | AC-1 to AC-4, AC-29, AC-31, EC-6 | pending | pending |
    -| US-2 | FR-4 to FR-7, FR-11, FR-12 | AC-5 to AC-11, AC-19 to AC-22, EC-1 to EC-5, EC-8 | pending | pending |
    -| US-3 | FR-8, FR-9, FR-10, FR-17 | AC-12 to AC-18, AC-28, AC-30, AC-32, EC-7, EC-9, EC-10 | pending | pending |
    +| US-1 | FR-1, FR-2, FR-3, FR-17 | AC-1 to AC-4, AC-29, AC-31, EC-6 | pending | pending |
    +| US-2 | FR-4 to FR-7, FR-11, FR-12, FR-17 | AC-5 to AC-11, AC-19 to AC-22, EC-1 to EC-5, EC-8 | pending | pending |
    +| US-3 | FR-8, FR-9, FR-10, FR-11, FR-17 | AC-12 to AC-18, AC-28, AC-30, AC-32, AC-33, EC-7, EC-9, EC-10 | pending | pending |
     | US-4 | FR-13, FR-14, FR-15 | AC-23 to AC-25 | pending | pending |
    @@ -190,2 +191,4 @@
     | RV-17 | Section 12 | Minor | No blank line before the sign-off table. | Reviewer (run 2) | Blank line added | Resolved |
    +| RV-18 | Section 11 | Minor | FR-17 and FR-11 not listed under every source story in the matrix. | Reviewer (run 3) | Matrix rows updated | Resolved |
    +| RV-19 | A-3, section 6 | Minor | The 25 percent rule for a job created outside business hours had no criterion. | Reviewer (run 3) | AC-33 added | Resolved |
     
    ... full diff: gates/requirements-3.diff
Waivers needing owner sign-off: none
