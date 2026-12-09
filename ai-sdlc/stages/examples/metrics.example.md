# SDLC Metrics — Example schema (illustrative only)

Never treat these sample values as benchmark evidence. Replace with measurements from the actual client/run.

| Run / stage | Index status | Index queries | Search calls | Files opened | Files changed | Elapsed time | Input tokens | Output tokens | Total tokens | Rework cycles | Verification |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|
| example-run / discovery | fresh | 3 | 1 | 5 | 0 | 4m | unavailable | unavailable | unavailable | 0 | n/a |
| example-run / implementation | fresh | 2 | 0 | 4 | 3 | 18m | unavailable | unavailable | unavailable | 0 | `npm test`: PASS (example only) |

## Measurement rules

- Capture model/client, repo commit, task scope, date, and token-reporting source in each real run.
- Token counts must come from client/provider telemetry. If not exposed, use `unavailable`.
- Compare indexed and non-indexed brownfield runs only when task scope and verification criteria are comparable. Report elapsed time, actual tokens, search calls, and files opened; do not claim savings from an unpaired run.
- Track `full_rework_cycles` separately from `minor_edits`. Default cap is 2 full rework cycles per stage; at the cap, stop and ask for direction, while still addressing critical safety/correctness issues with an explicit record.
- A run is `DONE` only when required gates are approved, implementation scope is resolved, tests/build results are recorded, state/audit/metrics are updated, and limitations are disclosed. Otherwise use `PARTIAL` or `BLOCKED`.
