# Code mode

Checked against: the plan task, the spec rows it covers, the accepted ADRs, the rules for the layer, the stack conventions, `build-code-skill`.

- The diff implements the task and nothing from out of scope.
- It follows every accepted ADR; any deviation is a Blocker and is returned to the Architect.
- It follows the rules (the files in `sdlc-docs/knowledge/development/`) and the stack conventions.
- No existing contract changes unless the spec says so (Feature 1 endpoints, `Job` JSON).
- Error handling, validation and "rejected requests change nothing" match the spec.
- Shared state is guarded as the ADR requires; no raw collection is exposed.
- Tests exist for the task's done check, are tagged, and were not weakened.
- Nothing unrelated is mixed in (refactoring, formatting, unrelated documentation).
- The change summary states what was run and what was not verified.

Example item (task ID first): `RV-7 | T-2: ReservationService.reserve | Blocker | Applies line 1 before validating line 2, contradicting ADR-002 (validate everything, then apply). | reviewer-agent (code) | | Open`
