GATE CARD  feature-004  stage workflow-planning  attempt 1  version v2 (9c0ab80e)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 3 resolved (not listed)
Changed since last gate (v1): planning/workflow-plan.md +22 -6
    --- v1/planning/workflow-plan.md
    +++ now/planning/workflow-plan.md
    @@ -20,2 +20,5 @@
     | review | ALWAYS | EXECUTE | standard | Code review for quality and security. Not comprehensive: no access control or persistence in scope. |
    +| commit | ALWAYS | EXECUTE | n/a | Human gate; the commit is made only on the owner's word. |
    +| push-review | ALWAYS | EXECUTE | n/a | Scan of the range before the owner pushes; no gate. |
    +| pull-request | ALWAYS | EXECUTE | n/a | Writes the pull-request text only; human gate. |
     | Deployment | n/a | Not applicable | n/a | Not a stage of the feature workflow. |
    @@ -27,4 +30,4 @@
     |---|---|---|---|
    -| 1 | `sla-backend` | US-1, US-2, US-3; FR-1 to FR-12, FR-17; AC-1 to AC-22, AC-28 to AC-33; EC-1 to EC-10; NFR-1, NFR-2, NFR-4 | Priority, time source, due-time rules, derived state and `closedAt` act on one job model and one response shape; split further they could not be tested alone. |
    -| 2 | `sla-frontend` | US-4, US-5; FR-13 to FR-16; AC-23 to AC-27; NFR-3 | Depends on the response fields of unit 1 (a contract, not code). Separate because it builds and tests with `npx vitest run` and `npm` build, not Maven. |
    +| 1 | `sla-backend` (AC-28 for the backend suites) | US-1, US-2, US-3; FR-1 to FR-12, FR-17; AC-1 to AC-22, AC-28 to AC-33; EC-1 to EC-10; NFR-1, NFR-2, NFR-4 | Priority, time source, due-time rules, derived state and `closedAt` act on one job model and one response shape; split further they could not be tested alone. |
    +| 2 | `sla-frontend` (AC-28 for the frontend suites) | US-4, US-5; FR-13 to FR-16; AC-23 to AC-27; NFR-3 | Depends on the response fields of unit 1 (a contract, not code). Separate because it builds and tests with `npx vitest run` and `npm` build, not Maven. |
     
    @@ -46,3 +49,7 @@
         REVIEW --> G5{"Human approves review"}
    -    G5 --> COMMIT["commit, push-review, pull-request"]
    +    G5 --> COMMIT["commit"]
    +    COMMIT --> G6{"Human approves commit"}
    +    G6 --> PUSH["push-review"]
    +    PUSH --> PR["pull-request"]
    +    PR --> G7{"Human approves PR text"}
         DR -. "rework, cap 2" .-> ADR
    @@ -53,4 +60,4 @@
     Source of the loops: the dotted rework edges come from the failure rule in `ai-sdlc/docs/orchestration.md` and from KADR-007 (`state spec-change` returns to `requirements`, cap 2 per target stage); `feature.yaml` has no rework field.
    -Text alternative: requirements is done and user-stories skipped. Workflow planning needs human approval. Then adr, design-review (human accepts the ADRs), plan (human approves), build, test (human approves the evidence), review (human approves), then commit, push-review and pull-request. A failed design review goes back to adr; a failed test or review goes back to build; a spec change goes back to requirements. Each loop is limited to 2 rounds.
    -Validation per `ai-sdlc/stages/common/content-validation.md`: node ids are unique and not reserved words (`REQ`, `US`, `WP`, `ADR`, `DR`, `PLAN`, `BUILD`, `TEST`, `REVIEW`, `COMMIT`, `G1` to `G5`); every label is quoted; no subgraph; dotted edges use quoted labels; the code fence is balanced. A Mermaid renderer was not run.
    +Text alternative: requirements is done and user-stories skipped. Workflow planning needs human approval. Then adr, design-review (human accepts the ADRs), plan (human approves), build, test (human approves the evidence), review (human approves), then commit (human approves), push-review, and pull-request (human approves). A failed design review goes back to adr; a failed test or review goes back to build; a spec change goes back to requirements. Each loop is limited to 2 rounds.
    +Validation per `ai-sdlc/stages/common/content-validation.md`: node ids are unique and not reserved words (`REQ`, `US`, `WP`, `ADR`, `DR`, `PLAN`, `BUILD`, `TEST`, `REVIEW`, `COMMIT`, `PUSH`, `PR`, `G1` to `G7`); every label is quoted; no subgraph; dotted edges use quoted labels; the code fence is balanced. A Mermaid renderer was not run.
    ... full diff: gates/workflow-planning-2.diff
Waivers needing owner sign-off: none
