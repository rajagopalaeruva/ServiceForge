GATE CARD  feature-006  stage plan  attempt 2  version v3 (a16e00f4)
Result: ready for the owner to review
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: STALE, the artifact changed after v2 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (2):
- RV-32 Section 2.6 title and T-6 ("authority `planning/workflow-...: The authority is circular. Plan 2.6, T-6 and ADR-024 all name workflow-plan 2a as the authority, but 2a sti...
- RV-33 T-25 done check ("the full suite stays green after them")...: T-25 cannot meet its done check at its place in the order. The full backend suite is red until T-9 (R-B: se...
Open Questions (4):
- RV-11 v0.2 RV-25: test-stage tasks (T-v3, T-14, T-v4, T-v5) are...: Orchestrator: confirm with `pipeline.py status --feature 6` that T-1 is ready once T-v3 is Done while the t...
- RV-34 Dependencies across stages: T-v3 (test) before T-1, T-2, ...: Extends RV-11, which is still Open. Orchestrator: run `pipeline.py status --feature 6` and say (a) whether ...
- RV-35 Q-8, T-8 Done check and Human gate, T-9 Human gate, secti...: The route is sound (T-8 fills 2.1, version 0.4 with a change-log row, owner re-confirms only the FR-26 file...
- RV-37 Q-9 (alternative not named): Q-9 exists because T-3 builds a two-argument method that T-22 replaces. ADR-024 is accepted and fixes the f...
Minors: 5 open, 8 resolved (not listed)
Carried: 2 (accepted at an earlier gate, closed, not listed)
Changed since last gate (v2): plan.md +169 -114
    --- v2/plan.md
    +++ now/plan.md
    @@ -2,3 +2,3 @@
     
    -Small tasks, each with dependencies, an owner and a done check. Phase 4 of `ai-sdlc/docs/orchestration.md`; coverage is checked by `python ai-sdlc/scripts/pipeline.py plan --feature 6` (run by the orchestrator, not by the planner). Depth: standard. Units are the recorded ids `u-1-backend-paging`, `u-2-seed-and-test-edits`, `u-3-frontend-test-setup`, `u-4-calendar-paging` (`planning/workflow-plan.md` section 5). Each task names its unit in square brackets at the start of the Task cell.
    +Small tasks, each with dependencies, an owner and a done check. Phase 4 of `ai-sdlc/docs/orchestration.md`; coverage is checked by `python ai-sdlc/scripts/pipeline.py plan --feature 6` (run by the orchestrator, not by the planner). Depth: standard. Units are the recorded ids `u-1-backend-paging`, `u-2-seed-and-test-edits`, `u-3-frontend-test-setup`, `u-4-calendar-paging`, `u-5-status-filter` (`planning/workflow-plan.md` section 5). Each task names its unit in square brackets at the start of the Task cell.
     
    @@ -6,8 +6,8 @@
     |---|---|
    -| **Feature / spec** | `sdlc-docs/state/workflows/feature-006/spec.md` (Status `Approved`, version 0.8) |
    -| **ADRs** | ADR-020, ADR-021, ADR-022, ADR-023. All four are `proposed` when this plan is written. The plan cannot be set `Approved` and the build cannot start until a human has accepted them (section 3, gates). |
    -| **Status** | In Review |
    -| **Version** | 0.2 (revised 2026-12-13 for RV-7 to RV-19 and the owner decisions of that date; still In Review) |
    +| **Feature / spec** | `sdlc-docs/state/workflows/feature-006/spec.md` (Status `Approved`, version 0.9; 36 FR, 48 AC, EC-1 to EC-40) |
    +| **ADRs** | ADR-020, ADR-021, ADR-022, ADR-023, ADR-024 (all `accepted`; ADR-024 extends ADR-021 and ADR-022) |
    +| **Status** | Draft |
    +| **Version** | 0.3 (redo for spec v0.9 and ADR-024; replaces plan v0.2, which was written for spec v0.8 and approved then) |
     | **Planner** | Architect agent (planner duty) |
    -| **Approved by** | (human only; empty) |
    +| **Approved by** | (blank: the owner approves v0.3; the approval of v0.2 does not carry over) |
     
    @@ -15,5 +15,5 @@
     
    -Every `Must` FR appears in at least one task, every ADR appears in at least one task, every unproved ADR claim has a `T-v` task scheduled before the work that relies on it, every task has an owner, inputs, output and done check, and no task depends on a later one. The orchestrator runs the `plan` command to check this; the planner has no shell and did not run it.
    -
    -Requirement-to-task map (all 30 FRs, 4 NFRs; every AC is mapped in section 2.2):
    +Every `Must` FR appears in at least one task, every ADR appears in at least one task, every unproved ADR claim has a `T-v` task scheduled before the work that relies on it, every task has a unit, an owner, inputs, output and done check, and no task depends on a later one. The orchestrator runs the `plan` command to check this; the planner has no shell and did not run it.
    +
    +Requirement-to-task map (all 36 FRs, 4 NFRs; every AC is mapped in section 2.2, every EC in section 2.5):
     
    ... full diff: gates/plan-3.diff
Waivers needing owner sign-off: none
