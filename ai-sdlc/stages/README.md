# Stage guides

Step-by-step guides for the workflow stages. Each guide says what the stage does, in what order, what it produces, and how it ends. The workflow definitions in `ai-sdlc/workflows/*.yaml` name the guides a stage uses (`guides:`); `ai-sdlc/docs/phases.md` is the one-page phase table.

Origin: modified copy of the Kiro SDLC Lifecycle Template by Rajagopal Aeruva (ADR KADR-001; the original is not edited). What changed and why: `ai-sdlc/docs/evidence/template-mapping.md`.

## How they are used

* The orchestrator loads `common/` at the start of a workflow. It reads a stage guide when it starts that stage, and passes the guide's path to the maker in the dispatch brief.
* Guides are plain files read by path. Nothing depends on Kiro manual steering or on file-reference syntax inside steering.
* `<workflow-folder>` below means `sdlc-docs/state/workflows/<workflow-id>/` (for example `sdlc-docs/state/workflows/feature-003/`).
* Workflow state lives in `state.json` of that folder and is written only by `python ai-sdlc/scripts/aisdlc.py state ...`. `audit.md` and `metrics.md` sit beside it.

## Folders

| Folder | Guides | Workflow stage |
|---|---|---|
| `common/` | process overview, state and audit, approval gates, question format, content validation, depth levels, tool adapters, code indexing | all |
| `planning/` | workspace detection, requirements analysis, user stories, workflow planning | `requirements`, `user-stories`, `workflow-planning` |
| `design/` | solution design, technical design | `adr`, `plan` |
| `development/` | code generation | `build` |
| `testing/` | build and test | `test` |
| `delivery/` | commit, push review, pull request (KADR-003) | `commit`, `push-review`, `pull-request` |
| `migration/` | assessment, poc, transformation, validation, cutover, rollback procedure, and `targets/` (Java 21, Spring Boot 4, React) | `assessment`, `poc`, `transformation`, `validation`, `cutover` of the migration workflow |
| `review/` | deployment, maintenance (draft, no workflow uses them yet) | none |
| `examples/` | shape of audit and metrics entries, state commands | none |

## Rules that hold in every guide

1. The maker never reviews or tests its own output. Review and test run in the checker agents (`reviewer-agent`, `tester-agent`).
2. A human approves only where the workflow says `approval: true`. The gate text is in `common/approval-gates.md`.
3. Clarifying questions go in question files, not in chat (`common/question-format.md`).
4. Depth (minimal, standard, comprehensive) never removes safety, tests, audit or a gate (`common/depth-levels.md`).
5. Metrics are real or `unavailable`; nothing is estimated (`common/state-and-audit.md`).

`python ai-sdlc/scripts/aisdlc.py stages --check` verifies the structure of this folder.
