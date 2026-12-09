# Maintenance (CONDITIONAL)

> Framework mapping: DRAFT, not wired into any workflow. The bug workflow covers defects in shipped code today. Documents would go to `sdlc-docs/state/workflows/<workflow-id>/review/`.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a maintenance engineer owning a shipped system.

**Trigger:** CONDITIONAL — the final lifecycle phase. May also be the ENTRY point
when the user brings a change to an already-deployed system.

## Execute IF
- A defect, regression, or incident must be fixed in a live system.
- A small enhancement or change request lands against shipped software.
- A dependency/security update or deprecation needs to be managed.

## Skip IF
- The system is not yet shipped (there is nothing to maintain).
- The request is a brand-new build, not a change to existing software.

## Prerequisites
- The target system is deployed (Deployment complete, or pre-existing).

## Operating Model

Maintenance does not reinvent the lifecycle — it loops back into the earlier
phases at reduced depth, sized to the change:

- **Triage** the request (classify as fix / enhancement / dependency / deprecation
  and assess severity and blast radius).
- **Loop back** to Requirements Analysis (minimal depth) to capture the change,
  then Design (only if the change touches structure), then Implementation and
  Testing for the affected unit(s), then Deployment if a release is required.
- Record the maintenance item as its own small unit of work in the workflow's `state.json` (recorded by the orchestrator).

## Execution Steps

### Step 1: Triage
Classify the request and record severity, affected components, and whether a
hotfix or a scheduled change is appropriate. If anything is unclear, use a
`sdlc-docs/state/workflows/<workflow-id>/review/maintenance-questions.md` per `ai-sdlc/stages/common/question-format.md`.

### Step 2: Scope the change
Decide which earlier phases the change re-enters and at what depth. For a trivial
fix this may be Implementation + Testing only; for a larger enhancement it may
re-enter Requirements and Design.

### Step 3: Execute the loop
Run the selected earlier stages at the chosen depth, each with its own gate.
Honor the docs-vs-code separation and append all interactions to `audit.md`.

### Step 4: Produce artifact
Create `sdlc-docs/state/workflows/<workflow-id>/review/maintenance-log.md` capturing the item, its
triage classification, the phases re-entered, and the outcome. Append new items
over time rather than overwriting.

### Step 5: Update state
Record the maintenance item and its completion in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 6: Gate
```markdown
# ✅ Maintenance Complete

- Item: [fix | enhancement | dependency | deprecation]
- Severity: [...]
- Phases re-entered: [...]

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/review/maintenance-log.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Revise the maintenance work.
> ✅ **Approve & Continue** — Close this maintenance item or start another.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
