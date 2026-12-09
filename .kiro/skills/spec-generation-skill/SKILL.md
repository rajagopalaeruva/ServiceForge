---
name: spec-generation-skill
description: Use whenever turning a raw feature intent into a committed requirements specification under sdlc-docs/state/workflows/feature-NNN/. This is the BA agent's primary skill — load it before writing or revising any spec. Defines the template, requirement-quality rules, traceability, and the review/approval lifecycle.
---

# Spec Generation Skill

## When to use this

- A "develop this feature" instruction arrives and no spec exists yet under `sdlc-docs/state/workflows/feature-NNN/` (create it).
- A human reviewer has annotated an existing spec, or a requirement must change (revise it under change control — see "Review, approval and change control").

## When NOT to use this, and on failure

- Do not use it for bugs (use `bug-analysis-skill`; a requirement gap found there comes back here as a change), for ADRs, or for code.
- Do not use it to rewrite Feature 1's grandfathered spec or to edit an `Approved` spec without change control.
- If the intent is too vague to write verifiable ACs, do not guess: write the `Q-n` with a proposed default and mark the dependent requirements `Proposed`.
- If a prior feature's decision log that the new feature depends on cannot be found or does not fix the value you need, raise it as a `Q-n` to the human; do not invent the decision.
- If `scripts/` traceability checks fail to run, say so; do not mark the matrix complete.

## Standards this skill applies

This is a lightweight application of widely used SDLC requirements practice, scaled to a training repo:

- **ISO/IEC/IEEE 29148** requirement qualities — every requirement is *necessary, unambiguous, complete, singular, feasible, verifiable, consistent and traceable*.
- **User stories (INVEST)** with **Given/When/Then** acceptance criteria (BDD style).
- **MoSCoW** prioritisation (Must / Should / Could / Won't-this-time).
- **ISO/IEC 25010** quality characteristics as the checklist for non-functional requirements.
- **Requirements traceability matrix (RTM)** from story to requirement to acceptance criterion to test.
- **Formal review and baselining** — a human inspects and approves before development starts; later changes go through change control.

## The one-file rule

Every feature has exactly **one** spec file: `sdlc-docs/state/workflows/feature-NNN/spec.md`. It is the complete requirements document. Do not create a second requirements file for the same feature — two files drift apart. (Feature 1 uses the earlier short format and is grandfathered; do not rewrite it.)

## Requirement-writing rules

1. **Unique, stable IDs.** `US-n` (user story), `FR-n` (functional requirement), `AC-n` (acceptance criterion), `EC-n` (edge case), `NFR-n` (non-functional), `M-n` (metric), `DEP-n` (dependency), `A-n` (assumption), `R-n` (risk), `Q-n` (open question), `D-n` (deferred decision), `RV-n` (review annotation). IDs are never reused or renumbered; a removed item is marked *Withdrawn*, not deleted.
2. **"Shall" statements.** Write `FR`/`NFR` as "The system shall …". One obligation per statement (singular). Use *shall* for mandatory behaviour; priority lives in the MoSCoW column, not in the verb.
3. **Verifiable.** Every `FR` maps to at least one `AC`. An `AC` is a pass/fail Given/When/Then a tester can turn into one test. If it cannot be phrased pass/fail, do not write it — raise a `Q-n` instead.
4. **Banned vague wording** unless quantified: *fast, quickly, user-friendly, appropriate, adequate, etc., and/or, as needed, robust, flexible, easy, support, handle*. Replace with a number, a status code, a named field, or an observable outcome.
5. **No design or implementation.** State observable behaviour and constraints, not classes, endpoints' internal structure, or algorithms. An HTTP status or an existing contract (e.g. `ApiError`) is a *behavioural* requirement and is allowed; choosing a class or URL path is the Developer's job.
6. **Consistency.** No two requirements may conflict, and nothing may contradict a decision in `sdlc-docs/state/workflows/` or a rule in `sdlc-docs/knowledge/development/` unless a dependency row explicitly supersedes it.
7. **Do not guess.** Every ambiguity becomes a `Q-n` with a *proposed default* and the requirement that depends on it is marked `Proposed`. Never silently pick one reading.

## The template

Load `references/spec-template.md` (in this skill's folder) when you create a spec and copy it. It must be followed; sections may say "None" but may not be omitted. Row shapes and good/bad examples are in `references/examples.md`.

Section order: header table, 1 Business context, 2 Glossary/assumptions/constraints, 3 Dependencies, 4 User stories, 5 Functional requirements, 6 Acceptance criteria, 7 Edge cases, 8 NFRs, 9 Metrics, 10 Risks and open questions, 11 Traceability matrix, 12 Review and approval, 13 Change log.

## Deterministic checks (run, do not eyeball)

Run the script below if you have a shell. If you do not (the BA has none), ask the orchestrator to run it and pass the output back; the orchestrator runs it for you per `orchestrator-agent.md`. Do not claim the checks passed without output.

```
python .claude/skills/spec-generation-skill/scripts/lint_spec.py sdlc-docs/state/workflows/feature-NNN/spec.md [--json]
```

It checks duplicate IDs, FR with no AC, AC with no or unknown FR (errors, exit 1) and banned vague wording in FR/AC/NFR rows (warnings). Fix every error before handing over; fix or quantify warnings. If it cannot run, say so; do not claim the checks passed.

## How to fill in "Depends on" / section 3 correctly

Never write "the previous feature". Open that feature's file under `sdlc-docs/state/workflows/` and name the *specific* decision (by its heading) and the value it fixes — e.g. "Feature 1, *Decision: buffered interval detection* — a booked job occupies `[start, end + 45 min)`". State what this feature *relies on* and what it *must not change*. If the real dependency is on a model or status (e.g. a job being `SCHEDULED`), say that rather than naming an unrelated decision. Also list any applicable `sdlc-docs/knowledge/development/*.md` file.

## How to fill in "Out of scope" correctly

Ask: what is the next, obviously related feature someone might be tempted to fold in? Name it explicitly (e.g. releasing a reservation, low-stock alerts). This keeps two related features from silently becoming one over-scoped build.

## How to fill in acceptance criteria, edge cases and metrics

- Cover, for every input: valid, boundary (exact limit), just-beyond-limit, empty/missing, wrong type, unknown reference, forbidden state, repeated/duplicate, and concurrent use. Record each in section 7 even when the answer is "rejected with 400".
- Fix the **error precedence** when a request can have several problems, so outcomes are deterministic and testable.
- State exact HTTP status and error contract for every rejection, and that rejected requests change no state.
- A metric must have a target and a measuring method. If it cannot be measured in this build, label it an outcome KPI.
- Seed data a tester needs for deterministic assertions is a requirement; specify it (mark `Proposed` until confirmed).

## Review, approval and change control

Status lifecycle: `Draft → In Review → Approved → Implemented → Verified`.

- The **BA agent** produces `Draft`/`In Review` documents only. **Only a human** may set `Approved`, by completing the sign-off table in section 12. The BA must never fabricate a reviewer, a decision or a date.
- Seed section 12 with annotations for every open `Q-n` and every `Proposed` item that needs a decision, with `Raised by: BA-agent`, `Status: Open`.
- When a human annotates, resolve each `RV-n` (change the requirement, or record why not), bump the version, add a change-log row, and leave the document `In Review` until the human signs off.
- After `Approved`, any change to a requirement is a **change request**: the BA revises the spec, bumps the major version, logs it, and the human re-approves before the Developer proceeds. The Developer and Tester never edit requirements; they raise defects against the spec back to the BA.
- Developer sets `Implemented`; Tester sets `Verified`.

## Quality gate before handing to the human (self-review checklist)

- [ ] Every section present; no placeholder text.
- [ ] Every `FR` has ≥1 `AC`; every `AC` traces to an `FR`; every `US` has ≥1 `FR`.
- [ ] Every Must `AC` is pass/fail and uses no banned vague wording.
- [ ] Error statuses and precedence are specified; rejected requests are stated to cause no state change.
- [ ] Dependencies name a specific decision/rule/model, with "relies on" and "must not change".
- [ ] Out of scope names the next tempting feature.
- [ ] Each `Q-n` has a proposed default and a matching `RV-n`.
- [ ] Traceability matrix is complete; metrics have targets and methods.
- [ ] Status is `In Review` (never `Approved`).
