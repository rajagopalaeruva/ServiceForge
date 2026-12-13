GATE CARD  migration-001  stage assessment  attempt 1  version v1 (3250341a)
Result: ready for the owner to review
Script checks:
- state check: PASS
- gate, plan and traceability checks: SKIPPED (feature workflow only)
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (5):
- RV-1 Baseline numbers, JDK evidence line: The quoted `mvn -v` line contains a personal machine path (`C:\Users\<name>\.jdks\openjdk-17.0.2`). `ai-sdl...
- RV-2 Target stack and compatibility row 1 (Boot 3.2.5 on Java 21): This is the claim the whole migration rests on. The source is the reference page for 3.2.12, and the report...
- RV-3 Removed-API search and row 7: The list of searched APIs has no source. The cited Oracle page is described as a language-changes page, so ...
- RV-4 Compatibility report, missing row: default charset: JDK 18 made UTF-8 the default charset (JEP 400). The surefire properties show this machine runs with Cp1252...
- RV-5 Compatibility rows 3, 4, 5 are `Unknown`; Risks, "No ques...: Compiler plugin, surefire and Mockito/Byte Buddy are the components most likely to fail a JDK 21 build, and...
Open Questions (0):
Minors: 9 open, 0 resolved (not listed)
Changed since last gate: first card for this stage, no earlier version
Waivers needing owner sign-off: none
