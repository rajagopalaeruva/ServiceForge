# Path map

Old path to new path for every file moved by the layer separation (ADR-012). Accepted ADRs and moved records that cite old paths stay as written; use this table to follow them. No stub files were left behind.

## Stage S2 (2026-12-09)

| Old path | New path |
|---|---|
| `pipeline/features/feature-1-technician-availability.md` | `sdlc-docs/state/workflows/feature-001/spec.md` |
| `pipeline/features/feature-2-parts-reservation.md` | `sdlc-docs/state/workflows/feature-002/spec.md` |
| `pipeline/plans/feature-2-plan.md` | `sdlc-docs/state/workflows/feature-002/plan.md` |
| `pipeline/decisions/feature-1-decisions.md` | `sdlc-docs/state/workflows/feature-001/decisions.md` |
| `pipeline/decisions/feature-2-decisions.md` | `sdlc-docs/state/workflows/feature-002/decisions.md` |
| `pipeline/bugs/bug-001-booking-overlap.md` | `sdlc-docs/state/workflows/bug-001/bug.md` |
| `pipeline/bugs/bug-002-job-time-range-validation.md` | `sdlc-docs/state/workflows/bug-002/bug.md` |
| `pipeline/bugs/bug-003-validation-error-contract.md` | `sdlc-docs/state/workflows/bug-003/bug.md` |
| `pipeline/bugs/bug-004-non-scheduled-jobs-block-calendar.md` | `sdlc-docs/state/workflows/bug-004/bug.md` |
| `pipeline/decisions/adr/ADR-001-serialise-stock-changes-with-one-lock.md` | `sdlc-docs/knowledge/architecture/decisions/ADR-001-serialise-stock-changes-with-one-lock.md` |
| `pipeline/decisions/adr/ADR-002-validate-everything-then-apply.md` | `sdlc-docs/knowledge/architecture/decisions/ADR-002-validate-everything-then-apply.md` |
| `pipeline/decisions/adr/ADR-003-store-reservations-separately-from-jobs.md` | `sdlc-docs/knowledge/architecture/decisions/ADR-003-store-reservations-separately-from-jobs.md` |
| `pipeline/decisions/adr/ADR-004-map-errors-to-apierror-in-one-place.md` | `sdlc-docs/knowledge/architecture/decisions/ADR-004-map-errors-to-apierror-in-one-place.md` |
| `pipeline/decisions/adr/ADR-005-parse-quantity-strictly-on-the-reservation-request-only.md` | `sdlc-docs/knowledge/architecture/decisions/ADR-005-parse-quantity-strictly-on-the-reservation-request-only.md` |
| `pipeline/rules/booking-conflicts.md` | `sdlc-docs/knowledge/development/booking-conflicts.md` |
| `pipeline/rules/api-error-contract.md` | `sdlc-docs/knowledge/development/api-error-contract.md` |
| `pipeline/memory/memory_store.json` | `sdlc-docs/memory/memory_store.json` |
| `pipeline/runs/next-session-brief.md` | `sdlc-docs/state/runs/next-session-brief.md` |
| `pipeline/runs/s0-retirement-log.md` | `sdlc-docs/state/runs/s0-retirement-log.md` |
| `pipeline/runs/s1-resolver-log.md` | `sdlc-docs/state/runs/s1-resolver-log.md` |
| `tools/memory_pipeline/data/extract-sources.json` | `sdlc-docs/memory/config/extract-sources.json` |
| `tools/memory_pipeline/data/replay-seed.json` | `sdlc-docs/memory/config/replay-seed.json` |
| `pipeline/config/memory-project.json` | `sdlc-docs/memory/config/memory-project.json` |

Not moved in S2: `pipeline/validation/tester-agent/` holds no tracked file (placed by a later stage if it gets one); framework files (`pipeline/*.md`, templates, agents, skills, scripts, guardrails, memory design documents, framework ADRs) move in S3. Until then guards and gates also search `pipeline/decisions/adr` (config key `extra_adr_dirs`).

## Known broken relative links after S2

Links inside moved or unmoved Markdown files that resolved before S2 and do not now. They are not edited (ADR-012 D3, D5). A new entry is a failure of the S2 link check.

| File (new path) | Relative link that no longer resolves |
|---|---|
| `.claude/skills/build-code-skill/SKILL.md` | `../../../pipeline/decisions/adr/ADR-004-map-errors-to-apierror-in-one-place.md` |
| `sdlc-docs/knowledge/architecture/decisions/ADR-004-map-errors-to-apierror-in-one-place.md` | `../../bugs/bug-003-validation-error-contract.md` |
| `sdlc-docs/knowledge/development/api-error-contract.md` | `../bugs/bug-003-validation-error-contract.md` |
| `sdlc-docs/knowledge/development/api-error-contract.md` | `../decisions/adr/ADR-004-map-errors-to-apierror-in-one-place.md` |
| `sdlc-docs/knowledge/development/booking-conflicts.md` | `../bugs/bug-001-booking-overlap.md` |
| `sdlc-docs/knowledge/development/booking-conflicts.md` | `../decisions/feature-1-decisions.md` |
| `sdlc-docs/state/workflows/bug-001/bug.md` | `../decisions/feature-1-decisions.md` |
| `sdlc-docs/state/workflows/bug-001/bug.md` | `../features/feature-1-technician-availability.md` |
| `sdlc-docs/state/workflows/bug-001/bug.md` | `../orchestration.md` |
| `sdlc-docs/state/workflows/bug-001/bug.md` | `../rules/booking-conflicts.md` |
| `sdlc-docs/state/workflows/bug-002/bug.md` | `../features/feature-1-technician-availability.md` |
| `sdlc-docs/state/workflows/bug-002/bug.md` | `bug-001-booking-overlap.md` |
| `sdlc-docs/state/workflows/bug-002/bug.md` | `bug-003-validation-error-contract.md` |
| `sdlc-docs/state/workflows/bug-003/bug.md` | `../decisions/adr/ADR-004-map-errors-to-apierror-in-one-place.md` |
| `sdlc-docs/state/workflows/bug-003/bug.md` | `../features/feature-1-technician-availability.md` |
| `sdlc-docs/state/workflows/bug-003/bug.md` | `../features/feature-2-parts-reservation.md` |
| `sdlc-docs/state/workflows/bug-003/bug.md` | `bug-002-job-time-range-validation.md` |
| `sdlc-docs/state/workflows/bug-004/bug.md` | `../decisions/feature-1-decisions.md` |
| `sdlc-docs/state/workflows/bug-004/bug.md` | `../features/feature-1-technician-availability.md` |
| `sdlc-docs/state/workflows/bug-004/bug.md` | `../features/feature-2-parts-reservation.md` |
| `sdlc-docs/state/workflows/bug-004/bug.md` | `../rules/booking-conflicts.md` |
| `sdlc-docs/state/workflows/bug-004/bug.md` | `bug-001-booking-overlap.md` |
| `sdlc-docs/state/workflows/feature-001/decisions.md` | `../bugs/bug-001-booking-overlap.md` |
| `sdlc-docs/state/workflows/feature-001/decisions.md` | `../bugs/bug-004-non-scheduled-jobs-block-calendar.md` |
| `sdlc-docs/state/workflows/feature-001/decisions.md` | `../features/feature-2-parts-reservation.md` |
| `sdlc-docs/state/workflows/feature-001/decisions.md` | `../rules/booking-conflicts.md` |
| `sdlc-docs/state/workflows/feature-001/spec.md` | `../bugs/bug-001-booking-overlap.md` |
| `sdlc-docs/state/workflows/feature-001/spec.md` | `../bugs/bug-002-job-time-range-validation.md` |
| `sdlc-docs/state/workflows/feature-001/spec.md` | `../bugs/bug-003-validation-error-contract.md` |
