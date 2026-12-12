GATE CARD  feature-005  stage plan  attempt 1  version v3 (002d6799)
Result: ready for the owner to review
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (7):
- RV-1 WP-RV-1: unit name and per-stage depth: The plan uses the state unit id `wo-list-filter` and notes it is U-1 in the workflow plan. Whether `state.j...
- RV-2 Checker not run: `pipeline.py plan --feature 5` and `aisdlc.py state check` were not run (no shell). The Orchestrator runs t...
- RV-8 No live-check task: The spec names none; the HTTP tests run on a random port in the full context. Default: no live check. Say i...
- RV-9 WP-RV-7, WQ-3: `Feature2RestartHttpTest`: Default chosen: excluded for the whole feature, listed as a known gap (R-4). Owner to confirm
- RV-12 WP-RV-2, WP-RV-3, WP-RV-8: approval date, stories review ...: Not plan matters. The plan uses "Approved v0.3, recorded 2026-12-12" for the spec and takes the workflow pl...
- RV-25 Gate role for Tester-run build tasks (T-v1, T-v2) and Rev...: `gate --role Developer` checks entry for the build stage. Please confirm the Orchestrator may dispatch the ...
- RV-26 Checker matching rule and `--waive` format: The planner has no shell. Please confirm at the first `traceability --feature 5` run that the checker match...
Minors: 4 open, 15 resolved (not listed)
Parse problem: decisions.md: file missing
Changed since last gate (v2): plan.md +76 -61
    --- v2/plan.md
    +++ now/plan.md
    @@ -11,3 +11,3 @@
     | **Status** | Draft |
    -| **Version** | 0.2 (reworked after the plan-mode review RV-15 to RV-24; still pinned to spec v0.3) |
    +| **Version** | 0.3 (reworked after the plan-mode review RV-27 to RV-34; v0.2 answered RV-15 to RV-24; still pinned to spec v0.3) |
     | **Planner** | Architect agent (planner duty) |
    @@ -25,3 +25,3 @@
     
    -**Status of Tester-owned and Reviewer-owned build tasks (RV-18).** The Tester and the Reviewer never set a status. When the result of T-v1 or T-v2 is recorded in section 4 (or the review of T-15 is recorded in section 6), the **Orchestrator** sets the task to `Built` through `aisdlc.py state`, on the owner's reported result. It is the same status as for a Developer task, so `aisdlc.py state check` is OK after `build`. `Verified` and `Done` stay with the human. The stage stays `build`; no task is moved to `test`.
    +**Status of Tester-owned and Reviewer-owned build tasks (RV-18).** The Tester and the Reviewer never set a status. No `aisdlc.py state` command sets a task status, and `state check` reads the Status cell of the task row in this file. So the **Orchestrator edits only the Status cell of a task row in `plan.md`**, after the stage's check has passed, as in run 1. It is recorded in section 4 (paragraph "Task status edits"). It sets `Built` for: T-1 to T-6, T-v1, T-v2 and T-15 when the build-stage check passes (T-v1 and T-v2 after their result is in section 4; T-15 only when no Blocker or Major row is open, RV-31); T-7 to T-12 and T-14 when the test-stage check passes; T-13 when the review-stage check passes. `Verified` and `Done` stay with the human. The stage of a task never changes. Framework finding **F2-7 candidate**: the framework has no command to set a task status, so the Orchestrator edits the plan cell by hand.
     
    @@ -40,4 +40,2 @@
     
    -Before T-1 starts, the Orchestrator confirms and records (section 4a, row "Fixed-command check") that the full-suite command works as written under PowerShell (RV-24); T-1 repeats the evidence.
    -
     * Compile: `mvn -B test-compile`
    @@ -46,3 +44,3 @@
     
    -`Feature2RestartHttpTest` is excluded from every run (A-3, R-3 of the spec) and is reported as **not run**, never as passed. The Orchestrator confirms that the full-suite command works as written (including the `!` exclusion under PowerShell) before T-1 starts; if it does not, T-1 does not start and the command is corrected in a plan revision.
    +`Feature2RestartHttpTest` is excluded from every run (A-3, R-3 of the spec) and is reported as **not run**, never as passed. Before T-1 starts the Orchestrator makes one check and records it in section 4a (row "Fixed-command check", RV-24, RV-34): a one-class run with the quoting as written (`mvn -B test "-Dtest=BookingOverlapRegressionTest" "-Dserver.port=0"`), not the full suite. The `!` exclusion is shown only by T-1. If the quoting fails, T-1 does not start and the command is corrected in a plan revision.
     
    @@ -52,5 +50,5 @@
     
    -**Traceability waivers (RV-16, answers RV-7).** No test method can carry AC-12, AC-19, NFR-2 or NFR-4 honestly, so no tagged artifact is created for them (a test that shells out to `git` or `npm`, or asserts "no database", would be a fake check). They are waived explicitly: `--waive AC-12,AC-19,NFR-2,NFR-4,EC-12`.
    -
    -| Waived ID | Reason | Where the evidence is |
    +**Traceability waivers (RV-16, answers RV-7).** No test method can carry AC-12, AC-19, NFR-2 or NFR-4 honestly, so no tagged artifact is created for them (a test that shells out to `git` or `npm`, or asserts "no database", would be a fake check). The checker reads only AC and EC rows, so NFR-2 and NFR-4 are never listed and are not in `--waive` (RV-33). AC-12, AC-19 and EC-12 are waived explicitly: `--waive AC-12,AC-19,EC-12`. The reasons for all five stay in the table.
    +
    +| ID with no tagged test | Reason | Where the evidence is |
    ... full diff: gates/plan-3.diff
Waivers needing owner sign-off: none
