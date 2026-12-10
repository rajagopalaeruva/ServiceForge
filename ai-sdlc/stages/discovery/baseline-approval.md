# Baseline Approval
> Framework mapping: stage `baseline-approval`. Orchestrator coordinates, a human decides. Reference: section 4.7 ("require human review for critical architecture and business-flow assumptions") and 15.
**Assume the role** of the orchestrator presenting the discovery baseline to its owner.
## Prerequisites
* `validation` done and `discovery check --strict` exits 0.
## Execution Steps
### Step 1: Present
Show the human the counts from `discovery status`, the critical facts that need review (the architecture and business-flow assumptions that are `Inferred` or `Discovered` only), and every contradicted or unverifiable fact. Use the two-option block in `../common/approval-gates.md`.
### Step 2: Record the decision
When the human names facts they accept, run `python ai-sdlc/scripts/aisdlc.py discovery approve F-0001 F-0002 --by "<name>"`, only after the human said so in words. Append the human's words to the workflow `audit.md` with `state audit`.
### Step 3: Write the baseline version
Commit everything under `sdlc-docs/knowledge/`, run `state stage-start` and `state stage-done` for this stage if it is still pending, then run `python ai-sdlc/scripts/aisdlc.py discovery baseline <workflow-id> --by "<name>"`. The script writes `sdlc-docs/knowledge/discovery/discovery-version.json` (`version`, a counter starting at 1; `commit`, the HEAD it describes; `date`; `workflow`; `facts`; `by`) and moves an earlier baseline's ledger to `sdlc-docs/knowledge/discovery/history/<version>/`. It refuses unless `discovery check --strict` passes. No agent writes this file. Commit the result.
### Step 4: Approve the stage
`Approve & Continue` is `state approve --by <name>`. Run it only after the human chose it.
## Completion
The baseline is recorded. A later change is handled by `python ai-sdlc/scripts/aisdlc.py discovery impact --since <commit>`; it lists stale facts and the documents to update, and says whether a full rediscovery is advised.