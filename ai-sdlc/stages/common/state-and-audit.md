# State, audit and metrics

Three files per workflow, in `sdlc-docs/state/workflows/<workflow-id>/`. Keep them distinct. The layout is fixed by ADR-015.

## `state.json` and `state.md`: resumable progress

`state.json` holds the stage list, each stage's status, attempts, rework cycles, approval and artifacts, and a checkpoint. Only `python ai-sdlc/scripts/aisdlc.py state ...` writes it, under a lock, and it regenerates `state.md`. Never edit either by hand. Read the position with `aisdlc.py state resume <workflow-id>` and check consistency with `aisdlc.py state check <workflow-id>`.

Planning fields (all optional, set with `aisdlc.py state set-plan <workflow-id> [--project-type greenfield|brownfield] [--depth minimal|standard|comprehensive] [--units a,b]`):

| Field | Meaning |
|---|---|
| `project_type` | `greenfield` or `brownfield`, from workspace detection |
| `depth` | the depth chosen in workflow planning (`depth-levels.md`) |
| `units` | units of work: list of `{name, status}` with status `pending`, `in_progress` or `done` |

A conditional stage that does not run is `skipped` with a note stating the reason. Update the state in the same interaction in which a stage changes.

## `audit.md`: append-only interaction log

Log every user input and every significant AI action with a timestamp. Capture the user's complete raw input; never summarize or paraphrase it.

**Append or edit; never overwrite.** Overwriting duplicates history and loses the trail. Read the file, then append the new entry.

```markdown
## [Stage name or interaction type]
**Timestamp**: [ISO 8601, e.g. 2026-01-01T12:00:00Z]
**User Input**: "[complete raw input, verbatim]"
**AI Response**: "[action taken or response]"
**Context**: [stage, decision, or action]
---
```

Do not write credentials or personal data into the audit. Framework problems found during a run are noted here too.

## `metrics.md`: honest measurement

For each stage record start and end time, elapsed time, input, output and total tokens if the client reports them, retries and rework cycles, files searched, opened and changed, index status, verification commands and results, and the gate decision. If a value is not available, write `unavailable`. Never estimate it as fact.

A **rework cycle** is a material return to a previously approved stage, caused by changed requirements, a failed gate, failed verification or a defect in the delivered artifact (`aisdlc.py state rework`). Minor edits inside a stage are not counted.

Rework cap, set at workflow planning (default 2 full cycles per stage): at the cap, stop, write the root cause and the options, and ask the human for direction instead of looping. Security and correctness fixes are never suppressed by the cap; they proceed with a note in `audit.md`. The gate does not enforce the cap yet (a later wave does).

The files in `examples/` show the shape of an entry only. They are not measurements.
