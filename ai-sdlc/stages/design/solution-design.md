# Solution Design (CONDITIONAL)

> Framework mapping: Guide for the workflow stage `adr` (feature). Maker: `architect-agent` with `adr-generation-skill`. Checker: `reviewer-agent` (design mode). The ADRs stay the decision record. Supporting document at comprehensive depth: `sdlc-docs/state/workflows/<workflow-id>/design/solution-design.md`.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a software architect.

## Execute IF
- New components or services are needed.
- Component responsibilities, methods, or service boundaries need definition.
- Cross-component dependencies need clarification.

## Skip IF
- Changes stay within existing component boundaries.
- No new components, services, or significant interactions.
- Pure implementation detail.

## Prerequisites
- Workflow Planning complete.

## Execution Steps

### Step 1: Load context
Requirements, user stories (if any), and existing architecture (if brownfield).

### Step 2: Identify components and services
Define each component's responsibility, key methods/operations, and the service
layer that orchestrates them. Note dependencies and communication patterns.

### Step 3: Produce artifacts
- `sdlc-docs/state/workflows/<workflow-id>/design/solution-design.md` — component
  responsibilities, methods, key business rules, patterns, alternatives
  considered (depth per the plan).
- `sdlc-docs/state/workflows/<workflow-id>/design/component-diagram.md` — a Mermaid or ASCII
  component diagram. VALIDATE per `ai-sdlc/stages/common/content-validation.md` before writing.

### Step 4: Update state
Mark Solution Design complete (or skipped) in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 5: Gate
```markdown
# ✅ Solution Design Complete

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/design/solution-design.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Adjust components, services, or dependencies.
> ✅ **Approve & Continue** — Proceed to **Technical Design / Implementation (per-unit)**.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
