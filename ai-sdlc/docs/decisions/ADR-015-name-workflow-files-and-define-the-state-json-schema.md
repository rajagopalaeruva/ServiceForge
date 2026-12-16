---
status: accepted
date: 2026-12-09
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---
# ADR-015: Fix the file names inside workflow folders and the `state.json` schema
Related: ADR-012 (layers, "Workflow state", Q-J), ADR-014, `ai-sdlc-kit/PLAN.md` section 2 (target tree) and Wave 2, `ai-sdlc/workflows/*.yaml`, `scripts/s1/payload/resolver.py` (`V2` layout), `semantic-review/2026-12-09-s1a-rerun.md` issue 5 (v2 slug), `semantic-review/2026-12-09-adr-015-design-review.md` (DR-n) and `...-design-review-2.md` (NDR-n)
Front matter: process ADR, so `drivers` is empty and `feature` is `all`. The owner accepted the first version on 2026-12-09 before the design review ran. Two review passes then found 3 Blockers and 22 Major items in total; the owner approved the resolutions on the same day and this text is the amended version (see Design review). The ADR lives in `ai-sdlc-kit/drafts/` so ServiceForge stays untouched. It moves to `ServiceForge/pipeline/decisions/adr/` with an index row as an owner-approved change (PLAN section 6: framework ADRs live there until Wave 3).
## Context and Problem Statement
ADR-012 puts each workflow in `sdlc-docs/state/workflows/<type>-NNN/` with `state.json`, `state.md`, `audit.md` and `metrics.md`. It leaves two things open and says no `state.json` may be created before they are approved (Q-J):
1. What the other files in that folder are called. The S1a resolver `V2` layout assumes `spec.md`, `plan.md` and `bug.md` at the folder root; that was an assumption of mine, not a decision. Today's names carry the number and a slug (`feature-1-technician-availability.md`, `feature-2-plan.md`, `bug-001-booking-overlap.md`). `status.py` derives the displayed slug from the spec file stem, which under `spec.md` would always print `spec`. PLAN section 2 lists phase folders (`planning/ design/ development/ testing/ review/`), while the workflow definitions use stage ids (`requirements`, `adr`, `plan`, `build`, `test`, `review`), so the link between the two is undefined.
2. What `state.json` contains. S2 creates it for six migrated workflows (Features 1 and 2, Bugs 1 to 4), and resume and the integrity check (Wave 2) read it. The owner's template keeps progress in a Markdown checklist, which cannot be schema-checked.
Constraints: the gate, plan, status and traceability scripts read the spec and plan through the resolver and read the Markdown `Status` rows, not `state.json`. The memory extractor finds bug records by the pattern `^bug-(\d+)-.*\.md$` in one folder, and decision logs through explicit paths in `extract-sources.json` (`extract.mjs:185`, `:231`), so renamed files need an extractor and source-file change. PyYAML and `jsonschema` are not installed, so checks use the standard library only (ADR-006). Migrated records keep their IDs and content (ADR-012).
## Decision Drivers
* D1: Every file a script or agent opens has one fixed name that the resolver builds from the workflow id alone.
* D2: Migrated records keep their content; only their path changes, and the path map records each move.
* D3: Resume and integrity checks read machine-readable state, validated with the standard library only.
* D4: One writer for `state.json`, so agents and humans cannot leave it half-edited.
* D5: Small schema (Q-J default). Fields are added by a version bump.
* D6: The same layout for every workflow type, differing only in stages and phase folders.
* D7: The memory record IDs survive the move (ADR-012 D3 memory check).
## Considered Options
### File names
* Option A: Fixed names, no number or slug in the name. Primary documents at the folder root, stage documents (if any) in a phase folder. The slug lives in `state.json`.
* Option B: Keep today's names (`feature-1-<slug>.md`) inside the new folder.
* Option C: Fixed names, every document inside a phase folder (`planning/spec.md`).
### `state.json`
* Option X: One small versioned JSON file, validated, written only by a command; `state.md` generated from it.
* Option Y: Markdown only, as in the template.
* Option Z: JSON plus a rich model (token counts, per-step history, agent sessions).
## Decision Outcome
Chosen: file names Option A, state Option X.
### D-1 Folder, ID and slug
Folder `sdlc-docs/state/workflows/<type>-<nnn>/`, `type` in `feature | bug | migration | discovery | tech-debt`, `nnn` three digits (limit 999 per type, never reused). The folder name is the workflow `id` and must equal `<type>-<nnn>`. `slug` matches `^[a-z0-9]+(-[a-z0-9]+)*$`, is set at `init` (`--slug`, `--title`), and never changes. Old numbers map directly (`feature-1` to `feature-001`, `bug-001` to `bug-001`). `state.json` is created now only for `feature` and `bug`; the other three types get theirs when their wave starts.
### D-2 Files at the folder root
| File | Written by | Rule |
|---|---|---|
| `state.json` | `aisdlc.py state` only | Schema in D-5. Atomic write: temp file `state.json.tmp`, then rename, under the lock file `state.json.lock`. |
| `state.json.tmp`, `state.json.lock` | `aisdlc.py state` | Git-ignored. A lock that holds a dead process id, or is older than 10 minutes, is taken over. |
| `state.md` | generated from `state.json` | Never edited by hand; regenerated on every write. |
| `audit.md` | agents and orchestrator, append only | Entry format from the template. Framework bugs found in a run are noted here (PLAN section 6). |
| `metrics.md` | orchestrator at stage end | Numbers from `run-summary` (ADR-009) where available, otherwise `unavailable`. |
| `spec.md` | feature, output `spec` | Replaces `pipeline/features/feature-N-<slug>.md`. |
| `plan.md` | feature, output `plan` | Replaces `pipeline/plans/feature-N-plan.md`. |
| `decisions.md` | feature, output `decisions` (optional) | Replaces `pipeline/decisions/feature-N-decisions.md`. |
| `bug.md` | bug, output `bug-record` | Replaces `pipeline/bugs/bug-NNN-<slug>.md`. |
| `migration.md` | migration, output `migration-record` | Name reserved now; content defined in Wave 5. |
Reason for the root: gates and status open these files by workflow id alone, and a stage rename never moves them (D1). Option C fails the same test in reverse.
### D-3 Where each stage output goes
Each output in a workflow YAML declares its `kind`, so no name is derived by rule:
* `kind: file`, `file: <name>`: a document in the workflow folder. The name is the one in D-2, or `<phase>/<name>.md` for a stage document that has no other home. No document of the second kind exists today; phase folders are created on first use and may stay empty.
* `kind: section`, `in: <file or ADR>`: a section of another artifact. The writer is the stage's maker, as today.
* `kind: adr`: a product ADR in `knowledge/architecture/decisions/` (ADR-012).
* `kind: product`: product files (code, tests), listed by path in `state.json` `artifacts`.
| Workflow | Output id | Kind and target | Written by |
|---|---|---|---|
| feature | `spec` | file `spec.md` | ba-agent |
| feature | `adr` | adr | architect-agent |
| feature | `design-review-rows` | section: the ADR's Design review table | reviewer-agent (design mode) |
| feature | `plan` | file `plan.md` | architect-agent |
| feature | `decisions` | file `decisions.md` (optional) | architect-agent |
| feature | `code`, `tests` | product | developer-agent, tester-agent |
| feature | `test-evidence` | section: `spec.md` section 14 (spec template); Feature 2 already does this | tester-agent |
| feature | `review-findings` | section: `plan.md` review table | code-review-agent |
| bug | `bug-record` | file `bug.md` | bug-agent |
| bug | `failing-regression-test`, `code` | product | tester-agent, developer-agent |
| bug | `reproduction`, `fix-proposal`, `test-evidence` | section of `bug.md` | tester-agent, bug-agent, tester-agent |
### D-4 Stage and phase table
The `phase` key is added to every stage in the workflow YAML and copied to `state.json`. Stages are listed in workflow order; a phase is a label and may be non-contiguous (`plan` follows `design-review`).
| Workflow | Stage id | Phase | Approval |
|---|---|---|---|
| feature | requirements | planning | yes |
| feature | adr | design | no |
| feature | design-review | design | yes |
| feature | plan | planning | yes |
| feature | build | development | no |
| feature | test | testing | yes |
| feature | review | review | yes |
| bug | triage | investigation | yes |
| bug | reproduce | investigation | no |
| bug | fix-proposal | investigation | yes (a human approves the proposed fix, as in the bug template) |
| bug | regression-test | development | no |
| bug | implement | development | no |
| bug | verify | validation | yes |
Both `feature.yaml` and `bug.yaml` go from 0.1.0 to 0.2.0 before S2 (`phase`, `kind`, `file`; for bugs the six stages above, in the bug template's order). The bug template statuses map to stages in order: New and Triaged to `triage`; Reproduced to `reproduce`; Analysed, Fix Proposed and Approved to `fix-proposal`; Regression Reproduced to `regression-test`; Implemented to `implement`; Verified and Closed to `verify`. Routed to BA, Cannot Reproduce, Duplicate, Rejected and Reopened set no stage; Deferred is a workflow status (D-5). Migration, discovery and tech-debt phases are defined when their wave starts; their YAML files stay drafts and carry no `state.json`.
### D-5 `state.json` schema (`schema_version` 1)
```json
{
  "schema_version": 1,
  "id": "feature-001",
  "type": "feature",
  "number": 1,
  "slug": "technician-availability",
  "title": "Technician availability",
  "workflow": { "id": "feature", "version": "0.2.0" },
  "status": "in_progress",
  "created": "2026-12-09T10:00:00Z",
  "updated": "2026-12-09T11:30:00Z",
  "current_stage": "build",
  "stages": [
    {
      "id": "requirements",
      "phase": "planning",
      "status": "done",
      "attempts": 1,
      "rework_cycles": 0,
      "approval": { "state": "approved", "by": "Rajagopal Aeruva", "at": "2026-12-09T10:20:00Z" },
      "started": "2026-12-09T10:00:00Z",
      "completed": "2026-12-09T10:20:00Z",
      "artifacts": [ { "path": "sdlc-docs/state/workflows/feature-001/spec.md" } ],
      "note": ""
    }
  ],
  "checkpoint": { "stage": "build", "step": "task 3 of 7", "at": "2026-12-09T11:30:00Z", "commit": "abc1234" },
  "migrated_from": null
}
```
Each rule is a validator rule with a unit test.
* Required: `schema_version`, `id`, `type`, `number`, `slug`, `workflow`, `status`, `created`, `updated`, `current_stage`, `stages`, `checkpoint`. Optional: `title`, `migrated_from`. Unknown keys are an error. Timestamps are ISO 8601 UTC with `Z`. `id` equals `<type>-<nnn>` from `type` and `number`, and equals the folder name.
* `artifacts[]` entries are `{path, anchor?, sha256?}`. A `section` output is recorded as `{path, anchor}` (the file and heading that holds it), so the consistency check and `resume` can point to it.
* Stage `status`: `pending | in_progress | awaiting_approval | done | skipped | failed | blocked`. `approval.state`: `not_required | pending | approved | rejected | migrated`.
* Approval rules: `not_required` if and only if the workflow definition says the stage needs no approval; `pending`, `approved` and `rejected` only on stages that need it. `approved` needs `by` and `at`. `migrated` needs neither (no human approval is claimed) and is valid only when `migrated_from` is non-null.
* Stage list: exactly the stage ids and phases of the workflow definition of the recorded `workflow.version`, in order. Older versions are read from `ai-sdlc/workflows/history/<id>-<version>.yaml`, the current one from `<id>.yaml`; a missing definition is an error. A stage-list change needs a version bump. `aisdlc.py workflows --record` copies each active workflow file to `workflows/history/<id>-<version>.yaml` when that version has no copy yet (run at every release). `workflows --check` fails when an active version has no copy, or when its stage ids or phases differ from the copy of the same version (a stage-list change without a version bump). `aisdlc.py state migrate-workflow` moves a state to the current version, updates `workflow.version`, and adds any new stage as `pending`; it refuses a version that removes a stage.
* Order: a stage may be `done` or `skipped` only if every earlier stage is `done` or `skipped`. At most one stage is `in_progress`, `awaiting_approval`, `failed` or `blocked`.
* `done` needs `completed` and approval `approved`, `not_required` or `migrated`. `skipped` needs a non-empty `note`; on a stage whose definition requires approval it also needs approval `approved` (a human approves the skip) or `migrated`.
* `current_stage` is the first stage that is not `done` or `skipped`. It is null only when the workflow status is `done`.
* Workflow `status`: `not_started | in_progress | blocked | deferred | done | abandoned`. All stages `done` or `skipped` requires `done`, and `done` requires it. `not_started` requires every stage `pending`. A `failed` or `blocked` stage requires workflow `blocked`. `deferred` and `abandoned` are set by command and keep `current_stage`.
* `checkpoint` is `{stage, step, at, commit}`. It may be null when the workflow is `not_started`, `done` or `abandoned`, or when `migrated_from` is non-null. Any command that leaves an open workflow without a checkpoint sets an automatic one (`step` "auto: after <command>", `commit` the HEAD of `--root`, or `unknown`). Every later writer command refreshes an `auto:` checkpoint, keeping the previous `commit` when HEAD cannot be read. A checkpoint set with `state checkpoint` is kept until `rework` resets one at or after its target stage.
* Migrated records (D-7): `created` and `updated` are the dates of the first and last git commit of the old file; a `done` stage's `completed` is the last commit date of its evidence file, and may be null only when `migrated_from` is non-null.
* Counters: `attempts` counts every start of a stage, `rework_cycles` counts material returns to an approved stage (template definition). The rule is `attempts <= max_retries + 1` and `rework_cycles <= max_iterations` from `config/policies.yaml`, with `on_limit` choosing stop or escalate. Wave 6 enforces it; until then the fields are informational.
* `sha256` is recorded only for accepted ADRs, when the `design-review` stage is approved. The hashed bytes are the file with line endings normalised to LF, and without the front-matter lines `status`, `date` and `decision-makers` and without the `## Design review` section (both change in normal work, DR-9, NDR-10). A mismatch is a finding. Living documents (`spec.md`, `plan.md`, `bug.md`, `decisions.md`) have no hash; the consistency check covers them.
* Authority: until Wave 6, `status`, `gate`, `plan` and `traceability` read the Markdown rows and decide gates. `state.json` is the resume and audit record. `state check` runs this consistency check, and a mismatch is a finding with exit 1:
| Stage (type) | Source | `done` requires |
|---|---|---|
| requirements (feature) | `spec.md` Status | Approved, In Progress, Implemented, Verified or Done; `Pre` only when `migrated_from` is set |
| adr (feature) | ADR files of the feature | at least one ADR file, or the feature has a row in the "Features without ADRs" table |
| design-review (feature) | ADR front matter | no ADR of the feature has status `proposed` |
| plan (feature) | `plan.md` Status | Approved, In Progress or Done |
| build (feature) | `plan.md` task rows | every task Built or Verified |
| test (feature) | `plan.md` task rows | every task Built or Verified, and at least one Verified (Developer tasks stay Built; Tester tasks are Verified) |
| review (feature) | none | no check (no script reads review findings) |
| triage, reproduce, fix-proposal, regression-test, implement, verify (bug) | `bug.md` Status | status at or after the mapped one in D-4 order (verify: Verified or Closed); no check for Deferred or Routed to BA |
The status words are those of `common.py` line 14 and the bug template. No script reads bug records today, so the bug rows are new code in `aisdlc_lib`.
### D-6 Writer and commands
`python ai-sdlc-kit/scripts/aisdlc.py state <command> --root <repo>` is the only writer. It validates before and after, takes the lock, writes atomically, then regenerates `state.md`. `init <type> <number> --slug S [--title T]` accepts `--dry-run`, which prints the JSON and writes nothing. `import` (S2 only) writes the values of D-7. `check`, `render` and `resume` (prints stage, step, next action) do not change state. `state schema` prints the field table. Changes made by the other commands:
| Command | From | To and fields changed |
|---|---|---|
| `init` | none | workflow `not_started`; all stages `pending`; approval `pending` or `not_required` from the definition; checkpoint null |
| `stage-start` | stage `pending` or `failed`, and every earlier stage `done` or `skipped` (F1-10) | `in_progress`; `attempts` +1; `started` set; workflow `in_progress`; `current_stage` set |
| `stage-done` | `in_progress` | `awaiting_approval` with approval `pending` if approval is needed, else `done` with `completed` set |
| `approve` | `awaiting_approval` | `done`; approval `approved` with `by` and `at`; `completed` set |
| `reject --note` | `awaiting_approval` | `in_progress`; approval `rejected` (reset to `pending` by the next `stage-done`); `attempts` unchanged |
| `skip --note` | `pending` or `in_progress` | `skipped` (approval rule of D-5) |
| `fail --note` | `in_progress` | `failed`; workflow `blocked` |
| `block --note` | `pending` or `in_progress` | `blocked`; workflow `blocked` |
| `unblock` | `blocked` | `in_progress` if `started` is set, else `pending`; workflow `in_progress` |
| `rework --to S` | stage S is `done` | S `in_progress`, approval `pending` or `not_required`, `completed` null, `rework_cycles` +1, `attempts` +1; later stages `pending` (their approval reset the same way); workflow `in_progress` |
| `defer`, `undefer` | workflow not `done` | `deferred` and back to `in_progress` (or `not_started` if all stages are `pending`); stage statuses unchanged |
| `abandon` | workflow not `done` | `abandoned` |
| `checkpoint` | any open workflow | sets `checkpoint` |
| `migrate-workflow` | any | see D-5 |
When the last stage reaches `done` or `skipped`, the workflow becomes `done` and `current_stage` null. Every command refuses a state the validator would reject.
Guard: the ADR-008 guard has no `state.json` pattern today. Adding `sdlc-docs/state/workflows/[^/]+/state\.json` to `DEFAULT_PROTECTED` is an owner-run protected change with its own `guard-selftest` case (a file-tool edit of `state.json` returns `ask`; the `aisdlc.py state` command does not). `ask` is a speed bump; `state check` is the real control.
`ai-sdlc/schemas/state.schema.json` (outside the protected `config/` folder) is documentation and editor support only. A test checks that its key list equals the validator's, so the two cannot drift; the validator, not the file, enforces the rules.
### D-7 Migrated workflows (S2)
The S2 script creates `state.json` with `migrated_from` `{ "paths": [<old files>], "commit": "<pre-S2 commit>", "note": "..." }` and `slug` from the old file name, using the `import` command. This amends the sentence in ADR-012 D2 that says migrated records are checked for folder names only; ADR-012 is not edited and its index row points here. One rule decides every stage: the evidence in the record wins. A stage with its artifact and Markdown status is `done` (approval `migrated`, or `not_required` where the definition says so); a stage without evidence is `skipped` with a note naming the missing evidence, unless the record shows the work was not reached (a `deferred` bug), in which case it is `pending`. The S2 script holds a per-record stage table; the dry run prints it with the evidence line for each stage, and the owner reads it before `--apply`. Expected result, confirmed or corrected by the dry run:
| Workflow | Stage values (approval) | Evidence | Workflow status |
|---|---|---|---|
| feature-001 | `requirements` done (`migrated`); `adr` skipped (`not_required`); `design-review`, `plan`, `test`, `review` skipped (`migrated`); `build` skipped (`not_required`). Note on each skip: "pre-baked reference; no pipeline records of this stage exist" | spec Status `Pre`; no plan; index row "Features without ADRs"; Developer gate exit 1 in the baseline | `done` |
| feature-002 | `requirements` done (`migrated`); `adr` done (`not_required`); `design-review` skipped (`migrated`, "accepted before design review existed"); `plan` done (`migrated`); `build` done (`not_required`); `test` done (`migrated`); `review` done (`migrated`) | spec Verified; ADR-001 to ADR-005 accepted; `_index.md` says they have no Design review table; plan Status and task rows read by the dry run; plan section 6.1 and the merge approval line prove `review`, otherwise it is skipped | `done` |
| bug-001 | stages with evidence in the record done, others skipped (earlier format, grandfathered) | Status Verified | `done` |
| bug-002, bug-003 | all six stages done (`verify` `migrated`) where the record's sections show them | Status Closed | `done` |
| bug-004 | `triage` done (`migrated`); the other five `pending`; `current_stage` `reproduce` | Status Deferred; section 14 shows New, Triaged, Routed to BA, Deferred | `deferred` |
Memory and path changes in S2 (D7): the extractor's bug source scans `sdlc-docs/state/workflows/bug-*/bug.md` and takes the number from the folder name; the four decision-log sources in `extract-sources.json` get their new `decisions.md` paths. Both the extractor and `extract-sources.json` change. The record IDs stay (`mem-x-bug-001` to `mem-x-bug-004`, and the decision-log IDs). The `source_hash` of the four bug records changes because it includes the path, so a sync reports them as updated; the ID set does not change. The path map lists each old and new file name. Relative links inside moved records are not edited; the ADR-012 link check lists them. Files outside the workflow folder: run briefs and logs from `pipeline/runs/` go to `sdlc-docs/state/` and `run-summary` output to `state/runs/summaries` (resolver). `pipeline/validation/tester-agent/` has no row in ADR-012's map; S2 adds one sending it to `sdlc-docs/state/validation/tester-agent/`. `traceability.py` reads the spec through the resolver and product tests; no script reads stage documents.
### Consequences
* Good: Every path is built from type and number (D1). The slug no longer depends on file-name parsing. Resume and checks read one validated file (D3, D4).
* Good: The S1a resolver `V2` paths stay; the `status.py` slug and the `Spec:`/`Plan:` messages change under `v2` (task 3).
* Bad: A file name no longer shows its workflow; a search for `spec.md` needs the folder. The path map and `source_path` rewrites carry old and new names.
* Bad: Both workflow YAML files change (0.2.0) before S2, and every later stage-list change needs a version bump, a history copy and a `migrate-workflow` run.
* Bad: Two records of progress exist until Wave 6 (Markdown rows and `state.json`); the consistency check makes the gap visible but not impossible.
* Neutral / follow-up (deliverable, when): (1) `phase`, `kind`, `file` on `feature.yaml` and `bug.yaml` at 0.2.0, history copies, `workflows --check` for them, and `python` instead of `py` in `policies.yaml` line 1: before S2, kit only. (2) `aisdlc_lib/state.py` (validator, commands, consistency table), `ai-sdlc/schemas/state.schema.json` and its key-list test: before S2, kit only. (3) `status.py` slug from `state.json` with a test, and the `spec`/`plan` messages: S2 script, owner-run. (4) Guard pattern: owner-run, after the validator exists. (5) Extractor and `extract-sources.json` change with the ID-set test, and the `validation` row in the path map: S2 script.
### Confirmation
Before S2 (Tester, from `ServiceForge-AI-SDLC/`), command `python -m unittest discover -s ai-sdlc-kit/tests`, tests in `ai-sdlc-kit/tests/test_state.py`:
* The validator rejects: an unknown key, a missing required key, `id` different from type and number or from the folder, a slug outside the pattern, number above 999, a stage list that differs from the definition of the recorded version, a missing definition, two active stages, a `done` after a `pending` stage, a `done` stage with pending approval, `skipped` with an empty note, `skipped` on an approval stage without `approved` or `migrated`, `approved` without `by` and `at`, `migrated` without `migrated_from`, `not_required` on a stage that needs approval, workflow `done` with a pending stage, workflow `in_progress` with all stages done, `not_started` with a started stage, `failed` without workflow `blocked`, a wrong `current_stage`, a null checkpoint on an `in_progress` workflow that is not migrated.
* `state init feature 99 --root <scratch> --slug demo --dry-run` prints JSON and creates no file. Without `--dry-run` it creates `state.json` and `state.md`, `state check` exits 0, and a second `init` for number 99 is refused.
* Every command in the D-6 table has a test for its state change, including `reject`, `rework` (later stages reset, `rework_cycles` +1) and `defer`/`undefer`. Resume: after `stage-start` and `checkpoint`, `state resume` names that stage and step. A write interrupted between the temp file and the rename leaves the old `state.json` valid (simulated). A second concurrent writer fails on the lock; a lock with a dead process id is taken over.
* The accepted-ADR hash reports a mismatch after an edit of the Decision Outcome, ignores a CRLF/LF difference, and ignores a change of `status` and of the Design review section. The consistency check reports a mismatch between `state.json` and each row of the D-5 table.
* One fixture per D-7 row passes `state check` (feature-001, feature-002, bug-001 to bug-004 as in the table, including the `deferred` bug with a null checkpoint).
* `workflows --check` rejects a stage without `phase`, an output without `kind`, a stage-list change without a version bump, and an active version with no history copy. The key-list test of `state.schema.json` passes.
After S2:
* `state check` exits 0 for the six migrated folders. The dry-run table matches the committed `state.json` files.
* `status`, `gate`, `plan` and `traceability` for features 1 and 2 give the same exit codes and the same FAIL lines as the baseline after replacing each old path by its path-map entry; `status` shows the slug from `state.json`.
* The memory record ID set equals the set before S2, including `mem-x-bug-001` to `mem-x-bug-004` and the decision-log IDs; every `source_path` resolves.
* `ai-sdlc/docs/path-map.md` has one row per moved workflow file (old name to new name).
## Pros and Cons of the Options
### Option A: Fixed names, root primary documents
* Good: D1, D2, D6. Gates and status find a file from the workflow id alone, and stage changes never move it.
* Bad: Names alone do not identify the workflow; the extractor, `status.py` and the path map need changes (listed above).
### Option B: Keep today's names
* Good: The file name identifies the workflow; no slug handling.
* Bad: Resolver lookups need globs or the slug (D1); a new workflow must invent a slug before a file can exist.
### Option C: Everything in phase folders
* Good: One rule for all documents.
* Bad: The gate must know which phase holds a file, and a stage rename moves it.
### Option X: Small JSON
* Good: D3, D4, D5. Standard-library parse, atomic write, rule-based validation.
* Bad: Hard to read raw; mitigated by generated `state.md`.
### Option Y: Markdown only
* Good: Matches the template; easy to read and edit.
* Bad: No machine check; resume depends on parsing checklists (fails D3).
### Option Z: Rich JSON
* Good: One place for everything.
* Bad: Fails D5; metrics are in `metrics.md` and token data comes from Kiro session files (ADR-009), which are not reliably available.
## More Information
* Revisit when: Wave 6 (retry limits, one source of truth for status) or Wave 7 needs fields this schema lacks (bump `schema_version`), or a second assistant than Kiro writes state.
* Owner answers, 2026-12-09: Q-1 to Q-6 "go with default". Amended on the same day: migrated stages use approval state `migrated`, not `approved` with `by: migrated`; the schema file is documentation only, with the validator as the enforcer; the owner approved the resolutions of both review passes.
* Open questions: None.
## Design review
Two passes on 2026-12-09, both after acceptance: `semantic-review/2026-12-09-adr-015-design-review.md` (22 rows) and `...-design-review-2.md` (22 old rows re-checked, 16 new). The third pass was not run (owner decision); the resolutions below are checked by the owner. Columns follow `_template.md`.
| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | D-2 and D-3 gave different paths | Blocker | Output names must be data | Reviewer | `kind` and `file` per output, D-3 table | Resolved, to verify |
| DR-2 | Invented stage documents | Major | No author or reader | Reviewer | D-3 sections; NDR-5 `anchor` | Resolved, to verify |
| DR-3 | Extractor cannot read `bug.md` | Blocker | `mem-x-bug` records lost | Reviewer | D-7 extractor and source-file change, ID test | Resolved, to verify |
| DR-4 | Migrated statuses wrong | Blocker | Feature 1 not built by the pipeline | Reviewer | `migrated` approval, D-7 table | Resolved, to verify |
| DR-5 | Bug stages undefined | Major | Not mapped | Reviewer | D-4 six stages, 0.2.0, `deferred` | Resolved, to verify |
| DR-6 | Amends ADR-012 D2 unsaid | Major | | Reviewer | D-7 amendment sentence | Resolved, to verify |
| DR-7 | Guard claim false | Major | | Reviewer | D-6 guard task and test | Resolved, to verify |
| DR-8 | Writer commands missing | Major | | Reviewer | D-6 table | Resolved, to verify |
| DR-9 | Hash fires on normal work | Major | | Reviewer | D-5 hash rule | Resolved, to verify |
| DR-10 | Two sources of truth | Major | | Reviewer | D-5 authority and consistency table | Resolved, to verify |
| DR-11 | Workflow edits break state | Major | | Reviewer | D-5 version history | Resolved, to verify |
| DR-12 | Schema rule gaps | Major | | Reviewer | D-5 rules, D-6 transitions | Resolved, to verify |
| DR-13 | Checks cannot run | Major | | Reviewer | Confirmation, `--slug`, `--dry-run` | Resolved, to verify |
| DR-14 | Coverage gaps | Major | | Reviewer | Confirmation | Resolved, to verify |
| DR-15 | Unnamed files | Major | | Reviewer | D-2 `decisions.md`, D-7 | Resolved, to verify |
| DR-16 | No phase table | Major | | Reviewer | D-4 | Resolved, to verify |
| DR-17 to DR-22 | Counters, `python`, late review record, slug and limits, option reasons, deliverables | Minor | | Reviewer | D-5, D-6, D-1, Consequences | Resolved, to verify |
| NDR-1 | Feature 2 `design-review` has no evidence | Major | | Reviewer | D-7 table: skipped, note | Resolved, to verify |
| NDR-2 | Bug mapping not monotone | Major | | Reviewer | D-4 template-order stages | Resolved, to verify |
| NDR-3 | No source for migrated dates and checkpoint | Major | | Reviewer | D-5 migrated rules (git dates, null checkpoint) | Resolved, to verify |
| NDR-4 | Two rules for bug stage states | Major | | Reviewer | D-7 one rule, bug-004 explicit | Resolved, to verify |
| NDR-5 | `artifacts[]` has paths only | Minor | | Reviewer | D-5 `anchor`; D-3 `test-evidence` home | Resolved, to verify |
| NDR-6 | Wrong memory IDs, source file not named | Minor | | Reviewer | D-7 `mem-x-bug-001`, both files, hash note | Resolved, to verify |
| NDR-7 | Command effects undefined | Major | | Reviewer | D-6 table, workflow `done` rule | Resolved, to verify |
| NDR-8 | Feature 1 skip note wrong | Minor | | Reviewer | D-7 wording | Resolved, to verify |
| NDR-9 | Consistency table missing | Major | | Reviewer | D-5 table | Resolved, to verify |
| NDR-10 | ADR hash fires in normal lifecycle | Major | | Reviewer | D-5 hash at design-review approval, exclusions | Resolved, to verify |
| NDR-11 | `feature.yaml` version, history copies | Major | | Reviewer | D-4, D-5 `migrate-workflow`, history check | Resolved, to verify |
| NDR-12 | Approval bypass | Major | | Reviewer | D-5 approval rules, D-7 values | Resolved, to verify |
| NDR-13 | `--slug`, stale lock | Minor | | Reviewer | D-1, D-2 | Resolved, to verify |
| NDR-14 | `traceability`, `validation` folder | Minor | | Reviewer | D-7 | Resolved, to verify |
| NDR-15 | Counter rule, `py` | Minor | | Reviewer | D-5 counters, Consequences (1) | Resolved, to verify |
| NDR-16 | JSON Schema file cannot enforce rules | Minor | | Reviewer | D-6 documentation-only file and key-list test | Resolved, to verify |
| OWN-1 | Owner approval of resolutions | | Approved both review passes, 2026-12-09 | Rajagopal Aeruva | This amended text | Confirmed by the owner ("yes", 2026-12-09) when asked to start the kit work |
