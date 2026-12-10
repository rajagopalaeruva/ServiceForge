---
name: discovery-skill
description: Use when discovering an existing repository (brownfield) and writing facts and knowledge documents. Defines how to extract a fact, cite it, rate its confidence and state what is unknown. Used by the maker agents in the discovery workflow.
---
# Discovery Skill
## When NOT to use this, and on failure
- Not for a new feature, a bug fix or a migration; those have their own workflows.
- Not to validate facts; that is the validator-agent.
- If the repository cannot be read (no git history, no commit), stop and report it. Do not write facts from memory.
## One fact, one claim
A fact is one checkable statement about the repository at one commit ("OrderService reserves stock before saving the job"), not a paragraph. Split a claim that has an `and` in it when the halves could be wrong separately.
## Writing a fact
Append one JSON line to `sdlc-docs/knowledge/discovery/facts.jsonl`. Formats and rules are in `ai-sdlc/stages/discovery/ledger-format.md`. Take the next id after the highest one in the file.
- `status`: `Discovered` when the text of a file says it (a build file lists a dependency). `Inferred` when you derived it from several places (a flow, a pattern, a layering); list the ids it rests on in `derived_from`. `Unknown` when the evidence is missing; say what is missing in `note`.
- `source`: repo, branch, commit (the commit you read), path, timestamp, and `symbol` and `lines` when the claim is about a class, function or block. The path must exist at that commit and the symbol must occur in the file. The orchestrator runs `python ai-sdlc/scripts/aisdlc.py discovery check` and returns the findings to you; you have no shell.
- `confidence`: `high` when one explicit source states it, `medium` when you read the code and the reading is direct but not stated, `low` when it is a guess from names or layout.
- Never write `Validated` or `Human Approved`. They are computed from the validator's verdicts and the human's approvals.
## Writing a document
Start the file with `<!-- discovery: <workflow id> -->`. Cite a fact after each claim that depends on it: `[F-0012]`. Do not write a claim without a fact behind it. Where you do not know, say `Unknown` and cite the Unknown fact. Never overwrite a file that has no discovery header; it belongs to a person. Write next to it and cite it.
## Scope
Read only the folders in `discovery_roots` of `sdlc-docs/knowledge/development/project.yaml`, minus `discovery_exclude`. Do not describe the framework itself or generated output as the product.
## Mechanical facts
The orchestrator runs `python ai-sdlc/scripts/aisdlc.py discovery scan` before your first stage. It writes the mechanical facts (inventory, build files, declared dependencies) with provenance filled in by code. Start from them; do not rewrite them by hand.