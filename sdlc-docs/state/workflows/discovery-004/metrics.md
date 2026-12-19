# Metrics

One block per recorded stage. A value that was not measured is `unavailable`; nothing is estimated.

The `Credits` line is read from `sdlc-docs/usage-log.md` when the block is written and can be stale: turns after that moment (the approval turn, rework, a stage that is redone) can belong to the stage. Run `python ai-sdlc/scripts/pipeline.py usage-log` by hand before `state metrics` for a fresh number.

## repository-discovery
- Recorded: 2026-12-19T06:51:16Z
- Started: 2026-12-19T06:15:35Z
- Completed: 2026-12-19T06:50:59Z
- First started: 2026-12-19T06:15:35Z
- Elapsed (last attempt): 0h 35m 24s
- Elapsed (since first start): 0h 35m 24s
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

## code-analysis
- Recorded: 2026-12-19T07:00:06Z
- Started: 2026-12-19T06:52:39Z
- Completed: 2026-12-19T07:00:05Z
- First started: 2026-12-19T06:52:39Z
- Elapsed (last attempt): 0h 7m 26s
- Elapsed (since first start): 0h 7m 26s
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

## code-analysis
- Recorded: 2026-12-19T07:00:22Z
- Started: 2026-12-19T06:52:39Z
- Completed: 2026-12-19T07:00:05Z
- First started: 2026-12-19T06:52:39Z
- Elapsed (last attempt): 0h 7m 26s
- Elapsed (since first start): 0h 7m 26s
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
- Recorded: 2026-12-19T07:05:01Z
- Started: 2026-12-19T07:02:53Z
- Completed: 2026-12-19T07:05:00Z
- First started: 2026-12-19T07:02:53Z
- Elapsed (last attempt): 0h 2m 7s
- Elapsed (since first start): 0h 2m 7s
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
- Recorded: 2026-12-19T07:15:51Z
- Started: 2026-12-19T07:05:02Z
- Completed: 2026-12-19T07:15:50Z
- First started: 2026-12-19T07:05:02Z
- Elapsed (last attempt): 0h 10m 48s
- Elapsed (since first start): 0h 10m 48s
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

## debt-risk
- Recorded: 2026-12-19T07:26:42Z
- Started: 2026-12-19T07:17:25Z
- Completed: 2026-12-19T07:26:41Z
- First started: 2026-12-19T07:17:25Z
- Elapsed (last attempt): 0h 9m 16s
- Elapsed (since first start): 0h 9m 16s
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
- Recorded: 2026-12-19T07:36:30Z
- Started: 2026-12-19T07:28:18Z
- Completed: 2026-12-19T07:36:29Z
- First started: 2026-12-19T07:28:18Z
- Elapsed (last attempt): 0h 8m 11s
- Elapsed (since first start): 0h 8m 11s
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

## baseline-approval
- Recorded: 2026-12-19T07:40:00Z
- Started: 2026-12-19T07:39:36Z
- Completed: 2026-12-19T07:39:38Z
- First started: 2026-12-19T07:39:36Z
- Elapsed (last attempt): 0h 0m 2s
- Elapsed (since first start): 0h 0m 2s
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
- Gate decision: approved by Rajagopal Aeruva

## commit
- Recorded: 2026-12-19T07:46:20Z
- Started: 2026-12-19T07:44:22Z
- Completed: 2026-12-19T07:46:18Z
- First started: 2026-12-19T07:44:22Z
- Elapsed (last attempt): 0h 1m 56s
- Elapsed (since first start): 0h 1m 56s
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
- Gate decision: approved by Rajagopal Aeruva

## Trace summary (discovery-004)

- Guard decisions: deny 0, ask 0, allow 0 (counted, not listed), guard failures 0
- Command runs: 0 (0 with a non-zero exit)
- Sub-agents: 6, delegated credits 53.25 (approximate: some runs overlapped)
  - general-task-execution: 6 run(s), 53.25 credits
- Source: `trace.log` of this workflow. Sub-agent figures are as of the last `usage-log` run.


## push-review
- Recorded: 2026-12-19T07:50:23Z
- Started: 2026-12-19T07:46:41Z
- Completed: 2026-12-19T07:50:22Z
- First started: 2026-12-19T07:46:41Z
- Elapsed (last attempt): 0h 3m 41s
- Elapsed (since first start): 0h 3m 41s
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

## Credits (final, run 1)
- Recorded: 2026-12-19T07:50:49Z
- Source: usage-log at 2026-12-19 07:50:49 UTC
- Stages with no usage-log row are `unavailable`. Turns after the last stage completion are not in any stage row, so the last stage can be lower than a by-hand count.

| Stage | Sessions | Credits |
|---|---:|---:|
| repository-discovery | 1 | 52.67 |
| code-analysis | 1 | 18.26 |
| architecture-runtime | unavailable | unavailable |
| build-test-deploy | 1 | 27.17 |
| debt-risk | 1 | 24.50 |
| validation | 1 | 39.18 |
| baseline-approval | 1 | 11.33 |
| commit | 1 | 6.46 |
| push-review | 1 | 6.54 |

- Total: 186.11

## Credits (final, run 2)
- Recorded: 2026-12-19T07:51:03Z
- Source: usage-log at 2026-12-19 07:51:02 UTC
- Stages with no usage-log row are `unavailable`. Turns after the last stage completion are not in any stage row, so the last stage can be lower than a by-hand count.

| Stage | Sessions | Credits |
|---|---:|---:|
| repository-discovery | 1 | 52.67 |
| code-analysis | 1 | 18.26 |
| architecture-runtime | unavailable | unavailable |
| build-test-deploy | 1 | 27.17 |
| debt-risk | 1 | 24.50 |
| validation | 1 | 39.18 |
| baseline-approval | 1 | 11.33 |
| commit | 1 | 6.46 |
| push-review | 1 | 6.54 |

- Total: 186.11
