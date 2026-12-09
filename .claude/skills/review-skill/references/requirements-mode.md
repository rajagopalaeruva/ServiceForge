# Requirements mode

Checked against: the intent, earlier specs, `sdlc-docs/state/workflows/`, `sdlc-docs/knowledge/development/`, `spec-generation-skill`. Run `python .claude/skills/spec-generation-skill/scripts/lint_spec.py <spec>` first and record its result. The reviewer has no shell: the orchestrator runs it and passes the output in. If none was supplied, record "lint not checked" and do not treat the mechanical checks as passed.

- Every `FR` is one obligation, phrased "shall", and maps to a user story and at least one `AC`.
- Every `AC` is pass/fail Given/When/Then; no banned vague wording (fast, quickly, user-friendly, appropriate, adequate, etc., and/or, as needed, robust, flexible, easy, support, handle) unless quantified.
- Dependencies name a specific decision, rule or model, with what is relied on and what must not change.
- Out of scope names the next tempting feature.
- Edge cases cover boundary, just-beyond-limit, empty or missing, wrong type, unknown reference, forbidden state, duplicate and concurrent use, and error precedence is fixed.
- No requirement contradicts another, an accepted ADR or an active rule.
- No design or implementation choices appear in requirements.
- Every assumption and open question has a proposed default and an owner; nothing is silently guessed.
- Metrics have targets and a way to measure them; business KPIs are separated from measurable ones.

Example item: `RV-4 | AC-9 | Major | "handles invalid input" is vague; name the status and ApiError. | reviewer-agent (requirements) | | Open`
