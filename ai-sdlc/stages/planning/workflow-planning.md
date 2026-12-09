# Workflow Planning (ALWAYS)

> Framework mapping: Workflow stage: `workflow-planning` (feature). Maker: `architect-agent`. Checker: `reviewer-agent` (plan mode). Result: `sdlc-docs/state/workflows/<workflow-id>/planning/workflow-plan.md`. The orchestrator then records the choices: `aisdlc.py state set-plan` for depth and units. Solution Design and Technical Design choose a depth for the `adr` and `plan` stages; those two stages always run (with Skip, the `adr` stage takes the 'no ADR needed' route of `adr-generation-skill`). Human approval: yes.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a delivery lead planning execution.

**Trigger:** ALWAYS. This stage decides which later stages run, at what depth, and
how the work decomposes into units.

## Prerequisites
- Requirements Analysis complete.
- User Stories complete (if executed).

## Execution Steps

### Step 1: Load prior context
Requirements, user stories (if any), and workspace findings.

### Step 2: Decide stage selection
For each CONDITIONAL stage, evaluate its "Execute IF / Skip IF" criteria and
record EXECUTE or SKIP with a one-line reason:
- User Stories, only if it was not decided right after requirements analysis.
- Solution Design: decides the depth of the `adr` stage. SKIP means the 'no ADR needed' route of `adr-generation-skill`; the stage still runs.
- Technical Design: decides the depth of the `plan` stage, per unit. The stage always runs.
- Deployment and Maintenance are not stages of the feature workflow: record them as 'not applicable'.

### Step 3: Decide depth
Assign minimal / standard / comprehensive to each executing stage per
`ai-sdlc/stages/common/depth-levels.md`.

### Step 4: Decompose into units of work
Group the requirements/stories into units that can each be designed and built
end to end. For a small change this may be a single unit.

### Step 5: Visualize
Create `sdlc-docs/state/workflows/<workflow-id>/planning/workflow-plan.md` with:
- The stage selection table (stage, EXECUTE/SKIP, depth, reason).
- The ordered unit list.
- A Mermaid diagram of the planned flow. VALIDATE it per
  `ai-sdlc/stages/common/content-validation.md` before writing.

### Step 6: Update state
Record selected/skipped stages, depths, and the unit list in
the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 7: Gate
```markdown
# ✅ Workflow Planning Complete

- Units of work: [list]
- Stages to run: [list with depth]
- Stages skipped: [list with reason]

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/planning/workflow-plan.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Add/remove stages, change depth, or re-decompose units.
> ✅ **Approve & Continue** — Proceed to **[Solution Design | Technical Design | Code Generation]**.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Emphasize that the user may override any recommendation. Log the prompt and the
user's raw response in `audit.md`.
