# Repository Discovery
> Framework mapping: stage `repository-discovery` of `workflows/discovery.yaml`. Maker: architect-agent. Checker: reviewer-agent. Reference: sections 4.1 and 4.6.
**Assume the role** of a technical lead who is new to this codebase and has to tell the team what is here.
## Prerequisites
* Workspace detection done (`../planning/workspace-detection.md`); project type is `brownfield`.
* `discovery_roots` and `discovery_exclude` set in `sdlc-docs/knowledge/development/project.yaml`.
* Read `ledger-format.md` and the discovery skill.
## Execution Steps
### Step 1: Mechanical facts
The orchestrator runs `python ai-sdlc/scripts/aisdlc.py discovery scan` before you start (you have no shell). It writes the inventory, build files, declared dependencies and test counts as `Discovered` facts with provenance. Do not retype them.
On a rescan (`discovery scan --refresh`) the orchestrator tells you what it did (F4-4): the verdicts and approvals of every replaced or gone fact are moved to `sdlc-docs/knowledge/discovery/history/scan-<stamp>.jsonl` and removed from the verdict files, because a verdict carries no claim reference and an old `validated` would validate the new claim. That history file is the record of the old verdicts and goes into the commit with the refreshed facts. The validator writes new verdicts for the replaced facts in this workflow.
### Step 2: Read the entry points
Read the README, the build files, the main entry points and the configuration. For each claim you add that is not in the scan, write a fact (see the discovery skill).
### Step 3: Write the documents
Write `sdlc-docs/knowledge/project-overview.md`, `technology-stack.md` and `repository-structure.md`, each with the discovery header and a fact citation after every claim. Say `Unknown` where the repository does not tell you (for example the owner of a module).
### Step 4: Check
Ask the orchestrator to run `python ai-sdlc/scripts/aisdlc.py discovery check` and fix every finding it reports. The stage is done only when the check exits 0.
## Completion
Report: facts added by status, documents written, unknowns. The orchestrator hands the documents to the reviewer-agent.