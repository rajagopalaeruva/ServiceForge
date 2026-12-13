# Feature 6 workflow plan (tech-jobs-paging)

Stage: workflow-planning. Owner: architect-agent. Status: Draft for review. No approval is recorded here.
Source: `spec.md` v0.8 (Approved), `planning/stories.md` (ST-1 to ST-13), `planning/personas.md`.
Depth rules: `ai-sdlc/stages/common/depth-levels.md`.

## 1. Stage selection

| Stage | Decision | Depth | Reason |
|---|---|---|---|
| User Stories | Done earlier (`planning/stories.md`) | n/a | Not decided here. |
| Solution Design (the `adr` stage) | EXECUTE | standard | The breaking change from a JSON array to a page object, strict parameter parsing (A-17, repeated parameters, `page` before `size`, 404 before 400) and the stable two-key order (FR-18) have real alternatives to compare. One concern per ADR. The test-framework choice for the frontend is already fixed by the owner (Q-2 option A, FR-27), so it gets no option comparison. Not comprehensive: no database, no new service, one endpoint, in-memory. |
| Technical Design (the `plan` stage) | EXECUTE | standard | Four units with dependencies, a per-method test edit list for FR-26, and three frontend config files. The plan states the depth per unit in section 3. |
| Deployment | Not applicable | n/a | Not a stage of the feature workflow. |
| Maintenance | Not applicable | n/a | Not a stage of the feature workflow. |

## 2. Units of work

Order is the build order. A single unit was rejected: the backend contract, the seed and test edits, the frontend test setup and the calendar change have different owners of risk, different checks (`mvn` against `npm`) and different review focus.

| Unit | Name | Covers | Depends on | Why a separate unit |
|---|---|---|---|---|
| U-1 | backend-paging | FR-1 to FR-20, FR-23, FR-24; ST-1 to ST-8, ST-11, ST-12 (shape part) | none | Defines the response contract that U-4 consumes. Includes the FR-20 seed (technician 2 with 45 jobs), because AC-1, AC-2, AC-4, AC-5, AC-6, AC-7, AC-10, AC-12, AC-17 and AC-25 need it and AC-20 checks it. FR-24 tests move to `items` in the same unit. Seed-hit tests are fixed in U-2, so the full backend suite is green only after U-2. |
| U-2 | seed-and-test-edits | FR-26; ST-12 (seed part) | U-1 | The seed change (44 jobs for technician 2, 45 in total) touches many existing tests. Each edit is listed by file and method and may change only a count, total or id literal. Kept apart so that review can check the edit list alone. The seed itself is in U-1. |
| U-3 | frontend-test-setup | FR-27 to FR-30; ST-13 | none | Dev dependencies and Karma and Jasmine config only. No runtime change. Can run in parallel with U-1 and U-2. |
| U-4 | calendar-paging | FR-21, FR-22, FR-25; ST-9, ST-10 | U-1 (contract), U-3 (spec runner) | Calendar loads all pages with `size=100`, shows "Could not load jobs." on any failed page. Its specs need U-3. |

Per-unit depth for the plan stage (all within the stage depth `standard`):

| Unit | Plan detail |
|---|---|
| U-1 | Standard: tasks per concern (parameters, ordering, errors, response), each with AC ids. |
| U-2 | Standard, with the full FR-26 list by file and method (no seed work). Minimal prose, maximal precision. |
| U-3 | Minimal: config-only tasks with the AC-35 to AC-37 checks. |
| U-4 | Standard: service loop, error handling, two specs. |

## 3. Flow

Text description: U-1 and U-3 start first. U-2 (the FR-26 test edits) follows U-1, which already holds the seed. U-4 waits for U-1 and U-3. All four feed the test and review stages. The stages in order are solution design, technical design, build, test, review.

```mermaid
flowchart TD
    WP["Workflow planning"] --> SD["Solution design (adr, standard)"]
    SD --> TD["Technical design (plan, standard)"]
    TD --> U1["U-1 backend-paging"]
    TD --> U3["U-3 frontend-test-setup"]
    U1 --> U2["U-2 seed-and-test-edits"]
    U1 --> U4["U-4 calendar-paging"]
    U3 --> U4
    U2 --> TEST["Test"]
    U4 --> TEST
    TEST --> REV["Review and merge"]
```

## 4. Facts for later stages

1. **FR-26 is `Proposed` in the approved spec (v0.8).** AC-23 and AC-34 (Must) and the Definition of Done depend on it. The owner decided on 2026-12-13 to carry it to the plan gate (recorded by the assistant on the owner's instruction). The plan must list the edited tests by file and method and flag FR-26 as awaiting the owner's confirmation at the plan gate. It is not confirmed by this document.
2. **The MCP client is out of scope** (R-5, A-18, D-5, DEP-6). Nothing under `tools/` is touched. It breaks after this feature ships until the follow-up feature. No unit, ADR or task may change it.
3. **The frontend has no test setup yet** (DEP-4, DEP-7). FR-27 to FR-30 add the seven dev dependencies, the `test` script, the `test` target and `tsconfig.spec.json`. No runtime dependency may be added (FR-30). These dependencies are fixed by the owner (Q-2 option A), so the ADR stage should not reopen them.
4. The frontend spec files named in the Definition of Done (AC-21, AC-22, AC-31 to AC-33) are new. There is no existing frontend test to keep or edit.
5. Seed jobs must obey the buffered interval and the 409 rules (DEP-1). Technician 3 keeps no jobs; jobs 1 to 3 are unchanged.
6. Checks must not use port 8080 (working agreement).
7. The plan must fix the number of frontend specs N (AC-35, at least 5).
8. The plan must carry the R-3 search commands and the full-suite result that found the FR-26 methods (AC-34).

## 5. Values for `state set-plan` (not recorded by this agent)

- adr depth: `standard`
- plan depth: `standard`
- Recorded unit ids: `u-1-backend-paging`, `u-2-seed-and-test-edits`, `u-3-frontend-test-setup`, `u-4-calendar-paging`
- U-1 to U-4 in this file are short names for these ids, in that order. Later stages cite the recorded ids where a tool matches them.

## 6. Validation of this file

Mermaid checked by hand against `ai-sdlc/stages/common/content-validation.md`: labels with special characters are quoted, there are no subgraphs, and node ids (`WP`, `SD`, `TD`, `U1` to `U4`, `TEST`, `REV`) are not reserved words. Code fences and table column counts are balanced. A mermaid renderer was not run.

## 7. Review log

Plan-mode review of this workflow plan by reviewer-agent. Checked: stage selection table against `ai-sdlc/stages/planning/workflow-planning.md` and `depth-levels.md`; FR-1 to FR-30 coverage by unit against spec v0.8 section 5 and `planning/stories.md` traceability rows; AC-1 to AC-5, AC-12, AC-25 preconditions against unit order; Mermaid syntax by reading; the carried facts. Script checks were not repeated.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Section 2, U-1 "Depends on: none" and U-2 "Depends on: U-1" | Major | U-1 covers FR-1 to FR-6, FR-12, FR-14, but AC-1, AC-2, AC-4, AC-5, AC-6, AC-7, AC-10, AC-12 and AC-25 are written "given the seeded technician 2 with 45 jobs (FR-20)". FR-20 sits in U-2, which runs after U-1. A later stage would build U-1 and find its own acceptance tests cannot pass. State how this is handled: move the FR-20 seed itself into U-1 (leaving only the FR-26 test-edit list in U-2), or say that U-1's technician 2 checks run after U-2 and U-1 is not "done" before. Update the dependency column and the Mermaid diagram to match. | reviewer-agent (plan) | FR-20 and ST-11 moved into U-1 (section 2). U-2 keeps FR-26 and the seed-hit test edits only. FR-1 to FR-20, FR-23, FR-24 in U-1; each FR is in one unit. Dependencies unchanged (U-1 none, U-2 on U-1) and still match the diagram. Note added that the full backend suite is green only after U-2. | Resolved |
| RV-2 | Section 5 and the recorded state (`u-1-backend-paging` to `u-4-calendar-paging`) | Minor | Section 5 lists "U-1 backend-paging" while the recorded unit ids are lowercase and hyphenated. The case difference does not change meaning if the later stages read ids from `state.json`. It would mislead only if a task or ADR cites "U-1" and a tool matches the recorded id exactly. Write the recorded ids in section 5 and note that U-1 to U-4 in this file are short names for them. | reviewer-agent (plan) | Section 5 now lists the four recorded ids and says U-1 to U-4 are short names for them. | Resolved |
| RV-3 | Section 4, facts for later stages | Minor | AC-35 requires the plan to fix the number of frontend specs N (at least 5), and AC-34 requires the plan to carry the R-3 search commands with the full-suite result that found the FR-26 methods. Neither is in the facts list. Add both as obligations of the plan stage. | reviewer-agent (plan) | Facts 7 and 8 added in section 4. | Resolved |
| RV-4 | Section 6 | Minor | The Mermaid diagram was checked by hand and reads as valid (flowchart TD, quoted labels, unique ids, no reserved words). It was not rendered. No change needed unless a renderer is available. | reviewer-agent (plan) | | Open |
| RV-5 | Section 1 stage selection table | n/a | Passed. Every conditional stage has a decision and a reason: User Stories (done), Solution Design (EXECUTE, standard), Technical Design (EXECUTE, standard), Deployment and Maintenance (not applicable). Depths used (standard, minimal) are valid under `depth-levels.md`. | reviewer-agent (plan) | | Resolved |
| RV-6 | Section 2 coverage | n/a | Passed. FR-1 to FR-19, FR-23, FR-24 in U-1; FR-20, FR-26 in U-2; FR-27 to FR-30 in U-3; FR-21, FR-22, FR-25 in U-4. Each of the 30 FRs appears in exactly one unit. Story ids match the traceability rows in `stories.md`. | reviewer-agent (plan) | | Resolved |
| RV-7 | Section 4, facts 1 to 3 | n/a | Passed. FR-26 `Proposed`, carried to the plan gate by the owner's decision of 2026-12-13, and not confirmed by this file. MCP client out of scope (R-5, A-18, D-5, DEP-6). FR-27 to FR-30 carried, with no runtime dependency (FR-30). | reviewer-agent (plan) | | Resolved |
| RV-8 | Re-check of RV-1 (section 2, U-1 and U-2 rows; section 3; spec FR-20, AC-1 to AC-20) | n/a | Confirmed. U-1 now holds FR-20 and ST-11, so AC-1, AC-2, AC-4 to AC-7, AC-10, AC-12, AC-17, AC-20 and AC-25 (all "given technician 2 with 45 jobs") no longer wait on a later unit. U-2 keeps FR-26 and ST-12 (seed part), and its "Depends on U-1" matches the diagram edge U1 to U2. The note that the full backend suite is green only after U-2 is present. | reviewer-agent (plan) | | Resolved |
| RV-9 | Re-check of RV-2 (section 5) | n/a | Confirmed. Section 5 lists `u-1-backend-paging`, `u-2-seed-and-test-edits`, `u-3-frontend-test-setup`, `u-4-calendar-paging` in order and says U-1 to U-4 are short names for them. | reviewer-agent (plan) | | Resolved |
| RV-10 | Re-check of RV-3 (section 4, facts 7 and 8; spec AC-34, AC-35) | n/a | Confirmed. Fact 7 fixes N (AC-35, at least 5) as a plan obligation. Fact 8 carries the R-3 search commands and the full-suite result for the FR-26 methods (AC-34). | reviewer-agent (plan) | | Resolved |
| RV-11 | Re-check of FR coverage, dependencies and diagram (section 2, section 3; spec FR-1 to FR-30) | n/a | Confirmed. U-1 FR-1 to FR-20, FR-23, FR-24 (22 FRs); U-2 FR-26; U-3 FR-27 to FR-30; U-4 FR-21, FR-22, FR-25. That is 30 FRs, each once, none missing. Dependencies (U-1 none, U-2 U-1, U-3 none, U-4 U-1 and U-3) match the diagram edges and the text description. | reviewer-agent (plan) | | Resolved |
| RV-12 | Row RV-6 above (section 7) | Minor | RV-6 still reads "FR-20, FR-26 in U-2", which was true of the earlier version and is false now (FR-20 is in U-1). It is a historical row of a passed check. RV-11 supersedes it. A reader of the log only could be misled, the plan body is not. No change required for the next stage. | reviewer-agent (plan) | | Open |
| RV-13 | Section 2, U-1 row; spec AC-23 and AC-34 | Minor | AC-23 (FR-23, FR-24, FR-26) and AC-34 (FR-24, FR-26) are whole-suite or whole-diff checks. U-1's own ACs (AC-1 to AC-20, AC-24) do not need U-2. The existing note says only that the suite is green after U-2. The plan stage may state that AC-23 and AC-34 are verified at the end of U-2, not at the end of U-1. Optional. | reviewer-agent (plan) | | Open |
