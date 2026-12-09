# Process Overview

Map of the lifecycle. The orchestrator reads this before routing. The stage list, owners and gates of a workflow are in `ai-sdlc/workflows/<type>.yaml`; the phase table is `ai-sdlc/docs/phases.md`.

## Phases

1. **Planning**: determine WHAT to build and WHY, then plan the work.
2. **Design**: decide HOW the solution is shaped (ADRs, design review).
3. **Development**: build it (code and tests, per task).
4. **Testing**: verify it independently against the spec.
5. **Review**: review the change and merge.

## Stage triggers (feature workflow 0.3.0)

| Stage | Guide | Trigger |
|---|---|---|
| Workspace detection | `planning/workspace-detection.md` | ALWAYS, by the orchestrator at workflow start (not a stage) |
| `requirements` | `planning/requirements-analysis.md` | ALWAYS |
| `user-stories` | `planning/user-stories.md` | CONDITIONAL (its Execute IF and Skip IF rules) |
| `workflow-planning` | `planning/workflow-planning.md` | ALWAYS |
| `adr`, `design-review` | `design/solution-design.md` | ALWAYS; the guide sets the depth |
| `plan` | `design/technical-design.md` | ALWAYS; the guide sets the depth, per unit |
| `build` | `development/code-generation.md` | ALWAYS, per task |
| `test` | `testing/build-and-test.md` | ALWAYS |
| `review` | `ai-sdlc/docs/phases.md` phase 7 | ALWAYS |
| Deployment, maintenance | `review/*.md` | Not wired into any workflow (draft) |

A skipped conditional stage is recorded with `aisdlc.py state skip --note "<reason>"`. A skip needs a reason.

## Flow

```mermaid
flowchart TD
    Start(["Request"]) --> WD["Workspace detection (orchestrator)"]
    WD --> RA["requirements"]
    RA -.-> US["user-stories (conditional)"]
    RA --> WP["workflow-planning"]
    US --> WP
    WP --> ADR["adr and design-review"]
    ADR --> PL["plan"]
    PL --> BU["build (per task)"]
    BU --> TE["test"]
    TE --> RV["review"]
    RV --> End(["Complete"])
    TE -.->|failure| BU
    TE -.->|requirement gap| RA
```

## Roles

* The orchestrator coordinates and records state. It writes no artifact and approves nothing.
* A maker agent produces the stage's artifact. A checker agent (reviewer, tester) examines it in a separate context.
* The human answers question files and approves at the gates the workflow marks.
* Adaptive depth: the lifecycle adapts to the intent, greenfield or brownfield, complexity, risk and blast radius (`depth-levels.md`).

## Definition of done

A workflow is done only when:

* approved scope is implemented or explicitly deferred;
* tests and builds have recorded results, and known failures and limitations are stated;
* `state.json` and `audit.md` are current (measured numbers are in the audit entries until a metrics writer exists; `metrics.md` is filled where one is available);
* every required gate is approved;
* changed files and verification evidence are listed;
* deployment and rollback controls are covered where they apply.

If an item is unmet, the run is `BLOCKED` or `PARTIAL`, not `DONE`.
