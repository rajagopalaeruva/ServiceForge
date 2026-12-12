GATE CARD  feature-005  stage requirements  attempt 1  version v1 (c8ce2cd5)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (1):
- RV-8 Q-8, EC-8, FR-9: reviewer-agent (requirements)
Minors: 0 open, 0 resolved (not listed)
Parse problem: spec.md: row RV-1 has severity 'Confirm consumer list by grep'
Parse problem: spec.md: row RV-2 has severity 'Decide repeated-parameter behaviour'
Parse problem: spec.md: row RV-3 has severity 'Cite upstream decision headings'
Parse problem: spec.md: row RV-4 has severity 'Confirm that excluding `Feature2RestartHttpTest` is acceptable'
Parse problem: spec.md: row RV-5 has severity '**Blocker.** The list does not match the grep run for this review. (a) `Feature2PartsHttpPart1Test` hit once and is not listed. (b) `BookingOverlapRegressionTest` and `Feature2RestartHttpTest` are listed as "probable" readers but had no hit, so that claim is unsupported; remove them or show another reason. (c) `Feature3StatusChangeStateHttpTest` (8 hits) and `Feature3StatusChangeValidationHttpTest` (2) are only covered by "every Feature 3 HTTP test"; name them, as hit counts show direct use beyond `Feature3HttpSupport`. (d) `Feature3CompatibilityHttpTest` and `Feature2RegressionHttpTest` are confirmed (2 and 3 hits). (e) `TechnicianAvailabilityServiceTest` (1), `TechnicianAvailabilityService` (3) and `MockDataStore` (1) are confirmed internals; keep item 5 and mention the main-code callers. Frontend items 1 and 2 are confirmed. Replace section 3 with the confirmed list, then close Q-7 and RV-1.'
Changed since last gate: first card for this stage, no earlier version
Waivers needing owner sign-off: none
