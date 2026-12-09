# Deployment (CONDITIONAL)

> Framework mapping: DRAFT, not wired into any workflow. A project that needs it adds a stage with `guides:` pointing here. Documents would go to `sdlc-docs/state/workflows/<workflow-id>/review/`.
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a DevOps / SRE engineer.

**Trigger:** CONDITIONAL — the Deployment phase of the lifecycle.

## Execute IF
- The change must be deployed to an environment (dev/staging/prod).
- Monitoring, alerting, or runbooks need to exist or change.
- There are production-readiness or rollback concerns.

## Skip IF
- Local-only or library change with no deployment.
- Deployment is handled entirely by a separate pipeline outside this workflow.

## Prerequisites
- Build and Test complete.

## Execution Steps

### Step 1: Deployment planning
Define target environment(s), deployment method (CI/CD, IaC, manual), required
configuration and secrets (referenced by name, never by value), and rollback
strategy.

### Step 2: Observability
Specify logs, metrics, traces, dashboards, and alerts needed to run the change
safely. Note SLOs/SLIs if applicable.

### Step 3: Readiness checklist
Capture a go/no-go checklist: migrations, feature flags, capacity, security
review, and on-call/runbook ownership.

### Step 4: Produce artifacts
Create under `sdlc-docs/state/workflows/<workflow-id>/review/`:
- `deployment-plan.md`
- `observability.md`
- `readiness-checklist.md`
- `rollback-plan.md`

### Step 5: High-risk confirmation
Deploying to or modifying production is high-risk. Describe what the action does,
what could go wrong, and whether it is reversible, and get explicit user
confirmation before executing any production-affecting command. Do not run such
commands on your own initiative.

### Step 6: Update state
Mark Deployment complete in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 7: Gate
```markdown
# ✅ Deployment Complete

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/review/deployment-plan.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Adjust the deployment, observability, or rollback plan.
> ✅ **Approve & Continue** — Enter **Maintenance** (if selected) or finish the workflow.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
