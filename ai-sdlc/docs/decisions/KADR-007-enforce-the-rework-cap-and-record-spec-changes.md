---
status: accepted
date: 2026-12-10
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---
# KADR-007: Enforce the rework cap and record spec changes
Related: ADR-015 (workflow files and `state.json`, D-5 schema), KADR-003 (schema version 2, `delivery`), `ai-sdlc/docs/evidence/wave9-rehearsal-1-framework-problems.md` (ST-1, ST-2, WF-2). Front matter: process ADR, so `drivers` is empty and `feature` is `all`. `decision-makers` stays empty until a human accepts it. The owner decided on 2026-12-10 (catalogue, owner decision 1): cap 2, counted per target stage.
## Context and Problem Statement
`state rework --to <stage>` adds 1 to `rework_cycles` of the target stage and never compares it with a limit (ST-2, `state.py` rework branch). The guide `stages/common/state-and-audit.md` says "default 2 full cycles per stage" and "the gate does not enforce the cap yet". `config/policies.yaml` says `max_iterations: 3` and nothing reads it (`aisdlc.py` only validates the file). The number is 2 in one place and 3 in another, and in rehearsal 1 the orchestrator counted by hand (audit 10:08).
Two loops (test and review) both return to `build`, so "per stage" had no stated unit (WF-2). A spec change raised in design (Q-D) has no state command. `rework --to requirements` resets every later stage, and the rehearsal ran the change outside state, with spec 1.0 and 1.1 approved while state showed design-review in progress (ST-1).
## Decision Drivers
* The cap is enforced by a command, not kept in the orchestrator's memory.
* One number in one place. The unit is stated.
* Security and correctness fixes are never blocked by the cap (existing guide rule), but they leave a record.
* A spec change is a recorded event with a version, a reason and an owner (the BA).
* Small change: no new schema version unless the record needs it.
## Considered Options
1. Keep the cap as guide text and hand counting. Rejected: it failed in rehearsal 1.
2. Put `rework:` (loops and max) in each workflow file, as the catalogue first proposed. Rejected: five workflow files change and bump versions for one number.
3. One cap in `config/policies.yaml` with per-stage overrides, read by `state.py`; `state rework` refuses at the cap; a new `state spec-change` command with a `spec_changes` record (schema version 3) (chosen).
4. As option 3, but treat a spec change as `rework --to requirements --note ...` with no new command or record. Rejected: the spec version and the BA ownership have nowhere to go, which is the ST-1 gap.
## Decision Outcome
Chosen: option 3.
**Unit.** The cap counts `rework_cycles` of the target stage, that is the stage named by `--to`. A return from `test` to `build` and a return from `review` to `build` both add to `build`. Cap 2 means a stage may be reworked twice. The third `rework --to <same stage>` is refused.
**Where the number lives.** `config/policies.yaml` gets `defaults.max_rework: 2` and an optional `max_rework` on a `stages:` entry (same shape as the existing per-stage `max_retries`). `check_policy` requires `defaults.max_rework` as an integer >= 0 and validates the override like the other limits. The existing `max_iterations: 3` is not read by any code and is not changed by this KADR. The guide text is reworded so that the rework cap is `max_rework`, and `max_iterations` is described as not enforced. If `policies.yaml` or the key is missing, `state.py` uses 2 and `policy --validate` reports the missing key. `apply()` stays a pure function: the CLI reads `policies.yaml` and passes `cap` and `override` (with `by` and `note`) into `apply()`, which makes the check.
**At the cap.** `state rework` and `state spec-change` exit non-zero, leave the state unchanged and print: the stage, `rework_cycles` and the cap, and "stop, write the root cause and the options, ask the human". The human may allow one more cycle with `--override --by <human> --note <reason>`. The command accepts `--override` only with both `--by` and `--note`, sets the target stage `note` to "cap override by <by>: <note>" (appended after a semicolon when a note exists), and then proceeds. `rework` keeps its current status rules (a defect in a `done` workflow can still be reworked). `apply()` gets `cap=None` and `override=None` parameters; `cap=None` means no check, so existing calls and tests are unchanged. The CLI picks the cap from the `stages:` entry that matches the workflow's `workflow` and the `--to` stage, else `defaults.max_rework`. `--reason` of `spec-change` goes only to `spec_changes`; the override note goes only to the stage `note`. The agent text keeps the rule that the orchestrator asks the human; the command cannot tell a human from an agent (ADR-008 and the guard limits apply as before). Security and correctness fixes use the same override, so they are never blocked and always carry a note.
**Spec change (ST-1).** New command: `aisdlc.py state spec-change <workflow-id> --version <V> --reason <text> --requested-by <name> [--override --by <human> --note <reason>] --root .`. `--requested-by` is the person who asked for the change. `--by` and `--note` are used only with `--override`, as in `rework`.
* Feature workflow only: it targets the stage `requirements`, which only `feature.yaml` has. On other workflows the command is refused with that message. A spec change there uses `rework --to <stage>`.
* Allowed when `requirements` is `done` and the workflow is not `done`, `abandoned` or `deferred`.
* Effect: it reuses the `rework` path of `apply()` with `to=requirements` (which also enforces that `requirements` is `done`). The state change is (target `in_progress`, `rework_cycles` + 1, every later stage set to `pending` with its approval reset). The stage `requirements` has the BA as maker, so the BA owns the change.
* Records an entry in a new optional top-level list `spec_changes` in `state.json`: `{"version": "<V>", "reason": "<text>", "by": "<name>", "at": "<time>", "from_stage": "<current stage id, read before the reset>", "cycle": <rework_cycles after>}`. `by` holds the `--requested-by` value, the person who asked for the change. `schema_version` becomes 3 (ADR-015 D5), versions 1 and 2 stay valid, and `spec_changes` is refused in versions below 3. `new_state` keeps creating version 2 states, and `spec-change` itself sets the version to 3 when it first writes the record, so the existing version-2 tests (`test_state.py` new-state, title and schema checks) stay valid. Touched: `SCHEMA_VERSIONS`, the JSON schema enum and `TOP_OPTIONAL`, `state.schema.json`. The constant `SCHEMA_VERSION` stays 2 (the version `new_state` creates), so the generated schema title keeps "schema_version 2" and `test_state.py:442` is unchanged; the title text is not updated. `test_state.py:488-492` treats 3 as an invalid version and changes to use 4. The `delivery` checks that test `schema_version != 2` (`state.py:108`, `:545`) change to `< 2`, with a test for version 3 plus `delivery`.
* The cap applies as for `rework --to requirements`.
* Limit: `spec-change` resets all later stages, including approved ones. Resetting only the approvals that depend on the spec needs a dependency list per stage, which the workflow files do not have. That is deferred (see Known limit).
**Output.** `state rework` and `state spec-change` print "cycle N of CAP" for the target stage.
## Consequences
* Good: the third cycle on one stage cannot happen without a named human and a reason. The two numbers become one (`max_rework`).
* Good: a spec change in design has a command, a version, a reason and an owner, and it counts against the cap.
* Cost: `state.py` (cap check, `spec-change`, `spec_changes`, schema version 3, JSON schema, the two `delivery` version checks), `aisdlc.py` (argument parsing, `check_policy`), `policies.yaml`, `state-and-audit.md`, the orchestrator and BA agent text, tests.
* Existing runs need no migration: no cycle count is changed. A stage already at 2 or more cycles in an old state is refused at its next rework, which is intended.
* Known limit: `--override` is a flag, so an agent could pass it. The guard does not inspect it. The orchestrator text forbids it without a human decision, and `audit.md` shows the note.
* Known limit: `spec-change` resets all later stages instead of only the dependent approvals (see above). Any approved later stage must be approved again.
* Known limit: the cap is not stored in `state.json`. The catalogue asked for that (ST-2); storing it needs a stage field and is not worth a schema change while the number is in one file. `state resume` prints the cap read at that time.
## Confirmation
* Unit tests: `rework` at cycle 0 and 1 passes; at 2 it is refused with the state unchanged; `--override` without `--by` or `--note` is refused; with both it passes and the note is written; a stage `max_rework` override is used; a missing `policies.yaml` gives cap 2; test-to-build and review-to-build both count on `build`.
* `spec-change`: refused when `requirements` is not `done`; writes `spec_changes` and bumps to version 3; `spec_changes` in version 2 is refused; counts against the cap; later stages are `pending`.
* `check_policy` accepts the new key and refuses a negative or non-integer `max_rework`. `aisdlc.py init --check`, `policy --validate`, `state check` and `guard-selftest` pass.
* The product session logs any rework or spec-change finding in `FINDINGS-1.md`.
## More Information
Closed: WF-2 (unit stated, stop procedure is the override, cap read from one file). Closed in part: ST-1 (command and record; reset of only the dependent approvals deferred) and ST-2 (cap enforced; not stored in `state.json`).
**Rollout.** A kit upgrade with an old `policies.yaml` that lacks `max_rework` runs with cap 2, and `policy --validate` reports the missing key until it is added. Existing states are not migrated.
