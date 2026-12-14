# Approval Gates

Two kinds of gate exist. Do not mix them.

* **Script gate**: a command in the workflow's `gate:` field (`pipeline.py gate --role ...`, `plan`, `traceability`). The orchestrator runs it and reports PASS or FAIL with the reasons. A failed gate is never worked around.
* **Human gate**: a stage with `approval: true` in the workflow. The human gets exactly one format, below.

## The 2-option human gate

End the stage with this block (substitute the artifact path and the next stage):

```markdown
> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/<path-to-artifact>`
> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes**: Ask for modifications based on your review.
> ✅ **Approve & Continue**: Approve and proceed to **<Next Stage>**.
```

## Rules

* Present the gate, then stop. Do not proceed until the human chooses.
* Log the prompt in `audit.md` before asking and the human's raw reply after receiving it.
* **Request Changes** loops back into the current stage (`aisdlc.py state reject --note "<what to change>"`, which counts one rework cycle).
* **Approve & Continue** advances (`aisdlc.py state approve --by <name>`). Only the human's words approve; an agent never runs `approve` on its own judgment.
* After the decision is recorded (`approve`, then the audit entry with the human's words), run `aisdlc.py state metrics <workflow-id> --stage <stage>`. `approve` prints a WARNING when `audit.md` has no `## <stage>` entry (exact stage id) and never warns about metrics; the metrics warning comes at `stage-done` of an ungated stage, at the next `stage-start` (for the stage before it) and at `state check` once the workflow is `done`. Gate order: audit, card, card-review, human's choice, approve, audit, metrics.
* The only third option allowed: when a conditional stage was skipped and the human may want it back, add one line `📎 Add <Stage>`. Never a free-form menu.
* Before the gate, show the gate card (`aisdlc.py state card <workflow-id>`): script check results, open Blockers, Majors and Questions, the Minor count, the change since the last card and any waivers that need sign-off. It replaces the short checker table; the full review table stays in the artifact. Its result line is one of `ready for the owner to review`, `NOT READY FOR APPROVAL` (open Blockers or a failed check), `NOT READABLE` (rows it could not parse: the counts are incomplete) or `NOT CHECKED` (no review table found); only the first is a clean card. The checker never approves, and neither does the card.

## Completion announcement

Precede the gate with a one-line header such as `# ✅ <Stage Name> Complete`, and optionally a short factual list of what was produced. Put review instructions only in the gate block.
