---
status: accepted
date: 2026-12-09
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---
# KADR-002: Record brownfield discovery as facts with provenance
Related: ADR-012 (layers), ADR-015 (workflow state), KADR-001 (stage guides), `ai-sdlc-kit/drafts/S4b-plan.md` (decisions D1 to D11, owner: go with recommendations), reference notes sections 4.6, 4.7, 14 and 15. Front matter as in KADR-001: process ADR, `decision-makers` stays empty until a human accepts it.
## Context and Problem Statement
The discovery workflow was a three-stage draft with no validator, no provenance and no way to refresh after a code change. Reference section 4.7 asks that discovery is not complete when documents exist; every claim needs a status, and critical assumptions need a human. Markdown documents alone cannot be checked against the repository, and a maker that writes both the claim and its "validated" mark grades itself.
## Decision Drivers
* A fact must be checkable by a script: the file, symbol and lines it cites must exist at the commit it names.
* The maker must not be able to mark its own work `Validated` or `Human Approved`.
* Incremental rediscovery needs a map from changed files to facts.
* No new runtime dependency (Python standard library, git).
## Considered Options
1. Provenance inline in each markdown document.
2. A facts ledger (`facts.jsonl`) that documents cite by id, with verdicts and approvals in separate files (chosen).
3. A database or the memory store as the fact store.
## Decision Outcome
Chosen: option 2.
* **Ledger.** `sdlc-docs/knowledge/discovery/facts.jsonl`, format in `ai-sdlc/stages/discovery/ledger-format.md`. Maker statuses: `Discovered`, `Inferred`, `Unknown`. Confidence `high`, `medium`, `low`.
* **Who sets what.** `Validated` is computed from the validator-agent's verdicts (`verdicts/*.jsonl`); `Human Approved` from `approvals.jsonl`, written by `aisdlc.py discovery approve --by <person>`. `discovery check` rejects those statuses in `facts.jsonl`, verdicts not written by `validator-agent`, and approvals by an agent name.
* **Deviation from plan D2 and D6.** The plan said only the validator may write `Validated` and that it updates the ledger through a command. A separate verdict file gives the same separation without giving the validator a shell. The validator has no shell: build and test commands run through `discovery run-commands` (orchestrator), restricted to `validation_commands` in `project.yaml`, list form, no shell string, clean tree. Network use is not blocked by the framework.
* **Deviation from plan D10.** `state.json` for discovery gets no `baseline_version` or `base_commit`; they live in `discovery-version.json`. Only `STATE_TYPES` gains `discovery`.
* **Commands.** `run-commands` reads `validation_commands` from the committed `project.yaml` (an uncommitted edit stops it), starts only executables in a fixed allowlist, and resolves them through `PATH` (so `npm` and `mvn` work on Windows).
* **Strict check.** `discovery check --strict` (the gate before the baseline approval) requires a verdict for every fact that is not `Unknown` or superseded (`superseded_by`), and no contradicted fact.
* **Scan.** `discovery scan` writes mechanical facts (inventory, build files, declared dependencies, test counts) from `git ls-files` at HEAD, with provenance filled by code.
* **Incremental.** `discovery impact --since <sha>` maps `git diff -M` to facts through their cited paths, lists the documents citing stale facts, files added without a fact, and memory records whose source path changed (read only). It advises full rediscovery when a build file, schema, migration or application config changed, or when 30% or more of the cited facts are stale.
* **Workflow.** `discovery.yaml` 0.2.0: seven stages; the validation stage's checker is `validator-agent`; the last stage is a human approval. Reviewer-agent checks stages 1 to 5 with no discovery mode of its own (known limit below).
## Consequences
* Good: every claim in a discovery document can be traced and tested; contradictions are visible; refresh is cheap.
* Bad: more ceremony than prose documents; ids must be kept in step with documents; a symbol check is text search, so a symbol that occurs elsewhere in the file passes.
* Known limits: a verdict is bound to a fact id, not to its text, so a maker can edit a claim after it was validated (a claim hash needs a command the validator does not have; to be decided); the project roots in `project.yaml` (`backend`, `frontend`, `README.md`) are mine and differ from `consumer-roots.txt` (D9 said to read those); `verdicts/` is separated from `facts.jsonl` by convention and by `discovery check`, not by file permissions that the guard enforces; the reviewer-agent has no discovery mode (it reviews a document against the cited facts as in design mode); no stored-hash check of a cited file's content; the scan reads only `pom.xml`, `package.json` and a few other build files.
## Confirmation
`aisdlc.py discovery check` exits 0 on a ledger from the run; `workflows --check`, `stages --check`, `init --check` pass; the tests in `ai-sdlc/scripts/tests/test_s4b.py` pass.