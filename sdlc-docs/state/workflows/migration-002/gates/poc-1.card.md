GATE CARD  migration-002  stage poc  attempt 1  version v1 (273a06fe)
Result: ready for the owner to review
Script checks:
- state check: PASS
- gate, plan and traceability checks: SKIPPED (feature workflow only)
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (4):
- RV-3 Machine paths, lines 9 and 10 (check 7): Line 9 had a user-profile path and line 10 a temp-folder log path [redacted here by the developer]. `ai-sdl...
- RV-4 "Byte Buddy, Mockito" and "Framework versions managed by ...: Only the Byte Buddy, Mockito and AssertJ versions say how they were obtained (`mvn -B dependency:tree -Dinc...
- RV-5 Line 15, "Port 8080: not used by any command of mine": assessment.md section 5 requires every later measurement to record whether 8080 was checked and not to read...
- RV-8 rollback.md step 3 (check 6): `git switch -c <branch>-rollback migration-002-base` is run while the working tree may still hold the uncom...
Open Questions (1):
- RV-12 rollback.md "The rollback point"; tag is local: The tag lives only in the local clone unless pushed. If the owner wants the rollback point to survive loss ...
Minors: 7 open, 0 resolved (not listed)
Changed since last gate: first card for this stage, no earlier version
Waivers needing owner sign-off: none
