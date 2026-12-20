# SDLC Metrics — Example schema (illustrative only)

Never treat these sample values as benchmark evidence. Replace with measurements from the actual client/run.

| Run / stage | Index status | Index queries | Search calls | Files opened | Files changed | Elapsed time | Input tokens | Output tokens | Total tokens | Rework cycles | Verification |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| example-run / discovery | fresh | 3 | 1 | 5 | 0 | 4m | unavailable | unavailable | unavailable | 0 | n/a |
| example-run / implementation | fresh | 2 | 0 | 4 | 3 | 18m | unavailable | unavailable | unavailable | 0 | `npm test`: PASS (example only) |

## Block written by `aisdlc.py state metrics` (illustrative, credits line only)
```
## requirements
...
- Files changed: 0
- Credits: 3.42 (from usage-log at 2026-12-12 15:31:00 UTC, 4 sessions)
- Index status: fresh
```
The `Credits` line is read from `sdlc-docs/usage-log.md` when the block is written and can be stale (later turns, rework). It is `unavailable` when there is no log or no row for the stage. Run `python ai-sdlc/scripts/pipeline.py usage-log` by hand first for a fresh number. The stage blocks hold no sub-agent line: `Sub-agents: n, delegated credits x` is written once, in the `## Trace summary` block, when the workflow is `done`.

## Measurement rules

- Capture model/client, repo commit, task scope, date, and token-reporting source in each real run.
- Token counts must come from client/provider telemetry. If not exposed, use `unavailable`.
- Compare indexed and non-indexed brownfield runs only when task scope and verification criteria are comparable. Report elapsed time, actual tokens, search calls, and files opened; do not claim savings from an unpaired run.
- Track `full_rework_cycles` separately from `minor_edits`. Default cap is 2 full rework cycles per stage; at the cap, stop and ask for direction, while still addressing critical safety/correctness issues with an explicit record.
- A run is `DONE` only when required gates are approved, implementation scope is resolved, tests/build results are recorded, state/audit/metrics are updated, and limitations are disclosed. Otherwise use `PARTIAL` or `BLOCKED`.
