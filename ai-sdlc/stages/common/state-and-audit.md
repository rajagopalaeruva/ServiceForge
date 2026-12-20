# State, audit and metrics

Three files per workflow, in `sdlc-docs/state/workflows/<workflow-id>/`. Keep them distinct. The layout is fixed by ADR-015.

## `state.json` and `state.md`: resumable progress

`state.json` holds the stage list, each stage's status, attempts, rework cycles, approval, start times, and a checkpoint (the `artifacts` list of older files is still accepted but no command writes it, F1-13). Only `python ai-sdlc/scripts/aisdlc.py state ...` writes it, under a lock, and it regenerates `state.md`. Never edit either by hand. Read the position with `aisdlc.py state resume <workflow-id>` and check consistency with `aisdlc.py state check <workflow-id>`.

Planning fields (all optional, set with `aisdlc.py state set-plan <workflow-id> [--project-type greenfield|brownfield] [--depth minimal|standard|comprehensive] [--units a,b]`):

| Field | Meaning |
|---|---|
| `project_type` | `greenfield` or `brownfield`, from workspace detection |
| `depth` | the depth chosen in workflow planning (`depth-levels.md`) |
| `units` | units of work: list of `{name, status}` with status `pending`, `in_progress` or `done` |

A conditional stage that does not run is `skipped` with a note that names the Skip IF criterion that applies (at least 15 characters; the command refuses a shorter note and prints the criteria). The command cannot judge the meaning, so the human reads the note at the next gate (F1-12). Update the state in the same interaction in which a stage changes.

Stages run in workflow order: `stage-start` refuses a stage while an earlier one is not `done` or `skipped` (F1-10). `rework` and `spec-change` clear the `note` of the target stage and every later stage, so a stage that was skipped is skipped again with a fresh note (F1-4, F1-5). An automatic checkpoint follows the current stage; one set with `state checkpoint` is kept until a rework resets its stage (F1-3).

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

Do not write credentials or personal data into the audit. Framework problems found during a run are noted here too. The memory extractor (`audit-log` kind) turns each entry into a record from the stage, the timestamp and the `AI Response` only; it never reads the `User Input`.

## `metrics.md`: honest measurement

For each stage record first start, last start and end time, elapsed time of the last attempt and since the first start (a reworked stage restarts the last-attempt clock), input, output and total tokens if the client reports them, retries and rework cycles, files searched, opened and changed, index status, verification commands and results, and the gate decision. If a value is not available, write `unavailable`. Never estimate it as fact.

Write one block per stage with `aisdlc.py state metrics <workflow-id> --stage S [--tokens-in N --tokens-out N --files-searched N --files-opened N --files-changed N --index-status T --verify "command = result"]` (`--verify` can repeat). The command takes times, attempts, rework cycles and the gate decision from `state.json`, writes every flag you leave out as `unavailable`, and appends to `metrics.md` (it creates the file on the first call). Run it after the gate decision, with the numbers the client reported. A second call for the same attempt (same `Started`, `Completed` and `Attempts`) is refused, so a call whose output was lost cannot write a duplicate block (F10-7); to correct values, repeat the command with `--replace`, which rewrites that block in place. A rework run has another `Started` or `Attempts` and appends a new block.

The `- Credits:` line comes from `sdlc-docs/usage-log.md` (per workflow and stage, all Kiro sessions of the repository in the workflow's date range), written as `Credits: 3.42 (from usage-log at <time>, N sessions)`; it is `unavailable` when the log is missing or has no row for the stage. **The line can be stale.** The Stop hook can run before the last turn's record is saved, and turns after the block is written (the approval turn, rework, a stage that is redone) can belong to the stage. Run `python ai-sdlc/scripts/pipeline.py usage-log` by hand first for a fresh number. Gap turns (a human wait between stages) are counted in the stage that completed most recently, which is approximate.

**Final credits.** The per-stage lines are never rewritten. At the end of a workflow run `python ai-sdlc/scripts/pipeline.py usage-log` by hand, then `aisdlc.py state credits <workflow-id>`: it appends a block `## Credits (final, run N)` to `metrics.md` with one row per stage, read from a fresh `usage-log.md` (it warns when the log is older than the last stage completion; a missing log gives `unavailable` rows; a rerun appends block N+1, and a reader takes the highest N). Turns after the last stage completion are in no stage row, so the last stage can be lower than a by-hand total. The per-stage lines can add up to more than the final log (seen in run 5: 115.2 against 81.64, cause not found); quote the final block.

**Sub-agent credits.** The per-stage `Credits` line mixes the main session and its sub-agents and is `unavailable` until the turn ends. The line `Sub-agents: n, delegated credits x` and the list per agent are in the `## Trace summary` block, which `state` writes once, when the workflow turns `done` (it reads the `sub-agent` events of `trace.log`). Do not look for it in the stage blocks.

**Warnings.** `state approve` warns when `audit.md` has no `## <stage>` entry. The metrics warning (no `## <stage>` block) comes at `stage-done` of a stage without a gate, at the next `stage-start` for the stage before it, and at `state check` once the workflow is `done`; `approve` no longer warns about metrics.

A **rework cycle** is a material return to a previously approved stage, caused by changed requirements, a failed gate, failed verification or a defect in the delivered artifact (`aisdlc.py state rework`). Minor edits inside a stage are not counted.

Rework cap (KADR-007): 2 cycles per target stage, set by `max_rework` in `config/policies.yaml` (a `stages:` entry overrides it for one workflow and stage; `max_iterations` is not enforced). The count is `rework_cycles` of the stage named by `--to`, so a return from test and a return from review both count on `build`. `aisdlc.py state rework` and `state spec-change` refuse the next cycle at the cap. Stop, write the root cause and the options, and ask the human for direction instead of looping. A human may allow one more cycle with `--override --by <human> --note <reason>`; the reason is written to the stage note and the audit entry records it. Security and correctness fixes are never blocked by the cap: they use the override with a note. `state resume` shows the cycle count and the cap for the current stage. A spec change after `requirements` is approved (feature workflow) is `aisdlc.py state spec-change <workflow-id> --version <V> --reason "<why>" --requested-by <name>`: it returns `requirements` to the BA, counts as a rework cycle, sets every later stage to pending and records an entry in `spec_changes` (schema version 3).

**Gate card.** `aisdlc.py state card <workflow-id> [--stage S] [--waive IDS]` prints a one-page summary for a human gate and stores it under `sdlc-docs/state/workflows/<id>/gates/` (`<stage>-<k>.card.md`, `ledger.json`, and for `file` and `adr` outputs a snapshot and the diff against the previous version). It reads `state.json` and never changes it. `k` is the artifact version: it rises only when the artifact text changes (line endings are ignored). `aisdlc.py state card-review <workflow-id> --stage S` counts one reviewer run for the current version; the card shows the count against the limit of 1 (advisory) and marks a version STALE when the artifact changed after the last review. Script checks on the card (`state check`, the entry gate role named in the workflow, `plan` coverage at `plan`, traceability at `test`) are not repeated by reviewers. A check that did not run shows NOT CHECKED, never PASS. The card reads review rows (RV, DR) from the stage's outputs and from the files named in the stage key `findings:` (feature 0.5.0; a missing `findings:` file is skipped, an `optional: true` output too). It finds the columns by header name; only a table with an ID and a Severity column is a review table. `n/a` severity counts as Minor. Status `Resolved`, `Rejected`, `Closed` or `Withdrawn` closes a row; `Carried` closes it and is counted on its own line. A table with no Status column takes the status from the first word of the Comment, and the card says so in a note. Any row it cannot parse makes the result `NOT READABLE`, never ready; so does a missing required output. A workflow still on feature 0.4.0 has no `findings:` key: its card reads review rows from the stage outputs only (the `review` stage reads `plan.md`). Run `aisdlc.py state migrate-workflow <workflow-id>` to move it to 0.5.0.

**Open tasks and `approve`.** `state approve` is refused while a plan task of that stage is `Todo` or `Doing` (the message names them), because only the approve sets `Verified` and a task set `Built` afterwards stays `Built`. Set the tasks with `state task <workflow-id> --task T-n --status Built`, then approve. Only the owner may approve anyway: `--accept-open-tasks "<the owner's reason, at least 15 characters>"` writes the reason and the task ids to `audit.md`; the tasks stay unverified.

**NOT READY cards and `approve`.** `aisdlc.py state approve` builds the card of the stage in memory and refuses when its Result is `NOT READY FOR APPROVAL` (an open Blocker, or a failed or unchecked script check such as traceability). Fix the cause and run the card again. Only the owner may decide to approve anyway: `state approve <workflow-id> --by <name> --accept-not-ready "<the owner's reason, at least 15 characters>"` records the approval and writes the reason and the card's Result line to `audit.md`; the agent never invents the reason. A card that cannot be built does not block the approve. Review rows whose ids are not `RV-n` or `DR-n` are not counted; the card prints a note naming them.

**Plan task status.** `aisdlc.py state task <workflow-id> --task T-n --status Todo|Doing|Built` changes only the Status cell of that row in `plan.md`, under the workflow lock. `Verified` is refused there: `state approve` of a stage with a human gate marks the `Built` tasks of that stage (Stage cell; empty means `build`; a plan without a Stage column: all tasks at `test`) `Verified` and lists the tasks it left open.

**Checkpoint.** An `auto:` checkpoint follows the workflow after every state command and after `audit` and `metrics`. A checkpoint set with `state checkpoint` stays until the next one; `state resume` prints a WARNING when it names a stage other than the current one.

The files in `examples/` show the shape of an entry only. They are not measurements.
