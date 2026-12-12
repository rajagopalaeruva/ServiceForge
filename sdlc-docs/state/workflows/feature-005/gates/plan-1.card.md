GATE CARD  feature-005  stage plan  attempt 1  version v1 (f90e23c3)
Result: ready for the owner to review
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (3):
- RV-15 T-v1 probe controller (T-v1, section 2.2, T-5 done check): T-v1 stays in the suite after T-5, and its probe controller serves a path the plan does not name. If it map...
- RV-16 Traceability for AC-12, AC-19 (T-10), NFR-2, NFR-4; T-12 ...: AC-12 and AC-19 are Must ACs whose evidence is a mechanical check recorded in section 4b. No task produces ...
- RV-17 T-3, T-4 `F5U_` tests (RV-14); workflow-plan section 6; d...: `workflow-plan.md` section 6 says feature tests are "written by the tester, not the developer", and the des...
Open Questions (2):
- RV-18 Stage and status of T-v1 and T-v2 (answers RV-3): Agreed that stage `build` is right: T-5 depends on both, and a `test`-stage task cannot gate a `build`-stag...
- RV-19 Build-stage checker; T-13; section 3 blueprint: `feature.yaml` gives `build` the checker `reviewer-agent`. The plan has no task where the Reviewer reviews ...
Minors: 5 open, 0 resolved (not listed)
Parse problem: plan.md: row RV-1 has severity "The plan uses the state unit id `wo-list-filter` and notes it is U-1 in the workflow plan. Whether `state.json` can hold depth per stage (test Comprehensive, delivery Minimal) is the Orchestrator's to confirm; the plan does not depend on it"
Parse problem: plan.md: row RV-2 has severity '`pipeline.py plan --feature 5` and `aisdlc.py state check` were not run (no shell). The Orchestrator runs them and reports any problem'
Parse problem: plan.md: row RV-3 has severity 'They are verification tasks owned by the Tester but carry stage `build` because T-5 cannot start before them. If the Orchestrator prefers them as stage `test`, T-5 must stop depending on them and the ADR failure route loses its place before the controller. Default: stage `build`'
Parse problem: plan.md: row RV-4 has severity 'Section 1 says "one controller method, one service method". The file list in section 2 of this plan (four new files, two new classes plus the DTO and the controller) replaces it. Section 1 of `workflow-plan.md` is not edited by the planner. The Orchestrator may ask the Architect for a corrected workflow plan'
Parse problem: plan.md: row RV-5 has severity 'T-v1 and T-v2 use a nested `@TestConfiguration` probe so no other test context gains a handler. The T-v2 probe is deleted after its result is recorded, because the real `JobListController` would clash with it. Deleting a file created in this feature is not an edit of a baseline test. Confirm'
Changed since last gate: first card for this stage, no earlier version
Waivers needing owner sign-off: none
