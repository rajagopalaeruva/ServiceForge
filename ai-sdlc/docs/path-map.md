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

## Stage S3a (framework layer)

| Old path | New path |
|---|---|
| `pipeline/ARCHITECTURE.md` | `ai-sdlc/docs/ARCHITECTURE.md` |
| `pipeline/bugs/_template.md` | `ai-sdlc/templates/bug-template.md` |
| `pipeline/config/path-allowlist.txt` | `ai-sdlc/config/path-allowlist.txt` |
| `pipeline/config/path-map.txt` | `ai-sdlc/config/path-map.txt` |
| `pipeline/config/paths.json` | `ai-sdlc/config/paths.json` |
| `pipeline/config/product-exclusions.txt` | `ai-sdlc/config/product-exclusions.txt` |
| `pipeline/config/product-tokens.txt` | `ai-sdlc/config/product-tokens.txt` |
| `pipeline/decisions/adr/ADR-000-record-architecture-decisions.md` | `ai-sdlc/docs/decisions/ADR-000-record-architecture-decisions.md` |
| `pipeline/decisions/adr/ADR-006-write-pipeline-tools-in-python.md` | `ai-sdlc/docs/decisions/ADR-006-write-pipeline-tools-in-python.md` |
| `pipeline/decisions/adr/ADR-007-separate-product-pipeline-documents-and-tools.md` | `ai-sdlc/docs/decisions/ADR-007-separate-product-pipeline-documents-and-tools.md` |
| `pipeline/decisions/adr/ADR-008-guard-irreversible-agent-actions-with-a-pretooluse-hook.md` | `ai-sdlc/docs/decisions/ADR-008-guard-irreversible-agent-actions-with-a-pretooluse-hook.md` |
| `pipeline/decisions/adr/ADR-009-measure-agent-runs-from-kiro-session-files.md` | `ai-sdlc/docs/decisions/ADR-009-measure-agent-runs-from-kiro-session-files.md` |
| `pipeline/decisions/adr/ADR-010-run-the-guard-in-copilot-cli.md` | `ai-sdlc/docs/decisions/ADR-010-run-the-guard-in-copilot-cli.md` |
| `pipeline/decisions/adr/ADR-011-adopt-the-unified-ai-sdlc-as-target-architecture-by-additive-waves.md` | `ai-sdlc/docs/decisions/ADR-011-adopt-the-unified-ai-sdlc-as-target-architecture-by-additive-waves.md` |
| `pipeline/decisions/adr/ADR-012-separate-framework-generated-output-and-product-in-stages.md` | `ai-sdlc/docs/decisions/ADR-012-separate-framework-generated-output-and-product-in-stages.md` |
| `pipeline/decisions/adr/ADR-013-retire-the-powershell-pipeline-scripts-before-the-layer-move.md` | `ai-sdlc/docs/decisions/ADR-013-retire-the-powershell-pipeline-scripts-before-the-layer-move.md` |
| `pipeline/decisions/adr/ADR-014-use-python-as-the-launcher-for-the-pipeline-commands.md` | `ai-sdlc/docs/decisions/ADR-014-use-python-as-the-launcher-for-the-pipeline-commands.md` |
| `pipeline/decisions/adr/_index.md` | `ai-sdlc/docs/decisions/_index.md` |
| `pipeline/decisions/adr/_template.md` | `ai-sdlc/templates/adr-template.md` |
| `pipeline/guardrails/hook-probe-findings.md` | `ai-sdlc/docs/evidence/guardrails/hook-probe-findings.md` |
| `pipeline/memory/adr-memory-store.md` | `ai-sdlc/docs/evidence/memory/adr-memory-store.md` |
| `pipeline/memory/experiments/README.md` | `ai-sdlc/docs/evidence/memory/experiments/README.md` |
| `pipeline/memory/experiments/floor.mjs` | `ai-sdlc/docs/evidence/memory/experiments/floor.mjs` |
| `pipeline/memory/experiments/latency.mjs` | `ai-sdlc/docs/evidence/memory/experiments/latency.mjs` |
| `pipeline/memory/experiments/queries.mjs` | `ai-sdlc/docs/evidence/memory/experiments/queries.mjs` |
| `pipeline/memory/experiments/scaling.mjs` | `ai-sdlc/docs/evidence/memory/experiments/scaling.mjs` |
| `pipeline/memory/experiments/weights.mjs` | `ai-sdlc/docs/evidence/memory/experiments/weights.mjs` |
| `pipeline/memory/hook-probe-findings.md` | `ai-sdlc/docs/evidence/memory/hook-probe-findings.md` |
| `pipeline/memory/memory-architecture.md` | `ai-sdlc/docs/evidence/memory/memory-architecture.md` |
| `pipeline/memory/memory-audit-report.md` | `ai-sdlc/docs/evidence/memory/memory-audit-report.md` |
| `pipeline/memory/memory-audit-resolution.md` | `ai-sdlc/docs/evidence/memory/memory-audit-resolution.md` |
| `pipeline/memory/store-comparison.md` | `ai-sdlc/docs/evidence/memory/store-comparison.md` |
| `pipeline/memory/store-results.md` | `ai-sdlc/docs/evidence/memory/store-results.md` |
| `pipeline/orchestration.md` | `ai-sdlc/docs/orchestration.md` |
| `pipeline/phases.md` | `ai-sdlc/docs/phases.md` |
| `pipeline/plans/_template.md` | `ai-sdlc/templates/plan-template.md` |
| `pipeline/rules/security-baseline.md` | `ai-sdlc/config/security-baseline.md` |
| `scripts/pipeline.py` | `ai-sdlc/scripts/pipeline.py` |
| `scripts/pipeline_tools/__init__.py` | `ai-sdlc/scripts/pipeline_tools/__init__.py` |
| `scripts/pipeline_tools/adr_guard.py` | `ai-sdlc/scripts/pipeline_tools/adr_guard.py` |
| `scripts/pipeline_tools/common.py` | `ai-sdlc/scripts/pipeline_tools/common.py` |
| `scripts/pipeline_tools/gates.py` | `ai-sdlc/scripts/pipeline_tools/gates.py` |
| `scripts/pipeline_tools/guard_protected.py` | `ai-sdlc/scripts/pipeline_tools/guard_protected.py` |
| `scripts/pipeline_tools/guard_selftest.py` | `ai-sdlc/scripts/pipeline_tools/guard_selftest.py` |
| `scripts/pipeline_tools/guard_shell.py` | `ai-sdlc/scripts/pipeline_tools/guard_shell.py` |
| `scripts/pipeline_tools/paths_check.py` | `ai-sdlc/scripts/pipeline_tools/paths_check.py` |
| `scripts/pipeline_tools/plan.py` | `ai-sdlc/scripts/pipeline_tools/plan.py` |
| `scripts/pipeline_tools/push.py` | `ai-sdlc/scripts/pipeline_tools/push.py` |
| `scripts/pipeline_tools/resolver.py` | `ai-sdlc/scripts/pipeline_tools/resolver.py` |
| `scripts/pipeline_tools/run_summary.py` | `ai-sdlc/scripts/pipeline_tools/run_summary.py` |
| `scripts/pipeline_tools/status.py` | `ai-sdlc/scripts/pipeline_tools/status.py` |
| `scripts/pipeline_tools/traceability.py` | `ai-sdlc/scripts/pipeline_tools/traceability.py` |
| `scripts/tests/test_cli_and_parity.py` | `ai-sdlc/scripts/tests/test_cli_and_parity.py` |
| `scripts/tests/test_guard_copilot.py` | `ai-sdlc/scripts/tests/test_guard_copilot.py` |
| `scripts/tests/test_guard_scope.py` | `ai-sdlc/scripts/tests/test_guard_scope.py` |
| `scripts/tests/test_guard_selftest.py` | `ai-sdlc/scripts/tests/test_guard_selftest.py` |
| `scripts/tests/test_guard_shell.py` | `ai-sdlc/scripts/tests/test_guard_shell.py` |
| `scripts/tests/test_pipeline_tools.py` | `ai-sdlc/scripts/tests/test_pipeline_tools.py` |
| `scripts/tests/test_pre_push_hook.py` | `ai-sdlc/scripts/tests/test_pre_push_hook.py` |
| `scripts/tests/test_resolver.py` | `ai-sdlc/scripts/tests/test_resolver.py` |
| `scripts/tests/test_resolver_guard.py` | `ai-sdlc/scripts/tests/test_resolver_guard.py` |
| `scripts/tests/test_run_summary.py` | `ai-sdlc/scripts/tests/test_run_summary.py` |
| `scripts/tests/test_run_summary_extra.py` | `ai-sdlc/scripts/tests/test_run_summary_extra.py` |
| `scripts/tests/test_s2.py` | `ai-sdlc/scripts/tests/test_s2.py` |
| `tools/memory_pipeline/.gitignore` | `ai-sdlc/tools/memory_pipeline/.gitignore` |
| `tools/memory_pipeline/chroma-smoke.mjs` | `ai-sdlc/tools/memory_pipeline/chroma-smoke.mjs` |
| `tools/memory_pipeline/package-lock.json` | `ai-sdlc/tools/memory_pipeline/package-lock.json` |
| `tools/memory_pipeline/package.json` | `ai-sdlc/tools/memory_pipeline/package.json` |
| `tools/memory_pipeline/qdrant-smoke.mjs` | `ai-sdlc/tools/memory_pipeline/qdrant-smoke.mjs` |
| `tools/memory_pipeline/src/cli.mjs` | `ai-sdlc/tools/memory_pipeline/src/cli.mjs` |
| `tools/memory_pipeline/src/config.mjs` | `ai-sdlc/tools/memory_pipeline/src/config.mjs` |
| `tools/memory_pipeline/src/core.mjs` | `ai-sdlc/tools/memory_pipeline/src/core.mjs` |
| `tools/memory_pipeline/src/extract.mjs` | `ai-sdlc/tools/memory_pipeline/src/extract.mjs` |
| `tools/memory_pipeline/src/filters.mjs` | `ai-sdlc/tools/memory_pipeline/src/filters.mjs` |
| `tools/memory_pipeline/src/hook-launch.mjs` | `ai-sdlc/tools/memory_pipeline/src/hook-launch.mjs` |
| `tools/memory_pipeline/src/lock.mjs` | `ai-sdlc/tools/memory_pipeline/src/lock.mjs` |
| `tools/memory_pipeline/src/open-store.mjs` | `ai-sdlc/tools/memory_pipeline/src/open-store.mjs` |
| `tools/memory_pipeline/src/record.mjs` | `ai-sdlc/tools/memory_pipeline/src/record.mjs` |
| `tools/memory_pipeline/src/retain.mjs` | `ai-sdlc/tools/memory_pipeline/src/retain.mjs` |
| `tools/memory_pipeline/src/stores/chroma-store.mjs` | `ai-sdlc/tools/memory_pipeline/src/stores/chroma-store.mjs` |
| `tools/memory_pipeline/src/stores/json-store.mjs` | `ai-sdlc/tools/memory_pipeline/src/stores/json-store.mjs` |
| `tools/memory_pipeline/src/stores/qdrant-store.mjs` | `ai-sdlc/tools/memory_pipeline/src/stores/qdrant-store.mjs` |
| `tools/memory_pipeline/src/sync-run.mjs` | `ai-sdlc/tools/memory_pipeline/src/sync-run.mjs` |
| `tools/memory_pipeline/src/sync.mjs` | `ai-sdlc/tools/memory_pipeline/src/sync.mjs` |
| `tools/memory_pipeline/src/text.mjs` | `ai-sdlc/tools/memory_pipeline/src/text.mjs` |
| `tools/memory_pipeline/src/tokens.mjs` | `ai-sdlc/tools/memory_pipeline/src/tokens.mjs` |
| `tools/memory_pipeline/test/bugs.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/bugs.test.mjs` |
| `tools/memory_pipeline/test/chroma.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/chroma.test.mjs` |
| `tools/memory_pipeline/test/cli.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/cli.test.mjs` |
| `tools/memory_pipeline/test/contract.mjs` | `ai-sdlc/tools/memory_pipeline/test/contract.mjs` |
| `tools/memory_pipeline/test/core.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/core.test.mjs` |
| `tools/memory_pipeline/test/extract.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/extract.test.mjs` |
| `tools/memory_pipeline/test/hook.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/hook.test.mjs` |
| `tools/memory_pipeline/test/json.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/json.test.mjs` |
| `tools/memory_pipeline/test/lock.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/lock.test.mjs` |
| `tools/memory_pipeline/test/qdrant.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/qdrant.test.mjs` |
| `tools/memory_pipeline/test/record.test.mjs` | `ai-sdlc/tools/memory_pipeline/test/record.test.mjs` |
| `tools/memory_pipeline/node_modules/` (untracked, ignored) | `ai-sdlc/tools/memory_pipeline/node_modules/` |

Sources copied (the installed copy stays at its fixed path and is regenerated by `init`):

| Installed copy | Source |
|---|---|
| `.githooks/pre-push` | `ai-sdlc/hooks/githooks/pre-push` |
| `.kiro/hooks/guard-accepted-adr.json` | `ai-sdlc/hooks/kiro/guard-accepted-adr.json` |
| `.kiro/hooks/guard-protected.json` | `ai-sdlc/hooks/kiro/guard-protected.json` |
| `.kiro/hooks/guard-shell.json` | `ai-sdlc/hooks/kiro/guard-shell.json` |
| `.kiro/hooks/memory-sync.json` | `ai-sdlc/hooks/kiro/memory-sync.json` |
| `.claude/skills/adr-generation-skill/SKILL.md` | `ai-sdlc/skills/adr-generation-skill/SKILL.md` |
| `.claude/skills/adr-generation-skill/references/examples.md` | `ai-sdlc/skills/adr-generation-skill/references/examples.md` |
| `.claude/skills/bug-analysis-skill/SKILL.md` | `ai-sdlc/skills/bug-analysis-skill/SKILL.md` |
| `.claude/skills/bug-analysis-skill/references/severity-status-examples.md` | `ai-sdlc/skills/bug-analysis-skill/references/severity-status-examples.md` |
| `.claude/skills/bug-analysis-skill/scripts/next_id.py` | `ai-sdlc/skills/bug-analysis-skill/scripts/next_id.py` |
| `.claude/skills/build-code-skill/SKILL.md` | `ai-sdlc/skills/build-code-skill/SKILL.md` |
| `.claude/skills/code-review-skill/SKILL.md` | `ai-sdlc/skills/code-review-skill/SKILL.md` |
| `.claude/skills/code-review-skill/references/checklists.md` | `ai-sdlc/skills/code-review-skill/references/checklists.md` |
| `.claude/skills/migration-safety-skill/SKILL.md` | `ai-sdlc/skills/migration-safety-skill/SKILL.md` |
| `.claude/skills/migration-safety-skill/scripts/find_consumers.py` | `ai-sdlc/skills/migration-safety-skill/scripts/find_consumers.py` |
| `.claude/skills/review-skill/SKILL.md` | `ai-sdlc/skills/review-skill/SKILL.md` |
| `.claude/skills/review-skill/references/code-mode.md` | `ai-sdlc/skills/review-skill/references/code-mode.md` |
| `.claude/skills/review-skill/references/design-mode.md` | `ai-sdlc/skills/review-skill/references/design-mode.md` |
| `.claude/skills/review-skill/references/plan-mode.md` | `ai-sdlc/skills/review-skill/references/plan-mode.md` |
| `.claude/skills/review-skill/references/requirements-mode.md` | `ai-sdlc/skills/review-skill/references/requirements-mode.md` |
| `.claude/skills/spec-generation-skill/SKILL.md` | `ai-sdlc/skills/spec-generation-skill/SKILL.md` |
| `.claude/skills/spec-generation-skill/references/examples.md` | `ai-sdlc/skills/spec-generation-skill/references/examples.md` |
| `.claude/skills/spec-generation-skill/references/spec-template.md` | `ai-sdlc/skills/spec-generation-skill/references/spec-template.md` |
| `.claude/skills/spec-generation-skill/scripts/lint_spec.py` | `ai-sdlc/skills/spec-generation-skill/scripts/lint_spec.py` |
| `.claude/skills/test-verification-skill/SKILL.md` | `ai-sdlc/skills/test-verification-skill/SKILL.md` |

Known broken relative links after S3a are listed in `sdlc-docs/state/runs/s3a-framework-log.md`.
