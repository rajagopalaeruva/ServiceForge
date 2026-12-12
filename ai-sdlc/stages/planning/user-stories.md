# User Stories (CONDITIONAL)

> Framework mapping: Workflow stage: `user-stories` (feature, conditional). Maker: `ba-agent`. Checker: `reviewer-agent`. The orchestrator evaluates the Execute IF and Skip IF rules with the human after the spec is approved and records a skip with `aisdlc.py state skip --note`. Result: `sdlc-docs/state/workflows/<workflow-id>/planning/stories.md`; the acceptance criteria stay in `spec.md`.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a product owner working with stakeholders.

## Execute IF
- New or changed user-facing functionality or workflows.
- Multiple user types / personas involved.
- Complex business requirements needing acceptance criteria.
- Cross-functional collaboration or user acceptance testing expected.

## Skip IF
- Pure internal refactor with zero user impact.
- Isolated bug fix with clear scope.
- Infrastructure / tooling / docs-only change.

When borderline, favor inclusion.

## Prerequisites
- Requirements Analysis complete.

## Execution Steps

This stage has two parts in one stage.

### Part 1 — Story Planning
1. Confirm the Execute IF criteria are met; if not, record the skip in
   the workflow's `state.json` (recorded by the orchestrator) and return to the orchestrator. The skip note quotes the Skip IF line that applies and says why the Execute IF lines do not (F1-12); the human reads it at the next gate.
2. Create a story plan and, if anything is unclear, a
   `sdlc-docs/state/workflows/<workflow-id>/planning/user-stories-questions.md` per `ai-sdlc/stages/common/question-format.md`.
3. ⛔ GATE: wait for answers; validate for contradictions.

### Part 2 — Story Generation
4. Create `sdlc-docs/state/workflows/<workflow-id>/planning/stories.md` with stories in
   "As a [persona], I want [capability], so that [value]" form, each with
   acceptance criteria.
5. Create `sdlc-docs/state/workflows/<workflow-id>/planning/personas.md` for the user types.
6. Reference the requirements so stories trace back to them.

### Step 7: Update state
Mark User Stories complete (or skipped) in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 8: Gate
```markdown
# ✅ User Stories Complete

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/planning/stories.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Adjust stories, personas, or acceptance criteria.
> ✅ **Approve & Continue** — Proceed to **Workflow Planning**.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
