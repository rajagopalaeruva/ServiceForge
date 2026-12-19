GATE CARD  feature-004  stage design-review  attempt 2  version v2 (b0f31792)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: STALE, the artifact changed after v1 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (0):
Open Questions (2):
- ADR-025/DR-14 Consequences, DR-11 test list; spec AC-28 and Definition ...: AC-28 allows an update to 'an assertion that compares the whole job body'. Does that include the six-field ...
- DR-14 AC-28 reading: Does "assertion that compares the whole job body" include the six-field name-set assertions? Default: yes.
Minors: 4 open, 10 resolved (not listed)
Carried: 18 (accepted at an earlier gate, closed, not listed)
Changed since last gate (v1): adr/ADR-025-derive-sla-state-when-a-job-is-read.md +9 -7, adr/ADR-026-read-all-sla-times-from-one-injected-clock.md +3 -2, adr/ADR-027-carry-priority-in-the-booking-body-as-an-untyped-value.md +3 -2
    --- v1/adr/ADR-025-derive-sla-state-when-a-job-is-read.md
    +++ now/adr/ADR-025-derive-sla-state-when-a-job-is-read.md
    @@ -1,5 +1,5 @@
     ---
    -status: proposed
    +status: accepted
     date: 2026-12-18
    -decision-makers:
    +decision-makers: Rajagopal Aeruva
     feature: 4
    @@ -30,3 +30,3 @@
     * NFR-4: a read of the job list writes no job data.
    -* FR-8, A-4 / AC-12: exact boundaries (25 percent left is `ON_TRACK`; `now` equal to `slaDueAt` is `AT_RISK`; 14:01 is `BREACHED`), the same for every read path (booking 201, listing, status-change 200, FR-11).
    +* FR-8, A-4 / AC-12: exact boundaries (50 percent left is `ON_TRACK`; `now` equal to `slaDueAt` is `AT_RISK`; 14:01 is `BREACHED`), the same for every read path (booking 201, listing, status-change 200, FR-11).
     * AC-13, AC-14, AC-17, AC-32 / EC-10: `closedAt` and `status` agree in every response, including when a read runs alongside a status change.
    @@ -78,3 +78,3 @@
     
    -* Everything is compared in whole seconds with integer arithmetic. `now` is truncated to whole seconds inside the calculator's state method (and again by `now(Clock)`), so a direct call with a sub-second value gives the same result as a truncated one. `BREACHED` when `now` is after `slaDueAt`; `AT_RISK` when `now` equals `slaDueAt`; otherwise `ON_TRACK` when remaining seconds times 4 is greater than or equal to the window seconds (`slaDueAt` minus `createdAt`), and `AT_RISK` when it is less. No floating point. The window is counted from `createdAt` (A-3, AC-33).
    +* Everything is compared in whole seconds with integer arithmetic. `now` is truncated to whole seconds inside the calculator's state method (and again by `now(Clock)`), so a direct call with a sub-second value gives the same result as a truncated one. `BREACHED` when `now` is after `slaDueAt`; `AT_RISK` when `now` equals `slaDueAt`; otherwise `ON_TRACK` when remaining seconds times 2 is greater than or equal to the window seconds (`slaDueAt` minus `createdAt`), and `AT_RISK` when it is less. No floating point. The window is counted from `createdAt` (A-3, AC-33).
     
    @@ -98,3 +98,3 @@
     * Good: AC-16 holds by construction; there is nothing to go stale. Listing writes nothing (NFR-4); the view is a copy and the stored job is not touched.
    -* Good: one place for the 25 percent rule (WR-2 in the workflow plan) and for the weekend and business-hour rules; boundary tests call the calculator directly with fixed values.
    +* Good: one place for the AT_RISK percent rule (50 percent since spec 1.1) (WR-2 in the workflow plan) and for the weekend and business-hour rules; boundary tests call the calculator directly with fixed values.
     * Good: no existing test file needs an edit except whole-body assertions: the six-argument `Job`, the single-argument service and controller constructors, the four-argument `bookJob`, the `ResponseEntity<Job>` return type and the `assertSame` on the stored job all stay.
    @@ -111,3 +111,3 @@
     
    -* AC-12 (boundaries 12:59, 13:00, 13:01, 14:00, 14:01), AC-33 (window counted from `createdAt`, 23:15 and 23:16) and A-4: unit tests on the calculator with fixed times, including a sub-second `now` (for example 13:00:00.9 reads like 13:00:00) and the integer boundary (remaining x 4 equal to the window is `ON_TRACK`, one second less is `AT_RISK`).
    +* AC-12 (boundaries 11:59, 12:00, 12:01, 14:00, 14:01), AC-33 (window counted from `createdAt`, Sunday 05:30 and 05:31) and A-4: unit tests on the calculator with fixed times, including a sub-second `now` (for example 12:00:00.9 reads like 12:00:00) and the integer boundary (remaining x 2 equal to the window is `ON_TRACK`, one second less is `AT_RISK`).
     * AC-5 to AC-11, EC-1 to EC-5, FR-5: unit tests on the due-time rules, P1, P2 and P3.
    ... full diff: gates/design-review-2.diff
Waivers needing owner sign-off: none
