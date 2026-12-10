# Validation
> Framework mapping: stage `validation`. Maker: architect-agent (writes the report). Checker: validator-agent. Reference: section 4.7.
**Assume the role** of a quality engineer who does not trust the documents until the repository agrees with them.
## Prerequisites
* `debt-risk` done. `discovery run-commands` has been run if the commands are available.
## Execution Steps
### Step 1: Validator pass
The orchestrator calls the validator-agent with the fact scope (all facts that are not `Unknown` or superseded, or the stale ones after an incremental run). An `Unknown` fact gets no verdict: `discovery check` rejects a `validated` verdict on it. The validator writes verdicts to `sdlc-docs/knowledge/discovery/verdicts/`. Checks per reference 4.7: modules against structure, dependencies against source references, APIs against implementation and tests, database models against schemas and migrations, deployment against infrastructure files, build and test steps against the recorded command results, documents against source, and missing or contradictory information.
### Step 2: Restate contradicted facts
For each contradicted fact the maker writes a new fact with the correct claim, sets `superseded_by` on the old fact to the new id, and updates the documents that cited the old one. The old fact stays in the ledger; its verdict explains why it is wrong. The validator checks the new facts.
### Step 3: Write the reports
The orchestrator runs `python ai-sdlc/scripts/aisdlc.py discovery status` and gives you the output. Write `discovery/confidence-and-gaps.md` (counts by effective status and confidence, every Unknown, contradicted, unverifiable and low-confidence fact, and what evidence would close each gap) and `discovery/discovery-report.md` (scope, commit, commands run and their results, what was validated, what was not). Cite facts.
### Step 4: Check
The orchestrator runs `discovery check --strict`. It must exit 0: every fact that is not Unknown or superseded has a verdict, and none is contradicted.
## Completion
Report the counts. Facts that need a person (architecture and business-flow assumptions) are listed for `baseline-approval`.