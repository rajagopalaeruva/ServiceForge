# Code Generation (ALWAYS, per-unit)

> Framework mapping: Workflow stage: `build` (feature). Maker: `developer-agent` with `build-code-skill`. Checker: `reviewer-agent` (code mode) at the review stage. The code plan is the task list of the approved `sdlc-docs/state/workflows/<workflow-id>/plan.md`, so the plan approval replaces the plan gate in Part 1. Entry gate: `python ai-sdlc/scripts/pipeline.py gate --role Developer --feature N`. No human approval per task.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role: Implementing Engineer.** Responsibility: implement the approved plan without acting as the independent reviewer. At entry, announce the role switch and discard prior stage-specific assumptions; carry forward only approved requirements, design decisions, and unit scope.

**Runs per unit of work.** Two parts in one stage: plan, then generate.

## Prerequisites
- Workflow Planning complete.
- Technical Design complete for this unit (if it was executed).

## Execution Steps

### Part 1 — Code Planning
1. Create `sdlc-docs/state/workflows/<workflow-id>/plan.md`: an ordered
   checklist of the files to create/modify and the tests to add, each as a `[ ]`
   item.
2. For brownfield work, follow ``ai-sdlc/stages/common/custom-code-indexing.md``: query a verified index first, then inspect the most relevant definitions, callers, tests, and nearby conventions. If no fresh index is available, use targeted repository search and record the fallback. Do not broadly grep/open files without a question to answer.
3. ⛔ GATE: present the plan and wait for approval before generating code.

### Part 2 — Generation
4. Execute the plan. Write application code at the WORKSPACE ROOT, not in
   `sdlc-docs/`. Mark each checklist item `[x]` in the same interaction it is done.
5. Add tests alongside the code. If no test framework exists, set up the standard
   one for the project's ecosystem.
6. Write a short summary to `sdlc-docs/state/workflows/<workflow-id>/plan.md`
   (what was built, where, and how it was verified). Keep code itself out of
   `sdlc-docs/` — summaries only.

### Step 7: Verify
Run the build/compile step and the relevant tests. Fix failures before the gate.
Report what was verified and anything that could not be.

### Step 8: Update state
Mark this unit's Code Generation complete in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 9: Gate
```markdown
# ✅ Code Generation Complete — {unit-name}

- Files changed: [list]
- Verification: [build/test result]

> **📋 REVIEW REQUIRED:**
> Please examine the changes and `sdlc-docs/state/workflows/<workflow-id>/plan.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Revise the implementation.
> ✅ **Approve & Continue** — Proceed to the **next unit** or **Build and Test**.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
