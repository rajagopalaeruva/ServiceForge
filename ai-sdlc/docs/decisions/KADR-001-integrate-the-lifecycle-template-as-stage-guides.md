---
status: accepted
date: 2026-12-09
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---
# KADR-001: Integrate the owner's lifecycle template as stage guides

Related: ADR-012 (layers), ADR-015 (workflow folder and `state.json`; this ADR adds optional fields and does not supersede it), PLAN.md section 3 (Wave 3, "template integration (S4)"), `spike/wave1.5-findings.md` (manual steering and `#[[file:]]` do not load in the CLI).

Front matter: process ADR, so `drivers` is empty and `feature` is `all`. `decision-makers` stays empty until a human accepts it. Framework ADRs added after ADR-015 use the prefix `KADR-` (PLAN.md).

## Context and Problem Statement

The owner's "Kiro SDLC Lifecycle Template" (24 files, `templates/kiro_sdlc-templates`) describes six stages, each with a guide: workspace detection, requirements analysis, user stories, workflow planning, solution design, technical design, code generation, build and test, deployment, maintenance. It also has shared rules (state and audit, approval gates, question files, depth levels, content validation, tool adapters, code indexing). The framework has the same ideas in part (phases, gates, checkers, per-workflow state) but no stage guides, no conditional stages, no depth levels and no workspace detection.

The template cannot be installed as it is. It relies on manual steering with `#[[file:...]]` references, which the CLI does not load (Wave 1.5, finding 4). It keeps one `sdlc-state.md` for the project, where ADR-015 fixes one `state.json` per workflow. Its single-session role switching would let a maker review its own work, which the framework forbids (checkers are separate agents).

## Decision Drivers

* One behavior in the CLI and the IDE.
* Keep the checker rule: the maker never reviews or tests its own output.
* Keep ADR-015 file names and the state validator; existing workflows must still pass `state check`.
* The framework stays neutral (no product tokens under `ai-sdlc/`).
* The original template is never edited, and its author is credited.

## Considered Options

* **A. Stage guides in `ai-sdlc/stages/`, read by path.** Template content rewritten for the per-workflow layout; workflow stages name their guides.
* **B. Install the template unchanged as `.kiro/steering/sdlc/` manual steering.**
* **C. Fold the template text into the existing agent files.**

## Decision Outcome

Chosen: **A**.

1. **Location and loading.** The guides live in `ai-sdlc/stages/` (`common/`, `planning/`, `design/`, `development/`, `testing/`, `review/`, `examples/`). They are plain files without Kiro front matter. The orchestrator agent has `ai-sdlc/stages/common/*.md` in its `resources`; it reads a stage guide when the stage starts and passes the path in the dispatch brief.
2. **Workflow definitions** gain optional stage keys: `guides` (list of paths under `ai-sdlc/stages/`), `conditional` (true or false) and `criteria` (text; required when `conditional` is true). The state validator ignores them, so `state.json` stays unchanged for them.
3. **Feature workflow 0.3.0** adds two stages after `requirements`: `user-stories` (conditional, maker `ba-agent`, no approval) and `workflow-planning` (maker `architect-agent`, checker `reviewer-agent`, human approval). Workspace detection is not a stage: the orchestrator does it when it creates or resumes a workflow. Solution design and technical design are guides for the existing `adr` and `plan` stages and set their depth; those two stages always run. Version 0.2.0 stays in `workflows/history/`; features 1 and 2 keep it.
4. **`state.json`, `schema_version` stays 1.** Optional top-level keys `project_type` (`greenfield`, `brownfield`), `depth` (`minimal`, `standard`, `comprehensive`) and `units` (list of `{name, status}`, status `pending`, `in_progress` or `done`). `aisdlc.py state set-plan` writes them. A conditional stage that does not run uses the existing `skipped` status with its required note. The rework counter per stage already exists.
5. **Audit.** `aisdlc.py state audit` appends one entry in the template's format (timestamp, raw user input, response, context) to the workflow's `audit.md`, so an orchestrator without a write tool can keep the audit.
6. **Gates.** The template's two-option gate text is used for human gates only (`approval: true`). Script gates report PASS or FAIL.
7. **Checks.** `aisdlc.py stages --check` (also run by `workflows --check`) verifies the required guides, that no template construct (`#[[file:`, `inclusion: manual`, the old `sdlc-docs/requirements/...` paths, `sdlc-state.md`) is left, that relative links and every `guides:` entry resolve, and that a conditional stage has `criteria`.
8. **Provenance.** `ai-sdlc/stages/README.md` names the template and its author. `ai-sdlc/docs/evidence/template-mapping.md` lists, per template file, what was taken, changed or left out.

### Consequences

* Good: no dependence on manual steering; the orchestrator context grows by about 4k tokens (the common rules).
* Good: new capability (workspace detection, conditional stages, depth, question files, honest metrics, rework cap record) without a second state file.
* Neutral: feature runs started before 0.3.0 do not have the two new stages. Their workflow version is recorded and `state check` uses the history copy.
* Bad: the guides are copies; a change to the original template is not picked up (accepted; the mapping file lists what was taken and changed).
* Not done here: enforcing the rework cap and token budgets (Wave 6), a metrics writer command, the discovery and migration stage sets (S4b, Wave 5), and the deployment and maintenance guides are drafts that no workflow uses.

### Confirmation

`aisdlc.py stages --check`, `workflows --check`, `state check` on every workflow, `init --check`, the product-token check in `pipeline.py paths --check`, and the tests in `ai-sdlc/scripts/tests/test_s4a.py`.

## Pros and Cons of the Options

### A. Stage guides read by path

* Good: works in the CLI and the IDE; one copy; checkable.
* Bad: the template text is rewritten, so it diverges from the original.

### B. Manual steering, unchanged

* Good: no rewrite.
* Bad: does not load in the CLI; single state file; role switching without independent checkers.

### C. Fold into the agent files

* Good: nothing new to load.
* Bad: agent files grow and repeat the same rules; no per-stage loading.

## More Information

Template source: `templates/kiro_sdlc-templates`, author Rajagopal Aeruva (license decided before Wave 8, DR-22 of ADR-012). The plan and the owner's decisions D1 to D8 are in the kit: `ai-sdlc-kit/drafts/S4a-plan.md`.

## Design review

| # | Finding | Severity | Resolution |
|---|---|---|---|
| DR-1 | The plan listed `workspace-detection` as a stage. The workflow check requires a human approval for a maker stage without a checker, and an approval after orientation is noise. | Minor | Workspace detection is done by the orchestrator at workflow start and is not a stage (decision 3). |
| DR-2 | The plan added a `stage_selection` field to `state.json`. Stage status `skipped` with a note already records execute or skip with a reason. | Minor | No `stage_selection` field (decision 4). |
| DR-3 | The orchestrator has no write tool, so it cannot append to `audit.md`. | Minor | `state audit` command (decision 5). |
