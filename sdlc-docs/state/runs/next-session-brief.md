# Next-session brief (written 2026-11-25)

Purpose: let a new session start from the repo alone. The repo is the source of truth; this file is a pointer, not a record. Start as always: read `AGENTS.md`, run `python scripts/pipeline.py guard-selftest`, then `python scripts/pipeline.py status --feature N` if a feature is in play.

## What exists now

| Piece | State | Where |
|---|---|---|
| Folder layout | Accepted. `tools/` holds standalone projects (`tools/memory_pipeline/`, `tools/mcp-server/`); `scripts/` holds pipeline commands; `pipeline/` holds documents. | ADR-007 |
| Irreversibility guard | Built and enabled. Denies history rewrite, `git push`, recursive or wildcard deletes, download-and-run and port 8080; asks on `git commit`, `git add -A`, single deletes, `mvn clean` and edits to hook, guard and steering files. Safety net for mistakes, not a security boundary. | ADR-008, `scripts/pipeline_tools/guard_*.py`, `.kiro/hooks/guard-*.json` |
| Guard self-test | `python scripts/pipeline.py guard-selftest`. Run it at session start: a failing hook lets the command run, so a broken guard is silent. | `scripts/pipeline_tools/guard_selftest.py` |
| Run measurement | Built. `python scripts/pipeline.py run-summary [--session ID\|latest] [--from T] [--to T] [--label L] [--json] [--write] [--force]`. Reads Kiro's own session files read-only and prints numbers only (credits, per-turn cost, context use, tool calls and failures, sub-agent briefs, hooks, guard denials). Kiro CLI only; the file format is Kiro's and versioned (exit code 3 when it changes). | ADR-009, `scripts/pipeline_tools/run_summary.py` |
| Hook facts | Payloads, deny and ask, sub-agent coverage and fail-open behaviour are recorded. | `pipeline/guardrails/hook-probe-findings.md` |

Checks that passed when these were built: Python suite 165 tests; guard tests 43 with 12 of 12 rule mutants killed; run-summary tests 48 with 20 of 20 mutants killed; run-summary totals reconciled against an independent count on a live session.

## Facts to remember

* Hooks give no tokens. Cost comes from `run-summary` (credits). Credits depend on the model: the sessions so far show `auto`, so pin one model before comparing runs.
* Cost per turn grows with session length (about 10 times over one long session). Use one fresh session per milestone or phase.
* A hook that fails (script error, missing executable, timeout) lets the command run. Only `guard-selftest` and an occasional live check (one denied command) show that the guard is alive.
* Sub-agent credits are in `creditSplit.delegated`, not in the per-turn usage.
* Do not put machine paths, personal paths or secrets in the repo (`pipeline/rules/security-baseline.md`).

## Agreed order and what is left

1. Hook probe: done. Irreversibility guard: done. Run measurement (`run-summary`): done.
2. **Validate and improve the test agent and the code review agent** (next, one new session per agent). See below.
3. Baseline protocol and runs. Open decisions: which task (recommended: replay Feature 2 on a branch reset from `main`, keeping the approved spec, ADRs and plan), pin a model (recommended), number of runs (recommended 2) and one session per phase (recommended).
4. Deterministic checks, each with a short ADR: a status moved to Approved, accepted, Verified or Done without a recorded approval; files changed outside a task's scope; plan dependency cycles and done checks that need later tasks; BOM and line endings; port 8080; reviewer verdict fields.
5. LLM as judge: later, after calibrating it against hand scoring.

## Validating the test agent and the code review agent

Method: seeded defects, scored by count, no judge needed. One variable per iteration; repeat each run at least twice; compare with the ADR-009 rule (a change counts only if the ranges do not overlap and no quality measure got worse). Read cost with `run-summary` for the session of each run.

* **Test agent** (`.claude/agents/tester-agent.md`, `.claude/skills/test-verification-skill/SKILL.md`): give it a frozen spec (for example Feature 2's) and no implementation; it writes tests. Run them against the real code and against a fixed set of deliberately broken copies (mutants). Measures: mutants killed, acceptance criteria with a tagged test (`python scripts/pipeline.py traceability --feature N`), tests that pass for the wrong reason.
* **Code review agent** (`.claude/agents/code-review-agent.md`, `pipeline/rules/security-baseline.md`): give it a diff with planted problems from the security baseline (a secret, missing input validation, a wildcard CORS origin, a leaked stack trace) plus a few decoys that look wrong but are fine. Measures: found, missed, false positives; repeat for variation.
* Keep the seeded sets and their answer keys in the repo (documents only), and keep the maker and the reviewer separate: the agent under test must not see the answer key.

## Wave 0 of the Unified AI SDLC adoption (in progress, 2026-12-09)

Target and plan: ADR-011 (`proposed`) and `pipeline/ARCHITECTURE.md`. Done so far, all **uncommitted** for owner review: ADR-011, `ARCHITECTURE.md`, `_index.md` row and open questions Q-C/Q-D/Q-E, launcher switch `py` -> `python` in docs, agents, skills, prompts and the hook files (`.kiro/hooks/guard-*.json`, `.github/hooks/guard.json`, `AGENTS.md`), launcher-agnostic `guard_selftest.py`. `python` 3.13 is now on the owner's User PATH; guard-selftest and 173 tests pass under it.

Next, in order:
1. New terminal: `python scripts/pipeline.py guard-selftest` (confirms hooks see the new PATH).
2. Owner: add a `pipeline/ARCHITECTURE.md` row to "Where things live" in `AGENTS.md` (protected file); decide Q-E (security baseline); accept ADR-010.
3. Reviewer agent, design mode, on ADR-011 (DR-n rows); Architect resolves; owner accepts.
4. Owner reviews `git status` and commits Wave 0 (the stray root `package-lock.json` is not part of it).
5. Remaining Wave 0: Linux CI job (unittest + guard-selftest), dedupe `hook-probe-findings.md` (`pipeline/guardrails/` vs `pipeline/memory/`). Removed (owner decision 2026-12-09): "retire `scripts/*.ps1`". It is not a Wave 0 item; ADR-006 Q-1 conditions govern and retirement is a separate later decision.
6. Then Wave 1 per ADR-011: `pipeline/workflows/`, `pipeline/config/`, `pipeline/debt/`, agent contracts and canonical agents (ADR-012, ADR-013), memory pipeline port to Python for parity.

## Open items

* The memory test "finds decision-log sections, all ADR rows and both rules" (`tools/memory_pipeline/test/extract.test.mjs`, line 44) expects 6 ADR rows and the index now has 10. It failed before the move to `tools/` too. Fix by reading the count from the index, in its own commit.
* The vault notes and the vault commit are the owner's; they are not tracked here.
