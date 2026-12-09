# AGENTS.md — ServiceForge

This file is the entry point any coding agent (Claude Code, GitHub Copilot, Codex CLI, or equivalent) should read first when working in this repository. It is intentionally tool-agnostic — every tool-specific file in this repo (`.claude/`, `.github/`) points back to it and to `ai-sdlc/docs/orchestration.md`.

## What this repo is

**ServiceForge** is a Field Service Management platform: work orders, technician scheduling, parts inventory, a customer portal, SLA tracking, mobile dispatch. This boilerplate ships with **Feature 1 — Technician Availability Calendar** already built, as the worked reference for everything built on top of it.

- **Backend:** Java 17, Spring Boot 3, in-memory mock data (no real database — this is a training boilerplate, not a production system).
- **Frontend:** Angular, calling the backend REST API, mock data end to end.

## How to run it

```bash
# Backend (from /backend)
mvn spring-boot:run          # serves http://localhost:8080

# Frontend (from /frontend)
npm install
npm start                    # serves http://localhost:4200

# Pipeline checks (from the repo root; needs Python 3, standard library only, nothing to pip install;
# `python` must be a real interpreter on PATH (Windows: disable the Store alias, or keep `py` and edit the hook files back; macOS/Linux: `python3` also works).
# The hook files call `python` too. Tested on Windows with Python 3.13 only; 3.9 or newer is expected to work.
# ADR-006 is accepted (2026-11-21): the Python tools are the reference; the scripts/*.ps1 were retired in stage S0, ADR-013, tag pre-S0)
python ai-sdlc/scripts/pipeline.py status --feature N
python ai-sdlc/scripts/pipeline.py gate --role Developer --feature N
python ai-sdlc/scripts/pipeline.py plan --feature N
python ai-sdlc/scripts/pipeline.py traceability --feature N [--strict] [--waive AC-1,AC-2]
python ai-sdlc/scripts/pipeline.py push [--range R] [--strict]
python ai-sdlc/scripts/pipeline.py guard-adr            # hook helper: reads the hook JSON on stdin
python ai-sdlc/scripts/pipeline.py guard-selftest       # ADR-008: checks the guard runs and its two hook files are enabled (a failing hook lets commands run, so run this at session start)
# every command except guard-adr also takes --json
python -m unittest discover -s ai-sdlc/scripts/tests    # tests for the pipeline tools
```

## The one rule every agent follows here

**"Develop this feature" is a standing instruction, not a one-off prompt.** Whenever anyone (human or agent) says "develop this feature: <intent>", the work must go through the pipeline defined in **[`ai-sdlc/docs/orchestration.md`](ai-sdlc/docs/orchestration.md)** (summary: [`ai-sdlc/docs/phases.md`](ai-sdlc/docs/phases.md)): Requirements → ADR → Design review → Work plan → Build → Test → Review and merge, coordinated by the Orchestrator agent, with a human approving at the gates listed there. Start with `python ai-sdlc/scripts/pipeline.py status --feature N`. Do not skip straight to writing code.

Bug fixing is owned by the **bug agent** (`.claude/agents/bug-agent.md`) and follows the [bug-fix route](ai-sdlc/docs/orchestration.md#bug-fix-route) in the same document, using one record per bug from `ai-sdlc/templates/bug-template.md`. Requirement gaps go to the BA's feature route. Analysis-only or documentation-only requests do not authorize a code fix.

## Where things live

| What | Where |
|---|---|
| The orchestration pipeline (tool-agnostic, read this first) | `ai-sdlc/docs/orchestration.md` |
| Agent role definitions (Orchestrator / BA / Architect / Reviewer / Developer / Tester / Bug) | `.claude/agents/*.md` — plain markdown with a small YAML header for Claude Code; readable as-is by any tool |
| Skills (reusable how-to knowledge) | `.claude/skills/*/SKILL.md` |
| Feature requirements specifications (one file per feature; template in `.claude/skills/spec-generation-skill/references/spec-template.md`, lifecycle in `.claude/skills/spec-generation-skill/SKILL.md`; Feature 1 uses the earlier short format) | `sdlc-docs/state/workflows/feature-NNN/spec.md` |
| Decisions made while building a feature (what later features must remember) | `sdlc-docs/state/workflows/feature-NNN/decisions.md` |
| Architecture Decision Records (MADR; one file per design decision, written by the Architect before the Developer builds; template and index inside) | `sdlc-docs/knowledge/architecture/decisions/ADR-NNN-<slug>.md`, `_template.md`, `_index.md` |
| Work plans and agent blueprints (one per feature; template inside; coverage checked by `python ai-sdlc/scripts/pipeline.py plan`) | `sdlc-docs/state/workflows/feature-NNN/plan.md`, `_template.md` |
| Phase table (owners, reviewers, gates, human approvals) | `ai-sdlc/docs/phases.md` |
| Bug records (template: `ai-sdlc/templates/bug-template.md`) | `sdlc-docs/state/workflows/bug-NNN/bug.md` — severity/priority, evidence, root cause, impact, options, approval, and resolution per bug |
| Project-wide rules | `sdlc-docs/knowledge/development/*.md` — durable invariants, including `booking-conflicts.md` and `api-error-contract.md` |
| Automated pipeline checks (status, entry gates, plan coverage, test traceability, ADR guard); usage in `ai-sdlc/docs/orchestration.md` | `ai-sdlc/scripts/pipeline.py` |
| Standalone tools with their own dependencies and tests: the memory pipeline (`ai-sdlc/tools/memory_pipeline/`) and the dispatcher MCP server (`tools/mcp-server/`). Placing rule: ADR-007. | `tools/` |

## Coding conventions

- **Backend (Java/Spring Boot):** package-by-layer (`model`, `data`, `service`, `controller`, `dto`); constructor injection, no field injection; REST endpoints return `ResponseEntity<T>`; validation errors return `400` with an `ApiError` body; not-found returns `404` with an `ApiError` body.
- **Frontend (Angular):** one component per screen area under `src/app/`; HTTP calls isolated in `services/`; no business logic in components — components render and delegate.
- **Both:** no real database, no external services — mock/in-memory data only, seeded at startup. Do not introduce a database dependency without an explicit decision recorded in `sdlc-docs/state/workflows/`. This rule applies to the application (`backend/`, `frontend/`); tooling under `scripts/` and `tools/` may use local files and the stores decided in MEM-ADR-001 (ADR-007).

## Cross-tool notes

- **Codex / any AGENTS.md-aware CLI agent:** you're already reading the right file. Go to `ai-sdlc/docs/orchestration.md` next.
- **GitHub Copilot:** see `.github/copilot-instructions.md`, the reusable prompt files in `.github/prompts/` and the custom agent in `.github/agents/` (the `.claude/agents/*.md` headers name Claude Code tools, so Copilot-specific wrappers map them). The irreversibility guard (`.kiro/hooks/`) is Kiro-only; `.github/hooks/guard.json` runs the same guard commands in Copilot but is unverified until the live check in ADR-010 passes (the `.github/hooks/` file is loaded at session start). `python ai-sdlc/scripts/pipeline.py run-summary` is Kiro-only, so Copilot runs are not comparable on cost with Kiro runs.
- **Claude Code:** see `CLAUDE.md` — it imports this file and adds the subagent/skill wiring specific to Claude Code.
