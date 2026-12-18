# Workflow plan: feature-004, SLA tracking for jobs
Stage: workflow-planning, owner: architect-agent (work done in the product session, as the orchestrator allows when the tool cannot nest agents). Inputs: `sdlc-docs/state/workflows/feature-004/spec.md` (version 1.0, 17 FR, 33 AC, lint OK; header Status is still In Review and the section 12 sign-off table is blank, both are the owner's to set) and the workflow definition `ai-sdlc/workflows/feature.yaml` (0.5.0). No user stories file: `user-stories` was skipped on the owner's word; spec section 4 holds US-1 to US-5.
This plan selects stages, depths and units. It contains no design and no code. It is a recommendation: the human may override any row. Status: In Review (approval is the human's).

## 1. Scope in one paragraph
Priority (P1, P2, P3) on booking, `createdAt` from a time source tests can fix, `slaDueAt` per priority (P1 around the clock, P2 business hours, P3 business days), `slaState` computed at read time (five states), `closedAt` stored at status change, the five new fields in the booking, listing and status-change responses, mock-data defaults, and in the React frontend a badge, a due-time hover text and a priority select. 17 FR, 33 AC (all Must), 10 EC, 4 NFR. Brownfield: it touches Feature 1 booking and listing, and amends the Feature 3 status-change response (spec DEP-2). In-memory only, no new dependency, no new page.

## 2. Stage selection
Classification is taken from `ai-sdlc/workflows/feature.yaml`. Only `user-stories` is CONDITIONAL there.
| Stage | Classification | Decision | Depth | Reason |
|---|---|---|---|---|
| requirements | ALWAYS | EXECUTE (done) | n/a | Spec 1.0 approved at the gate by the owner; spec 1.1 (AT_RISK threshold) approved at the redo. |
| user-stories | CONDITIONAL | SKIP (done) | n/a | Skipped on the owner's word; the spec already holds US-1 to US-5 for the user-facing change. |
| workflow-planning | ALWAYS | EXECUTE (this document) | n/a | Always runs. |
| adr (Solution Design) | ALWAYS | EXECUTE | standard | Three design questions need a recorded decision: how business time and the five-state value are computed (FR-6, FR-7, FR-8, FR-9, A-3, A-4), where the single time source lives so tests can fix it (NFR-1), and how `closedAt` is written in the same step as the status change under the ADR-016 lock (FR-10, AC-32). The Architect applies the significance test and keeps ADR-004, ADR-016 and ADR-017 consistent. Standard, not comprehensive: no new dependency or persistence. |
| design-review | ALWAYS | EXECUTE | standard | Always follows `adr`; depth inherited. |
| plan (Technical Design) | ALWAYS | EXECUTE | standard | Standard for two units: 33 AC and 10 EC must each map to a test task; the plan coverage check (`pipeline.py plan`) is required. |
| build | ALWAYS | EXECUTE | standard | Backend and frontend code; the Feature 1 to 3 suites must pass unchanged except whole-body assertions (AC-28). |
| test | ALWAYS | EXECUTE | standard | Backend tests per priority, weekend cases, five states, invalid priority, `closedAt`, a concurrency case (AC-32); frontend tests for badge and form. `e2e-playwright` is not part of this stage (owner runs it by hand). |
| review | ALWAYS | EXECUTE | standard | Code review for quality and security. Not comprehensive: no access control or persistence in scope. |
| commit | ALWAYS | EXECUTE | n/a | Human gate; the commit is made only on the owner's word. |
| push-review | ALWAYS | EXECUTE | n/a | Scan of the range before the owner pushes; no gate. |
| pull-request | ALWAYS | EXECUTE | n/a | Writes the pull-request text only; human gate. |
| Deployment | n/a | Not applicable | n/a | Not a stage of the feature workflow. |
| Maintenance | n/a | Not applicable | n/a | Not a stage of the feature workflow. |
Solution Design decision (depth of `adr`): EXECUTE, standard. Technical Design decision (depth of `plan`): EXECUTE, standard, two units.

## 3. Units of work
| Order | Unit id | Covers | Why this grouping |
|---|---|---|---|
| 1 | `sla-backend` (AC-28 for the backend suites) | US-1, US-2, US-3; FR-1 to FR-12, FR-17; AC-1 to AC-22, AC-28 to AC-33; EC-1 to EC-10; NFR-1, NFR-2, NFR-4 | Priority, time source, due-time rules, derived state and `closedAt` act on one job model and one response shape; split further they could not be tested alone. |
| 2 | `sla-frontend` (AC-28 for the frontend suites) | US-4, US-5; FR-13 to FR-16; AC-23 to AC-27; NFR-3 | Depends on the response fields of unit 1 (a contract, not code). Separate because it builds and tests with `npx vitest run` and `npm` build, not Maven. |

## 4. Flow
```mermaid
flowchart TD
    REQ["requirements (done)"] --> US["user-stories (skipped)"]
    US --> WP["workflow-planning (this plan)"]
    WP --> G1{"Human approves plan"}
    G1 --> ADR["adr: standard"]
    ADR --> DR["design-review"]
    DR --> G2{"Human accepts ADRs"}
    G2 --> PLAN["plan: standard, 2 units"]
    PLAN --> G3{"Human approves plan.md"}
    G3 --> BUILD["build: standard"]
    BUILD --> TEST["test: standard"]
    TEST --> G4{"Human approves test evidence"}
    G4 --> REVIEW["review: standard"]
    REVIEW --> G5{"Human approves review"}
    G5 --> COMMIT["commit"]
    COMMIT --> G6{"Human approves commit"}
    G6 --> PUSH["push-review"]
    PUSH --> PR["pull-request"]
    PR --> G7{"Human approves PR text"}
    DR -. "rework, cap 2" .-> ADR
    TEST -. "rework, cap 2" .-> BUILD
    REVIEW -. "rework, cap 2" .-> BUILD
    G3 -. "spec-change, cap 2" .-> REQ
```
Source of the loops: the dotted rework edges come from the failure rule in `ai-sdlc/docs/orchestration.md` and from KADR-007 (`state spec-change` returns to `requirements`, cap 2 per target stage); `feature.yaml` has no rework field.
Text alternative: requirements is done and user-stories skipped. Workflow planning needs human approval. Then adr, design-review (human accepts the ADRs), plan (human approves), build, test (human approves the evidence), review (human approves), then commit (human approves), push-review, and pull-request (human approves). A failed design review goes back to adr; a failed test or review goes back to build; a spec change goes back to requirements. Each loop is limited to 2 rounds.
Validation per `ai-sdlc/stages/common/content-validation.md`: node ids are unique and not reserved words (`REQ`, `US`, `WP`, `ADR`, `DR`, `PLAN`, `BUILD`, `TEST`, `REVIEW`, `COMMIT`, `PUSH`, `PR`, `G1` to `G7`); every label is quoted; no subgraph; dotted edges use quoted labels; the code fence is balanced. A Mermaid renderer was not run.

## 5. Rework cap
2 rework rounds per target stage (KADR-007; `max_rework` in `config/policies.yaml`). A third failure stops the workflow and goes to the human.

## 6. Risks and watch-list for later stages
| ID | Risk | Where to watch |
|---|---|---|
| WR-1 | Business-hour arithmetic at 09:00, 17:00 and weekend edges (AC-7 to AC-11, AC-33). | `adr`, `test` |
| WR-2 | The AT_RISK threshold (50 percent since spec 1.1) is a number in spec, ADR, plan and tests; a change to it must reach all four. | `adr`, `plan`, `test` |
| WR-3 | Whole-body assertions of booking, listing and status-change responses in the Feature 1 to 3 suites (backend and frontend) may be updated for the new fields (AC-28); no other existing assertion may change. | `build`, `review` |
| WR-4 | Mock jobs read as BREACHED against a real clock (spec R-1), and calendar tests must fix the clock. | `test` |
| WR-5 | `frontend/node_modules` must exist for `npx vitest run`; e2e is run by the owner, never on port 8080. | `build`, `test` |

## 7. Review
| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Section 4 | Minor | No human gate for commit and pull-request in the flow. | Reviewer | G6 and G7 added to the diagram and text | Resolved |
| RV-2 | Section 2 | Minor | commit, push-review, pull-request missing from the table. | Reviewer | Three rows added | Resolved |
| RV-3 | WR-3 | Minor | Watch-list narrower than AC-28. | Reviewer | Wording matches AC-28 | Resolved |
| RV-4 | Section 3 | Question | Which unit owns the frontend part of AC-28. | Reviewer | Unit 2 owns the frontend suites, unit 1 the backend suites (stated in the table) | Resolved |
| RV-5 | Section 7 | Question | Where reviewer rows for workflow-plan.md go. | Reviewer | This section, as proposed | Resolved |
