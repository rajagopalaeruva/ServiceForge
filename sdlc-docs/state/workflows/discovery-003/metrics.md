# Metrics

One block per recorded stage. A value that was not measured is `unavailable`; nothing is estimated.

The `Credits` line is read from `sdlc-docs/usage-log.md` when the block is written and can be stale: turns after that moment (the approval turn, rework, a stage that is redone) can belong to the stage. Run `python ai-sdlc/scripts/pipeline.py usage-log` by hand before `state metrics` for a fresh number.

## repository-discovery
- Recorded: 2026-12-18T14:28:14Z
- Started: 2026-12-18T13:57:31Z
- Completed: 2026-12-18T14:28:08Z
- First started: 2026-12-18T13:57:31Z
- Elapsed (last attempt): 0h 30m 37s
- Elapsed (since first start): 0h 30m 37s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: 0.20 (from usage-log at 2026-12-18 14:27:29 UTC, 1 session)
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## code-analysis
- Recorded: 2026-12-18T14:38:51Z
- Started: 2026-12-18T14:28:40Z
- Completed: 2026-12-18T14:38:50Z
- First started: 2026-12-18T14:28:40Z
- Elapsed (last attempt): 0h 10m 10s
- Elapsed (since first start): 0h 10m 10s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## architecture-runtime
- Recorded: 2026-12-18T14:43:23Z
- Started: 2026-12-18T14:39:40Z
- Completed: 2026-12-18T14:43:23Z
- First started: 2026-12-18T14:39:40Z
- Elapsed (last attempt): 0h 3m 43s
- Elapsed (since first start): 0h 3m 43s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## build-test-deploy
- Recorded: 2026-12-18T14:54:39Z
- Started: unavailable
- Completed: unavailable
- First started: unavailable
- Elapsed (last attempt): unavailable
- Elapsed (since first start): unavailable
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 0
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## debt-risk
- Recorded: 2026-12-18T15:01:51Z
- Started: 2026-12-18T14:56:38Z
- Completed: 2026-12-18T15:01:50Z
- First started: 2026-12-18T14:56:38Z
- Elapsed (last attempt): 0h 5m 12s
- Elapsed (since first start): 0h 5m 12s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## validation
- Recorded: 2026-12-18T15:11:44Z
- Started: 2026-12-18T15:03:50Z
- Completed: 2026-12-18T15:11:44Z
- First started: 2026-12-18T15:03:50Z
- Elapsed (last attempt): 0h 7m 54s
- Elapsed (since first start): 0h 7m 54s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required

## Trace summary (discovery-003)

- Guard decisions: deny 0, ask 0, allow 381 (counted, not listed), guard failures 0
- Command runs: 0 (0 with a non-zero exit)
- Sub-agents: 9, delegated credits 104.56
  - architect-agent: 5 run(s), 75.74 credits
  - reviewer-agent: 2 run(s), 11.86 credits
  - validator-agent: 2 run(s), 16.95 credits
- Source: `trace.log` of this workflow. Sub-agent figures are as of the last `usage-log` run.


## push-review
- Recorded: 2026-12-18T15:55:55Z
- Started: 2026-12-18T15:46:37Z
- Completed: 2026-12-18T15:47:29Z
- First started: 2026-12-18T15:46:37Z
- Elapsed (last attempt): 0h 0m 52s
- Elapsed (since first start): 0h 0m 52s
- Input tokens: unavailable
- Output tokens: unavailable
- Total tokens: unavailable
- Attempts: 1
- Rework cycles: 0
- Files searched: unavailable
- Files opened: unavailable
- Files changed: unavailable
- Credits: unavailable
- Index status: unavailable
- Verification: unavailable
- Gate decision: not_required
