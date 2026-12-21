# Install and update the AI SDLC framework
Checked in a scratch Python and React repo (2026-12-20). Not tried: a Kiro, Claude Code or Copilot session in the new repo, the memory tool, a model-driven stage.

## 1. What you copy
The framework is the folder `ai-sdlc/` of its home repository. Copy it from a frozen release tag, not from a working branch. `ai-sdlc/VERSION` names the release and `ai-sdlc/CHANGELOG.md` lists what each release changed. Edit the framework only in its home repository, never in a copy.

```
git -C <home-repo> archive <tag> ai-sdlc -o <temp>/ai-sdlc.tar
tar -xf <temp>/ai-sdlc.tar -C <target-repo>
```
(Use a file, not a pipe: PowerShell corrupts binary pipes.) `git archive` leaves out `node_modules` and untracked files. A plain folder copy works too if you exclude `ai-sdlc/tools/memory_pipeline/node_modules`.

## 2. Requirements
- A real `python` on PATH, 3.9 or newer, standard library only. On Windows turn off the Microsoft Store alias. The hook files call `python` as well.
- `git`. The target must be a git repository (discovery and the push scan read git).
- Node and `npm install` in `ai-sdlc/tools/memory_pipeline` only if you use the memory tool. It is optional. The default store is a JSON file; Chroma and Qdrant are options and need their own server.

## 3. New project (empty or new repo)
Run from the repo root (the folder that holds `ai-sdlc/` and `.git`):
0. `ai-sdlc/VERSION` tells you which release you copied.
1. `python ai-sdlc/scripts/aisdlc.py init --new` creates `sdlc-docs/knowledge/development/project.yaml`, `AGENTS.md` and the ADR index (a file that exists is never overwritten), then installs the generated files for Kiro (`.kiro/`), Claude Code (`.claude/`) and Copilot (`.github/`, `.githooks/`).
2. Edit `project.yaml`: uncomment and fill `discovery_roots`, `discovery_exclude` and `validation_commands`, and check `tester_write_paths`. The keys are described in `ai-sdlc/docs/ARCHITECTURE.md`, section "Project settings".
3. `python ai-sdlc/scripts/aisdlc.py init` again (the tester agent's write paths are generated from `project.yaml`).
4. Verify: `init --check` (INIT OK), `stages --check`, `workflows --check`, `policy --validate`, `scopes --check`, `migration check-config` (CONFIG OK), `python ai-sdlc/scripts/pipeline.py guard-selftest` (all PASS).
5. Commit `project.yaml`, `AGENTS.md` and the installed files.

## 4. Existing project (it already has an `AGENTS.md`)
1. Add two lines to your `AGENTS.md` where the framework block goes: a line starting `<!-- ai-sdlc:begin` and a line `<!-- ai-sdlc:end -->`. Without them `init` stops with "the markers are missing". `init` writes only between the markers.
2. Create `sdlc-docs/knowledge/development/project.yaml` by hand or run `init --new` (it keeps your `AGENTS.md`). Then continue with steps 2 to 5 above.

## 5. Settings outside the framework folder
- Run `git config core.hooksPath .githooks` once per clone to turn on the pre-push scan.
- The pre-push scan blocks the framework's own test fixtures (fake secrets in `ai-sdlc/tools/memory_pipeline/test/*`, two audit notes and two tests). `init --new` writes a root `.pushscan-allow` with those five paths if the file does not exist. In an existing project that already has a `.pushscan-allow`, `init --new` leaves it alone: add the five path lines listed in `NEW_PUSHSCAN_ALLOW` (`ai-sdlc/scripts/aisdlc.py`) yourself; an agent may not edit that file. Never list a path that holds a real secret.
- The delivery stages (`push-review`, `pull-request`) need a remote named `origin` with `origin/HEAD` set to the base branch (`git remote set-head origin -a`) and `git ls-remote origin`. A local bare repository is enough. Without it the stages stop with "not pushed".
- Add to `.gitignore`: `/sdlc-docs/usage-log.md` and `/sdlc-docs/.usage-log-*.tmp` (written by the usage hook every turn) and `/ai-sdlc/tools/memory_pipeline/node_modules/`.
- Python projects with a virtual environment: `validation_commands` start `python`, `npm` and so on from PATH, with no shell. Activate the environment (for example `backend\.venv\Scripts\Activate.ps1`) in the terminal or IDE session before an agent runs `discovery run-commands` or the tests, or the commands use the wrong Python. The first word must be on the allowed list (`python`, `pytest`, `npm`, `npx`, `node`, `mvn`, `mvnw`, `gradle`, `gradlew`, `dotnet`, `go`, `cargo`, `make`, `py`); tools such as `uv run` or `poetry run` are refused, so call `python -m pytest`.
- Copilot: check once that the guard hook fires (the path to `pipeline.py` is in `.github/hooks`).
- `ai-sdlc/config/product-tokens.txt`, `product-exclusions.txt` and `scope-marks.yaml` hold values of one project (the first project's, in the copy you take). Edit them for your project or empty them before the first push; `scopes --check` ignores a project mark whose rule file is absent. The list of files that are yours is in `ai-sdlc/docs/ARCHITECTURE.md`, section "Files in `ai-sdlc/` that belong to one project".

## 6. First workflow
`python ai-sdlc/scripts/aisdlc.py state init feature 1 --slug <slug> --title "<title>"`, then `stage-start`, `state check`, `state resume`. For a repo that already has code, run `discovery scan` first; it reads `pom.xml`, `package.json`, `requirements.txt` and `pyproject.toml` for dependency names. `discovery run-commands` refuses unless `project.yaml` is committed and the tree is clean outside `sdlc-docs/` (by design).

## 7. Update to a newer framework release
1. Commit or stash your work. Read `ai-sdlc/VERSION` (your release) and the entries of `ai-sdlc/CHANGELOG.md` in the new copy that are newer than it. The files that are yours are listed in `ai-sdlc/docs/ARCHITECTURE.md` (`config/product-tokens.txt`, `product-exclusions.txt`, `scope-marks.yaml`, `security-baseline.md`).
2. Replace the folder: remove `ai-sdlc/`, extract the new one from the new tag (a plain overwrite leaves deleted files behind). Restore those files from git (`git checkout -- ai-sdlc/config/<file>` before you commit the replacement, or copy them back; `scope-marks.yaml` also needs any new `framework` marks the release added: compare with `git diff`). Send a change you want in the framework back to its home repository (a patch or a note); do not keep it only in your copy.
3. `python ai-sdlc/scripts/aisdlc.py init`, then `init --check` and the checks of section 3 step 4. `init` rewrites the installed files; review `git status`.
4. Workflows started on an older definition: `aisdlc.py state check <id>` reports problems, `state migrate-workflow <id>` moves a state to the current definition (not tried; read the output of `state check` first).
5. Run the test suite of the framework once if you changed anything inside `ai-sdlc/`: `cd ai-sdlc/scripts/tests && python -m unittest discover` (about 6 to 10 minutes).

## 8. Known limits
- The framework was built and exercised on one Java, Spring and Angular project, later migrated to React. A scratch check on a Python and React repo covered the commands above and no model run. Several guides and guard rules still name Maven, Spring and ports 8080 and 4200.
- Foreground shell calls in some tool consoles end with exit -1 after printing everything; start long commands detached and read the output file.
## 9. Optional: turn on memory (Node)
The Stop hook `.kiro/hooks/memory-sync.json` is installed with the framework, but it does nothing until the project has a sources file (no log line, no folder). To turn memory on:
1. `cd ai-sdlc/tools/memory_pipeline && npm install` (needed only for Qdrant or Chroma; the JSON file store has no packages).
2. Create `sdlc-docs/memory/config/extract-sources.json` (the sources the extractor reads: kinds `decision-log`, `adr-index`, `rule`, `bug-dir`, `audit-log`; a `namespace` of your own such as `myproject:main:dev`) and `sdlc-docs/memory/config/memory-project.json`. These are your project's files, outside `ai-sdlc/`, so the update in section 7 keeps them.
3. Settings in `memory-project.json`: `"syncStores": ["json", "qdrant"]` (the stores the hook writes to, in order; default `["json"]`; the JSON file `sdlc-docs/memory/memory_store.extracted.json` is the local copy) and `"extractedCollection": "<project>_extracted"` (the Qdrant or Chroma collection; default `memory_extracted`, so give each project its own name when projects share one server). The environment variables `MEMORY_SYNC_STORES` and `MEMORY_COLLECTION` override both.
4. Qdrant (default `localhost:6333`): `podman run -d --name qdrant -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage docker.io/qdrant/qdrant`. The first use downloads the embedding model (internet needed once). If the server is down, the hook logs `qdrant: ERROR ...` in `sdlc-docs/memory/sync.log` and the JSON store is still written.
5. Check: `node ai-sdlc/tools/memory_pipeline/src/sync-run.mjs`, then read `sdlc-docs/memory/sync.log`. Add `/sdlc-docs/memory/sync.log` and the other run files in that folder to `.gitignore` unless you want them committed.
