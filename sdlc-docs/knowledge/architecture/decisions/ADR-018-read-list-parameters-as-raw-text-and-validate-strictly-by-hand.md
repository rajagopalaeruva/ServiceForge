---
status: accepted
date: 2026-12-12
decision-makers: Rajagopal Aeruva
feature: 5
drivers: [FR-3, FR-4, FR-6, FR-9, FR-10, FR-11, FR-17, FR-18, NFR-1, AC-10, AC-11, AC-12, AC-13, AC-14, AC-20, AC-21, AC-22, EC-1, EC-2, EC-3, EC-5, EC-6, EC-7, EC-8, EC-10, EC-11, EC-15, EC-16, EC-17, EC-18, EC-20, EC-21, EC-23]
supersedes:
---

# ADR-018: Read the list parameters as raw text and validate them strictly by hand

Spec: `sdlc-docs/state/workflows/feature-005/spec.md` (v0.3) Â· Related: ADR-004 (accepted, not edited), ADR-017 "Validate the status body by hand in the controller, before the service" (accepted, feature 3, same pattern for a request body), `sdlc-docs/knowledge/development/api-error-contract.md`

> **Numbering (decided by the owner, see ADR-018-Q-2).** The numbers 018 and 019 stay on this branch and are renumbered at merge. Branch `demo/sla-tracking` has different ADR-016 to ADR-018. Every citation of ADR-016 or ADR-017 in this ADR and in ADR-019 means this branch's ADRs from feature 3 (ADR-016 "Change job status under the existing parts-service lock", ADR-017 "Validate the status body by hand in the controller, before the service"), not the other branch's. Citations carry the title for that reason. Renumbering touches the file names, the H1s, the `_index.md` rows and the cross-references between ADR-018 and ADR-019.

## Context and Problem Statement

`GET /api/jobs` takes four optional query parameters: `status`, `technicianId`, `page`, `size`. The spec is stricter than a default Spring binding is likely to be:

* FR-17 / AC-20: a repeated parameter is a 400 naming that parameter.
* FR-18 / AC-22 / EC-17, EC-20, EC-21, EC-23: only an optional `-` plus decimal digits is accepted for the numbers. `+1`, spaces, `1.0`, `1e1`, `-`, `-0` and leading zeros such as `007` are 400. A `status` with a leading or trailing space is 400.
* FR-9 / AC-11 / EC-5: an empty value (`status=`, `page=`, `size=`) is 400, not "absent".
* FR-18 / AC-21: `technicianId` must fit 64 bits, `page` and `size` 32 bits, else 400 naming the parameter.
* FR-11 / AC-14 / EC-10: the first failing check in the order `status`, `technicianId`, `page`, `size` is the one reported, and all of them come before the 404 for an unknown technician.
* NFR-1 and `api-error-contract.md`: every 4xx carries an `ApiError` from the shared handler. No new local 400 mapping, no class name in the message, and (existing practice, ADR-004, ADR-017) the rejected value is not echoed.

Assumptions about Spring's default conversion, **as far as I know and not yet verified** (they are tested before the code relies on them, see Confirmation): for a typed `@RequestParam` (`Integer`, `Long`), Spring's number conversion trims whitespace, accepts a leading `+` and hex text such as `0x10`, accepts `007` as 7, turns an empty string into `null` (so the default would apply), and, when the parameter is repeated, takes the first value. If these hold, a default typed binding cannot meet FR-17, FR-18 or EC-5. The plan (WR-6, RV-5) carries the same assumption.

## Decision Drivers

* FR-17, FR-18, EC-5: repeated, padded, signed, empty and non-canonical values are all rejected.
* FR-11 / AC-14: one place decides the order of checks.
* NFR-1 / api-error-contract: 400 stays in `ApiExceptionHandler`; no controller-built `ApiError`.
* NFR-2: no new dependency.
* Blast radius: no change to the shared handler, Jackson settings or conversion for any existing endpoint (FR-13, FR-14, FR-15; Feature 1 to 3 tests unchanged, AC-12).
* Checkability: each rule has a request in AC-11, AC-14, AC-20, AC-21 or AC-22 that proves it.

## Considered Options

* Option A: Read all query parameters as raw text (`MultiValueMap<String, String>`) and validate them in one strict reader in the controller layer. It checks in the FR-11 order, throws `InvalidRequestException` naming the parameter, and returns validated values. The unknown technician is checked after it (404).
* Option B: Typed `@RequestParam` (`JobStatus`, `Long`, `Integer`) with Spring's default conversion, plus extra checks where the default is too lenient.
* Option C: `@RequestParam String` per parameter, parsed by hand. A repeated parameter reaches the method as one comma-joined string, so it fails the strict check by accident.
* Option D: Register strict converters or formatters for `Long`, `Integer` and `JobStatus` application-wide (`WebMvcConfigurer`).
* Option E: Typed or `String` parameters with Bean Validation (`@Validated` on the controller, `@Pattern` on the parameters), mapped by a new handler method.

## Decision Outcome

Chosen option: "A", because it is the only option that sees exactly what the client sent (empty value, repeated value, padding) and so meets FR-17, FR-18 and EC-5 and the FR-11 order in one place, without touching the shared handler or any other endpoint's conversion.

Rules that follow from it:

* The `GET /api/jobs` method lives in a new controller class (working name `JobListController`, in `controller`, decided in ADR-019), not in `JobController`. Its method takes the raw parameter map, not typed parameters. It hands the map to the strict reader and then calls the service.
* Placement of the strict reader: its own final class in the `controller` package (working name `JobListParameters`), with one static method that takes the raw map and returns a small immutable holder of the four validated values. It is not a method on the controller class, so its rules are unit-tested directly without the web layer. Whether a second list endpoint reuses it is decided by that endpoint's own ADR (see Consequences). The plan sizes it as one class plus its test class.
* Per parameter, in the order `status`, `technicianId`, `page`, `size`: if present more than once, 400 naming it (FR-17); if present with text that is not accepted, 400 naming it (FR-9, FR-18). Absent means default (`page` 0, `size` 20) or no filter. A present empty value is not absent.
* `status` must equal a `JobStatus` name exactly (case-sensitive, no padding). `technicianId` is parsed as a 64-bit signed value, `page` and `size` as 32-bit signed values, from text that matches an optional `-` followed by digits with no leading zero (`0` alone is accepted; `-0`, `007`, `-` are not). Range is checked on the parsed value, so an out-of-range number is 400 naming the parameter and never a 500. `size` is then range-checked 1 to 100 and `page` at least 0 (FR-6). The exact pattern is the Developer's, within these rules.
* The 400 goes through `InvalidRequestException` and the existing `handleInvalidRequest` (ADR-004). The message names the parameter and does not echo the value. Wording follows the existing "Invalid value for parameter 'x'" form.
* Unknown technician (FR-10) is `NotFoundException` with message "No technician with id N", thrown after all four parameters pass.
* **Rule: query parameters other than the four are ignored** (decided by the owner, ADR-018-Q-1). Names are matched case-sensitively, so `Status=x`, `sort=id` and a repeated unknown name such as `foo=1&foo=2` are all ignored: no 400, no effect on the result. The reader looks up only the four names. This rule is **a spec gap**: spec v0.3 has no FR, AC or EC for it. The BA may add one under change control (optional; this ADR does not edit the spec). Until then it has no AC, and the check is the named test `unknownQueryParametersAreIgnored` (see Confirmation).

### Consequences

* Good: one place decides what a valid value is, so FR-11 order and FR-17 are testable against one reader.
* Good: no change to `ApiExceptionHandler`, to Spring conversion, or to any existing endpoint's 400 body (FR-13 to FR-15).
* Bad: the parameters have no compile-time types in the controller signature, and the strict reader is hand-written code with its own tests (the same trade-off ADR-017 accepted for the status body).
* Bad: this endpoint does not document its parameters through typed `@RequestParam` names. A later OpenAPI tool would not see them. None is in the repo today.
* Rules out: relying on Spring's default conversion for these parameters.
* Neutral / follow-up: a later `sort` parameter (D-1) adds a fifth checked parameter to the same reader and a new FR-11 position; that is a spec change. If a second list endpoint needs the same strictness, a human decides in its own ADR whether to share the reader.

### Confirmation

* AC-10, AC-11, AC-13, AC-14, AC-20, AC-21, AC-22 and the edge cases EC-1, EC-2, EC-3, EC-5, EC-6, EC-7, EC-8, EC-10, EC-11, EC-15, EC-16, EC-17, EC-18, EC-20, EC-21, EC-23: each request gives the stated status and, for a 400, an `ApiError` naming the parameter. AC-20 and AC-21 also assert the store is unchanged.
* Reader unit tests (own test class, no web layer) cover each FR-18 pattern rule and range, so the reader is checked apart from the HTTP tests.
* The ignore rule (no AC): test `unknownQueryParametersAreIgnored`. `?foo=1`, `?sort=id`, `?Status=x` and `?foo=1&foo=2` each return the same 200 body as the request without them.
* FR-10 / AC-12: AC-12 below covers the unchanged suites; the 404 after the parameter checks is AC-13 and AC-14.
* AC-14: `status=BOGUS&technicianId=abc&page=-1&size=0` names `status`; `technicianId=999&size=0` names `size` (400 before 404).
* NFR-1: messages contain no class or package name and not the rejected value (checked in the AC-11 and AC-22 assertions).
* Premise tests, one named test each, in `Feature5ParameterBindingPremiseTest` (precedent: `Adr017JacksonPremiseTest`), so that the reasoning is checked and not assumed. **Who and when:** the Architect schedules them in the plan as verification tasks `T-vâ€¦` before the controller build task. The Tester agent writes and runs them, independent of the Developer, and records the observed values as evidence. Expected values below are my assumptions about Spring and the container; each test asserts the value stated, and a different observed value is a failed premise, not a test to loosen.
  * `defaultNumberBindingAcceptsPlusPaddingHexAndLeadingZeros`: a typed `Long` and `Integer` request parameter gives `+1` â†’ 1, ` 1` â†’ 1, `0x10` â†’ 16 and `010` â†’ 10 (decimal; `010` differs between decimal 10 and octal 8, so the test shows which one Spring uses). This is the reason B fails.
  * `emptyNumericParameterArrivesAsNull`: `page=` on a typed optional parameter arrives as `null` (reason B fails EC-5).
  * `repeatedScalarParameterTakesFirstValue`: `page=0&page=1` on a typed `Integer` gives 0 and no error (reason B fails FR-17).
  * `rawParameterMapKeepsEmptyAndRepeatedValues`: with `MultiValueMap<String, String>`, `status=` arrives as one empty string, a bare `status` as one empty string or no value (the test records which; the reader treats both as present and empty, so 400), and `size=5&size=6` as two values (premise for A, decisive).
  * `percentEncodedPaddingArrivesDecoded`: `%201` arrives as ` 1`, `1%20` as `1 `, a literal `+1` as ` 1` (query-string decoding turns `+` into a space) and `%2B1` as `+1`. The strict reader then rejects all four with 400 naming the parameter (AC-22). The decoding values are asserted as stated; if the container decodes `+` differently, the test fails and the observed value is recorded, and the reader assertion (400) must still hold.
* Which premises A depends on: only `rawParameterMapKeepsEmptyAndRepeatedValues` and `percentEncodedPaddingArrivesDecoded`. The first three tests support the reasons against B, C and D. If one of them fails, the choice of A stands.
* **If a premise test fails (tests run after a human may have accepted this ADR):** an accepted ADR is not edited. (1) If a premise A depends on fails, the Architect writes a superseding ADR and the human decides. (2) If only a reason against B, C or D fails (for example Spring turns out to reject `+1`), A still stands. The Developer records the observed fact in the feature decisions log and tells the Reviewer, and the human decides whether a superseding ADR is wanted. While this ADR is `proposed`, the Architect amends it and notes the change in History.
* AC-12: Feature 1 to 3 suites pass unchanged (no shared conversion changed).

## Pros and Cons of the Options

### Option A: Raw text map, strict reader in the controller layer

* Good, because empty, repeated and padded values are all visible (FR-17, FR-18, EC-5).
* Good, because the check order and the 400 mapping are in one place (FR-11, NFR-1).
* Bad, because it is hand-written and untyped at the signature. It needs its own tests for every rule in FR-18.

### Option B: Typed `@RequestParam` with default conversion

* Good, because it is the least code and fully typed.
* Bad, because the default is likely to accept `+1`, padding, hex and leading zeros, to treat an empty value as absent, and to take the first of repeated values (to be confirmed by the premise tests). Fails AC-20, AC-22 and EC-5 as written.
* Bad, because extra checks added on top would need the raw text anyway, which is Option A.

### Option C: `String` parameters parsed by hand

* Good, because empty and absent are distinguishable and the numbers can be parsed strictly.
* Bad, because a repeated parameter is detected only because Spring joins the values with a comma, a conversion rule this ADR would depend on (to be confirmed by test), and the FR-11 order is spread over four method parameters.

### Option D: Strict converters registered application-wide

* Good, because the controller keeps typed parameters.
* Bad, because it changes conversion for every existing `Long` and `Integer` path and query value, including `jobId` and `{id}`, and so changes 400 bodies Features 1 to 3 already return (FR-13 to FR-15). It still cannot see an empty or repeated value.

### Option E: Bean Validation on the parameters

* Good, because the rules read as annotations.
* Bad, because with typed parameters it cannot see repeated values or an empty value, and it cannot enforce the FR-11 order across parameters, since each constraint is checked on its own. These reasons decide against E. (A further possible cost, a new handler method in the shared `ApiExceptionHandler` for constraint failures on method parameters, depends on Spring behaviour that no premise test here checks. It is unverified and this ADR does not rely on it.)

## More Information

* Revisit when: Spring or Boot is upgraded and a premise test starts to fail, a second list endpoint needs the same rules, or `sort` is added (D-1).
* Questions (IDs are prefixed so they are not confused with the spec's Q-1 to Q-11). Decisions below were given by the owner in the conversation and recorded here by the assistant on the owner's instruction. The date is the latest date in the repo records; no clock was available.
  * ADR-018-Q-1 (was Q-1): are query parameters other than the four ignored? **Resolved 2026-12-12 (Rajagopal Aeruva): yes, ignored.** Now an explicit rule in Decision Outcome. Spec gap for the BA to optionally add; the spec is not edited here.
  * ADR-018-Q-2 (was Q-2, covers ADR-019 too): the final ADR numbers. **Resolved 2026-12-12 (Rajagopal Aeruva): the numbers stay 018 and 019 and are renumbered at merge.** Citations of ADR-016 and ADR-017 mean this branch's feature 3 ADRs; the other branch has different ones (see the note under the title).

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Number note under the title, Open question Q-2 | Question | ADR numbers 018 and 019 collide with different ADRs on `demo/sla-tracking`. The same branch also holds a different ADR-016 and ADR-017, and this ADR and ADR-019 cite ADR-016 and ADR-017 by number (Related line, Decision Drivers, Consequences). If the owner renumbers only 018 and 019, those two citations will still point at the wrong ADR after a merge. Owner to decide the numbers and say how ADR-016 and ADR-017 are to be cited (by title as well as number, for example). Not a Blocker by instruction. | reviewer-agent (design) | Owner decided: numbers stay 018 and 019, renumber at merge; ADR-016 and ADR-017 citations mean this branch's feature 3 ADRs and now carry their titles. Note under the title rewritten; ADR-018-Q-2 set to Resolved. | Resolved |
| DR-2 | Decision Outcome, last rule; Open question Q-1 | Question | "Query parameters other than the four are ignored" is a behaviour rule the spec v0.3 does not state. No AC or EC covers it and Confirmation has no check for it, so it would be untested. Owner (via the BA) to say: ignore, or reject with 400. If ignore, either add a spec row or record "no AC, covered by a named test in the plan". If reject, the spec changes under change control and this ADR's reader changes. | reviewer-agent (design) | Owner decided: ignore. Now an explicit rule (case-sensitive names, repeated unknown names ignored), named as a spec gap for the BA to optionally add, and checked by the named test `unknownQueryParametersAreIgnored` in Confirmation. Spec not edited. ADR-018-Q-1 Resolved. | Resolved |
| DR-3 | Context (Spring default conversion), Confirmation, test `defaultNumberBindingAcceptsPlusPaddingHexAndLeadingZeros` and `percentEncodedPaddingArrivesDecoded` | Minor | Two weaknesses in the premise tests. (a) The leading-zero case uses `007`, which reads as 7 under both decimal and octal parsing, so it cannot show how Spring treats `010`. Use a value where octal and decimal differ, and assert the actual result. (b) `percentEncodedPaddingArrivesDecoded` accepts "whichever the container does", so it has no fixed expected outcome. State the expected values to assert (or say the test records the observed value and the strict-reader rejection is the assertion). | reviewer-agent (design) | (a) Test now uses `010` and asserts 10 (decimal) plus fixed values for `+1`, ` 1`, `0x10`. (b) Fixed expected decoded values stated (`%201`, `1%20`, `+1`, `%2B1`), with the 400 from the reader as the second assertion. | Resolved |
| DR-4 | Pros and Cons, Option E | Minor | The claim that Spring 6 raises an exception that `ApiExceptionHandler` does not map for a failed method-parameter constraint is framework behaviour with no premise test, and the Spring version is not named. Mark it unverified, or drop it: the other stated reason (cannot see repeated values or enforce the FR-11 order) already decides against E. | reviewer-agent (design) | Option E now rests on the repeated/empty/order reasons. The handler-mapping claim is kept only as a parenthetical marked unverified and not relied on. | Resolved |
| DR-5 | Confirmation, premise tests and "T-vâ€¦" tasks | Minor | Says who is to write and run the premise tests and when. The working agreement has the tester write tests; the plan does not exist yet. Also say what status the ADR takes if a premise test fails after a human has accepted it (amend, or supersede), because acceptance comes before those tests run. Note that Option A's choice does not depend on every premise (repeated and empty values are the decisive ones). | reviewer-agent (design) | Confirmation now says the Tester writes and runs the tests in plan tasks `T-vâ€¦` before the controller task; names the two premises A depends on; and states the route after acceptance (supersede if an A premise fails, otherwise log the fact and the human decides). | Resolved |
| DR-6 | Decision Outcome, "strict reader in the controller layer" | Minor | The reader's home is not named (own class in `controller`, static method on `JobController` as in ADR-017, or other). It sets the unit-test target, and whether a second list endpoint may reuse it (Consequences, last bullet). Name the placement so the plan can size the task. | reviewer-agent (design) | Placement named: own final class `JobListParameters` in `controller` with one static method and an immutable result holder, unit-tested directly; reuse by another endpoint is left to that endpoint's ADR. | Resolved |
| DR-7 | Front matter `drivers`, `_index.md` row for ADR-018 | Minor | Traceability. (a) Decision Outcome and Confirmation rely on FR-10, AC-12, AC-13 and EC-1 to EC-23, which are not in `drivers`. (b) The `_index.md` Drivers cell does not match the front matter: it adds EC-16 and EC-19 (404 and paging cases, not parameter-reading) and omits EC-3 and EC-6. Make the two lists agree and match what the ADR decides. | reviewer-agent (design) | Front matter now adds FR-10, AC-10, AC-12, AC-13, EC-1, EC-2, EC-7, EC-11, EC-16; Confirmation names each EC instead of "EC-1 to EC-23"; the `_index.md` Drivers cell copies the same list (EC-19 dropped, it belongs to ADR-019). | Resolved |
| DR-8 | `_index.md` (Feature 5 additions) | Minor | (a) The intro sentence lists only ADR-001 to ADR-005, ADR-016 and ADR-017. (b) The "Developer gate" section has a paragraph for Features 2 and 3 but none for Feature 5. (c) The open-question IDs Q-1, Q-2, Q-3 (F5) reuse numbers the spec already uses (spec Q-1 to Q-11), and the ADR bodies use the bare IDs. Prefix them in the ADRs and the index (for example ADR-Q-1) so a reader cannot confuse them with spec questions. | reviewer-agent (design) | `_index.md`: intro lists ADR-018 and ADR-019, a Feature 5 Developer gate paragraph added, questions renamed ADR-018-Q-1, ADR-018-Q-2, ADR-019-Q-1 and set Resolved. The ADR bodies use the same IDs. | Resolved |
| DR-9 | Decision Outcome, first rule ("The controller method takes the raw parameter map") | Minor | Which controller class holds the `GET` method is not named. ADR-019 DR-8 shows that adding it to `JobController` with a new service dependency breaks `BookingOverlapRegressionTest` (compile). If ADR-019 moves the GET to a new controller class, this rule and the `_index.md` text "One `@GetMapping` on the existing `/api/jobs` controller" (Feature 5 table, first row) need the same wording. Re-check after ADR-019 DR-8 is resolved. | reviewer-agent (design) | Owner answered no to editing unlisted tests (ADR-019 DR-9) and chose the new controller class (ADR-019 DR-8). The first rule now names the new controller; the reader's placement (`JobListParameters` in `controller`) still fits. The `_index.md` first row of the Feature 5 table is reworded to match. | Resolved |
| DR-10 | Confirmation, premise test `percentEncodedPaddingArrivesDecoded` | Minor | The decoded values asserted (`+1` arrives as ` 1`, `%2B1` as `+1`) depend on the test harness. MockMvc `.param(...)` skips URL decoding, and a MockMvc URI template leaves a literal `+` as `+`. Only a real HTTP request to the full context on the random port (A-3) goes through the container's query decoding. Name the harness in the test description so the asserted values are not decided by the tool. The reader's 400 assertion holds in every case. I ran nothing; this is from reading the ADR and the existing test setup. | reviewer-agent (design) | | Open |
| DR-11 | Context, Decision Outcome (raw text map), AC-22 | Question | Query text the container rejects or alters before the controller runs is not covered: malformed percent escapes (`%zz`, a trailing `%`), characters illegal in a query string, invalid UTF-8. Depending on the container this gives a 400 with a non-`ApiError` body, or a dropped parameter that then reads as absent and returns 200. NFR-1 says every 4xx from this endpoint is an `ApiError`, and the spec has no case for it. Owner or BA: record it as known behaviour with no code, or add a case. Proposed default: record the observed behaviour once as Tester evidence and treat it as a known gap. Not a Blocker. Unverified: I could not run a request. | reviewer-agent (design) | | Open |
| DR-12 | Front matter `drivers`, Decision Drivers | Minor | The Decision Drivers list names NFR-2 (no new dependency), but `drivers` and the `_index.md` cell do not. ADR-019 lists it. Add it to both, or drop it from the body. | reviewer-agent (design) | | Open |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-12 | Proposed. Date is the latest date in the repo records; no clock was available to the Architect. | Architect agent |
| 2026-12-12 | Revised after design review (DR-1 to DR-8): numbering and citation note, explicit ignore rule and its test, reader placement, premise test values and ownership, Option E claim marked unverified, drivers and index aligned, questions prefixed and resolved on the owner's decisions. Status stays `proposed`. | Architect agent |
| 2026-12-12 | DR-9: first rule names the new controller class that holds the `GET` (owner decision on ADR-019 DR-8). Status stays `proposed`. | Architect agent |
| 2026-12-12 | Accepted by Rajagopal Aeruva (owner, option 1 at design-review). Recorded by the assistant on the owner's instruction. Open items carried: ADR-018 DR-10..12, ADR-019 DR-19, DR-20; premises unverified until the premise tests run. | Rajagopal Aeruva |
