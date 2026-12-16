---
name: review-skill
description: Use whenever reviewing a pipeline artifact (spec, ADR, work plan or code change). This is the Reviewer agent's primary skill. Defines the five review modes, the checklist for each, severity levels and the review-log formats.
---

# Review Skill

## When NOT to use this, and on failure

- Do not use it for a standalone code diff review outside a plan task; that is `code-review-skill`.
- Do not use it to write or fix an artifact, or to set `Approved` or `accepted`.
- If the artifact, or a file the mode names (spec, ADRs, rules, plan), cannot be read, say so and stop; do not review from memory.
- If `python ai-sdlc/scripts/pipeline.py plan --feature <n>` fails to run, as opposed to reporting a finding, record it as "not checked" and raise a Question; do not treat it as a pass.
- If the mode is unclear, ask which of the five modes applies.

## Principles

1. **Question and give feedback; do not fix.** The maker revises. The reviewer checks the revision.
2. **Cite and be specific.** Every item names an ID, section or line and what would resolve it.
3. **Check against sources, not impressions.** Read the files the mode names. State what you checked.
4. **"No issues" is a result only with the list of checks behind it.**
5. **A human still decides.** Reviewer output is input to that decision, not a substitute.

## Severity

| Severity | Meaning | Effect |
|---|---|---|
| Blocker | A defect that must be resolved before a human accepts (a missing option, an uncovered Must requirement, a conflict with an accepted ADR or rule, an untestable criterion) | The artifact cannot be accepted or approved while open |
| Major | A real weakness that should be fixed (a vague driver, an unstated assumption, a missing edge case) | Should be resolved; the human may accept with a recorded reason |
| Minor | Clarity or consistency | Optional |
| Question | A decision or fact only someone else can supply | Needs an answer; becomes Blocker if the artifact cannot be accepted without it |

## Log formats

**ADR (design mode)**, a table in the ADR under `## Design review`:

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Considered Options, Option B | Major | Option B's disadvantage is not tied to a driver. Name which driver it fails. | reviewer-agent (design) | | Open |

**Spec, plan, code, migration (requirements, plan, code, migration modes)**, in the artifact's existing review table (`RV-n`; for migration mode a `## Review` section at the end of the artifact). For code mode add the task ID at the start of the Item cell (`T-2: …`). Status values: Open, Resolved, Rejected (with a reason), Carried (the owner accepted it open at an earlier gate). Only the maker writes a Resolution; the reviewer confirms it. Every review table, including one in a separate review file (`design/design-review.md`, `review/code-review.md`), uses the seven-column header above in that order; the gate card reads columns by header name and reports a table it cannot read as NOT READABLE. A check that passed has Severity `n/a`.

## Modes

Pick the mode from the artifact, then read only that file (do not load the others):

| Artifact | Mode | Read |
|---|---|---|
| Feature spec | Requirements | `references/requirements-mode.md` |
| ADR | Design | `references/design-mode.md` |
| Work plan | Plan | `references/plan-mode.md` |
| Code change for a plan task | Code | `references/code-mode.md` |
| Migration stage artifact | Migration | `references/migration-mode.md` |

Each file lists what the mode is checked against, the checklist and an example log item.

## After the review

Report counts by severity, list the Blockers and Questions, and state what you checked. The maker resolves; you re-review once per revised version. The human accepts or approves only when no Blocker is open. The gate card (`aisdlc.py state card`) already runs the script checks (state check, entry gate, plan coverage, traceability): do not repeat them; review the judgment items only.
