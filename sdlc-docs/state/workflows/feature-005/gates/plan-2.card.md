GATE CARD  feature-005  stage plan  attempt 1  version v2 (00084a07)
Result: ready for the owner to review
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 5 resolved (not listed)
Parse problem: plan.md: row RV-1 has severity 'WP-RV-1: unit name and per-stage depth'
Parse problem: plan.md: row RV-2 has severity 'Checker not run'
Parse problem: plan.md: row RV-3 has severity 'Stage of T-v1 and T-v2'
Parse problem: plan.md: row RV-4 has severity 'WP-RV-4, workflow-plan section 1 is stale'
Parse problem: plan.md: row RV-5 has severity 'Probe tests are removed or kept apart'
Changed since last gate (v1): plan.md +75 -47
    --- v1/plan.md
    +++ now/plan.md
    @@ -11,3 +11,3 @@
     | **Status** | Draft |
    -| **Version** | 0.1 |
    +| **Version** | 0.2 (reworked after the plan-mode review RV-15 to RV-24; still pinned to spec v0.3) |
     | **Planner** | Architect agent (planner duty) |
    @@ -23,3 +23,5 @@
     
    -**Stage column.** Every task carries its own stage so `aisdlc.py state check` is OK after `build` (F1-9). Tasks T-1 to T-6, T-v1 and T-v2 have stage `build`: they are the baseline, the two premise checks that must run before the controller, and the new production code. Tasks T-7 to T-12 have stage `test` and T-13 has stage `review`; they may stay `Todo` while `build` is done. The premise tests T-v1 and T-v2 are written by the Tester but carry stage `build`, because the controller task cannot start until they have run (ADR-018 and ADR-019 Confirmation); see RV-3.
    +**Stage column.** Every task carries its own stage so `aisdlc.py state check` is OK after `build` (F1-9). Tasks T-1 to T-6, T-15, T-v1 and T-v2 have stage `build`: they are the baseline, the two premise checks that must run before the controller, the new production code and the build-stage review of that code. Tasks T-7 to T-12 and T-14 have stage `test` and T-13 has stage `review`; they may stay `Todo` while `build` is done. The premise tests T-v1 and T-v2 are written by the Tester but carry stage `build`, because the controller task cannot start until they have run (ADR-018 and ADR-019 Confirmation); see RV-3 and RV-18.
    +
    +**Status of Tester-owned and Reviewer-owned build tasks (RV-18).** The Tester and the Reviewer never set a status. When the result of T-v1 or T-v2 is recorded in section 4 (or the review of T-15 is recorded in section 6), the **Orchestrator** sets the task to `Built` through `aisdlc.py state`, on the owner's reported result. It is the same status as for a Developer task, so `aisdlc.py state check` is OK after `build`. `Verified` and `Done` stay with the human. The stage stays `build`; no task is moved to `test`.
     
    @@ -38,2 +40,4 @@
     
    +Before T-1 starts, the Orchestrator confirms and records (section 4a, row "Fixed-command check") that the full-suite command works as written under PowerShell (RV-24); T-1 repeats the evidence.
    +
     * Compile: `mvn -B test-compile`
    @@ -44,3 +48,17 @@
     
    -**Test kinds and tags.** The **Developer's unit tests** (inside T-3 and T-4) carry `F5U_AC_n`, `F5U_EC_n` and are not counted by the traceability check. The **independent HTTP tests** (T-7, T-8, T-9) are written from the spec and ADRs by a writer who never sees the implementation, carry `F5_AC_n`, `F5_EC_n`, `F5_NFR_n`, `ADR018_` and `ADR019_`, and live in classes separate from the Developer's. The **Tester's tests** (T-v1, T-v2, T-10 to T-12) carry the same tags; the tag is a prefix of the method name, followed by the method name fixed by the ADR, unchanged (for example `ADR018_repeatedScalarParameterTakesFirstValue`). Each AC and each EC has its own test method, so a failing sub-case cannot hide in a combined test. All new test classes are new files; no existing test is edited (AC-12).
    +**Test kinds and tags.** The **Developer's unit tests** (inside T-3 and T-4) carry `F5U_AC_<n>_`, `F5U_EC_<n>_` and are not counted by the traceability check. They cover the reader rules (T-3) and the filter, order and slice rules (T-4). The null-tolerance test and the service-level no-state-change test are **not** Developer tests: they are T-14, written by the Tester (RV-17). The **independent HTTP tests** (T-7, T-8, T-9) are written from the spec and ADRs by a writer who never sees the implementation, carry `F5_AC_<n>_`, `F5_EC_<n>_`, `F5_NFR_<n>_`, `ADR018_` and `ADR019_`, and live in classes separate from the Developer's. The **Tester's tests** (T-v1, T-v2, T-11, T-14) carry the same tags.
    +
    +**Tag rule (RV-16).** The tag is a prefix of the method name and always ends with an underscore, so `F5_AC_1_` cannot match `F5_AC_10_`: for example `F5_AC_1_listReturnsPage`, `F5_EC_7_...`, `F5_NFR_1_...`. ADR-named methods keep the name the ADR fixes, unchanged (for example `ADR018_repeatedScalarParameterTakesFirstValue`). Each AC and each EC has its own test method, so a failing sub-case cannot hide in a combined test. All new test classes are new files; no existing test is edited (AC-12).
    +
    +**Traceability waivers (RV-16, answers RV-7).** No test method can carry AC-12, AC-19, NFR-2 or NFR-4 honestly, so no tagged artifact is created for them (a test that shells out to `git` or `npm`, or asserts "no database", would be a fake check). They are waived explicitly: `--waive AC-12,AC-19,NFR-2,NFR-4,EC-12`.
    +
    +| Waived ID | Reason | Where the evidence is |
    +|---|---|---|
    ... full diff: gates/plan-2.diff
Waivers needing owner sign-off: none
