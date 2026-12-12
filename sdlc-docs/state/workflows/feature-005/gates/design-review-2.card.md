GATE CARD  feature-005  stage design-review  attempt 2  version v2 (023c90be)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (1):
- ADR-018/DR-11 Context, Decision Outcome (raw text map), AC-22: Query text the container rejects or alters before the controller runs is not covered: malformed percent esc...
Minors: 4 open, 17 resolved (not listed)
Changed since last gate (v1): adr/ADR-018-read-list-parameters-as-raw-text-and-validate-strictly-by-hand.md +7 -6, adr/ADR-019-filter-and-page-one-unlocked-copy-of-the-job-list.md +4 -3
    --- v1/adr/ADR-018-read-list-parameters-as-raw-text-and-validate-strictly-by-hand.md
    +++ now/adr/ADR-018-read-list-parameters-as-raw-text-and-validate-strictly-by-hand.md
    @@ -1,5 +1,5 @@
     ---
    -status: proposed
    +status: accepted
     date: 2026-12-12
    -decision-makers:
    +decision-makers: Rajagopal Aeruva
     feature: 5
    @@ -11,3 +11,3 @@
     
    -Spec: `sdlc-docs/state/workflows/feature-005/spec.md` (v0.3) · Related: ADR-004 (accepted, not edited), ADR-017 "Validate the status body by hand in the controller, before the service" (accepted, feature 3, same pattern for a request body), `sdlc-docs/knowledge/development/api-error-contract.md`
    +Spec: `sdlc-docs/state/workflows/feature-005/spec.md` (v0.3) Â· Related: ADR-004 (accepted, not edited), ADR-017 "Validate the status body by hand in the controller, before the service" (accepted, feature 3, same pattern for a request body), `sdlc-docs/knowledge/development/api-error-contract.md`
     
    @@ -76,4 +76,4 @@
     * NFR-1: messages contain no class or package name and not the rejected value (checked in the AC-11 and AC-22 assertions).
    -* Premise tests, one named test each, in `Feature5ParameterBindingPremiseTest` (precedent: `Adr017JacksonPremiseTest`), so that the reasoning is checked and not assumed. **Who and when:** the Architect schedules them in the plan as verification tasks `T-v…` before the controller build task. The Tester agent writes and runs them, independent of the Developer, and records the observed values as evidence. Expected values below are my assumptions about Spring and the container; each test asserts the value stated, and a different observed value is a failed premise, not a test to loosen.
    -  * `defaultNumberBindingAcceptsPlusPaddingHexAndLeadingZeros`: a typed `Long` and `Integer` request parameter gives `+1` → 1, ` 1` → 1, `0x10` → 16 and `010` → 10 (decimal; `010` differs between decimal 10 and octal 8, so the test shows which one Spring uses). This is the reason B fails.
    +* Premise tests, one named test each, in `Feature5ParameterBindingPremiseTest` (precedent: `Adr017JacksonPremiseTest`), so that the reasoning is checked and not assumed. **Who and when:** the Architect schedules them in the plan as verification tasks `T-vâ€¦` before the controller build task. The Tester agent writes and runs them, independent of the Developer, and records the observed values as evidence. Expected values below are my assumptions about Spring and the container; each test asserts the value stated, and a different observed value is a failed premise, not a test to loosen.
    +  * `defaultNumberBindingAcceptsPlusPaddingHexAndLeadingZeros`: a typed `Long` and `Integer` request parameter gives `+1` â†’ 1, ` 1` â†’ 1, `0x10` â†’ 16 and `010` â†’ 10 (decimal; `010` differs between decimal 10 and octal 8, so the test shows which one Spring uses). This is the reason B fails.
       * `emptyNumericParameterArrivesAsNull`: `page=` on a typed optional parameter arrives as `null` (reason B fails EC-5).
    @@ -132,3 +132,3 @@
     | DR-4 | Pros and Cons, Option E | Minor | The claim that Spring 6 raises an exception that `ApiExceptionHandler` does not map for a failed method-parameter constraint is framework behaviour with no premise test, and the Spring version is not named. Mark it unverified, or drop it: the other stated reason (cannot see repeated values or enforce the FR-11 order) already decides against E. | reviewer-agent (design) | Option E now rests on the repeated/empty/order reasons. The handler-mapping claim is kept only as a parenthetical marked unverified and not relied on. | Resolved |
    -| DR-5 | Confirmation, premise tests and "T-v…" tasks | Minor | Says who is to write and run the premise tests and when. The working agreement has the tester write tests; the plan does not exist yet. Also say what status the ADR takes if a premise test fails after a human has accepted it (amend, or supersede), because acceptance comes before those tests run. Note that Option A's choice does not depend on every premise (repeated and empty values are the decisive ones). | reviewer-agent (design) | Confirmation now says the Tester writes and runs the tests in plan tasks `T-v…` before the controller task; names the two premises A depends on; and states the route after acceptance (supersede if an A premise fails, otherwise log the fact and the human decides). | Resolved |
    +| DR-5 | Confirmation, premise tests and "T-vâ€¦" tasks | Minor | Says who is to write and run the premise tests and when. The working agreement has the tester write tests; the plan does not exist yet. Also say what status the ADR takes if a premise test fails after a human has accepted it (amend, or supersede), because acceptance comes before those tests run. Note that Option A's choice does not depend on every premise (repeated and empty values are the decisive ones). | reviewer-agent (design) | Confirmation now says the Tester writes and runs the tests in plan tasks `T-vâ€¦` before the controller task; names the two premises A depends on; and states the route after acceptance (supersede if an A premise fails, otherwise log the fact and the human decides). | Resolved |
     | DR-6 | Decision Outcome, "strict reader in the controller layer" | Minor | The reader's home is not named (own class in `controller`, static method on `JobController` as in ADR-017, or other). It sets the unit-test target, and whether a second list endpoint may reuse it (Consequences, last bullet). Name the placement so the plan can size the task. | reviewer-agent (design) | Placement named: own final class `JobListParameters` in `controller` with one static method and an immutable result holder, unit-tested directly; reuse by another endpoint is left to that endpoint's ADR. | Resolved |
    @@ -148 +148,2 @@
     | 2026-12-12 | DR-9: first rule names the new controller class that holds the `GET` (owner decision on ADR-019 DR-8). Status stays `proposed`. | Architect agent |
    +| 2026-12-12 | Accepted by Rajagopal Aeruva (owner, option 1 at design-review). Recorded by the assistant on the owner's instruction. Open items carried: ADR-018 DR-10..12, ADR-019 DR-19, DR-20; premises unverified until the premise tests run. | Rajagopal Aeruva |
    ... full diff: gates/design-review-2.diff
Waivers needing owner sign-off: none
