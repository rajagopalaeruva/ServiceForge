# Architecture Decision Records (product) - index

ADRs are written by the Architect agent (`.claude/agents/architect-agent.md`, skill `.claude/skills/adr-generation-skill/SKILL.md`) in MADR format, from `ai-sdlc/templates/adr-template.md`. Only a human sets `accepted`. The Developer builds inside every `accepted` ADR for the feature.

**Numbering:** the first ADR of a new project is ADR-016, not ADR-001. The framework's own ADR-000 to ADR-015 (`ai-sdlc/docs/decisions`) share the number space and `next_id.py adr` counts them.

Statuses: `proposed`, `accepted`, `rejected`, `deprecated`, `superseded by ADR-NNN`.

Read this index first. Open an ADR in full only when its one-line decision touches what you are building, and then read its Decision Outcome, Consequences and Confirmation.

Every new ADR goes through design review (Reviewer agent, design mode) before a human accepts it.

## Index
| ADR | Title | Decision in one line | Status | Feature | Drivers (requirements) |
|---|---|---|---|---|---|

## Features without ADRs

A feature appears here only when the Architect has recorded that it needs no ADR, with the reason. The Developer gate (`python ai-sdlc/scripts/pipeline.py gate`) accepts a feature with no ADR files only if it has a row here.

| Feature | Reason |
|---|---|

## Open questions for the human reviewer
| ID | ADR | Question | Status |
|---|---|---|---|

## Traceability note

Approved specs are baselined and are not edited to add ADR links. The Drivers column above is the link between each ADR and the spec's requirement IDs until the BA next revises the spec under change control.
