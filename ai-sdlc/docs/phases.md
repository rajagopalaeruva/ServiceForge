# Pipeline phases, owners, gates and human approvals

The one-page phase table. `ai-sdlc/docs/orchestration.md` describes each phase in detail; this file is the summary the Orchestrator and the humans read first. Check where a feature is with `python ai-sdlc/scripts/pipeline.py status --feature N`.

Flow: **Requirements → ADR → Design review → Work plan (with agent blueprint) → Build → Test → Review and merge → Delivery (commit, push review, pull request, KADR-003).**

Principles: one role per agent; the agent that makes an artifact never approves it; every phase leaves a file in the repo; gates are scripts where possible; humans approve decisions that are costly or hard to reverse, not routine work.

## Phase table

| # | Phase | Maker | Reviewer (agent) | Inputs | Output artifact | Entry gate | Exit gate | Human approval |
|---|---|---|---|---|---|---|---|---|
| 1 | Requirements | BA agent | Reviewer (requirements mode) | One-line intent, earlier specs and decisions | `sdlc-docs/state/workflows/feature-NNN/spec.md` | Intent given | Spec self-review passes; no open Blocker | **Scope and acceptance criteria** (sign-off table) |
| 2 | ADR | Architect agent | Reviewer (design mode, phase 3) | Approved spec, accepted ADRs, rules, code facts | `sdlc-docs/knowledge/architecture/decisions/ADR-NNN-*.md` (`proposed`) | `python ai-sdlc/scripts/pipeline.py gate --role Architect` | ADR quality gate passes | (given in phase 3) |
| 3 | Design review | Reviewer agent | — | Proposed ADRs, spec | `DR-n` rows in each ADR's Design review table | Phase 2 exit | No open Blocker; every `DR-n` has a resolution | **Accept ADRs** |
| 4 | Work plan and agent blueprint | Architect agent (planner duty) | Reviewer (plan mode) | Approved spec, accepted ADRs | `sdlc-docs/state/workflows/feature-NNN/plan.md` | `python ai-sdlc/scripts/pipeline.py gate --role Planner` | `python ai-sdlc/scripts/pipeline.py plan` passes; no open Blocker | **Approve the plan** |
| 5 | Build | Developer agent (and sub-agents named in the plan) | Build and tests | One plan task at a time, its spec rows and ADRs | Code, task status `Built` | `python ai-sdlc/scripts/pipeline.py gate --role Developer` | Task done check passes; full suite green | None per task |
| 6 | Test | Tester agent (independent sub-agent writes tests) | `python ai-sdlc/scripts/pipeline.py traceability` | Spec, ADRs (never the implementation) | Tests tagged `F<n>_AC_<m>`; evidence in the spec | `python ai-sdlc/scripts/pipeline.py gate --role Tester` | Traceability passes; every Must AC passes or is "not verified" with a reason | **Sign off failures, gaps and unverified criteria** |
| 7 | Review and merge | Developer (change summary) | Reviewer (code mode) | Diff, plan, evidence | Commit or pull request | Phases 5 and 6 exit | No open Blocker | **Approve merge** |
| 8 | Release and operate | Not applicable for this training repo | | | | | | |

Failures loop back to the owning phase: a code defect to 5, a test gap to 6, a design problem to 2 (new ADR), a requirement gap to 1 (change request). A bug follows the bug-fix route in `orchestration.md`.

## Where humans must approve

| Decision | Why a human |
|---|---|
| Scope and acceptance criteria (phase 1) | Defines what "done" means |
| ADR acceptance (phase 3) | Shapes later work, costly to reverse |
| The plan (phase 4) | Fixes task order and ownership |
| Failed or unverified criteria (phase 6) | A risk decision, not a technical one |
| Merge (phase 7) | Last point before the change lands |
| Changes to the pipeline, agents, gates or templates | They change how every later feature is built |
| Anything touching security, privacy, money or production data | Risk |
| A new dependency (database, test runner, library) | Needs its own recorded decision |

Everything else runs unattended inside an approved plan. Remove a gate only after several runs show it never changed an outcome.

## Statuses and who sets them

| Artifact | Statuses | Who may set them |
|---|---|---|
| Spec | Draft, In Review, Approved, Implemented, Verified | BA the first two; **human** `Approved`; Developer `Implemented`; Tester `Verified` |
| ADR | proposed, accepted, rejected, deprecated, superseded | Architect `proposed`; **human** the rest |
| Plan | Draft, In Review, Approved, In Progress, Done | Architect the first two; **human** `Approved`; Developer `In Progress`; Tester `Done` |
| Plan task | Todo, Doing, Built, Verified, Withdrawn | Developer `Doing` and `Built`; Tester `Verified`; Architect `Withdrawn` |
| Review item (`RV-n`, `DR-n`) | Open, Resolved, Rejected | Reviewer raises and confirms; the maker writes the resolution |

## Decisions recorded when this was adopted (2026-11-17)

| Question | Decision |
|---|---|
| Reviewer: separate agents per phase, or one with modes? | One Reviewer agent with a mode per phase (requirements, design, plan, code) |
| Planner: a new agent, or an Architect duty? | Architect duty |
| Retrofit Feature 2 with a plan before building? | Yes. `sdlc-docs/state/workflows/feature-NNN/feature-2-plan.md` is `In Review` |
| Retrofit design review for ADR-000 to ADR-005? | No. They were accepted by the human before the review step existed |
| Merge gate in this training repo? | Light: a change summary, a code-mode review, one human approval |
| Script extensions | `python ai-sdlc/scripts/pipeline.py gate --role Planner`, plan check in the Developer and Tester gates, `python ai-sdlc/scripts/pipeline.py plan`, `python ai-sdlc/scripts/pipeline.py status` |

<!-- s4a -->
## Planning stages and stage guides (KADR-001, feature workflow 0.3.0)
Two stages sit between requirements (phase 1) and the ADR (phase 2): `user-stories` (conditional, no human approval) and `workflow-planning` (Architect agent, Reviewer in plan mode, **human approval**). Workspace detection is done by the orchestrator at workflow start. The phase numbers above are unchanged. Each stage names its guide in `ai-sdlc/workflows/feature.yaml` (`guides:`); the guides are in `ai-sdlc/stages/`.

<!-- s4b -->
## Brownfield discovery (KADR-002)
The discovery workflow (`ai-sdlc/workflows/discovery.yaml`, 0.3.0) has nine stages. Seven are in three phases of its own: `discovery` (five maker stages), `validation` (validator-agent) and `approval` (human baseline). The last two are the `delivery` stages `commit` and `push-review` (KADR-003). It does not use phases 1 to 7 above. Facts are recorded in `sdlc-docs/knowledge/discovery/facts.jsonl`; see `ai-sdlc/stages/discovery/ledger-format.md`.
