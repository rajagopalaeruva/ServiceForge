# Build and Test (ALWAYS)

> Framework mapping: Workflow stage: `test` (feature). Maker: `tester-agent` with `test-verification-skill`, working from the spec and ADRs and never from the implementation. Evidence goes into `spec.md` section 14; `python ai-sdlc/scripts/pipeline.py traceability` must pass. Extra documents: `sdlc-docs/state/workflows/<workflow-id>/testing/`. Human approval: yes (failures, gaps and unverified criteria).
> `<workflow-id>` is the id in `state.json`, for example `feature-003`.

**Role.** Announce the stage and its owner (`Stage: <id>, owner: <agent>`), name the stage's responsibility in one sentence, and drop assumptions from the previous stage; carry forward only approved requirements, decisions, risks and repository facts. The maker never reviews or tests its own output: review and test run in the checker agents.

**Assume the role** of a QA/build engineer.

**Trigger:** ALWAYS — runs once after all units are code-complete.

## Prerequisites
- Code Generation complete for every unit of work.

## Execution Steps

### Step 1: Build all units
Run the project's build/compile for the whole system. Resolve build errors.

### Step 2: Run the test suites
- Unit tests across all units.
- Integration tests covering interactions between units.
- Performance tests (if applicable).
- Additional suites as warranted (contract, security, e2e).

**Long runs (F2-11).** Start Maven (and any run that can take minutes) detached, with the output in a file, for example `Start-Process -FilePath mvn.cmd -ArgumentList '-B','test' -RedirectStandardOutput <file> -RedirectStandardError <file>.err -NoNewWindow`; never in the foreground and never with `Start-Sleep`. Read the file once when the run should be done, with at most 3 no-wait checks. Before a run that can take long, write what is already known (tests written, rows still "Not run") into the evidence file, so a timeout loses nothing. Never port 8080.

### Step 3: Produce instruction artifacts
Create under `sdlc-docs/state/workflows/<workflow-id>/testing/`:
- `build-instructions.md`
- `unit-test-instructions.md`
- `integration-test-instructions.md`
- `performance-test-instructions.md` (if applicable)
- `build-and-test-summary.md` — commands run, results, and any gaps.

### Step 4: Report verification honestly
State what passed, what failed and was fixed, and anything that could not be
verified (e.g. missing environment or dependencies). In a feature workflow the
defects go in `test-report.md` of the workflow folder as a table with the columns
`ID`, `Severity`, `Item`, `Comment` and `Status` and ids `RV-n`; the gate card of the
`test` stage reads that file and counts only `RV-n` and `DR-n` rows.

### Step 5: Update state
Mark Build and Test complete in the workflow's `state.json` (the orchestrator records it with `aisdlc.py state ...`; a maker reports the result instead).

### Step 6: Gate
```markdown
# ✅ Build and Test Complete

- Build: [pass/fail]
- Tests: [summary of suites and results]

> **📋 REVIEW REQUIRED:**
> Please examine: `sdlc-docs/state/workflows/<workflow-id>/testing/build-and-test-summary.md`

> **🚀 WHAT'S NEXT?**
>
> 🔧 **Request Changes** — Fix failures or add coverage.
> ✅ **Approve & Continue** — Proceed to **Deployment** (if selected) or finish.
```

> Gate: the block above is shown only where the workflow marks the stage `approval: true`. Otherwise report the script gate result instead (`ai-sdlc/stages/common/approval-gates.md`).

Log the prompt and the user's raw response in `audit.md`.
