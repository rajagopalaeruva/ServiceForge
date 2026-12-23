GATE CARD  feature-004  stage plan  attempt 2  version v2 (9e6cced5)
Result: NOT CHECKED (no review table found)
Script checks:
- state check: PASS
- entry gate Planner: PASS
- plan coverage: PASS
Review of this version: STALE, the artifact changed after v1 was reviewed; counts below may be from the older version
Findings: not checked (no RV or DR review table found)
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 0 resolved (not listed)
Changed since last gate (v1): plan.md +10 -9
    --- v1/plan.md
    +++ now/plan.md
    @@ -4,8 +4,8 @@
     |---|---|
    -| **Feature / spec** | `sdlc-docs/state/workflows/feature-004/spec.md` (Status `Approved`, version 1.0) |
    +| **Feature / spec** | `sdlc-docs/state/workflows/feature-004/spec.md` (Status `Approved`, version 1.1) |
     | **ADRs** | ADR-025, ADR-026, ADR-027 (all `accepted`) |
    -| **Status** | In Review |
    -| **Version** | 0.1 |
    +| **Status** | Approved |
    +| **Version** | 0.2 |
     | **Planner** | architect-agent (Planner duty) |
    -| **Approved by** | |
    +| **Approved by** | Rajagopal Aeruva |
     ## 1. Coverage rule
    @@ -27,3 +27,3 @@
     | T-5 | Frontend: types, badge, tooltip, priority select | FR-13 to FR-16, FR-17, NFR-3 | T-4 | Developer | Spec FR-13 to FR-16, AC-23 to AC-27, `types.ts`, `lib/jobs.ts`, `TechnicianCalendar.tsx`, `services/technicianService.ts` | `Job` gets the five fields (optional, RV-16) and `BookJobRequest` gets `priority`; one badge per job with priority text, `slaState` text and a symbol that differs for `BREACHED`, `AT_RISK` and `ON_TRACK`; tooltip of the badge holds `slaDueAt` as local `YYYY-MM-DD HH:mm`; a priority select (P1, P2, P3, P3 selected) in the booking form, sent as `priority`. The frontend holds no SLA threshold and no state rule: it shows what the API sends | `npm run build` (cwd `frontend`) green; `npx vitest run` shows the existing frontend suites pass with no edit | none | Todo | build |
    -| T-t1 | Calculator unit tests (due times, states, boundary pins) | FR-5 to FR-9, FR-12, NFR-1, ADR-025 | T-1 | Independent test writer (sub-agent) | Spec section 6 and 7, ADR-025 Confirmation (not the implementation) | `backend/src/test/java/com/serviceforge/model/SlaCalculatorTest.java`. Tags: `F4_AC_5_`, `F4_AC_6_` (P1, with Friday 22:00 case), `F4_AC_7_`, `F4_AC_8_`, `F4_AC_9_` (P2 weekend and 08:00, 17:00, 20:00), `F4_AC_10_`, `F4_AC_11_` (P3 Saturday and Sunday), `F4_AC_12_` (12:59, 13:00, 13:01, 14:00, 14:01), `F4_AC_13_`, `F4_AC_14_`, `F4_AC_15_`, `F4_AC_33_` (23:15, 23:16), `F4_EC_1_` to `F4_EC_5_`, `F4_EC_9_`; a sub-second `now` and the integer boundary (remaining x 4 equals the window is ON_TRACK, one second less is AT_RISK) | `mvn -B test "-Dtest=SlaCalculatorTest"` green; every tag above present (`pipeline.py traceability --feature 4`). These are the tests that pin the AT_RISK boundary (section 5 R-1) | none | Todo | test |
    +| T-t1 | Calculator unit tests (due times, states, boundary pins) | FR-5 to FR-9, FR-12, NFR-1, ADR-025 | T-1 | Independent test writer (sub-agent) | Spec section 6 and 7, ADR-025 Confirmation (not the implementation) | `backend/src/test/java/com/serviceforge/model/SlaCalculatorTest.java`. Tags: `F4_AC_5_`, `F4_AC_6_` (P1, with Friday 22:00 case), `F4_AC_7_`, `F4_AC_8_`, `F4_AC_9_` (P2 weekend and 08:00, 17:00, 20:00), `F4_AC_10_`, `F4_AC_11_` (P3 Saturday and Sunday), `F4_AC_12_` (11:59, 12:00, 12:01, 14:00, 14:01), `F4_AC_13_`, `F4_AC_14_`, `F4_AC_15_`, `F4_AC_33_` (Sunday 05:30, 05:31), `F4_EC_1_` to `F4_EC_5_`, `F4_EC_9_`; a sub-second `now` and the integer boundary (remaining x 2 equals the window is ON_TRACK, one second less is AT_RISK) | `mvn -B test "-Dtest=SlaCalculatorTest"` green; every tag above present (`pipeline.py traceability --feature 4`). These are the tests that pin the AT_RISK boundary (section 5 R-1) | none | Todo | test |
     | T-t2 | HTTP tests for booking: priority, errors, order, response fields | FR-1 to FR-4, FR-11, FR-17, NFR-2, ADR-026, ADR-027 | T-4, T-ppins | Independent test writer (sub-agent) | Spec AC-1 to AC-5, AC-19, AC-29 to AC-31, EC-6 to EC-8; a test `Clock` bean as proved by T-vclock | Tests in the style of `Feature3HttpSupport` (MockMvc, no port): `F4_AC_1_` (P1, P2, P3), `F4_AC_2_`, `F4_AC_3_` (the eight values, exact message, list unchanged), `F4_AC_4_` (status body with `priority`), `F4_AC_5_` (clock fixed at 2026-12-17T10:00), `F4_AC_19_`, `F4_AC_29_` (unknown technician; conflict), `F4_AC_30_`, `F4_AC_31_`, `F4_EC_6_`, `F4_EC_7_` (malformed JSON unchanged), `F4_EC_8_` (past `startTime`) | `mvn -B test "-Dtest=Feature4BookingHttpTest"` green; message equals `priority must be P1, P2 or P3` and never contains the sent value (NFR-2) | none | Todo | test |
    @@ -54,3 +54,3 @@
     |---|---|---|---|---|
    -| R-1 | **AT_RISK threshold lives in one place.** The 25 percent rule is one constant, `SlaCalculator.AT_RISK_REMAINING_PERCENT` (value 25), in `model/SlaCalculator.java`. It is owned by task **T-1**; the integer comparison is written from this constant, not as a second literal. Nothing else holds the number: not the services, mapper, controllers or the frontend. The boundary tests that pin it are `F4_AC_12_` and `F4_AC_33_` and the integer-boundary test, all in `SlaCalculatorTest` (T-t1). A spec change to the threshold edits T-1's constant, the boundary values in those tests, spec A-3, A-4, AC-12, AC-33 and ADR-025 (WR-2 of the workflow plan). | Search `backend/src/main` for the literal 25 in SLA code: one hit | Developer (T-1) | Open |
    +| R-1 | **AT_RISK threshold lives in one place.** The AT_RISK percent rule (50 percent since spec 1.1) is one constant, `SlaCalculator.AT_RISK_REMAINING_PERCENT` (value 50), in `model/SlaCalculator.java`. It is owned by task **T-1**; the integer comparison is written from this constant, not as a second literal. Nothing else holds the number: not the services, mapper, controllers or the frontend. The boundary tests that pin it are `F4_AC_12_` and `F4_AC_33_` and the integer-boundary test, all in `SlaCalculatorTest` (T-t1). A spec change to the threshold edits T-1's constant, the boundary values in those tests, spec A-3, A-4, AC-12, AC-33 and ADR-025 (WR-2 of the workflow plan). | Search `backend/src/main` for the literal 50 in SLA code: one hit | Developer (T-1) | Open |
     | R-2 | A test binds port 8080 by mistake | The test-run rules in section 2; T-vbase and T-t5 search | Tester | Open |
    @@ -75,3 +75,3 @@
     | RV-14 | Waiver: AC-28 | No test carries a `F4_AC_28_` tag. AC-28 says the old suites pass unchanged; proof is the full green run, the `git diff` check in T-ppins and the T-t5 diff stat, not one test. Proposed waiver: `--waive AC-28`. Reason: a regression criterion over other tests. Owner signs off. | architect-agent | Owner to sign off. | Open |
    -| RV-15 | ADR-025 text vs R-1 | ADR-025 writes the comparison as remaining x 4 against the window. Plan asks for the constant `AT_RISK_REMAINING_PERCENT` (25), so the code is `remaining x 100 >= window x 25` (same result in integers). No ADR change needed unless the owner wants the x 4 form. | architect-agent | Proposed default. | Open |
    +| RV-15 | ADR-025 text vs R-1 | ADR-025 writes the comparison as remaining x 2 against the window. Plan asks for the constant `AT_RISK_REMAINING_PERCENT` (50), so the code is `remaining x 100 >= window x 50` (same result in integers). No ADR change needed unless the owner wants the x 2 form. | architect-agent | Proposed default. | Open |
     | RV-16 | Frontend `Job` type | Default: the five new fields are optional in `Job` so old fixtures still compile under `tsc --noEmit` (AC-28). If the owner wants them required, fixtures need edits that AC-28 does not allow. | architect-agent | Proposed default. | Open |
    ... full diff: gates/plan-2.diff
Waivers needing owner sign-off: none
