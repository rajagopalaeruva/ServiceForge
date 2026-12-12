GATE CARD  feature-005  stage workflow-planning  attempt 2  version v2 (a3832f98)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (3):
- RV-10 Section 7 baseline rule, WR-8, S-0: Section 7 and WR-8 say the build gate "will not pass without" the baseline. The only Developer gate the ADR...
- RV-11 Section 3 slices S-0 to S-5 vs stories US-4 and OQ-5: Several Must requirements sit in no slice. S-1 lists endpoint, filters, paging and 404 but no input validat...
- RV-12 Section 2 `plan` row ("Not read in this stage"), `plan.md...: `plan.md` still reads Status `Approved`, version 0.3, pinned to spec v0.3, and no longer matches spec v2.2....
Open Questions (3):
- RV-13 Section 2 `adr` and `design-review` rows, section 5: `feature.yaml` declares the `adr` output as kind `adr` and the `design-review` output as review rows "in ad...
- RV-14 Section 11 OQ-1, OQ-2, OQ-4 to OQ-6, spec section 12 sign...: The spec sign-off row reads "Approved v2.2 (option 2 ...); RV-43..49 carried to the plan", but the workflow...
- RV-15 Section 11 OQ-6, spec row 49: OQ-6 defers the check that FR-12 equals the approved v0.3 text to "the next spec revision". The spec is App...
Minors: 6 open, 6 resolved (not listed)
Parse problem: planning/workflow-plan.md: row RV-43 has 4 cells, expected at least 5
Parse problem: planning/workflow-plan.md: row RV-44 has 4 cells, expected at least 5
Parse problem: planning/workflow-plan.md: row RV-45 has 4 cells, expected at least 5
Parse problem: planning/workflow-plan.md: row RV-46 has 4 cells, expected at least 5
Parse problem: planning/workflow-plan.md: row RV-47 has 4 cells, expected at least 5
Changed since last gate (v1): planning/workflow-plan.md +179 -85
    --- v1/planning/workflow-plan.md
    +++ now/planning/workflow-plan.md
    @@ -1,6 +1,6 @@
    -# Feature 005 — Workflow plan (work order list with filters and paging)
    +# Feature 005 — Workflow plan (work order list with filters, sorting and paging)
     
     Stage: workflow-planning, owner: architect-agent, checker: reviewer-agent (plan mode). Human approval: yes.
    -Source: `spec.md` v0.3 (Approved), `planning/stories.md`, `ai-sdlc/workflows/feature.yaml` v0.4.0. Branch: `demo/wo-list-filter`.
    -Status: In Review. Not approved. Approval is recorded by the orchestrator only after the owner says so.
    +Source: `spec.md` v2.2 (Approved), `planning/stories.md` (US-1 to US-6, revised for v2.2), `ai-sdlc/workflows/feature.yaml` v0.4.0, `state.json` (rework cycle 1 of 2 for requirements). Branch: `demo/wo-list-filter`.
    +Status: In Review (redo after spec change v0.3 to v2.2). Not approved. Approval is recorded by the orchestrator only after the owner says so.
     
    @@ -8,5 +8,7 @@
     
    -One new read-only endpoint, `GET /api/jobs`, with `status`, `technicianId`, `page` and `size` and a paged response. The old route `GET /api/technicians/{id}/jobs` and all its consumers stay unchanged. No frontend screen. Backend only, in-memory data, no new dependency.
    -
    -Size and risk: small code change (one controller method, one service method, one paged DTO, parameter parsing). Verification is heavy: 23 Must AC, 23 EC, and a no-regression rule over 11 consumer items. Spec NFR-2 and AGENTS.md rule out a database or new dependency.
    +One new read-only endpoint, `GET /api/jobs`, with `status`, `technicianId`, `sortBy`, `sortDir`, `page` and `size` and a paged response (`items`, `page`, `size`, `totalItems`, `totalPages`). The old route `GET /api/technicians/{id}/jobs` and all its consumers stay unchanged. No frontend screen. Backend only, in-memory data, no new dependency (NFR-2).
    +
    +Size, from spec v2.2: 29 FR (FR-1 to FR-15 and FR-17 to FR-30; FR-16 withdrawn), 37 Must AC, 36 EC, NFR-1, 2, 4, 5 (NFR-3 withdrawn), 6 stories, 11 consumer items.
    +
    +Size and risk: a small to medium code change (new controller, new service, new paged type, strict parameter reader, a six-field comparator with null-last in both directions). Verification is heavy: 37 AC, 36 EC, a no-regression rule over 11 consumer items, and two ACs (AC-34, AC-37) that run on an isolated data set below the HTTP layer.
     
    @@ -16,11 +18,11 @@
     |---|---|---|---|---|---|
    -| requirements | Done | n/a | ba-agent / reviewer-agent | Approved 2026-12-12 | Spec v0.3 Approved. |
    -| user-stories | Done (EXECUTE) | n/a | ba-agent / reviewer-agent | none | New user-facing API, several personas. `planning/stories.md` exists. |
    -| workflow-planning | In progress | Standard | architect-agent / reviewer-agent | Yes | This file. |
    -| adr | EXECUTE | Standard | architect-agent / reviewer-agent | none (gate: `gate --role Architect`) | Real design choices exist (section 5). Not a "no ADR needed" case. |
    -| design-review | EXECUTE | Standard | reviewer-agent (design mode) | Yes | Mandatory after `adr`; human accepts ADRs here. |
    ... full diff: gates/workflow-planning-2.diff
Waivers needing owner sign-off: none
