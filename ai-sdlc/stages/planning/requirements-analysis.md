# Requirements Analysis (ALWAYS — adaptive depth)

> Framework mapping: Workflow stage: `requirements` (feature). Maker: `ba-agent` with `spec-generation-skill`. Checker: `reviewer-agent` (requirements mode). Result: `sdlc-docs/state/workflows/<workflow-id>/spec.md` in the spec template (acceptance criteria with IDs); the questions file is `sdlc-docs/state/workflows/<workflow-id>/planning/requirements-questions.md`. Human approval: yes (scope and acceptance criteria).
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a product owner.

**Trigger:** ALWAYS. Detail level adapts to complexity (see
`ai-sdlc/stages/common/depth-levels.md`).

## Prerequisites

- Workspace Detection complete.

## Execution Steps

### Step 1: Load context
If brownfield, read the relevant existing code and any docs the user referenced,
enough to ground the requirements in how the system actually works.

### Step 2: Analyze the request (intent analysis)
Characterize the request:
- **Clarity**: clear | vague | incomplete
- **Type**: new feature | bug fix | refactor | upgrade | migration | enhancement | new project
- **Scope**: single file | single component | multiple components | system-wide | cross-system
- **Complexity**: trivial | simple | moderate | complex

### Step 3: Determine depth
Pick minimal / standard / comprehensive per `ai-sdlc/stages/common/depth-levels.md`.

### Step 4: Completeness analysis
Evaluate each area and flag anything unclear: functional requirements,
non-functional requirements, user scenarios and edge cases, business context and
success criteria, technical context and integration points, quality attributes.
When in doubt, ask.

### Step 5: Clarifying questions
Unless the request is exceptionally clear, create
`sdlc-docs/state/workflows/<workflow-id>/planning/requirements-questions.md` per
`ai-sdlc/stages/common/question-format.md`. Ask about every unclear area.

### ⛔ GATE: await answers
Do not proceed to Step 6 until all questions are answered and validated for
contradictions. Present the question file and STOP.

### Step 6: Generate requirements
Create `sdlc-docs/state/workflows/<workflow-id>/spec.md`:
- Intent analysis summary at the top (type, scope, complexity).
- Functional and non-functional requirements.
- The user's answers incorporated.
- A brief key-requirements summary.

### Step 7: Update state
Mark Requirements Analysis complete in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 8: Gate
```markdown
# ✅ Requirements Analysis Complete

[Optional: factual bullet summary of key functional / non-functional requirements]

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/spec.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Ask for modifications to the requirements.
> [If User Stories will be skipped, add:] 📝 **Add User Stories** — Include the User Stories stage.
> ✅ **Approve & Continue** — Proceed to **[User Stories | Workflow Planning]**.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
