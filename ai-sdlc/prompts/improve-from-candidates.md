# Improve from candidates (recommend-only)

Run this prompt only when the owner asks for it, on one finished workflow. It costs credits; it never runs from a hook or a stage.

## Task

Read `sdlc-docs/state/workflows/<workflow-id>/candidates.md` and nothing else. If the file is missing or old, stop and ask the owner to run `python ai-sdlc/scripts/pipeline.py candidates <workflow-id>`.

Write `sdlc-docs/state/workflows/<workflow-id>/improvements.md`. Do not change any other file. Do not run commands other than reading the two files named here.

## What the rows are

A row of `candidates.md` is a signal that fired, with numbers and a pointer to the evidence. It is not a finding. Signals:

- S1 rework or rejected approval. S2 guard deny or ask per rule id. S3 command run with a non-zero exit. S4 stage far slower than the median (the time includes waiting for the owner, so on its own it is weak). S5 sub-agent share of delegated credits. S6 metrics block missing or Elapsed unavailable. S7 gate card problem (NOT READY, NOT CHECKED, STALE, reviews over limit, open blocker, waiver). S8 done stage with no audit entry, no metrics.md, a note set on a stage (existence only), stage-done with no commit. S9 memory queries with no result or over budget.
- The sources line says which files were read. A signal that needs a missing source cannot fire, so a row's absence proves nothing.

## Rules

1. Every item cites one or more row ids (`C-3`). Drop any item that has no citation. Do not cite a row for a claim it does not support.
2. Use only what the rows say: stage ids, rule ids, agent names, numbers, fixed words. Do not invent what a note, prompt or log said. Do not guess product facts.
3. For each item give: the likely cause, one fix, the framework file the fix touches, and a confidence. Name a framework file only when a row or a rule id points to it; otherwise write `file: not known, owner to locate`.
4. Confidence: `high` when two or more rows from different signals agree on the cause, `medium` when one row names the cause directly, `low` when you are inferring. Never mark `high` from a single S4 or S8-note row.
5. Prefer fixes that remove a manual step or make a check deterministic over fixes that add text for the model to follow.
6. No more than 10 items. Order by confidence, then by how many rows support it. Rows you could not explain go in the last section as they are.
7. You recommend. You do not approve, edit framework files, or open a pull request. The owner decides.

## Output format

```
# Improvement proposals (<workflow-id>)
Source: candidates.md (<number of rows> rows). Recommend-only: the owner approves each item before anything changes.

| Id | Cites | Likely cause | Fix | Framework file | Confidence |
|---|---|---|---|---|---|
| I-1 | C-2, C-7 | ... | ... | ... | high / medium / low |

## Rows without an explanation
C-4, C-9 (one line each: signal and stage, no guess)
```

Keep every cell to one sentence. If no row supports any item, write the header and `No item is supported by the rows.`
