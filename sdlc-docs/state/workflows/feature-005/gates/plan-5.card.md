GATE CARD  feature-005  stage plan  attempt 2  version v5 (76dd23ce)
Result: ready for the owner to review
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (5):
- RV-61 T-14 and T-17, Depends on cell: The cell lists T-4, T-16, T-19, T-v3 but not T-15, while the Done check says "Run after T-15 is `Built`" an...
- RV-62 T-7, T-8, T-9, T-18 (Depends T-1 only; Order paragraph; s...: The cells allow these test-stage tasks to start right after T-1, and the prose says "may be written alongsi...
- RV-63 Section 2 "Traceability waivers" and T-12 done check: `--...: The working agreement requires PowerShell-safe commands. In PowerShell an unquoted `a,b,c` is an array, and...
- RV-64 T-2 done check, existing tests pinned to the old `/api/jo...: Today `GET /api/jobs` has no handler. T-2 checks only which classes map the path, so a test that expects 40...
- RV-65 T-9 (AC-36, EC-35) and T-18 data in the shared store: These tests save jobs directly for technicians 1, 2 and 10, with chosen times, and the store has no remove ...
Open Questions (6):
- RV-46 Carried DR-22 and recheck OQ-A: read `status` once: Rule or ADR-020 is the owner's choice
- RV-47 Carried DR-23 and recheck OQ-B: AC-37 (and AC-34) proved ...: AC-34 allows a unit-level test; AC-37 says "requested". Applies to AC-37 only in wording
- RV-53 Carried old RV-36: Status-cell edits after approval need ...: Cannot be read from the plan; no check was read
- RV-57 Carried old RV-40: does the gate card read every table of...: Not run by the planner
- RV-59 Checkers not run: `pipeline.py plan --feature 5`, `traceability`, `state check`, `state card` and any `mvn`, `git` or `npm` c...
- RV-60 Carried defaults: no live-check task (old RV-8) and `Feat...: Owner has not changed either
Minors: 7 open, 10 resolved (not listed)
Parse problem: decisions.md: file missing
Changed since last gate (v4): plan.md +170 -167
    --- v4/plan.md
    +++ now/plan.md
    @@ -2,5 +2,5 @@
     
    -Small tasks, each with dependencies, an owner, and a check that says it is done. One plan per feature; it replaces nothing in the spec or the ADRs. Stage: plan (Technical Design guide `ai-sdlc/stages/design/technical-design.md`), depth standard, one unit `wo-list-filter` (named U-1 in `planning/workflow-plan.md`; see RV-1). At standard depth the per-unit design is this file; there is no separate `design/` file.
    -
    -**Pinned to spec v0.3.** The owner expects a later spec change after this plan is approved (add `sort`, change the size cap: spec D-1 and D-2). This plan and its task IDs follow v0.3 only. When the spec changes, the plan gets a new version and the tasks it touches are named in section 5 (R-3). Nothing in this plan builds `sort` or another cap.
    +Small tasks, each with dependencies, an owner, and a check that says it is done. One plan per feature; it replaces nothing in the spec or the ADRs. Stage: plan (Technical Design guide `ai-sdlc/stages/design/technical-design.md`), depth standard, one unit `wo-list-filter` (state unit id). At standard depth the per-unit design is this file; there is no separate `design/` file for the unit.
    +
    +**Pinned to spec v2.2** (29 FR: FR-1 to FR-15 and FR-17 to FR-30, FR-16 withdrawn; 37 Must AC; 36 EC). This version replaces v0.3, which was pinned to spec v0.3 and had no sort tasks. Task IDs T-1 to T-15, T-v1 and T-v2 keep their meaning where the row still exists; the rows that changed are named in section 7. New tasks: T-v3, T-16 to T-19. Nothing in this plan builds a size cap other than 20 default and 100 maximum, or any parameter beyond the six in FR-11 (spec D-2).
     
    @@ -8,8 +8,8 @@
     |---|---|
    -| **Feature / spec** | `sdlc-docs/state/workflows/feature-005/spec.md` (Status `Approved`, version 0.3, Product owner sign-off recorded 2026-12-12) |
    -| **ADRs** | ADR-018, ADR-019 (feature 5, both `accepted`, not edited by this plan). ADR-004 (central error mapping), ADR-016 and ADR-017 of this branch (feature 3) are respected and not changed. Numbers 018 and 019 are renumbered at merge (ADR-018-Q-2); this plan uses the current numbers |
    -| **Status** | Draft |
    -| **Version** | 0.3 (reworked after the plan-mode review RV-27 to RV-34; v0.2 answered RV-15 to RV-24; still pinned to spec v0.3) |
    +| **Feature / spec** | `sdlc-docs/state/workflows/feature-005/spec.md` (Status `Approved`, version 2.2, owner sign-off recorded in spec section 12) |
    +| **ADRs** | ADR-018, ADR-019 (feature 5, both `accepted`, not edited by this plan). The binding extension for spec v2.2 is `design/adr-recheck.md` section 4 (rules 4.1 to 4.4); this plan and the Developer cite it (answers ADR design review DR-24). ADR-004 (central error mapping) and ADR-016 and ADR-017 (feature 3) are respected and not changed. Numbers 018 and 019 are renumbered at merge; this plan uses the current numbers |
    +| **Status** | In Review (set before any other edit, so the stale v0.3 `Approved` cannot pass the Developer gate; design review DR-28) |
    +| **Version** | 0.4 (redo after spec change v0.3 to v2.2, rework cycle 1 of 2). Replaces v0.3, which was Approved against spec v0.3 only |
     | **Planner** | Architect agent (planner duty) |
    -| **Approved by** | (human only, not filled) |
    +| **Approved by** | Not approved. v0.3 approval is kept as history in the sign-off table in section 6 and does not apply to v0.4 |
     
    @@ -17,3 +17,3 @@
     
    -Before the plan goes to review: every `Must` functional requirement appears in at least one task; every accepted ADR of this feature appears in at least one task; every ADR claim that is not yet verified has a verification task; every task has an owner role, inputs, an output and a done check; no task depends on a later one. `python ai-sdlc/scripts/pipeline.py plan --feature 5` checks this. The planner has no shell and did not run it (RV-2).
    +Before the plan goes to review: every `Must` functional requirement appears in at least one task; every accepted ADR of this feature appears in at least one task; every ADR claim that is not yet verified has a verification task; every task has an owner role, inputs, an output and a done check; no task depends on a later one. `python ai-sdlc/scripts/pipeline.py plan --feature 5` checks this. **The planner has no shell and did not run it** (RV-59). Coverage was checked by hand in the table "Requirement coverage" in section 2.
     
    ... full diff: gates/plan-5.diff
Waivers needing owner sign-off: none
