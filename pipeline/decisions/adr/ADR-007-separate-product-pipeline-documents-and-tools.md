---
status: accepted
date: 2026-11-25
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---

# ADR-007: Keep pipeline documents, pipeline commands and standalone tools in separate folders

Related: ADR-000, ADR-006, `AGENTS.md`, `pipeline/memory/adr-memory-store.md` (MEM-ADR-001), `pipeline/rules/security-baseline.md`

## Context and Problem Statement

The repository holds the ServiceForge application and the pipeline that builds it, and the two are mixed:

* `pipeline/` should hold documents (features, decisions, plans, bugs, rules) but also holds a Node project with its own dependencies (`pipeline/memory/memory_pipeline/`, with `node_modules`) next to the memory documents.
* `mcp-server/` is a standalone Python project (own `pyproject`, own virtual environment, 4,600 files on disk) at the repo root, next to `backend/` and `frontend/`. It serves the dispatch workflow, not the application.
* `scripts/` holds the pipeline commands (`pipeline.py`, the legacy `.ps1`) and their tests.

More tooling is planned (hook guards, run logging, deterministic checks), and each new piece needs a clear place. `AGENTS.md` says "no real database, no external services" under "Coding conventions", next to the backend and frontend rules, so it is unclear whether it also covers tooling.

## Decision Drivers

* D1: `pipeline/` holds documents and records only.
* D2: Files that tools require at fixed locations stay where they are: `.claude/`, `.kiro/`, `.github/`, `.githooks/`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md`.
* D3: Few path changes. Only references to moved folders change.
* D4: Every moved project keeps its tests passing from its new location.
* D5: Accepted ADRs are immutable, so the change must not require editing them.
* D6: One short rule tells a reader where new code goes.

## Considered Options

* Option A: Add `tools/` for standalone projects that have their own dependencies (the memory pipeline and the MCP server). `scripts/` keeps the pipeline commands that hooks and agents call. `pipeline/` keeps documents and records only.
* Option B: Option A, and also move `scripts/pipeline.py` and its tests into `tools/`.
* Option C: Move nothing; add a map of product versus pipeline to `AGENTS.md`.

## Decision Outcome

Chosen option: "Option A". Rajagopal Aeruva chose it on 2026-11-25 (recorded by the assistant on his instruction in chat), and accepted the ADR the same day.

Rule for placing code:

| Folder | Holds |
|---|---|
| `backend/`, `frontend/` | The ServiceForge application |
| `scripts/` | Pipeline commands called by hooks and agents (`pipeline.py`, its tests, the legacy `.ps1`, new guards and checks) |
| `tools/` | Standalone projects with their own dependencies and tests |
| `pipeline/` | Documents and records: features, decisions, plans, bugs, rules, memory documents and memory store files |
| Repo root | Tool-required configuration and `AGENTS.md`, `CLAUDE.md`, `README.md` |

Moves:

| From | To |
|---|---|
| `pipeline/memory/memory_pipeline/` | `tools/memory_pipeline/` |
| `mcp-server/` | `tools/mcp-server/` |

`pipeline/memory/` keeps the memory design documents and the store and log files (`memory_store*.json`, `sync.log`).

Scope of the "no database, no external services" rule: it applies to the ServiceForge application (`backend/`, `frontend/`). Tooling under `scripts/` and `tools/` may use local files and the stores decided in MEM-ADR-001. This needs a one-line edit in `AGENTS.md`, which the owner approves separately.

### Consequences

* Good: `pipeline/` becomes documents only; a new tool has an obvious home; the root has fewer project folders.
* Good: Few references change. By a search on 2026-11-25: 16 tracked files mention `memory_pipeline`, 4 mention `mcp-server`, and 6 mention `scripts/pipeline.py` (which does not move).
* Bad: ADR-006 and other accepted ADRs and decision logs name the old paths. They are not edited (D5), so those paths are historical. This ADR and the index record the move.
* Bad: The memory store keeps pointers to repo paths, and the owner's vault notes link to them. Both go stale until re-synced or updated.
* Neutral / follow-up (for the Developer, in the move task):
  * Update `.gitignore`, `pipeline/memory/.gitignore`, `.pushscan-allow`, `.kiro/hooks/memory-sync.json`, `.mcp.json`, `.github/prompts/prep-job-dispatch.prompt.md`, the memory documents, both project READMEs and the "Where things live" table in `AGENTS.md`.
  * Change `tools/memory_pipeline/src/config.mjs`: `REPO_ROOT` uses three `..` from `src/`, and `DEFAULT_STORE_FILE` and `STATE_DIR` are anchored on `REPO_ROOT/pipeline/memory`, so the store, extracted store, `sync.log` and `.sync.lock` stay in `pipeline/memory/` (Q1 depends on this). Update the path comment in `config.mjs` line 6 and the usage comment in `cli.mjs` line 1.
  * Update `test/hook.test.mjs` (lines 138-139 assert the old hook command and file path) and the comment in `test/json.test.mjs` line 9.
  * A move carries untracked folders. Recreate the MCP server's `.venv` (absolute paths inside it) and run `npm ci` for the memory project. Stop any running MCP server first.
  * Do the move between features, in one commit that contains only the move, with the working tree clean.

### Confirmation

After the move, all of the following pass, and the old paths appear only in accepted ADRs and decision logs:

* `py -m unittest discover -s scripts/tests` (74 tests on 2026-11-21).
* Memory tests: `npm ci` then `npm test` in `tools/memory_pipeline/` (204 tests on 2026-11-20).
* MCP server tests: recreate `.venv`, then from `tools/mcp-server/` run `$env:PYTHONPATH="src"; .venv\Scripts\python -m pytest -q` (17 tests on 2026-11-22).
* `git grep -n -F "pipeline/memory/memory_pipeline"` and `git grep -n -E "(^|[^/])mcp-server/"` find the old paths only in accepted ADRs, decision logs, and the memory audit and result documents that record past runs (`memory-audit-report.md`, `memory-audit-resolution.md`, `store-results.md`, `store-comparison.md`). Any other hit is fixed.
* One memory sync run completes and writes its files under `pipeline/memory/` (not `tools/`), and `py scripts/pipeline.py push` reports no new finding.

## Pros and Cons of the Options

### Option A: `tools/` for standalone projects

* Good, because it meets D1, D3 and D5 and moves only two folders.
* Bad, because `scripts/` and `tools/` are two folders for pipeline code; the placing rule above is what keeps them apart.

### Option B: also move `pipeline.py`

* Good, because all pipeline code would be in one place.
* Bad, because ADR-006 (accepted) names `scripts/pipeline.py`, so a superseding ADR and edits to the hooks, `AGENTS.md` and tests would be needed (D3, D5).

### Option C: map only

* Good, because nothing breaks.
* Bad, because `pipeline/` keeps mixing documents and a Node project, and new tools have no home (D1, D6).

## More Information

* Revisit when: `scripts/` gains its own third-party dependencies, or a second standalone project needs a home that `tools/` does not fit.
* Open questions: None. Q1 (should the memory store files move with the code?) was answered on 2026-11-25: no, they stay in `pipeline/memory/`. Rajagopal Aeruva accepted the default in chat; recorded by the assistant on his instruction.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Consequences, follow-up bullet 2 ("Check that the memory code resolves the repo root and store files from its own location") | Major | This is not a check, it is a code change. `src/config.mjs` line 7 sets `REPO_ROOT` with four `..` from `src/`; at `tools/memory_pipeline/src` that is one level above the repo. Lines 9 and 13 build `DEFAULT_STORE_FILE` and `STATE_DIR` as `PIPELINE_DIR/..`; after the move that is `tools/`, so `memory_store.json`, `memory_store.extracted.json`, `sync.log` and `.sync.lock` would be read and written in `tools/`, outside `pipeline/memory/.gitignore`. The stated depth change (three to two) is correct for the folder, but `src/` goes from four to three. State that `config.mjs` must change (`REPO_ROOT` to three `..`; store and state paths anchored on `REPO_ROOT/pipeline/memory`) and that Q1's "store files stay" depends on it. Also update the path comment on line 6 and the usage comment in `cli.mjs` line 1. | Reviewer agent | Accepted. The follow-up now states the `config.mjs` change and the store-path anchoring (verified in `config.mjs` lines 7, 9, 13). | resolved |
| DR-2 | Consequences, update list, and D4 | Major | The list omits the memory tests. `test/hook.test.mjs` lines 138-139 assert the hook command is exactly `node pipeline/memory/memory_pipeline/src/hook-launch.mjs` and that the file exists at the old path, so the memory test suite fails after the move even when `memory-sync.json` is updated. Add `test/hook.test.mjs` (and the `json.test.mjs` comment on line 9) to the update list. | Reviewer agent | Accepted. Both test files are now in the update list (verified at `hook.test.mjs` lines 138-139). | resolved |
| DR-3 | Confirmation | Minor | `git grep -F "mcp-server/"` also matches `tools/mcp-server/`, so it can never show "only historical documents". The memory documents (audit report, store results) also name the old paths and are not accepted ADRs or decision logs, so "old paths appear only in accepted ADRs and decision logs" contradicts the update list. The memory and MCP test commands are not given (memory: `npm test` after `npm ci`; MCP: the command that gives 17 tests), so the counts cannot be re-run as written. Use a pattern that excludes `tools/` (for example `git grep -n -E "(^|[^/])mcp-server/"`), say which documents may keep old paths, and name the test commands. | Reviewer agent | Accepted. Confirmation now uses a pattern that excludes `tools/`, names the four memory documents that may keep old paths, and gives the test commands (`npm test`, `pytest -q`; checked in `package.json` and the MCP README). | resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-11-25 | Proposed | Assistant, acting as Architect |
| 2026-11-25 | Design review by Reviewer agent: approve with changes (DR-1, DR-2 Major; DR-3 Minor); all three resolved in the text | Assistant, acting as Architect |
| 2026-11-25 | Accepted; also approved the one-line `AGENTS.md` scope edit for the database rule. Recorded by the assistant on his instruction. | Rajagopal Aeruva |
