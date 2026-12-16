# AI SDLC core rules

Source: `ai-sdlc/steering/sdlc-core.md`. Installed to `.kiro/steering/sdlc/` by `python ai-sdlc/scripts/aisdlc.py init`. Do not edit the installed copy.

## The one rule
"Develop this feature" is a standing instruction, not a one-off prompt. Work on a feature goes through the pipeline in `ai-sdlc/docs/orchestration.md` (summary: `ai-sdlc/docs/phases.md`): Requirements, ADR, Design review, Work plan, Build, Test, Review and merge. The Orchestrator coordinates, and a human approves at the gates listed there. Start with `python ai-sdlc/scripts/pipeline.py status --feature N`. Do not skip straight to writing code.

Bug fixing is owned by the bug agent and follows the bug-fix route in `ai-sdlc/docs/orchestration.md`, with one record per bug from `ai-sdlc/templates/bug-template.md`. Requirement gaps go to the BA's feature route. Analysis-only or documentation-only requests do not authorize a code fix.

## Pipeline commands (from the repo root)
All paths in these instructions are relative to the git root (the folder that holds `ai-sdlc/` and `.git`; in this repo `ServiceForge/`). `cd` there first: a parent folder such as `ServiceForge-AI-SDLC/` has no `ai-sdlc/` and no git. `status` prints the root it found.
`python` must be a real interpreter on PATH (3.9 or newer, standard library only, nothing to install). The hook files call `python` too (ADR-014).
```
python ai-sdlc/scripts/pipeline.py status --feature N
python ai-sdlc/scripts/pipeline.py gate --role Developer --feature N
python ai-sdlc/scripts/pipeline.py plan --feature N
python ai-sdlc/scripts/pipeline.py traceability --feature N [--strict] [--waive AC-1,AC-2]
python ai-sdlc/scripts/pipeline.py push [--range R] [--strict]
python ai-sdlc/scripts/pipeline.py memory-brief --role Architect --feature <n> --as-of YYYY-MM-DD   # prints the memory block for the architect prompt (brief format, query from the spec) and writes memory-block.md; only when the run plan says memory is on
python ai-sdlc/scripts/pipeline.py candidates <workflow-id>   # writes candidates.md in the workflow folder: signals S1 to S9, input for ai-sdlc/prompts/improve-from-candidates.md (owner request only)
python ai-sdlc/scripts/pipeline.py usage-log            # writes sdlc-docs/usage-log.md (credits per turn and stage); the Stop hook runs it with --hook
python ai-sdlc/scripts/pipeline.py guard-adr            # hook helper: reads the hook JSON on stdin
python ai-sdlc/scripts/pipeline.py guard-selftest       # ADR-008: checks the guard runs and its two hook files are enabled
python ai-sdlc/scripts/aisdlc.py init --check           # installed agents, skills, hooks and steering equal their sources
python -m unittest discover -s ai-sdlc/scripts/tests    # tests for the pipeline tools
```
Every command except `guard-adr` also takes `--json`. A failing hook lets commands run, so run `guard-selftest` at session start. The guards also keep a local trace (written by the scripts, git-ignored `.log` files under `sdlc-docs/state/`: `trace.log` per workflow, `trace-unassigned.log`, `guard-allow.log`): one line per deny or ask (rule id, tier, tool name, command word, no arguments), a count of allowed calls per stage, and one line per `discovery run-commands` command. `AISDLC_TRACE=0` turns it off; `AISDLC_TRACE_DIR=<folder>` redirects it (tests and `guard-selftest` use these).

## Where framework things live
| What | Where |
|---|---|
| The orchestration pipeline (tool-agnostic, read this first) | `ai-sdlc/docs/orchestration.md` |
| Phase table (owners, reviewers, gates, human approvals) | `ai-sdlc/docs/phases.md` |
| Stage guides (how each stage is carried out, shared rules, examples) | `ai-sdlc/stages/` (index: `README.md`) |
| Agent definitions (source) | `ai-sdlc/agents/*.md`; installed to `.claude/agents/` and `.kiro/agents/` by `init` |
| Skills (reusable how-to knowledge) | `ai-sdlc/skills/*/SKILL.md`; installed to `.claude/skills/` and `.kiro/skills/` |
| Templates (plan, bug record, ADR) | `ai-sdlc/templates/` |
| Spec template and lifecycle | `ai-sdlc/skills/spec-generation-skill/` (`references/spec-template.md`, `SKILL.md`) |
| Automated pipeline checks | `ai-sdlc/scripts/pipeline.py` |
| Standalone tools with their own dependencies and tests (memory pipeline, placing rule ADR-007) | `ai-sdlc/tools/` |
| Framework decisions | `ai-sdlc/docs/decisions/` |

Project material (specs, plans, bug records, product ADRs, project rules, memory) is under `sdlc-docs/`; see the project's `AGENTS.md`.

## Cross-tool notes
* Codex or any AGENTS.md-aware CLI agent: the pipeline rule is in `AGENTS.md`; go to `ai-sdlc/docs/orchestration.md` next.
* Claude Code: `CLAUDE.md` imports `AGENTS.md` and the generated roster `.claude/sdlc-roster.md`.
* Kiro: this file is steering (always included). The irreversibility guard lives in `.kiro/hooks/`.
* GitHub Copilot: see `.github/copilot-instructions.md`, `.github/prompts/` and `.github/agents/`. `.github/hooks/guard.json` is unverified until ADR-010 passes its live check. `pipeline.py run-summary` is Kiro-only, so Copilot runs are not comparable on cost with Kiro runs.
