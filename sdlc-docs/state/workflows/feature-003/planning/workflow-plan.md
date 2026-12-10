# Workflow plan: feature-003, Job status change

Stage: workflow-planning, owner: architect-agent. Inputs: `sdlc-docs/state/workflows/feature-003/spec.md` (version 0.2; header says Approved, but the section 12 sign-off table is blank, see section 6 "Spec status") and `sdlc-docs/state/workflows/feature-003/planning/stories.md`. Workflow definition: `ai-sdlc/workflows/feature.yaml` (0.3.0).

This plan selects stages, depths and units. It contains no design and no code. It is a recommendation: the human may override any row. Status: In Review (not approved; approval is the human's).

## 1. Scope in one paragraph

One new endpoint, `PATCH /api/jobs/{jobId}/status`, moving a `SCHEDULED` job to `COMPLETED` or `CANCELLED`, with 400, 404 and 409 rejections as `ApiError`. 13 FR, 31 AC (all Must), 14 EC, 3 active NFR (NFR-1, NFR-3, NFR-4). Backend only, in-memory, single instance. Affects behaviour shared with Feature 1 (the existing job listing and booking paths) and Feature 2 (the reservation paths). Which layers change, and any design choice, are left to the `adr` and `plan` stages.

## 2. Stage selection

Classification is taken from `ai-sdlc/workflows/feature.yaml`. Only `user-stories` is CONDITIONAL there.

| Stage | Classification | Decision | Depth | Reason |
|---|---|---|---|---|
| requirements | ALWAYS | EXECUTE (done) | n/a | Spec 0.2 exists. |
| user-stories | CONDITIONAL | EXECUTE (done) | n/a | Criterion applied: new user-facing functionality (a status change on a job); the case is borderline for a backend-only change, and borderline favours inclusion. `planning/stories.md` exists. |
| workflow-planning | ALWAYS | EXECUTE (this document) | n/a | Always runs. |
| adr (Solution Design) | ALWAYS | EXECUTE | standard | FR-12 (exactly one 200 for concurrent requests) and G-5 (a reservation and a status change are not coordinated, because the parts lock does not guard job reads and the job list is read without it, RV-46; spec G-5, DEP-6, R-4) are likely to need a design choice on how job status is written and guarded. FR-4 to FR-9 may need a decision on error mapping. The Architect applies the significance test and may conclude that some of this is settled by an accepted ADR. If no decision passes the test, the stage takes the 'no ADR needed' route of `adr-generation-skill`. Standard, not comprehensive: one endpoint, one field, no new dependency. |
| design-review | ALWAYS | EXECUTE | standard | Always follows `adr`. Depth is inherited from `adr` (standard): the Reviewer in design mode checks any proposed ADR, or the recorded reason on the 'no ADR needed' route. |
| plan (Technical Design) | ALWAYS | EXECUTE | standard | Standard, not minimal, even for one unit: 31 AC and 14 EC must each map to a test task, and ADR claims not yet proved need verification tasks (`T-v`). The plan and its coverage check (`pipeline.py plan`) are required whatever the depth. |
| build | ALWAYS | EXECUTE | standard | Small backend change to existing job listing, booking and reservation behaviour shared with Features 1 and 2. The layers affected are left to the `adr` and `plan` stages. Not minimal: NFR-4 and AC-16 require existing suites to pass unchanged. |
| test | ALWAYS | EXECUTE | standard | 31 Must AC, including a 20-job concurrency test (AC-14) and a stock-invariant assertion (NFR-3). Tester writes the independent tests. |
| review | ALWAYS | EXECUTE | standard | Code review for quality and security against the team rules. Not comprehensive: no access control or persistence is in scope (G-2). |
| Deployment | n/a | Not applicable | n/a | Not a stage of the feature workflow. |
| Maintenance | n/a | Not applicable | n/a | Not a stage of the feature workflow. |

Solution Design decision (for the depth of the `adr` stage): EXECUTE, standard. Technical Design decision (for the depth of the `plan` stage): EXECUTE, standard, one unit.

## 3. Units of work

| Order | Unit id | Covers | Why this grouping |
|---|---|---|---|
| 1 | `job-status-change` | US-1 to US-5; FR-1 to FR-13; AC-1 to AC-31; NFR-1, NFR-3, NFR-4 | One endpoint and one field. The rejection rules, the concurrency rule and the reservation interaction all act on the same write path, so splitting them would create units that cannot be designed or tested alone. A single unit is the right size. |

## 4. Flow

```mermaid
flowchart TD
    REQ["requirements (done)"] --> US["user-stories (done)"]
    US --> WP["workflow-planning (this plan)"]
    WP --> G1{"Human approves plan"}
    G1 --> ADR["adr: standard, unit job-status-change"]
    ADR --> DR["design-review"]
    DR --> G2{"Human accepts ADRs"}
    G2 --> PLAN["plan: standard"]
    PLAN --> G3{"Human approves plan.md"}
    G3 --> BUILD["build: standard"]
    BUILD --> TEST["test: standard"]
    TEST --> G4{"Human approves test evidence"}
    G4 --> REVIEW["review: standard"]
    REVIEW --> G5{"Human approves merge"}
    DR -. "rework, cap 2" .-> ADR
    TEST -. "rework, cap 2" .-> BUILD
    REVIEW -. "rework, cap 2" .-> BUILD
```

Source of the loops: the dotted rework edges come from the failure rule in `ai-sdlc/docs/orchestration.md` (a failure returns to the owning stage), not from `feature.yaml`, which has no rework field.

Text alternative: requirements and user-stories are done. Workflow planning comes next and needs human approval. Then adr, design-review (human accepts the ADRs), plan (human approves), build, test (human approves evidence) and review (human approves the merge). Failed design review goes back to adr. Failed test or review goes back to build. Each loop is limited to 2 rounds.

Validation per `ai-sdlc/stages/common/content-validation.md`: all node ids are unique and not reserved words (`REQ`, `US`, `WP`, `ADR`, `DR`, `PLAN`, `BUILD`, `TEST`, `REVIEW`, `G1` to `G5`); every label is quoted; no subgraph; dotted edges use quoted labels; the code fence is balanced. A Mermaid renderer was not run.

## 5. Rework cap

2 rework rounds per loop (design-review to adr, test to build, review to build). The value 2 is the default in `ai-sdlc/stages/common/state-and-audit.md`, set at workflow planning; it is not in `feature.yaml`. A third failure stops the workflow and goes to the human.

## 6. Risks and watch-list for later stages

Known gaps from the spec, which later stages must carry and must not silently close:

| ID | What to watch | Stage |
|---|---|---|
| G-1 | A cancelled job keeps its reservations and stock. Do not add release logic. AC-11 asserts the kept state. | adr, build, test |
| G-2 | No access control on the endpoint. Do not add any; record it only. | adr, review |
| G-3 | No frontend change. Do not touch `frontend/`. | build, review |
| G-4 | A `COMPLETED` or `CANCELLED` job still blocks its calendar slot. Do not change booking-conflict detection. AC-31 asserts the current behaviour and is replaced only by the separate Feature 1 change request (D-4). | build, test |
| G-5 | A reservation and a status change at the same moment are not coordinated (RV-46: job list read without the parts lock). FR-12 still requires one 200 and one 409 for two status changes on the same job. EC-12 is not tested by design. The Architect decides whether and how the write is guarded; the spec states only the outcome. | adr, test |

Other points:

- **Accepted-ADR guard.** The Architect must check every accepted ADR against the change before writing anything, and must not contradict one. ADR-004 (central `@RestControllerAdvice` `ApiExceptionHandler`; own exception types for 404 and 409) and ADR-001 (one lock, private to one service operation, single instance) look relevant to the error mapping and to FR-12 and G-5. ADR-003 (parts and reservations kept apart from `Job`) is relevant to FR-3 and FR-11. This plan does not decide whether they constrain the design, or how. If a design needs to differ from an accepted ADR, the route is a new superseding ADR for the human, not an edit. The product ADR index lists ADR-001 to ADR-005 as accepted.
- **Existing-ADR guard for the Developer gate.** `_index.md` has no row for feature 3 yet. The gate needs either at least one ADR for feature 3 or a "Features without ADRs" row with a reason.
- **Existing suites unchanged (AC-16, NFR-4, M-2).** No edit or deletion of Feature 1 or Feature 2 tests. Check with the full backend run and `git diff --stat` on existing test files.
- **Error order (FR-9).** The order jobId, body, unknown job, current status, and `SCHEDULED` target on a closed job returning 400 (AC-25), are easy to get wrong. The plan needs explicit tests for AC-12, AC-25, AC-26.
- **Strict body handling (FR-6, AC-19 to AC-24, AC-29).** Non-text, null, wrong-case and extra-field bodies behave differently under lenient JSON parsing. ADR-005 settled this for Feature 2's quantity field only. Do not widen it to Feature 1 by accident (NFR-4).
- **Messages (NFR-1).** No class names, packages or stack traces in any 4xx body, including type-mismatch and unreadable-body cases.
- **Open review rows on the inputs.** Spec rows RV-16 to RV-20 are open minor rows. In `stories.md`, RV-7 and RV-8 (minor) are open, RV-2 is reopened, and RV-5 (is a technician story intended?) is a question for the human. None changes a requirement. The human should clear or accept them. The FR-3, FR-11 and FR-13 story links differ between spec sections 5 and 11 (RV-19(a)), which affects traceability reporting only.
- **Spec status (open item for the human).** Verified result: the spec header says `Approved`, version 0.2. The spec section 12 sign-off table is blank (no name, decision or date). The 0.2 change-log row still says the status stays `In Review`. The human has chosen to record the sign-off himself in spec section 12, and the orchestrator will add a change-log row after that. Until the sign-off is recorded, `python ai-sdlc/scripts/pipeline.py gate --role Architect --feature 3` may fail, and the `adr` stage should not start. The sign-off is not done yet.
- **Tooling.** Run `python ai-sdlc/scripts/pipeline.py gate` for each role and `pipeline.py plan --feature 3` before approval. Use a port other than 8080 for any live check. Tests run after compile, in separate steps.

## 7. Recommended values for `aisdlc.py state set-plan`

- Depth: `standard`
- Units: `job-status-change`

## 8. Review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Stage depths and single unit | Question | Human to confirm the recommendation in section 2 and section 3, or request a different depth or a split. | architect-agent | | Open |
| RV-2 | Rework cap | Question | Default of 2 applied. Human may change it. | architect-agent | | Open |

## 9. Review log

Mode: plan (workflow-planning stage). Reviewer: reviewer-agent. Row IDs continue from section 8 (RV-1 and RV-2 are the architect's questions, left untouched). The reviewer changed nothing outside this section and approves nothing.

Checked against: `ai-sdlc/stages/planning/workflow-planning.md`, `ai-sdlc/stages/common/depth-levels.md`, `ai-sdlc/stages/common/content-validation.md`, `ai-sdlc/stages/common/approval-gates.md`, `ai-sdlc/workflows/feature.yaml` (0.3.0), `ai-sdlc/docs/orchestration.md`, spec `spec.md` 0.2 (header, sections 3 to 13), `planning/stories.md`, the ADR `_index.md`, ADR-001, ADR-003 and ADR-004 (front matter, decision and consequences), and `state.json` (read only).

Passed:
- Stage ids: the nine ids in section 2 (requirements, user-stories, workflow-planning, adr, design-review, plan, build, test, review) equal the nine in `feature.yaml`. Deployment and Maintenance are recorded as not applicable, as the guide requires.
- Gates in the diagram match `approval:` in the yaml: true for workflow-planning, design-review, plan, test, review (G1 to G5); false for adr and build (no gate drawn). Rework edges point to the owning stage (DR to ADR, TEST and REVIEW to BUILD), consistent with the failure rule in `orchestration.md`.
- Mermaid read against the content-validation checklist: unique ids, none reserved, labels quoted, dotted edges `-. "text" .->`, no subgraph, fence balanced, text alternative present. Not rendered by this review either.
- Scope counts match the spec: 13 FR, 31 AC (all Must), 14 EC, active NFR-1, NFR-3, NFR-4 (NFR-2 dropped). The unit `job-status-change` covers US-1 to US-5, FR-1 to FR-13 and AC-1 to AC-31, so the unit list is consistent with the spec and with `stories.md`.
- ADR facts: `_index.md` lists ADR-001 to ADR-005 as accepted. It has no Index row for feature 3, and its "Features without ADRs" table holds only feature 1, so the plan's statement is correct. ADR-001 (one lock, private to one service operation, single instance), ADR-003 (parts and reservations kept apart from `Job`) and ADR-004 (central `@RestControllerAdvice` `ApiExceptionHandler`, own exception types for 404 and 409) are described correctly. ADR-005 is correctly limited to Feature 2's quantity field. The plan hedges and does not decide how they constrain the design.
- Gaps: G-1 to G-5 in section 6 agree with spec section 10 (G-5 as RV-46, EC-12 not tested, FR-12 unchanged). Open review rows are stated correctly: spec RV-16 to RV-20 minor and open; stories RV-7 and RV-8 minor open, RV-2 reopened, RV-5 a question; RV-19(a) is the FR link mismatch.
- No code or design decision found, apart from the leanings in RV-7 below.

Not checked: no Mermaid renderer, `pipeline.py plan`, `pipeline.py gate` or spec lint was run (the reviewer has no shell). `state.json` was read only.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-3 | Section 2, `adr` row, Reason | Major | The row says G-5 is "job state written without the lock that guards job reads, RV-46". Spec G-5, DEP-6 and R-4 say the opposite: the parts lock does not guard job reads, so the job list is read without the parts lock. Section 6 row G-5 states it correctly, so the plan contradicts itself, and the misstatement sits in the reason for EXECUTE. Reword the row to match spec G-5 and section 6. | reviewer-agent (plan) | `adr` row reworded: the parts lock does not guard job reads; the job list is read without it (RV-46); cites spec G-5, DEP-6, R-4. | Closed |
| RV-4 | Section 6, "Spec status"; header line 3 | Major | The plan says it did not re-read the section 12 sign-off table. Verified in this review: the header says `Approved` and version 0.2, but the sign-off table has both rows (Product owner, Reviewer) with no name, decision or date. The 0.2 change-log row says "Status stays `In Review`; sign-off table blank", and no later row records an approval. `state.json` shows the requirements stage approved by Rajagopal Aeruva at 2026-12-10T09:32:50Z, but its note field reads "Request Changes ... revise spec to 0.2", so it does not show that 0.2 itself was approved. `orchestration.md` says `Approved` is set by a human in the sign-off table, and `gate --role Architect` requires it. The plan should state this result instead of "not re-read", list it as an open item for the human (record the sign-off and a change-log row, or confirm the header is authoritative), and note that the `adr` gate may fail until then. | reviewer-agent (plan) | Header line and section 6 "Spec status" now state the verified result as an open item. The human records the sign-off in spec section 12, then the orchestrator adds a change-log row. Gate may fail until then. Sign-off not claimed as done. | Closed |
| RV-5 | Section 2, table columns and `requirements` / `user-stories` rows | Minor | The guide asks for a table of stage, EXECUTE or SKIP, depth and reason, with each CONDITIONAL stage evaluated. The Decision column uses "Already executed", "This document" and "Not applicable". No column says which stages are ALWAYS and which are conditional (only `user-stories` has `conditional: true` in `feature.yaml`). The `user-stories` row gives no criteria-based reason (the yaml criteria say to execute for new user-facing functionality and when borderline). Add a classification column, use EXECUTE for `user-stories` with the criterion that applied, and keep "done" as a note. | reviewer-agent (plan) | Classification column added from `feature.yaml`. `user-stories` is EXECUTE (done) with the criterion applied. | Closed |
| RV-6 | Section 4 diagram (dotted edges), section 5, RV-2 | Minor | The rework loops and the cap of 2 are not in `feature.yaml` (no rework field) or in `orchestration.md` and `approval-gates.md`, which only say failures return to the owning phase and that Request Changes counts a rework cycle. The plan presents "cap 2" as a default but cites no source, and the diagram is claimed to match the workflow. Name where the default comes from, or mark it as a proposal of this plan, and say that the dotted edges come from `orchestration.md` and not from the yaml. | reviewer-agent (plan) | Section 5 names `ai-sdlc/stages/common/state-and-audit.md` as the source of the default 2, set at workflow planning. Section 4 says the dotted edges come from `orchestration.md`, not `feature.yaml`. | Closed |
| RV-7 | Section 1 last sentence; section 2 `build` and `adr` rows | Minor | Wording leans into design before the `adr` stage. The `build` row names the layers to change ("model or data, service, controller, dto, exception mapping"), and section 1 names `MockDataStore` and the lock as touched code. The `adr` row says the requirements "force at least one design choice" and then allows the 'no ADR needed' route. These are Architect and Developer decisions. Describe the affected behaviour (existing job, listing, booking and reservation paths) and say the layers and any choice are left to `adr` and `plan`. | reviewer-agent (plan) | Layer, class and lock names removed from section 1 and the `build` and `adr` rows. Wording now describes affected behaviour and leaves layers and design choices to `adr` and `plan`. | Closed |
| RV-8 | Section 2, `design-review` and `plan` rows, Depth | Minor | `depth-levels.md` asks for depth driven by complexity, risk and scope. The `design-review` row justifies only its position ("Always follows `adr`"), not its depth. The `plan` row justifies standard by AC and EC counts but does not say why it is not minimal for a one-unit change. Add one reason per row, or mark depth as inherited from `adr` and `plan`. | reviewer-agent (plan) | `design-review` row: depth inherited from `adr`. `plan` row: says why standard and not minimal for one unit (31 AC and 14 EC map to test tasks, `T-v` tasks, coverage check). | Closed |
| RV-9 | Section 5; section 4 text alternative; RV-2 in section 8 | Minor | Re-review of the RV-6 fix. The source `ai-sdlc/stages/common/state-and-audit.md` says "default 2 full cycles per stage", and a rework cycle is counted against the stage returned to. Section 5 says "2 rework rounds per loop", and the diagram has two loops into `build` (test and review). Read per stage, `build` has a cap of 2 shared by both loops; read per loop, it has 4. Also, the source says that at the cap the workflow stops, writes the root cause and the options and asks the human, that security and correctness fixes are not suppressed by the cap (they proceed with a note in `audit.md`), and that the gate does not enforce the cap yet. Section 5 says only "a third failure stops the workflow". Use the source's unit (per stage, full cycles), say whether the cap on `build` is shared, and add the security and correctness exception. | reviewer-agent (plan) | | Open |

Re-review: RV-3 to RV-8 verified against the file and the sources and Closed. Facts checked: `state-and-audit.md` states "default 2 full cycles per stage", set at workflow planning; spec section 12 sign-off table is blank (Product owner and Reviewer rows empty) while the header says Approved, and the 0.2 change-log row says the status stays `In Review`; `feature.yaml` 0.3.0 has nine stages, only `user-stories` conditional, approval true for requirements, workflow-planning, design-review, plan, test and review. Sections 1 to 6 were read in full and no other new error was found. Not run: Mermaid renderer, `pipeline.py plan`, `pipeline.py gate`, lint (no shell). `state.json` not touched.

Counts after re-review: Open 1 (RV-9, Minor). Closed RV-3 to RV-8. Earlier counts: Blocker 0, Major 2 (RV-3, RV-4), Minor 4 (RV-5 to RV-8), Question 0 new. Open questions RV-1 and RV-2 in section 8 are still the human's. The plan is not approved by this review.
