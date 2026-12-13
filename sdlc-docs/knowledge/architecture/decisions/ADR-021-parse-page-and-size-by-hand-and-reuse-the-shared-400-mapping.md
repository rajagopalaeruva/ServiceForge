---
status: accepted
date: 2026-12-13
decision-makers: Rajagopal Aeruva (recorded by the assistant on the owner's instruction, 2026-12-13)
feature: 6
drivers: [FR-3, FR-4, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, FR-13, FR-16, FR-17, FR-19, NFR-2, AC-11, AC-6 to AC-10, AC-14 to AC-16, AC-25 to AC-29]
supersedes:
---

# ADR-021: Parse `page` and `size` by hand from the raw query values and reuse `InvalidRequestException` for the 400

Spec: `sdlc-docs/state/workflows/feature-006/spec.md` · Related: ADR-004 (one handler maps errors), ADR-005 and ADR-017 (strict hand parsing on one request, Jackson and shared handler unchanged), `api-error-contract.md`

## Context and Problem Statement

The spec fixes strict parameter rules: integer form only (optional `-`, ASCII digits, 32-bit range; `+1`, ` 1`, `1e2`, empty value rejected; `007` is 7; `-0` is 0) (FR-10, A-17); a repeated `page` or `size` is 400 (FR-12); `page` is checked before `size` (FR-17); an unknown technician is 404 before any parameter check (FR-16); every 400 names the parameter and leaks no class or package name (FR-11, NFR-2); nothing is changed on rejection (FR-19). Spring's default binding of `@RequestParam Integer` does not meet these rules, and the order "404 first, then page, then size" is easy to get wrong if binding happens before the controller body runs.

## Decision Drivers

* FR-3, FR-4: zero-based `page` and the defaults (0 and 20) when a parameter is omitted.
* FR-7, FR-8, FR-9: `size` above 100 or below 1 and a negative `page` are 400, not clamped.
* FR-13, AC-11: other query parameters are ignored.
* FR-10, AC-9, AC-28: exact accepted and rejected forms, including `+1`, a padded value, an empty value and `-0`.
* FR-12, AC-10, AC-26: repeated parameters detected.
* FR-16, AC-15, AC-27: 404 wins over every paging error.
* FR-11, NFR-2: `ApiError` body, parameter named, nothing internal.
* Convention: errors go through the shared `ApiExceptionHandler`; no second handler for one endpoint (ADR-004).

## Considered Options

* Option A: inject `HttpServletRequest` into the controller method and read the values with `request.getParameterValues("page")` and `request.getParameterValues("size")` (a `String[]` straight from the servlet container, with no Spring conversion). Check the technician first, then parse by hand and throw the existing `InvalidRequestException`.
* Option B: declare `@RequestParam(defaultValue=...) Integer page, Integer size` and rely on Spring conversion plus the existing `MethodArgumentTypeMismatchException` handler.
* Option C: bean validation (`@Min`, `@Max`) on the parameters.
* Option D: declare `@RequestParam(required = false) String page, String size` (typed `String`, so binding cannot fail and the 404 check still runs first) and parse by hand in the controller body.

## Decision Outcome

Chosen option: "Option A: hand parsing from `getParameterValues` that throws `InvalidRequestException`", because it sees each repeated value separately, so the message can say the parameter was repeated, and it does not depend on how Spring joins repeated values into one `String`. No spec requirement separates A from D: FR-12 and AC-10 need only a 400 that names the parameter, and D meets that. The reasons for A are message wording and independence from Spring's joining, set against D's more readable signature. The margin is small. Option D is viable (unverified, see below) and is the fallback if the test for Option A's mechanism fails.

Where the rules live: one private helper in `TechnicianController` (the precedent is ADR-017, which validates the status body by hand in the controller) parses a parameter and throws `InvalidRequestException`. The service receives two `int` values and applies no parsing. The same helper applies all rules, `page` first and then `size` (FR-17):

* absent parameter: `page` 0 and `size` 20 (FR-4); `page` is zero-based and echoed (FR-3);
* `page` below 0: 400 (FR-9); `size` below 1: 400 (FR-8); `size` above 100: 400 (FR-7); value outside the 32-bit range: 400 (FR-10);
* only `page` and `size` are read, so any other query parameter is ignored (FR-13, AC-11). Reading by name with `getParameterValues` does not inspect other keys.

Framework behaviour is unverified: that `getParameterValues("page")` returns `[""]` for `page=` (not an absent parameter) and two entries for a repeated parameter. AC-9 (`page=`, `size=`) and AC-10 (repeats) are the check. If either fails, switch to Option D.

### Consequences

* Good: one place implements the rules and the order; the existing handler already returns 400 plus `ApiError` (messages are our own text).
* Good: follows the hand-validation precedent of ADR-005 and ADR-017; Jackson and the handler stay unchanged.
* Bad: we write and test a small parser instead of using framework binding. It must take care of range (`Integer` overflow, `99999999999`) and of `-0` for `size` (0, therefore 400).
* Bad: the signature takes `HttpServletRequest` and does not show `page` and `size` as parameters; a reader must look in the method body. Option D would show them, which is a point in D's favour.
* Bad: parsing logic sits in the controller (a private helper). This follows ADR-017 but is still logic in the controller; it is parsing only, and the service gets two `int` values.
* Rules out: bean validation and framework defaults for this endpoint. `getAllTechnicians` and `getTechnician` are untouched (FR-23). A non-numeric path `id` still gets the existing type-mismatch 400 (EC-17) because path binding happens before the method body.
* Neutral / follow-up: messages use the existing wording style, for example "Invalid value for parameter 'page'", and a repeated parameter says so. Exact text is for the Developer, within FR-11.

### Confirmation

AC-6 to AC-10, AC-14 to AC-16, AC-25 to AC-29 through full-context HTTP tests (not port 8080), including the defaults (FR-4), `size` 101 and 0 (FR-7, FR-8), a negative `page` (FR-9) and AC-11 (an unrelated parameter such as `foo=bar` is ignored, FR-13); AC-9 and AC-10 also check the `getParameterValues` behaviour; M-3 coverage list; AC-19 (no state change on rejection). Review items: no new `@ExceptionHandler` and no change to `ApiExceptionHandler`; the parser is a private helper in `TechnicianController` that throws `InvalidRequestException`, and the service does no parsing.

## Pros and Cons of the Options

### Option A: hand parsing, shared exception

* Good, because it meets FR-10, FR-12, FR-16, FR-17 exactly and reuses the handler (FR-11, NFR-2).
* Bad, because it is custom code that needs its own tests.

### Option B: `@RequestParam Integer`

* Good, because it is the least code and idiomatic.
* Bad, because of Spring behaviour that is recalled, not verified in this repo: it trims and accepts `+1` and padded values, treats an empty value as absent, and gives no way to see a repeated parameter as an error (FR-10, FR-12 would fail). Binding also runs before the 404 check (FR-16 would fail), which is a property of path and parameter binding before the method body. No test in this feature proves these claims; they do not change the outcome while Option A stays.

### Option C: bean validation

* Good, because limits are declarative.
* Bad, because it still sits on top of Spring conversion (the same failures as B, unverified) and its validation-handler messages may name classes or fields in a different style (NFR-2 risk, unverified).

### Option D: typed `String` parameters, parsed by hand

* Good, because binding a `String` cannot fail, so the 404 check still runs first (FR-16); an empty value arrives as `""` and is rejected (FR-10); the signature shows `page` and `size`.
* Bad, because a repeated parameter reaches the method as one comma-joined `String` (`0,1`), which is recalled Spring behaviour and unverified. It would still fail the integer form and give a 400 naming the parameter, which meets FR-12, but the method cannot tell "repeated" from "contains a comma", so the message cannot say the parameter was repeated, and the rule depends on how Spring joins values. It is the fallback if Option A's mechanism fails.

## More Information

* Revisit when: a second endpoint needs the same parsing (move the parser to a shared helper), the contract is relaxed to accept lenient forms, or the AC-9 or AC-10 test shows `getParameterValues` does not behave as stated (then use Option D).
* Open questions: None.

## Design review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Considered Options, Option B and the claim "the only option that gives every rule" | Major | A viable option is missing: typed `String` parameters (`@RequestParam(required = false) String page, String size`) with hand parsing. A `String` binding never fails, so the 404 check still runs first (FR-16). An empty value arrives as `""` and is rejected (FR-10). A repeated parameter arrives comma-joined (`0,1`), fails the integer form and gives a 400 naming `page` (FR-12). Unverified claim by the reviewer, so it needs a check. The signature is also more self-describing than raw values, which the ADR lists as Option A's disadvantage. Add this as an option and compare it, or show why it fails FR-12 or FR-17. Until then "only option" is not supported. | reviewer-agent (design) | Added Option D (typed `String` parameters) and compared it. The "only option" claim is removed. D is viable and meets FR-10 and FR-16; its repeated-parameter handling rests on unverified comma-joining, and it cannot say "repeated" in the message. A stays chosen for that reason; D is the stated fallback if the AC-9 or AC-10 test fails. Not verified by running code in this revision. | Resolved |
| DR-2 | Decision Outcome, Option A ("all values of `page` and `size` as strings") | Major | The mechanism that delivers the raw values is not named. A `List<String>` or `String[]` `@RequestParam` runs Spring's collection conversion, which splits on commas and turns an empty value into an empty list. That would make `page=` look absent and apply the default, which breaks FR-10 and AC-9. Name the mechanism (for example `HttpServletRequest.getParameterValues`) and mark the framework behaviour as unverified with AC-9 (`page=`, `size=`) and AC-10 as the check. | reviewer-agent (design) | Option A now names `HttpServletRequest.getParameterValues` (no Spring collection conversion). The framework behaviour is marked unverified, with AC-9 and AC-10 as the check and a switch to Option D if they fail. Added to the revisit trigger and Confirmation. | Resolved |
| DR-3 | Decision Drivers and Decision Outcome (FR-3, FR-4, FR-7, FR-8, FR-13) | Major | The decision does not say where the other parameter rules live. Missing from the drivers and the text: defaults when omitted (FR-3, FR-4), `size` greater than 100 (FR-7) and less than 1 (FR-8), a negative `page` (FR-9 is listed, FR-7 and FR-8 are not), and ignoring other parameters (FR-13, AC-11). A raw "all values" map could reject `foo=bar` by mistake. State that the same parser applies the range rules in FR-17 order (`page` then `size`) and that unrelated parameters are ignored, and add FR-3, FR-4, FR-7, FR-8, FR-13 and AC-11 to the drivers and Confirmation. | reviewer-agent (design) | Decision Outcome now lists the rules the one helper applies (defaults, size above 100 and below 1, negative page, 32-bit range, `page` before `size`) and says other parameters are ignored because only `page` and `size` are read by name. FR-3, FR-4, FR-7, FR-8, FR-13 and AC-11 added to the front-matter drivers, Decision Drivers and Confirmation. | Resolved |
| DR-4 | Consequences, where the parser and range checks live | Minor | The parsing and validation sit in the controller. `AGENTS.md` and `stack-conventions.md` say no business logic in controllers, and ADR-020 says the controller only wraps the result. ADR-017 is a precedent for hand validation in the controller, but this ADR does not cite it as the reason this placement is acceptable. Say whether the parser is a controller method or a helper, and who throws `InvalidRequestException`. | reviewer-agent (design) | Decision Outcome says the parser is a private helper in `TechnicianController` that throws `InvalidRequestException`, cites ADR-017 as the precedent, and says the service receives two `int` values. The remaining cost is listed as a Bad consequence. | Resolved |
| DR-5 | Pros and Cons, Options B and C | Minor | Statements about Spring behaviour (trims and accepts `+1` and padded values, treats an empty value as absent, bean-validation messages name classes) are not proved and have no verification task. Mark them unverified, or point to the test that shows them. They do not change the outcome if Option A stays. | reviewer-agent (design) | Pros and Cons for Options B, C and D now say the Spring behaviour is recalled and unverified, and that no test in this feature proves it and it does not change the outcome. | Resolved |
| DR-6 | Checks that passed (ADR-021) | n/a | Checked: Context states the problem and the cited IDs (FR-9 to FR-12, FR-16, FR-17, FR-19, NFR-2, AC-6 to AC-10, AC-14 to AC-16, AC-25 to AC-29) exist in spec v0.8; `InvalidRequestException` and its handler `handleInvalidRequest` exist in `ApiExceptionHandler` (ADR-004), and `handleTypeMismatch` still covers a non-numeric path id (EC-17); no new handler, no Jackson change, no conflict with ADR-004, ADR-005 or ADR-017; every option has a disadvantage; Confirmation names AC and the M-3 list; a revisit trigger is stated; no open question. | reviewer-agent (design) | | Resolved |
| DR-7 | Re-check 1 of DR-1 to DR-5 (Considered Options A to D, Decision Outcome, Drivers, Confirmation) | n/a | Confirmed. DR-1: Option D is present and compared, and the "only option" claim is gone. DR-2: Option A names `HttpServletRequest.getParameterValues`, marks the behaviour unverified, and names AC-9 and AC-10 as the check with D as fallback. DR-3: the rules and their order, and FR-3, FR-4, FR-7, FR-8, FR-13 and AC-11, are in the drivers and Confirmation. DR-4: the helper, `InvalidRequestException` and the ADR-017 precedent are stated. DR-5: Spring behaviour in B, C and D is marked recalled and unverified. | reviewer-agent (design) | | Resolved |
| DR-8 | Decision Outcome, why A over D | Minor | The stated reason for A is that it sees repeated values separately and the message can say "repeated". FR-12 and AC-10 require only that the message names the parameter, and the ADR itself says D meets that. So the decisive driver for A over D is not a spec requirement; the real differences are message wording and independence from how Spring joins values, against D's more readable signature. Say that the margin is small and why A is still preferred, or name a spec driver. The sentence "it is not the only-option claim made earlier" refers to an earlier draft and means nothing to a new reader; remove it. | reviewer-agent (design) | Decision Outcome now says that no spec requirement separates A from D, names the real reasons (message wording, independence from Spring's joining, against D's signature), and says the margin is small. The stray sentence is removed. | Resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-13 | Proposed | Architect agent |
| 2026-12-13 | Revised for design review DR-1 to DR-5 (owner decision 2026-12-13, Rajagopal Aeruva); still proposed | Architect agent |
| 2026-12-13 | Revised for DR-8 (reason for A over D, stray sentence removed; owner decision 2026-12-13, Rajagopal Aeruva); still proposed | Architect agent |
