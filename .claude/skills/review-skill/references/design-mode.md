# Design mode

Checked against: the spec, `sdlc-docs/knowledge/architecture/decisions/_index.md` and related ADRs, `sdlc-docs/knowledge/development/`, `AGENTS.md`, `build-code-skill`, `adr-generation-skill`.

- The ADR passes the significance test and is one decision.
- Context states a problem, not the solution, and cites requirement IDs that exist.
- At least two real options, each compatible with `AGENTS.md` (no database, no external service, constructor injection).
- Every option is judged against named drivers; every option, including the chosen one, has a real disadvantage.
- The chosen option follows from the drivers; the stated reason is the decisive one.
- Consequences include what the decision rules out and what a later feature must do.
- Confirmation names `AC-`/`EC-`/`NFR-` IDs or a review item a tester can check.
- No conflict with an accepted ADR, a rule, or `AGENTS.md`; any departure is called out and superseding is proposed.
- Claims about library or framework behaviour that are not proved are marked unverified and have a verification task or test named.
- If the decision adds, removes or renames a field of an existing response or schema, search the existing tests for assertions that pin that shape (field-name sets, exact JSON, field counts); the ADR's Consequences section lists them and says whether the spec lets the task change them. Raise a missing test as a Major (F1-6).
- A revisit trigger is stated and observable.
- Open questions have a proposed default and an owner.

Example item (goes in the ADR's `## Design review` table): `DR-1 | Considered Options, Option B | Major | Option B's disadvantage is not tied to a driver. Name which driver it fails. | reviewer-agent (design) | | Open`
