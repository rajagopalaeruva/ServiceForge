# Workspace Detection (ALWAYS, at workflow start)

> Framework mapping: not a workflow stage. The orchestrator does this when it creates or resumes a workflow, before the first stage starts. It writes `project_type` to `state.json` with `python ai-sdlc/scripts/aisdlc.py state set-plan`. There is no gate and no artifact. Entries go to the workflow's `audit.md`.

**Assume the role** of a technical lead orienting to the project.

## Prerequisites

None. This runs first.

## Execution Steps

### Step 1: Log the request

Append the user's complete raw request to `sdlc-docs/state/workflows/<workflow-id>/audit.md` (create the folder with `aisdlc.py state init` if it is new). Never summarize the input.

### Step 2: Check for resume

If the workflow folder exists, run `python ai-sdlc/scripts/aisdlc.py state resume <workflow-id>` and continue from the stage it names. Announce what you are resuming. Never silently restart.

### Step 3: Scan the workspace

Decide the project type:

* **Greenfield**: empty or near-empty workspace, no application code.
* **Brownfield**: existing codebase present.

Note the primary languages, build tooling and test framework where they can be detected (`package.json`, `pom.xml`, `pyproject.toml` and similar). For brownfield work read `sdlc-docs/knowledge/` first, then follow `common/custom-code-indexing.md`.

### Step 4: Record

Run `python ai-sdlc/scripts/aisdlc.py state set-plan <workflow-id> --project-type greenfield|brownfield`. Record available integrations in `audit.md` as described in `common/tooling-and-integrations.md`.

### Step 5: Determine the next stage

The next stage is the first stage of the workflow definition (`requirements` for a feature). Brownfield context is gathered inside requirements analysis.
