GATE CARD  feature-004  stage workflow-planning  attempt 2  version v3 (f3767a48)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 3 resolved (not listed)
Changed since last gate (v2): planning/workflow-plan.md +1 -1
    --- v2/planning/workflow-plan.md
    +++ now/planning/workflow-plan.md
    @@ -70,3 +70,3 @@
     | WR-1 | Business-hour arithmetic at 09:00, 17:00 and weekend edges (AC-7 to AC-11, AC-33). | `adr`, `test` |
    -| WR-2 | The 25 percent threshold is a number in spec, ADR, plan and tests; a change to it must reach all four. | `adr`, `plan`, `test` |
    +| WR-2 | The AT_RISK threshold (50 percent since spec 1.1) is a number in spec, ADR, plan and tests; a change to it must reach all four. | `adr`, `plan`, `test` |
     | WR-3 | Whole-body assertions of booking, listing and status-change responses in the Feature 1 to 3 suites (backend and frontend) may be updated for the new fields (AC-28); no other existing assertion may change. | `build`, `review` |
Waivers needing owner sign-off: none
