---
status: accepted
date: 2026-11-25
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---

# ADR-009: Measure agent runs by reading Kiro's session files after the fact

Related: ADR-006, ADR-008, `pipeline/guardrails/hook-probe-findings.md`, `pipeline/orchestration.md` (token and context rules)

## Context and Problem Statement

The pipeline is to be improved by measuring a run, changing one thing, and measuring again. Nothing about cost or behaviour is measured today: the owner's notes say "no token counts were measured". The hook probe (2026-11-25) showed that hooks cannot supply cost: `PreToolUse` and `PostToolUse` payloads carry the tool name, input and output text, but no tokens, no credits, no agent identity, and the `Stop` payload carries only the session id.

On 2026-11-25 the structure of one Kiro CLI session was inspected (key names, counts and numbers only; no message content was read into any note). Kiro CLI 3.5.0 keeps each session under `%USERPROFILE%\.kiro\sessions\<workspace id>\<session id>\`, with `session.json` (schema and data-model versions, model id, workspace paths, status) and `messages.jsonl` (one JSON object per line, each with `id`, `timestamp` and a `payload` whose `type` is one of: `user`, `assistant`, `turn_start`, `turn_end`, `tool_call`, `tool_result`, `usage_summary`, `session_metadata`, `ContextualHookInvoked`, `sub_agent_start`, `sub_agent_complete` and others). The fields that matter:

* `usage_summary`: per turn, `elapsedTime`, `turnId`, `requestIds`, and `promptTurnSummaries[]` (one entry per turn here) holding `usage` (a number), `unit` (`credit`) and `usedTools`.
* `session_metadata`: always `key` and `value`. With `key` = `contextUsage`, `value.usagePercentage` is the share of the context window in use. With `key` = `creditSplit`, `value` is `{main, delegated, auxiliary}`, a cumulative credit total split into the main agent, sub-agents and helper calls.
* `tool_call`: `toolCallId`, `toolName`, `args`, `turnId`. `tool_result`: `toolCallId`, `success`, `status` (`approved`, `completed`, `failed`, `denied`), `content`, `turnId`. A result has no tool name; it is joined to its call by `toolCallId`.
* `sub_agent_start`: `subAgentName`, `subSessionId`, `prompt` (the brief). `sub_agent_complete`: `subSessionId`, `status`. Each sub-agent's own events (tool calls, results, hooks) are in a separate file `<session folder>\sub-executions\<subSessionId>.jsonl`, which has no `usage_summary`.
* `ContextualHookInvoked`: hook name and status.

Formats this ADR was checked against: `schemaVersion` 1.0.0, `dataModelVersion` 1, Kiro CLI 3.5.0.

Example from this one session (counted by script on 2026-11-25 while the session was still running, so totals grow): 37 turns with `usage_summary`, summing to 84.6 credits; at the last look `creditSplit` was main 94.3, delegated 7.7, auxiliary 0.006. Credits per turn rose from 0.1 to 0.5 early on to between 1.5 and 9.6 in the last turns. About 253 tool calls (117 `str_replace`, 103 shell, 26 `fs_write`, 7 `read_file`), 16 results with `success` false (12 `failed`, 4 `denied`), 7 sub-agent briefs of 370 to 4,482 characters, peak context use 27.5 percent. This is one session and one unrepeated sample: it shows what can be measured, not what the pipeline costs.

Answered: sub-agent credits are not in `usage_summary`; they appear in `creditSplit.delegated` (reviewer check DR-2, confirmed in the file).

## Decision Drivers

* D1: Cost per turn and per phase is measurable in Kiro's own unit (credits), together with context fill.
* D2: Behaviour is measurable: tool calls by tool, failed calls, repeated reads, sub-agent count and brief size, guard denials by rule, human messages.
* D3: No latency is added to agent work, and no new failure mode.
* D4: No conversation content, command text or secrets are copied into the repository. Only derived numbers, tool names and repo-relative paths are written.
* D5: Python standard library only, read-only on Kiro's files, unit-testable (ADR-006).
* D6: A change in Kiro's undocumented file format is detected and reported, not silently mis-read.
* D7: A run can be cut into phases, so phases can be compared.
* D8: Results are comparable between runs.

## Considered Options

* Option A: Hooks write a JSONL log (`PreToolUse` and `PostToolUse` on every tool) into a git-ignored `pipeline/runs/` folder.
* Option B: A read-only command that reads the session files Kiro already keeps and writes a short summary.
* Option C: Both A and B.
* Option D: Manual notes only (read credits from the client and write them down).

## Decision Outcome

Chosen option: "Option B". Rajagopal Aeruva chose the direction of measuring first with a git-ignored raw log and committed summaries on 2026-11-25; this ADR changes the raw log from a hook-written file to Kiro's own file, because the inspection shows it already holds more data (credits, context fill, results, sub-agent events) than hooks can see, at no cost to the agent.

**Command.** `py scripts/pipeline.py run-summary [--session <id>|latest] [--from <ISO time>] [--to <ISO time>] [--label <text>] [--json] [--write]`.

* Finds the session by scanning `session.json` files under `%USERPROFILE%\.kiro\sessions` (override: `KIRO_HOME`) for one whose workspace path is this repository. `latest` means the most recently modified one.
* Opens `messages.jsonl` read-only and never takes, changes or removes the lock file in the session folder. A live session may end in a partial line: a final line that does not parse is skipped and counted as `skipped`.
* Type and version handling (D6): `session.json` must have `schemaVersion` 1.0.0 and `dataModelVersion` 1; any other value prints "Kiro session format changed; summary may be wrong" and exits with code 3 unless `--force` is given. Lines whose `payload.type` is unknown are counted as `unknown`. A structural check also runs: the file must contain at least one `turn_start`, one `usage_summary` with a numeric `promptTurnSummaries[].usage`, and one `tool_call`. The command exits with code 3 (and says why) when turns exist but credits are zero, when a required event type is missing, or when `skipped` plus `unknown` is more than 10 percent of the lines. `--force` overrides the exit code but the warning is still printed and written into the summary.
* Prints a summary. With `--write` it writes `pipeline/runs/summaries/<date>-<label>.md` (committed, short, numbers only).

**Contents of a summary** (all derived, none copied from messages):

| Group | Measures |
|---|---|
| Window and model | start and end time, model ids seen, number of turns, human messages (`user` events), and the counts `skipped` and `unknown` |
| Cost | **credits total = `creditSplit` main + delegated + auxiliary**, reported as three numbers; the per-turn series from `usage_summary` (main agent only: minimum, median, maximum; mean of the first third and of the last third of turns, which shows the session-length effect and not phase content); elapsed time; context use at the end and at the peak. In a `--from/--to` window the split is the last snapshot at or before `--to` minus the last snapshot before `--from`. |
| Tools | calls by tool name; results with `success` false, counted by `status` (`failed` and `denied` separately) and by tool through the `toolCallId` join; shell command names (not arguments); repo-relative paths read more than once |
| Sub-agents | count, brief length (minimum, median, maximum), statuses |
| Guard and hooks | hook invocations by hook name; guard denials by rule ID, counted from tool results that contain `Blocked by guard rule IR-n` (rare in practice, so a small number is expected) |

**Privacy allowlist (D4).** The output may contain only: numbers; tool names and sub-agent names that match `^[A-Za-z][A-Za-z0-9._-]{0,40}$` (anything else is shown as `<other>`); shell command names that match the same pattern (so a first token such as `NAME=secret` is shown as `<other>`); paths taken from a tool's `path` argument, only when they are inside the repository and shorter than 200 characters, written repo-relative (anything else is shown as `<outside repo>`); and `--label`, which must match `^[A-Za-z0-9-]{1,40}$` or the command refuses. Error and warning messages are fixed text and never echo input from the file.

**Phases.** The session file has no pipeline phase. Phases are cut by `--from` and `--to` using times recorded in the run note (`pipeline/runs/summaries/` entry, section "Phase windows"), written by the owner or the Orchestrator at each gate.

**Quality and process are not in the session file.** Gate results, test counts, review findings, rework loops and defects come from the existing scripts and the pipeline records. The summary template has a manual section for them, filled from `py scripts/pipeline.py status|gate|plan|traceability --json`.

**Comparability rules** (written into the baseline protocol, the next document): credits depend on the model, so each summary records the model ids and two runs are compared only when they match; session length changes cost per turn (observed above), so the protocol fixes one session per phase; each variant is run at least twice. Decision rule: a change counts as an improvement only if the variant's range on the primary measure (credits total per phase) lies entirely below the baseline's range and no quality measure got worse. With two runs per side this is indicative evidence, and the report says so.

**Dependency.** This command is Python under ADR-006, which is accepted (2026-11-21). The note in `AGENTS.md` that still calls ADR-006 "proposed" is out of date.

### Consequences

* Good: Cost per turn, context fill, tool use and sub-agent briefs are measurable now, with no hook, no extra process and no latency.
* Good: The raw data stays in Kiro's folder outside the repository, so it cannot be committed by accident (D4). Only the derived summary is committed.
* Bad: The file format is Kiro's, undocumented and versioned. It can change with any Kiro update; the version check limits the damage but cannot prevent a break.
* Bad: Kiro CLI only. Claude Code and Copilot sessions are not covered.
* Bad: Credits are Kiro's billing unit, not tokens. They are good for before and after comparison on one model and one price table, not for absolute cost forecasts.
* Bad: Kiro's session folder holds full conversation text. The command reads it but never writes it out; the confirmation test below checks that.
* Neutral / follow-up: The baseline protocol (task, number of runs, session boundaries) is a separate document. Hooks for logging (Option A) are added only if a measure turns out to be missing from the session file.

### Confirmation

* Unit tests in `scripts/tests/` on a small synthetic session folder built in the test (one line per event type, a known credit total, one repeated read, one guard denial, one failed result): the summary numbers equal the known values.
* Structure tests: a truncated last line is skipped and counted; an unknown `schemaVersion` gives the message and exit code 3, and with `--force` a summary with the warning; a renamed `usage_summary` (so credits are zero) gives exit code 3; more than 10 percent unknown lines gives exit code 3.
* A cost test: with a synthetic `creditSplit` snapshot series, the credits total equals main plus delegated plus auxiliary, and a `--from/--to` window gives the difference of the two snapshots.
* A join test: a failed result is attributed to the right tool through `toolCallId`, and `failed` and `denied` are counted separately.
* A secrets test: the synthetic session plants a fake secret in each place an output string can come from: message text, a tool argument, a shell command's first token (`NAME=secret`), a path outside the repo, a sub-agent name, a malformed JSON line, a wrong `schemaVersion` and an invalid `--label`. The secret appears nowhere in the text output, the `--json` output, stderr or a written summary file. The same check runs on the real session (with a marker string chosen by the owner, not a real secret) before the first `--write`.
* A time-window test: `--from` and `--to` exclude lines outside the window.
* Reconciliation on the real session of 2026-11-25: the command's totals equal an independent count of the same fields (turns, `usage_summary` credits, `creditSplit`, tool calls, results with `success` false, sub-agent briefs). The session is live, so both counts are taken from the same copy of the file. The figures in Context are not the pass criterion.
* The command is run twice on the same session and gives the same output.

## Pros and Cons of the Options

### Option A: hooks write a JSONL log

* Good, because it works in any Kiro version that supports hooks, and the owner controls the fields.
* Bad, because it cannot see credits, context fill or sub-agent events, it adds about 130 ms for the guard-sized process on every tool event, and a failing hook is silent (fail-open).
* Bad, because the payload holds full commands and file contents, which need scrubbing before they are stored (D4).

### Option B: read Kiro's session files

* Good, because it meets D1 to D8 with one read-only command.
* Bad, because it depends on an undocumented format.

### Option C: both

* Good, because the hook log could fill gaps.
* Bad, because there are no known gaps yet; two sources would have to be reconciled for nothing.

### Option D: manual notes

* Good, because nothing is built.
* Bad, because per-turn data and tool counts cannot be collected by hand, and manual figures cannot be compared run to run (D8).

## More Information

* Revisit when: Kiro changes the session format or adds token counts, a measure the baseline needs is missing from the file, or sessions from another tool must be compared.
* Open questions:
  * Q1. Are sub-agent credits included in the parent's `usage_summary`? Answered 2026-11-25 (review DR-2, checked in the file): no. They are in `creditSplit.delegated`; sub-agent events are in `sub-executions\<subSessionId>.jsonl` without usage events.
  * Q2. Are summaries committed under `pipeline/runs/summaries/`? Default: yes, numbers only.
  * Q3. Which task is the baseline (replay Feature 2, or a new small feature such as complete and cancel jobs)? Default: decided in the baseline protocol, with the owner.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Context: field list (D1, D2) | Major | Three fields are described wrongly. (a) In `usage_summary`, `usage`, `unit` and `usedTools` are not top-level; they sit in `promptTurnSummaries[]` (one entry per turn here), next to `elapsedTime`, `turnId`, `requestIds`. (b) `session_metadata` has `key` and `value`; `usagePercentage` is `value.usagePercentage` where `key` is `contextUsage`. (c) `tool_result` has no `toolName`, so "failed results by tool" needs a join to `tool_call` by `toolCallId`; the ADR does not say so. A parser written from the ADR would read zero credits. Correct the field list and name the join. | Reviewer agent | Accepted. Context now has the field list with the right nesting (`promptTurnSummaries[]`, `session_metadata` key and value) and names the `toolCallId` join; the join has a test. | resolved |
| DR-2 | Open fact / Q1 and D1 total credits | Major | The file already answers Q1 in part. `session_metadata` with `key` `creditSplit` holds `main`, `delegated`, `auxiliary` (last seen: main 92.6, delegated 6.9, auxiliary 0.006), and sub-agent sessions are separate files under `<session>\sub-executions\<subSessionId>` with no `usage_summary` of their own. The `usage_summary` sum (84.6) is below `main`, so it probably excludes delegated credits and the "credits total" in the summary would understate cost for runs that use sub-agents (this pipeline always does). State which figure is the total, report `creditSplit` separately, and say how a `--from/--to` phase window attributes delegated credits (the split is cumulative, so it needs differences between snapshots). | Reviewer agent | Accepted and checked in the file (`creditSplit` main 94.3, delegated 7.7). The total is main plus delegated plus auxiliary, reported as three numbers; windows use snapshot differences; Q1 is answered; a cost test covers it. | resolved |
| DR-3 | D4 privacy design and its test | Major | The secrets test only checks that message content and tool arguments do not appear. Several outputs are strings derived from content: shell command names (a first token can be `NAME=secret` or a path with a token), repo-relative paths (a path outside the repo, or one holding a secret, has no defined handling), `--label` (free text that goes into the file name), sub-agent names, and the error text of the format-change message and of JSON parse errors. Define an allowlist (command name matches a fixed pattern, paths only if inside the repo, label restricted to `[A-Za-z0-9-]`, error messages never echo input) and make the test plant a secret in each of those places, including the `--json` output, stderr and the written file. Also run the same check on the real session before the first `--write`. | Reviewer agent | Accepted. A "Privacy allowlist" paragraph defines what may appear in output, and the secrets test plants a marker in each source, including the real-session run before the first `--write`. | resolved |
| DR-4 | D6 format-change handling | Major | Coverage is incomplete. The version check reads only `session.json`, but the nesting problem in DR-1 shows a change inside `messages.jsonl` can occur with the versions unchanged. Unknown types are ignored, so a renamed `usage_summary` would give 0 credits with exit code 0. Add a structural check: expected types and fields must be present, a missing or unreadable required field is counted and reported, and a non-zero exit follows when credits or turns are zero or the unknown share exceeds a stated limit. Also record the versions the tool is written for (they are not in the ADR). | Reviewer agent | Accepted. A structural check, the 10 percent limit, exit code 3 and the versions (`schemaVersion` 1.0.0, `dataModelVersion` 1) are in the Mechanism; tests added. | resolved |
| DR-5 | D3 "no latency, no new failure mode" | Minor | True for the agent run, because the command runs afterwards. It is not true for the command on a live session: Kiro appends to `messages.jsonl` (a `.lock` file sits in the session folder), so the last line may be partial. Specify that a truncated final line is skipped and counted, and that the command never takes or removes the lock. Add one test. | Reviewer agent | Accepted. The Mechanism says a truncated last line is skipped and counted and that the lock file is never touched; the structure tests cover it. | resolved |
| DR-6 | "Failed results" definition | Minor | `success` is false for 16 results, but their `status` is `failed` (12) and `denied` (4). Denied are consent refusals by the user, not tool failures. Say which the summary counts, or count both separately. Guard denials by text are rare in the sample (1 result, rule IR-1), so the guard measure rests on one example. | Reviewer agent | Accepted. Results with `success` false are counted by `status`, `failed` and `denied` separately. Guard denials counted by text are noted as rare, so the guard measure is small by nature. | resolved |
| DR-7 | D8 comparability and ADR-006 dependency | Minor | (a) "At least twice" gives no rule for deciding two runs differ. State the expected spread or the decision rule, otherwise two runs cannot separate a change from noise; first-third and last-third means also mix session length with phase content. (b) The command is Python-only under ADR-006, which is still `proposed` and keeps the `.ps1` scripts as reference. Say that ADR-009 depends on ADR-006 being accepted, or that the command ships with that risk. The change from the agreed hook-written raw log to Kiro's file is acknowledged and well argued; no other conflict found. | Reviewer agent | Partly accepted. (a) Accepted: a decision rule (non-overlapping ranges plus no worse quality, labelled indicative with two runs) is in the Comparability rules, and the first-third and last-third means are labelled as the session-length effect. (b) Not a defect: ADR-006 is accepted (2026-11-21; the index and its front matter say so). The "proposed" note in `AGENTS.md` is out of date; the ADR now says so and the owner decides whether to fix `AGENTS.md`. | resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-11-25 | Proposed | Assistant, acting as Architect |
| 2026-11-25 | Design review by Reviewer agent: approve with changes (DR-1 to DR-4 Major, DR-5 to DR-7 Minor); all resolved in the text. The reviewer also checked the claims against the real session file (counts only). | Assistant, acting as Architect |
| 2026-11-25 | Accepted. Recorded by the assistant on his instruction. | Rajagopal Aeruva |
