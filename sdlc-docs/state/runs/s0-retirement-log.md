# S0 retirement log (ADR-013)

Date: 2026-12-09. Starting commit `560873a` (tag `pre-S0`, pushed to origin). Branch `stage/S0`.

## Retired scripts and their replacements

| Retired (restore from tag `pre-S0`) | Replacement |
|---|---|
| `scripts/_adr.ps1` | internal helper, no command |
| `scripts/check-gates.ps1` | `python scripts/pipeline.py gate` |
| `scripts/check-plan.ps1` | `python scripts/pipeline.py plan` |
| `scripts/check-traceability.ps1` | `python scripts/pipeline.py traceability` |
| `scripts/pipeline-status.ps1` | `python scripts/pipeline.py status` |
| `scripts/check-push.ps1` | `python scripts/pipeline.py push` |
| `scripts/guard-accepted-adr.ps1` | `python scripts/pipeline.py guard-adr` |

## Files that still name a retired script (output of `git grep --untracked -l`)

Accepted and proposed ADRs are history. The Feature 2 spec and plan record commands that were run, so they stay as written.

* `pipeline/decisions/adr/ADR-006-write-pipeline-tools-in-python.md`
* `pipeline/decisions/adr/ADR-012-separate-framework-generated-output-and-product-in-stages.md`
* `pipeline/decisions/adr/ADR-013-retire-the-powershell-pipeline-scripts-before-the-layer-move.md`
* `pipeline/features/feature-2-parts-reservation.md`
* `pipeline/plans/feature-2-plan.md`

## Files edited by S0

* `.claude/agents/architect-agent.md`
* `.claude/agents/code-review-agent.md`
* `.claude/agents/developer-agent.md`
* `.claude/agents/git-push-review-agent.md`
* `.claude/agents/orchestrator-agent.md`
* `.claude/agents/reviewer-agent.md`
* `.claude/agents/tester-agent.md`
* `.claude/skills/bug-analysis-skill/scripts/next_id.py`
* `.claude/skills/build-code-skill/SKILL.md`
* `.claude/skills/code-review-skill/SKILL.md`
* `.claude/skills/migration-safety-skill/scripts/find_consumers.py`
* `.claude/skills/review-skill/SKILL.md`
* `.claude/skills/review-skill/references/plan-mode.md`
* `.claude/skills/spec-generation-skill/scripts/lint_spec.py`
* `.claude/skills/test-verification-skill/SKILL.md`
* `.githooks/pre-push`
* `.github/agents/code-review-agent.agent.md`
* `.github/agents/git-push-review-agent.agent.md`
* `.github/copilot-instructions.md`
* `.github/prompts/orchestrator-agent.prompt.md`
* `.pushscan-allow`
* `AGENTS.md`
* `CLAUDE.md`
* `pipeline/decisions/adr/_index.md`
* `pipeline/memory/adr-memory-store.md`
* `pipeline/orchestration.md`
* `pipeline/phases.md`
* `pipeline/plans/_template.md`
* `pipeline/rules/security-baseline.md`
* `scripts/pipeline_tools/adr_guard.py`
* `scripts/pipeline_tools/gates.py`
* `scripts/pipeline_tools/plan.py`
* `scripts/pipeline_tools/push.py`
* `scripts/pipeline_tools/status.py`
* `scripts/pipeline_tools/traceability.py`
* `scripts/tests/test_cli_and_parity.py`
* `scripts/tests/test_guard_shell.py`

## Tests

* After S0, `python -m unittest discover -s scripts/tests`: Ran 169 tests in 25.158s |  | OK. Before S0: 173 tests (8 parity tests removed, 4 hook tests added).

## Baseline before

```
status f1          exit 0   0 FAIL line(s)                           ok
gate f1            exit 1   2 FAIL line(s)                           ok
plan f1            exit 1   1 FAIL line(s)                           ok
traceability f1    exit 0   0 FAIL line(s)                           ok
status f2          exit 0   0 FAIL line(s)                           ok
gate f2            exit 1   1 FAIL line(s)                           ok
plan f2            exit 0   0 FAIL line(s)                           ok
traceability f2    exit 1   1 FAIL line(s)                           ok
guard-selftest     exit 0   0 FAIL line(s)                           ok
MATCHES BASELINE: yes
```

## Baseline after

```
status f1          exit 0   0 FAIL line(s)                           ok
gate f1            exit 1   2 FAIL line(s)                           ok
plan f1            exit 1   1 FAIL line(s)                           ok
traceability f1    exit 0   0 FAIL line(s)                           ok
status f2          exit 0   0 FAIL line(s)                           ok
gate f2            exit 1   1 FAIL line(s)                           ok
plan f2            exit 0   0 FAIL line(s)                           ok
traceability f2    exit 1   1 FAIL line(s)                           ok
guard-selftest     exit 0   0 FAIL line(s)                           ok
MATCHES BASELINE: yes
```
