GATE CARD  feature-006  stage workflow-planning  attempt 2  version v2 (015dc3dd)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: STALE, the artifact changed after v1 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (2):
- RV-16 Section 2, U-5 plan detail ("Test isolation task"); secti...: The isolation rule covers only the status-changing class. The "pristine" ACs (45 jobs, all `SCHEDULED`) are...
- RV-27 Reopens RV-16. Section 2a (list of ACs under the isolatio...: The list is not complete. (a) AC-3 asserts that technician 1 has exactly the two jobs 1 and 2 in that order...
Open Questions (0):
Minors: 10 open, 12 resolved (not listed)
Changed since last gate (v1): planning/workflow-plan.md +84 -19
    --- v1/planning/workflow-plan.md
    +++ now/planning/workflow-plan.md
    @@ -2,4 +2,4 @@
     
    -Stage: workflow-planning. Owner: architect-agent. Status: Draft for review. No approval is recorded here.
    -Source: `spec.md` v0.8 (Approved), `planning/stories.md` (ST-1 to ST-13), `planning/personas.md`.
    +Stage: workflow-planning. Owner: architect-agent. Status: Draft for review (RV-14 to RV-25 answered, not yet re-reviewed). No approval is recorded here.
    +Source: `spec.md` v0.9 (Approved, 36 FR, 48 AC), `planning/stories.md` (ST-1 to ST-14), `planning/personas.md`. Redone after the v0.9 status filter (FR-31 to FR-36); v0.8 units u-1 to u-4 keep their ids.
     Depth rules: `ai-sdlc/stages/common/depth-levels.md`.
    @@ -11,4 +11,4 @@
     | User Stories | Done earlier (`planning/stories.md`) | n/a | Not decided here. |
    -| Solution Design (the `adr` stage) | EXECUTE | standard | The breaking change from a JSON array to a page object, strict parameter parsing (A-17, repeated parameters, `page` before `size`, 404 before 400) and the stable two-key order (FR-18) have real alternatives to compare. One concern per ADR. The test-framework choice for the frontend is already fixed by the owner (Q-2 option A, FR-27), so it gets no option comparison. Not comprehensive: no database, no new service, one endpoint, in-memory. |
    -| Technical Design (the `plan` stage) | EXECUTE | standard | Four units with dependencies, a per-method test edit list for FR-26, and three frontend config files. The plan states the depth per unit in section 3. |
    +| Solution Design (the `adr` stage) | EXECUTE | standard | The breaking change from a JSON array to a page object, strict parameter parsing (A-17, repeated parameters, `page` before `size`, 404 before 400) and the stable two-key order (FR-18) have real alternatives to compare. One concern per ADR. v0.9 adds one new ADR (ADR-024, the `status` filter: parsing, check order `page`, `size`, `status`, filter before count and slice). ADR-024 EXTENDS ADR-021 and ADR-022 and does not supersede them. The owner ruled that reading (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction), as for ADR-016 and ADR-001. Accepted ADRs are not edited. ADR-024 must list each statement it amends: ADR-021 "only `page` and `size` are read" and "page then size"; ADR-022 "`totalItems` counts every status". `_index.md` gets a pointer on the ADR-021 and ADR-022 rows to ADR-024 (an index edit, not an ADR edit). The test-isolation rule (RV-72) is not an ADR: it is a test-setup rule, carried by this plan (section 2a). Spec R-8 stays a known wording error and the plan rule is the authority (owner decision, 2026-12-13); there is no spec v0.10. The test-framework choice for the frontend is already fixed by the owner (Q-2 option A, FR-27), so it gets no option comparison. Not comprehensive: no database, no new service, one endpoint, in-memory. |
    +| Technical Design (the `plan` stage) | EXECUTE | standard | Five units with dependencies, a per-method test edit list for FR-26, and three frontend config files. The plan states the depth per unit in section 3. |
     | Deployment | Not applicable | n/a | Not a stage of the feature workflow. |
    @@ -25,3 +25,40 @@
     | U-3 | frontend-test-setup | FR-27 to FR-30; ST-13 | none | Dev dependencies and Karma and Jasmine config only. No runtime change. Can run in parallel with U-1 and U-2. |
    -| U-4 | calendar-paging | FR-21, FR-22, FR-25; ST-9, ST-10 | U-1 (contract), U-3 (spec runner) | Calendar loads all pages with `size=100`, shows "Could not load jobs." on any failed page. Its specs need U-3. |
    +| U-4 | calendar-paging | FR-21, FR-22, FR-25, FR-36; ST-9, ST-10 | U-1 (contract), U-3 (spec runner) | Calendar loads all pages with `size=100`, sends no `status`, shows "Could not load jobs." on any failed page. Its specs need U-3 and assert no `status` (AC-21, AC-22). |
    +| U-5 | status-filter | FR-31 to FR-35; the `status` part of FR-5, FR-6, FR-13, FR-14, FR-17 (those FRs are counted in U-1, see 2b); ST-14; AC-38 to AC-48 | U-1 | Needs the U-1 page DTO, parser and seed. Kept apart from U-1 as a unit of review and build order, and because its tests change job status, which cannot be undone (separate test class, section 2a). U-5 edits U-1 code: the controller method and the service signature gain `status` (RV-20). ADR-024 fixes that signature once, so it is written once and not guessed in U-1; U-1's HTTP tests send no `status` and keep passing. The unit stays separate unless the owner asks to merge it. Does not depend on U-2 (its tests use only `items`). |
    +
    +### 2a. Test isolation rule (RV-72, RV-16; replaces spec R-8 wording)
    +
    +A closed job never returns to `SCHEDULED`, so tests cannot restore status. The rule covers every test class that counts exactly 45 jobs of technician 2, 2 of technician 1, or all-`SCHEDULED` jobs, including U-1's own: AC-1, AC-2, AC-4, AC-5, AC-6, AC-7, AC-10, AC-12, AC-17, AC-20, AC-25, AC-28, AC-30 and the U-5 classes (AC-38, AC-41 first part, AC-46, AC-48).
    +- Such a class gets a fresh context with `@DirtiesContext(classMode = BEFORE_CLASS)`. A class that changes status or books a job for technician 1 or 2 also gets `AFTER_CLASS`, so no later class sees the change. Cost: one extra Spring startup per such class. The plan stage names the tasks and may merge read-only count tests into one class to limit startups.
    +- The status-changing U-5 class (AC-39, AC-40, AC-41 second part, AC-47) creates job X and job Y once for the class (for example the 2040-03-01 and 2040-03-02 jobs). Its tests do not depend on method order beyond that setup.
    +- FR-26 edited tests must not share a context with the status-changing class.
    +- AC-18 inserts jobs directly and removes them, or uses its own store instance.
    +
    ... full diff: gates/workflow-planning-2.diff
Waivers needing owner sign-off: none
