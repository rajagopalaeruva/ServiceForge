# Technical Design (CONDITIONAL, per-unit)

> Framework mapping: Guide for the workflow stage `plan` (feature). Maker: `architect-agent`. Checker: `reviewer-agent` (plan mode). The per-unit design goes into `sdlc-docs/state/workflows/<workflow-id>/plan.md` (plan template); at comprehensive depth also `sdlc-docs/state/workflows/<workflow-id>/design/<unit-name>-technical-design.md`.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a senior engineer designing a unit of work.

**Runs per unit of work.** Covers functional design, non-functional
requirements, and the tech/infrastructure choices for that unit in one stage.

## Execute IF
- New data models, schemas, or non-trivial business logic in this unit.
- Performance, security, scalability, or reliability requirements apply.
- Tech-stack or infrastructure decisions are still open for this unit.

## Skip IF
- Simple, isolated logic change in this unit.
- No new business logic, data model, NFRs, or infrastructure impact.

## Prerequisites
- Workflow Planning complete.
- Solution Design complete (if it was executed).

## Execution Steps

### Step 1: Load context for this unit
Requirements, stories, solution design, and existing code for the unit's area.

### Step 2: Functional design
Define the unit's data models, business logic, and rules — technology-agnostic.

### Step 3: Non-functional requirements and patterns
Capture applicable NFRs (performance, security, scalability, reliability) and the
patterns that satisfy them. Select or confirm the tech stack for this unit.

### Step 4: Infrastructure mapping
Map the design to concrete infrastructure/services where relevant (datastore,
queue, compute, IaC). Keep production wiring injectable/testable where the
codebase expects it.

### Step 5: Produce artifact
Create `sdlc-docs/state/workflows/<workflow-id>/design/{unit-name}-technical-design.md`
containing functional design, NFRs + patterns, and infrastructure mapping.
Validate any diagrams per `ai-sdlc/stages/common/content-validation.md`.

### Step 6: Update state
Mark this unit's Technical Design complete (or skipped) in
the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 7: Gate
```markdown
# ✅ Technical Design Complete — {unit-name}

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/design/{unit-name}-technical-design.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Adjust the design, NFRs, or infrastructure mapping.
> ✅ **Approve & Continue** — Proceed to **Code Generation** for {unit-name}.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
