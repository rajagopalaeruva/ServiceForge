# Pipeline architecture: the Unified AI SDLC mapped onto this repo

Status: proposed with ADR-011 (2026-12-09). Maintained by the Architect at the end of each wave. Read this when you need to know where a pipeline capability lives, whether it exists yet, and which wave adds it.

The target is the owner's "Unified AI-Driven SDLC Orchestration Framework" (reference design, kept outside the repo; section numbers below refer to it). ADR-011 decided to reach it by adding folders and ADRs, not by moving folders (two declared exceptions: a skill rename and the memory pipeline port). The folder placing rule stays ADR-007: `pipeline/` documents and records, `scripts/` pipeline commands, `tools/` standalone projects.

## 1. Layer map (reference design section 17 → this repo)

| Layer | Box | Home in this repo | Status |
|---|---|---|---|
| Project onboarding | Greenfield: Requirements → Planning → Design | `ai-sdlc/docs/orchestration.md` (feature route), `ai-sdlc/docs/phases.md` | in place |
| Project onboarding | Brownfield: Repository → Discovery → Validation | `pipeline/workflows/discovery.md`, discovery role and skill, `pipeline/knowledge/` | missing (wave 3) |
| Project onboarding | Modernization: Assessment → PoC → Transformation | `pipeline/workflows/modernization.md`, `pipeline/migrations/` | missing (wave 4) |
| Project knowledge baseline | Architecture · Dependencies · Standards · Tests · Documentation · Memory | `AGENTS.md`, `sdlc-docs/knowledge/development/`, `sdlc-docs/state/workflows/`, `sdlc-docs/memory/`; provenance-bearing baseline in `pipeline/knowledge/` | partial: provenance-bearing baseline missing (wave 3) |
| Orchestration engine | Feature development | `ai-sdlc/docs/orchestration.md` phases 1 to 7; records in `sdlc-docs/state/workflows/feature-NNN/`, `sdlc-docs/knowledge/architecture/decisions/`, `sdlc-docs/state/workflows/feature-NNN/` | in place |
| Orchestration engine | Bug fix | bug-fix route in `ai-sdlc/docs/orchestration.md`; `sdlc-docs/state/workflows/` | in place |
| Orchestration engine | Technical debt | `pipeline/workflows/tech-debt.md`, `pipeline/debt/` | missing (wave 1) |
| Orchestration engine | Migration | `pipeline/workflows/modernization.md`, `pipeline/migrations/` | missing (wave 4) |
| Orchestration engine | Review | Reviewer agent, five modes (`.claude/skills/review-skill/`) | in place |
| Orchestration engine | Release | out of scope for this training repo (`ai-sdlc/docs/phases.md`, phase 8) | not planned |
| Shared services | Agent and skills engine | `.claude/agents/` (canonical), `.claude/skills/`; wrappers `.github/agents/`, `.github/prompts/` | partial: no execution contracts; one canonical set plus two wrapper sets (`.github/agents`, `.github/prompts`) kept by hand and not fully in step (wave 1) |
| Shared services | State management | statuses inside artifacts; `python ai-sdlc/scripts/pipeline.py status` derives the phase; `sdlc-docs/state/runs/` | partial: no checkpoint, resume, isolation or integrity check (wave 2) |
| Shared services | Memory engine | `sdlc-docs/memory/` (design, store), `ai-sdlc/tools/memory_pipeline/` (code), `.kiro/hooks/memory-sync.json` | partial: in place for semantic and bug episodes; Python port (waves 1 to 2), brownfield initialisation and extensions (waves 3, 5, 7) |
| Shared services | Policy and iteration engine | loop-back rules in prose (`ai-sdlc/docs/orchestration.md`) | missing: `ai-sdlc/config/policies.yaml`, `policy --validate` and gate enforcement (wave 1) |
| Shared services | Quality and evaluation | deterministic gates (`gate`, `plan`, `traceability`, `push`), `ai-sdlc/scripts/tests/`, `lint_spec.py` | partial: no evals or regression on agent and skill changes (wave 6) |
| Shared services | OpenTelemetry / run measurement | ADR-009 `run-summary` (Kiro session files) | partial: `usage-log` (credits per stage, by session), `metrics.md` per stage and the trace file are in place; Kiro session files only; no budget against actual (wave 5, as in ADR-011); no OpenTelemetry export |
| Shared services | Security and governance | ADR-008 guard (`guard-shell`, `guard-protected`, `guard-adr`, `guard-selftest`), `.kiro/hooks/`, `.github/hooks/guard.json`, `check-push`, `.githooks/pre-push`, `ai-sdlc/config/security-baseline.md`, human gates in `ai-sdlc/docs/phases.md` | partial: baseline is draft and not adopted (owner decision, wave 0), ADR-010 is proposed (wave 0), no prompt-injection rule or approval audit log (wave 7) |
| Shared services | Recovery and optimisation | context discipline in `ai-sdlc/docs/orchestration.md`; memory token budget | missing: checkpoint recovery and per-stage budgets (waves 2, 5) |
| Infrastructure and storage | Local storage · Databases · Vector store · Artifact storage · Telemetry collector · External integrations | files in the repo; optional Chroma and Qdrant adapters in `ai-sdlc/tools/memory_pipeline/`; MCP servers in `tools/mcp-server/` and `.mcp.json` | in place: files; databases, collectors and vector stores stay optional (ADR-007 scope) |

Statuses: the Status cell starts with one of `in place` (works today), `partial` (exists, named gap), `missing` (added by the named wave), `not planned`. Anything else follows a colon, and every `partial` or `missing` row names its wave. Waves, ADR numbers and the Wave 0 actions are in ADR-011; section 6 below says how they are kept current.

## 2. Workflows (reference design section 3)

| Workflow | Today | Target |
|---|---|---|
| Feature development | `ai-sdlc/docs/orchestration.md` phases 1 to 7 | unchanged; definition file `pipeline/workflows/feature.md` added in wave 1, `orchestration.md` becomes the index |
| Bug fix | bug-fix route, `ai-sdlc/templates/bug-template.md`, bug agent | definition file `pipeline/workflows/bug.md` (wave 1) |
| Technical debt | none | `pipeline/workflows/tech-debt.md`, `pipeline/debt/_template.md`, debt mode on an existing role (wave 1) |
| Technology modernization | none (`migration-safety-skill` covers in-memory data-model changes only) | `pipeline/workflows/modernization.md`, `pipeline/migrations/_template.md`, migration role with modes; the skill is renamed to say "data model" (wave 4) |
| Brownfield discovery | none | `pipeline/workflows/discovery.md`, discovery role with modes, `pipeline/knowledge/` with provenance statuses Discovered, Inferred, Validated, Human Approved, Unknown (wave 3) |

## 3. Folders added by the waves (nothing is moved)

```
pipeline/
  ARCHITECTURE.md        wave 0   this file
  workflows/             wave 1   one definition per workflow: stages, owners, gates, loop-backs, iteration limits
  config/                wave 1   policies.yaml: iteration, retry and token limits by project, workflow, stage, agent
  debt/                  wave 1   technical-debt records and template
  state/                 wave 2   derived, versioned workflow state for checkpoint and resume (committed or not: ADR-014)
  knowledge/             wave 3   project knowledge baseline, reference design section 15, every fact with provenance
  migrations/            wave 4   modernization records and template
  evals/                 wave 6   golden cases for agent, memory and regression evaluation (records here, runner under ai-sdlc/scripts/pipeline_tools/; Q-D)
```

Each addition is also recorded in the "Where things live" tables of `ai-sdlc/steering/sdlc-core.md` (framework files) or `AGENTS.md` (project files) in the same change.

## 4. Conventions the waves follow

* Agents with modes before new agents: the Reviewer already works this way (requirements, design, plan, code). Discovery and migration get one role each with modes; technical debt is a mode on an existing role. Ceiling: at most 12 role files in `.claude/agents/` (nine today, 11 expected). Settled in ADR-013.
* Framework versus project: a skill, rule or agent file states whether it is generic pipeline material or specific to the project (stack, domain rules, checklists). Introduced in wave 1 so a later plugin split (wave 8) is a filter, not a rewrite.
* One canonical agent source (`.claude/agents/`); the `.github/agents/` and `.github/prompts/` wrappers are generated and checked for drift (wave 1).
* Python standard library for pipeline commands (ADR-006). Launcher: the owner confirmed `python` on 2026-12-09, departing from ADR-006 D6. The alias precondition is met on his machine (python 3.13; `guard-selftest` passed, owner-reported). The switch is applied by the owner-run apply script with a superseding ADR that states "supersedes D6 of ADR-006"; ADR-006 stays `accepted` and the status vocabulary is unchanged (ADR-011 Wave 0 action 0.5). Until the switch is applied, existing hooks and docs keep ADR-006 D6 (`py` on Windows, `python3` elsewhere), and on a machine where `python` opens the Store use `py` or `python3`; commands written in this file use `python`. The `.ps1` scripts are not touched by ADR-011; their retirement is governed by ADR-006 Q-1 and is a separate later decision. The memory pipeline is ported to Python for parity before it is extended.
* Every capability lands behind its own ADR and the human gates in `ai-sdlc/docs/phases.md`. Accepted ADRs are never edited; a change is a superseding ADR (rules in `.claude/skills/adr-generation-skill/SKILL.md`).
* Optional services (vector store, telemetry collector, databases) never become prerequisites for running the pipeline.

## 5. Gap analysis record (2026-12-09)

Found in place: the seven-phase feature route with entry gates and human approvals; the bug-fix route with one record per bug; nine agents and eight skills; MADR ADRs with design review; deterministic checks (`status`, `gate`, `plan`, `traceability`, `push`, `guard-*`); the irreversibility guard for Kiro and Copilot CLI; a memory pipeline with the four-type taxonomy, a JSON store, optional vector adapters and an audited read path; run measurement from Kiro session files.

Found missing or partial: agent execution contracts (reference design section 6.3); hierarchical state, checkpoint and resume (section 7); independent retry and iteration policies (section 10.6); central configuration (section 16); brownfield discovery and the knowledge baseline with provenance (sections 4, 14, 15); the modernization workflow (section 5); evaluation (section 12.4); run measurement outside Kiro and budget against actual (sections 11.2, 12); prompt-injection rule, approval audit log and redaction rules (section 13).

Decisions taken in chat with the owner the same day and carried into ADR-011: the plugin is optional and last; the memory pipeline moves to Python; no folder restructure. Also raised in chat: launcher `python`, now confirmed by the owner (2026-12-09) with the alias precondition. `.ps1` retirement is not part of ADR-011 (owner decision 2026-12-09; ADR-006 Q-1 governs).

## 6. Keeping this file current

ADR numbers after ADR-011 in the wave table of ADR-011 are non-binding reservations. When a wave starts, its ADR takes the next free number then, and the Architect updates ADR-011's table and this file. Exceptions to "nothing moves" are declared in ADR-011 (skill rename in wave 4, memory pipeline replacement in waves 1 to 3).

<!-- s4a -->
## Stage guides (KADR-001)
`ai-sdlc/stages/` holds the step-by-step guides for workflow stages, derived from the owner's lifecycle template. Workflow definitions reference them with `guides:`; `aisdlc.py stages --check` verifies them. Mapping to the original template: `ai-sdlc/docs/evidence/template-mapping.md`.

<!-- s4b -->
## Brownfield discovery (KADR-002)
`ai-sdlc/scripts/aisdlc_lib/discovery.py` implements the facts ledger, its checks, the scan and the impact analysis. Guides: `ai-sdlc/stages/discovery/`. Agent: `validator-agent`. Skill: `discovery-skill`.

## Project settings (`project.yaml`)
`sdlc-docs/knowledge/development/project.yaml` holds the values that differ per project. `aisdlc.py init --new` creates it with `tester_write_paths` and the other keys as commented examples. `tester_write_paths` lists the folders the tester-agent may write to. `discovery_roots` and `discovery_exclude` list what `discovery scan` reads and skips. `validation_commands` lists the commands discovery may run (`name`, `run` as a list of words with no shell, optional `cwd`, `timeout`, and `count`, a regex with the named groups `tests`, `failures` and `skipped` that matches the tool's summary line, for example `Tests run: (?P<tests>\d+), Failures: (?P<failures>\d+), Errors: \d+, Skipped: (?P<skipped>\d+)$` for Maven; without all three groups no totals are recorded, and `check-config` warns); the first word must be an allowed executable (the default list includes `mvn`, `gradle`, `npm`, `npx`, `python`, `pytest`, `uv`, `poetry`, `pip`, `pnpm`, `yarn`; a project adds its own tools with a `validation_executables` list in `project.yaml`, and shells such as `bash`, `cmd` and `powershell` are never allowed). `aisdlc.py project detect` reads the build files and prints a proposed `project.yaml` (or writes it with `--out` to a new file, never over `project.yaml`); read every line, because the framework runs these commands. `aisdlc.py migration check-config` reports what is missing or wrong. After you change the file, run `aisdlc.py init` again so the generated agent files pick up the new values.

## Files in `ai-sdlc/` that belong to one project
`ai-sdlc/VERSION` names the release of the copy; `ai-sdlc/CHANGELOG.md` lists what each release changed. Edit the framework only in its home repository, never in a copy. When you replace a copy with a newer release, keep your own version of these files (restore them from git after the copy):

| File | Why it is yours |
|---|---|
| `config/product-tokens.txt` | product names that must not appear under `ai-sdlc/` (the check of ADR-012 D4); list your own |
| `config/product-exclusions.txt` | folders exempt from that check, with a reason each |
| `config/scope-marks.yaml` | `framework` marks come with the release; the `project` marks name rule files of one project (a missing file is ignored) |
| `config/security-baseline.md` | the default security baseline; adapt it to your stack and keep the edit |

The other files in `config/` (`paths.json`, `path-map.txt`, `path-allowlist.txt`, `policies.yaml`) were not reviewed for other projects.
