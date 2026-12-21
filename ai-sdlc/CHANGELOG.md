# Framework changelog
One entry per frozen release, newest first. The release name is a git tag and is also the single line of `ai-sdlc/VERSION`. A copy of this folder tells you which release it is by that file. Earlier changes (waves S0 to S4, run fix loops) are in the git history under the tags `pre-S0` to `fw-exp1`.

## fw-final13 (2026-12-21)
- Memory hook settings: `memory-project.json` accepts `syncStores` (the stores the Stop hook writes to, in order; default `["json"]`) and `extractedCollection` (the Qdrant or Chroma collection; default `memory_extracted`), so projects can share one server without sharing a collection. The environment variables `MEMORY_SYNC_STORES` and the new `MEMORY_COLLECTION` still override both. Two tests in `hook.test.mjs`.
- `docs/INSTALL.md` section 9 "Optional: turn on memory" (Node packages, the two project files, the settings, Qdrant, the check). Checked with HabitTracker (JSON file and Qdrant, 22 records) and with the hook tests on Windows and in WSL Ubuntu (Node 26).
## fw-final12 (2026-12-20)
- `init --new` also writes a starter `.pushscan-allow` (the five framework fixture paths; an existing file is kept), so the first push of a new install is not blocked by the framework's own fake secrets (R-9). `docs/INSTALL.md` says so and adds the `origin` and `origin/HEAD` requirement of the delivery stages (R-10).
- `state approve` is refused while a plan task of that stage is `Todo` or `Doing`, because a task set `Built` afterwards is never `Verified` (F11-17); `--accept-open-tasks "<reason>"` (15 characters or more) overrides it and writes the reason to `audit.md`. The orchestrator text says to set tasks `Built` before the approve. `tester-agent.md` no longer tells the tester to set tasks `Verified`.
- Gate card: at `requirements` it lists the AC and EC ids of `spec.md` (F11-2). The `test` stage now has `findings: [test-report.md]` (no workflow version bump) and the tester writes its defect table there with `RV-n` ids, so the test card counts open Majors (F11-15).
- The memory-sync hook worker exits at once, without a lock, log line or folder, when the memory sources file does not exist (F11-10).
- Guides: `pull-request.md` gives a `gh` command only when `origin` is a GitHub URL (F11-21) and allows `metrics.md` and untracked run files in `git status` (F11-22); `state-and-audit.md` and the metrics example say where the `Sub-agents` line is written (F11-6).

## fw-final11 (2026-12-20)
- `count` patterns: `migration check-config` now warns when a `count` regex lacks one of the named groups `tests`, `failures`, `skipped` (without all three `run-commands` records no totals and said nothing) and errors on an invalid regex. The `init --new` template and `docs/ARCHITECTURE.md` describe the named groups (they said "first group", which was wrong). `project detect` proposes a `count` only for Maven.
- `discovery run-commands` runs each command with `NO_COLOR=1` and without `FORCE_COLOR`, so the recorded output tail has no ANSI escape codes.

## fw-final10 (2026-12-20)
- Validation commands: the default executable list now includes `uv`, `poetry`, `pip`, `pnpm`, `yarn`, `bun`, `tox` and `nox`; a project can add tools with `validation_executables` in `project.yaml` (shells, `env`, `xargs` and anything with a path are refused; read from the committed file, checked by `migration check-config` and `discovery run-commands`).
- New `aisdlc.py project detect [--out FILE]`: proposes a `project.yaml` from the build files (Maven, Gradle, npm with Vitest, Jest or Playwright, Python with uv, Poetry or pip, Go, Cargo, .NET). It prints a draft, or writes a new file, and never writes `project.yaml` itself.
- Docs: `docs/INSTALL.md` explains the virtual environment and the allowed first words; `docs/ARCHITECTURE.md` describes the two additions.

## fw-final9 (2026-12-20)
- Portability to other stacks: `scopes --check` ignores a `project` mark whose rule file is absent; `init --new` writes a `project.yaml` with commented `discovery_roots`, `discovery_exclude` and `validation_commands` examples; `discovery scan` names the dependencies in `requirements.txt` and `pyproject.toml`; `state init` without a number prints a usage line; stack words in the security baseline and the core steering are now examples.
- Docs: "Project settings" in `docs/ARCHITECTURE.md`, with the list of files in `config/` that belong to one project; this changelog and `VERSION`; `docs/INSTALL.md` (install and update guide). Product names removed from the delivery and migration assessment guides (`paths --check` passes).

## fw-final8 (2026-12-19)
- `init --new`; the Copilot guard hook is installed by `init` with the corrected script path; `stage-done` warns when a stage without a gate has no metrics block; scan output names files (`--since` is ignored by `scan`).

## fw-final7 (2026-12-19)
- Discovery refresh brief: `depends_on` on facts, facts without a source path listed, changes outside `discovery_roots` seen, folder cover judged by age, advice gives its reason; `state metrics` refuses a duplicate block (`--replace`).

## fw-final6 (2026-12-19)
- `usage-log`: one header total, stages by largest overlap, turns of other sessions listed, a Total row, `--session <id>`.

## fw-final5 (2026-12-19)
- `discovery impact` judges each fact by its own source commit; `impact --brief` writes the refresh hand-off (carry list, stale list).

## fw-final4 (2026-12-18)
- Scan counts `.test.` files; scan output names files; `state metrics` refuses a stage that has not started.

## fw-final3 (2026-12-18)
- Review stage reads the plan rows; `state approve` warns on a NOT CHECKED card; `state spec-change` writes its audit entry.

## fw-final2 (2026-12-18)
- Traceability reads test folders from `project.yaml`; `state approve` refuses a NOT READY gate card unless `--accept-not-ready` gives a reason; status warnings after approve; card notes for other review ids.

## fw-final (2026-12-17)
- First frozen release of the final pass.
