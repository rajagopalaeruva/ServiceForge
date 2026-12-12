GATE CARD  feature-005  stage review  attempt 1  version not tracked
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: not tracked (no file or ADR output in this stage)
Open Blockers (0):
Open Majors (5):
- RV-61 T-14 and T-17, Depends on cell: The cell lists T-4, T-16, T-19, T-v3 but not T-15, while the Done check says "Run after T-15 is `Built`" an...
- RV-62 T-7, T-8, T-9, T-18 (Depends T-1 only; Order paragraph; s...: The cells allow these test-stage tasks to start right after T-1, and the prose says "may be written alongsi...
- RV-63 Section 2 "Traceability waivers" and T-12 done check: `--...: The working agreement requires PowerShell-safe commands. In PowerShell an unquoted `a,b,c` is an array, and...
- RV-64 T-2 done check, existing tests pinned to the old `/api/jo...: Today `GET /api/jobs` has no handler. T-2 checks only which classes map the path, so a test that expects 40...
- RV-65 T-9 (AC-36, EC-35) and T-18 data in the shared store: These tests save jobs directly for technicians 1, 2 and 10, with chosen times, and the store has no remove ...
Open Questions (7):
- RV-46 Carried DR-22 and recheck OQ-A: read `status` once: Rule or ADR-020 is the owner's choice
- RV-47 Carried DR-23 and recheck OQ-B: AC-37 (and AC-34) proved ...: AC-34 allows a unit-level test; AC-37 says "requested". Applies to AC-37 only in wording
- RV-53 Carried old RV-36: Status-cell edits after approval need ...: Cannot be read from the plan; no check was read
- RV-57 Carried old RV-40: does the gate card read every table of...: Not run by the planner
- RV-59 Checkers not run: `pipeline.py plan --feature 5`, `traceability`, `state check`, `state card` and any `mvn`, `git` or `npm` c...
- RV-60 Carried defaults: no live-check task (old RV-8) and `Feat...: Owner has not changed either
- RV-73 T-6: section 4a "New-files-only diff and rerun" cell, ite...: The cell proves "every test that passed at baseline passes again" with totals only (318 run, 0 failed, agai...
Minors: 12 open, 10 resolved (not listed)
Parse problem: plan.md: row RV-79 has severity 'n/a'
Changed since last gate: not tracked
Note: section 'review-findings' lives in plan.md: findings read, no snapshot
Waivers needing owner sign-off: none
