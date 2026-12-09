# Template mapping (KADR-001)

Source: the Kiro SDLC Lifecycle Template by Rajagopal Aeruva, `templates/kiro_sdlc-templates` (24 files; the original is never edited). Result: `ai-sdlc/stages/`. Columns: what was taken, what changed, where it lives now.

| Template file | Taken | Changed | Now |
|---|---|---|---|
| `orchestrator.md` | Role isolation, adaptive principle, hard rules, completion definition, execution order | Split. Routing and rules go into the orchestrator agent and `common/process-overview.md`; `#[[file:]]` loading and the install path contract are dropped | `ai-sdlc/agents/orchestrator-agent.md`, `stages/common/process-overview.md` |
| `README.md` | Design principles | Install instructions dropped (no steering install) | `stages/README.md` |
| `common/process-overview.md` | Phases, triggers, flow | Rewritten for the framework stage ids and phases | `stages/common/process-overview.md` |
| `common/state-and-audit.md` | Append-only audit, honest metrics, rework cycle and cap | One `sdlc-state.md` replaced by the per-workflow `state.json` (ADR-015); `state set-plan` and `state audit` commands | `stages/common/state-and-audit.md` |
| `common/approval-gates.md` | The two-option gate text | Only for human gates; script gates added | `stages/common/approval-gates.md` |
| `common/question-format.md`, `content-validation.md`, `depth-levels.md`, `tooling-and-integrations.md`, `custom-code-indexing.md` | All | Paths only | `stages/common/` |
| `requirements/workspace-detection.md` | Greenfield or brownfield, resume check, stack scan | Not a stage; no gate; result is `project_type` in `state.json` | `stages/planning/workspace-detection.md` |
| `requirements/requirements-analysis.md` | Steps, intent analysis, completeness, question file | Output is `spec.md` in the spec template; BA agent and checker named | `stages/planning/requirements-analysis.md` |
| `requirements/user-stories.md` | Execute IF, Skip IF, steps | Conditional stage `user-stories`; output `planning/stories.md` | `stages/planning/user-stories.md` |
| `requirements/workflow-planning.md` | Stage selection, depth, units | Stage `workflow-planning`; design stages set depth only | `stages/planning/workflow-planning.md` |
| `design/solution-design.md` | Steps, Execute IF | Guide for the `adr` stage | `stages/design/solution-design.md` |
| `design/technical-design.md` | Steps, Execute IF | Guide for the `plan` stage, per unit | `stages/design/technical-design.md` |
| `implementation/code-generation.md` | Plan, generate, verify | Code plan is the approved `plan.md`; summaries go to the plan's task notes | `stages/development/code-generation.md` |
| `testing/build-and-test.md` | Build, suites, honest verification | Tester agent works without the implementation; evidence in spec section 14 | `stages/testing/build-and-test.md` |
| `deployment/deployment.md`, `maintenance/maintenance.md` | All | Draft; no workflow uses them | `stages/review/` |
| `examples/audit.example.md`, `metrics.example.md` | All | Wording | `stages/examples/` |
| `examples/sdlc-state.example.md` | Not taken | Replaced by commands against `state.json` | `stages/examples/state-commands.example.md` |
| `scripts/validate-template.py` | Idea | Rewritten as `aisdlc.py stages --check` | `ai-sdlc/scripts/aisdlc.py` |
| `inclusion: manual` front matter, `#[[file:...]]` | Not taken | Do not load in the CLI (Wave 1.5) | none |

Mechanical part of the conversion (path substitution, front matter, role-switch paragraph, gate note): `ai-sdlc-kit/scripts/s4a/convert_template.py` in the kit repository.
