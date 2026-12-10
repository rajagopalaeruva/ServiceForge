---
status: accepted
date: 2026-12-10
decision-makers: Rajagopal Aeruva
feature: 3
drivers: [FR-6, FR-7, FR-9, NFR-1, NFR-4, AC-7, AC-8, AC-9, AC-12, AC-19, AC-20, AC-21, AC-22, AC-23, AC-24, AC-25, AC-26, AC-29, EC-3, EC-4, EC-5, EC-6, EC-10]
supersedes:
---

# ADR-017: Validate the status body by hand in the controller, before the service

Spec: `sdlc-docs/state/workflows/feature-003/spec.md` · Related: ADR-004 (accepted, not edited), ADR-005 (accepted, scope is Feature 2's quantity field), `sdlc-docs/knowledge/development/api-error-contract.md`

## Context and Problem Statement

FR-6 requires 400 with an `ApiError` that names the `status` field when the body is readable but `status` is missing, `null`, a non-text value, a wrong-case value, an unknown word, or `SCHEDULED`. Only upper-case `COMPLETED` and `CANCELLED` are valid. Extra body fields are ignored (EC-10, AC-29). A malformed or empty body gets 400 with the shared "Malformed request body" `ApiError` (AC-9). The human chose this reading on 2026-12-10 (Q-D). Spec 1.1 already carries the FR-6 change (FR-6, AC-9, EC-3): a missing or empty body, malformed JSON, the literal `null`, and readable JSON that is not an object (`[]`, `"x"`, `5`) all get the shared "Malformed request body" message and name no field. Only a JSON object body is checked for `status`. Spec 1.1 is In Review and awaits human re-approval; acceptance of this ADR depends on that re-approval (the Product owner sign-off row still records 0.2 only). FR-9 requires the order: invalid `jobId` (400), invalid body (400), unknown job (404), job not `SCHEDULED` (409). A `SCHEDULED` target on a closed job is 400, not 409 (AC-25).

The shared `ApiExceptionHandler` (ADR-004) maps an unreadable body to 400 with the fixed message "Malformed request body", which does not name `status`. It maps a path-variable type mismatch to a 400 that names the parameter, which already meets FR-7 and AC-10. It maps `InvalidRequestException` to 400 with the exception's own message, and `MethodArgumentNotValidException` (`handleValidation`) to 400 with "<field>: <message>". Jackson's default enum reading is, as far as I know, lenient for numbers (an integer can select an enum by position), so an enum-typed field could accept `{"status": 1}`. Jackson also probably coerces a number or boolean to a `String` field, and fails on an array or object for a `String` field. These are unverified and are tested before the code relies on them (see Confirmation).

ADR-005 settled strict parsing for Feature 2's quantity field only. It does not cover this endpoint, and changing global Jackson settings or the shared handler message would change Feature 1 and Feature 2 400 bodies (NFR-4).

## Decision Drivers

* FR-6 / AC-8, AC-19 to AC-24: each bad `status` value in a readable body gives 400 and the message names `status`. FR-6 lists "non-text value", which includes an array or an object.
* AC-9 / FR-6 / EC-3 (spec 1.1): a missing, empty or malformed body, the literal `null`, and readable JSON that is not an object each give 400 with the shared "Malformed request body" `ApiError`.
* FR-9 / AC-12, AC-25, AC-26: body problems are reported before job state, and `jobId` problems before body problems.
* FR-7 / AC-10: a bad `jobId` names the `jobId` parameter.
* NFR-1: no class name, stack trace or package name in any message.
* NFR-4 / AC-16: Feature 1 and Feature 2 contracts and tests stay unchanged.
* EC-10 / AC-29: unknown extra body fields are ignored.

## Considered Options

* Option A: The request object holds `status` as an untyped JSON value. The controller checks it by hand (text, exactly `COMPLETED` or `CANCELLED`) and throws `InvalidRequestException` naming `status`, before calling the service. The request body is required, so a missing or empty body is rejected by Spring as unreadable and gets the shared message.
* Option B: `status` typed as the `JobStatus` enum with default Jackson, plus a check that rejects `SCHEDULED` and null.
* Option C: `status` typed as `String`, compared by hand with the two allowed values.
* Option D: Strict field-level deserialiser (the ADR-005 pattern), with the shared handler changed to name the failing field from Jackson's error path.
* Option E: `status` typed as `String` with `@NotNull` and `@Pattern` (`COMPLETED|CANCELLED`) under `@Valid`, using the existing `handleValidation` (as `PartsController` already uses `@Valid`).

## Decision Outcome

Chosen option: "A". Option E is close: it needs no handler change, names `status` for null, wrong case, unknown words, `SCHEDULED`, and (if the coercion premise holds) for numbers and booleans, and it runs before the controller body, so FR-9 order holds. It fails on one case only. An array or an object as the `status` value fails inside Jackson for a `String` field, so the response is the shared "Malformed request body", which does not name `status`. FR-6 lists a non-text value, and the human's reading of AC-9 treats a readable body with a bad `status` as a "names `status`" case, so an array or object must name `status`. No current AC tests an array or object; this ADR adds one test for it (see Confirmation), and with that test Option E fails and Option A passes. If the BA or human narrows FR-6 so that arrays and objects count as unreadable, Option E becomes the better choice (less hand-written code, typed field) and this ADR should be revised before acceptance.

Option A is the only option that names `status` for every wrong value in a readable body (including arrays, objects, numbers and wrong case) without changing Jackson's global settings or any message Feature 1 and Feature 2 clients already receive (NFR-4).

Rules that follow from it:

* The path variable `jobId` is declared before the body parameter, so a `jobId` type mismatch (FR-7) is raised before the body is read (AC-26).
* The body parameter is required. A missing, empty or malformed body, the literal `null`, and a top-level JSON value that is not an object (`[]`, `"x"`, `5`) are rejected by Spring and Jackson before the controller runs and get the shared "Malformed request body" (FR-6, AC-9, EC-3 in spec 1.1). Only a request object that was read from a JSON object reaches the hand check of `status`.
* The body check runs in the controller before the service is called, so an invalid `status` wins over 404 and 409 (FR-9, AC-12, AC-25).
* Unknown job (404, `NotFoundException`) and not-`SCHEDULED` (409, `ConflictException`) come from the service operation in ADR-016, mapped by the existing advice (ADR-004). No new mapping code or exception type is needed.
* Messages name the field or parameter and do not echo the rejected value.

Why this differs from ADR-005: ADR-005 rejected a manual type check (its Option C) for the quantity field because the driver there was the number format, the shared "Malformed request body" message was good enough for it, and a typed field kept compile-time safety. Here the driver is naming `status` for every wrong type, and the shared message is not good enough. The value is a closed set of two words, so the type safety given up is small, and the check is confined to this one endpoint. The two decisions use the same test (does the shared message serve the requirement) and reach different answers because the requirements differ.

### Consequences

* Good: one place decides what a valid `status` is, with no dependence on Jackson coercion rules.
* Good: no change to `ApiExceptionHandler`, to global Jackson settings or to any Feature 1 or Feature 2 response.
* Bad: the type is checked by hand, so the request object carries no compile-time type for `status` (the trade-off ADR-005 rejected for the quantity field; see the reason above).
* Bad: malformed or empty JSON (for example `{"status":`) gets "Malformed request body", which does not name `status`. This follows AC-9 and the human's decision on Q-D. Jackson's parse error does carry a location, but the shared handler does not use it, and changing the handler is out of scope (NFR-4).
* Known gap (not fixed in Feature 3; spec 1.1 G-7): a `PATCH` with a body but a wrong or missing `Content-Type` (for example `curl -d` sends form encoding) gets Spring's 415 with its default body, not an `ApiError`, because `ApiExceptionHandler` has no handler for `HttpMediaTypeNotSupportedException`. A request with no body gets the shared 400 under AC-9, whatever its `Content-Type`. The existing POST endpoints behave the same way for the 415 case. Adding the handler would change a shared handler (NFR-4) and needs its own regression work, so it is left for a later bug or decision. `api-error-contract.md` is not met for this one case.
* Neutral / follow-up (D-3): `ServiceForgeApplication.corsConfigurer` allows only GET, POST, PUT, DELETE and OPTIONS for `/api/**`, so a browser at `http://localhost:4200` cannot call `PATCH`. Not needed now (G-3, no frontend change). The later frontend feature (D-3) must add `PATCH` to the CORS configuration deliberately, keeping CORS narrow (security baseline rule 6).
* Neutral / follow-up: a later endpoint that needs the same rule opts in the same way, or a human decides on a shared strict-enum reader in its own ADR.

### Confirmation

* AC-7, AC-8, AC-19 to AC-24: each body gives 400 and a message that names `status`. The AC-22 test also sends `{"status": 1}` and `{"status": 0}` (values an enum field would accept), so Option A's rule is exercised where Option B would pass them. Add array and object `status` values to the same test (naming `status`; this is what separates A from E). Trace: FR-6 ("`status` ... is not text", for a JSON object body) and EC-4 (non-text `status`, of which AC-22 and AC-23 are the number and boolean scenarios). No AC or EC names an array or object `status` value specifically; this test is an extra case under FR-6, not a new requirement.
* AC-9 / EC-3 / FR-6: no body, empty body, malformed body, the literal `null`, and non-object top-level bodies (`[]`, `"x"`, `5`) each give 400 with the shared "Malformed request body" `ApiError` that names no field.
* AC-10: three bad `jobId` values give 400 naming `jobId`.
* AC-12, AC-25: error order.
* AC-26 and ordering of `jobId` against the body: test `PatchStatusErrorOrderTest` with `badJobIdWithInvalidStatusNamesJobId` (AC-26) and `badJobIdWithMalformedBodyNamesJobId` (`abc` plus `{"status":`, FR-9 first two steps). Both expect 400 naming `jobId`.
* AC-29: an extra field is ignored.
* NFR-1: messages carry no class or package name.
* AC-16: Feature 1 and Feature 2 suites pass unchanged.
* Content-Type gap (spec 1.1 G-7): test `WrongContentTypeIsKnownGapTest` sends a request with a form-encoded body (a body, wrong `Content-Type`) and asserts only status 415 (a characterisation of the known gap, so a later change to it is noticed). It does not cover a request with no body, which is AC-9 (400).
* Library premises, one named test each, in `Adr017JacksonPremiseTest` (precedent: `Adr005JacksonPremiseTest`), so the reasoning is checked and not assumed:
  * `numberSelectsEnumByDefault`: `{"status": 1}` read into an enum field under the Boot `ObjectMapper` gives `COMPLETED` (an in-range value; the reason Option B fails).
  * `numberAndBooleanCoerceToStringField`: `{"status": 5}` and `{"status": true}` read into a `String` field give "5" and "true" (premise for Options C and E), and an array and an object for a `String` field fail to read (the reason E fails).
  * `unknownPropertiesAreIgnored`: an extra field is ignored by the Boot `ObjectMapper` (EC-10, AC-29 rely on it).
  * `emptyBodyIsRejectedAsUnreadable`: an empty body, with and without a `Content-Type` header, on a required `@RequestBody` gives the shared 400 and not a null body or a 415.
  * `nullLiteralBodyIsRejectedAsUnreadable`: a body of `null` on a required `@RequestBody` gives the shared 400.
  * `nonObjectBodyIsRejectedAsUnreadable`: top-level `[]`, `"x"` and `5` on a required `@RequestBody` of the request class give the shared 400 (EC-3, AC-9).
* The plan assigns the tasks that own these tests (verification tasks `T-v…`, scheduled before the controller build task).

## Pros and Cons of the Options

### Option A: Untyped value, checked by hand in the controller

* Good, because every wrong value in a readable body, including non-text types, produces a message naming `status`.
* Good, because no shared setting or message changes.
* Bad, because the type check is hand-written and `status` has no compile-time type.

### Option B: Enum field with default Jackson

* Good, because it is the least code and fully typed.
* Bad, because a number may select an enum value (to be confirmed by test), and an unknown word fails inside Jackson with the generic message, not naming `status`. Fails AC-21, AC-22 and AC-24 as written.

### Option C: String field, compared by hand

* Good, because wrong case and unknown words are easy to reject with a message that names `status`.
* Bad, because an array or object fails inside Jackson and gets the generic message, so the non-text case in FR-6 is not always named.

### Option D: Strict deserialiser plus a handler that names the failing field

* Good, because it keeps typed fields and fixes naming for every endpoint.
* Bad, because it changes the 400 text that Feature 1 and Feature 2 clients and tests see (NFR-4), so it needs its own regression work and decision.

### Option E: String field with `@NotNull` and `@Pattern` under `@Valid`

* Good, because it reuses the existing `handleValidation` ("status: <message>"), changes no shared code, and needs less hand-written code than A.
* Good, because the order in FR-9 holds: validation runs during argument resolution, before the controller body.
* Good, because null, wrong case, unknown words and `SCHEDULED` name `status`, and numbers and booleans do too if Jackson coerces them to String (premise test).
* Bad, because an array or object `status` fails inside Jackson and gets the shared "Malformed request body", which does not name `status`. This is the only case it loses, and it is the case that decides against it.

## More Information

* Revisit when: a second endpoint needs the same strictness, the shared handler is reworked to name fields (BUG-003 follow-up), the Jackson version changes its enum or String coercion defaults, or FR-6 is narrowed so that an array or object `status` counts as unreadable (then Option E wins).
* Q-D (closed 2026-12-10): the human chose to follow AC-9. A malformed or empty body gets 400 with the shared "Malformed request body"; a readable body with a bad `status` value gets 400 naming `status`. Spec 1.1 already carries this clarification of FR-6 (with AC-9 and EC-3, which also place `null` and non-object bodies on the shared-message side). Spec 1.1 awaits human re-approval, and acceptance of this ADR depends on it.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | More Information, Q-D; Consequences, second Bad bullet | Question | FR-6 (approved spec 0.2, Must, Confirmed) says a body that is "not readable JSON" gets 400 naming the `status` field. This design returns the shared "Malformed request body" for malformed JSON, which does not name `status`; AC-9 asks only for an `ApiError`. The ADR settles an inconsistency inside an approved spec by choosing AC-9. That is a spec decision, not a design decision. Also the claim "a parser error has no field to name" is asserted, not shown. The ADR cannot be accepted until the human or the BA answers Q-D: either the BA revises FR-6 under change control to match AC-9, or the human accepts the deviation with a recorded reason. The owner should be the human (the spec is approved), with the BA doing the edit. | reviewer-agent (design) | Human decision 2026-12-10 (Q-D): follow AC-9. A malformed or empty body gets 400 with the shared "Malformed request body"; a readable body with a bad `status` gets 400 naming `status`. The BA is clarifying FR-6 under change control. Context, Decision Drivers, Consequences and More Information now state this. The "parser error has no field to name" claim is replaced: the parse error has a location, but the shared handler does not use it and changing it is out of scope (NFR-4). Q-D closed in `_index.md`. | Closed |
| DR-2 | Considered Options; Decision Outcome ("the only option that names status for every wrong value") | Major | A common Spring option is missing: `status` typed as `String` with `@NotNull` and `@Pattern` under `@Valid`, as `PartsController` already uses `@Valid`. The existing `handleValidation` returns "status: <message>", so it names the field with no handler change and satisfies FR-9 (argument resolution runs before the controller). Option C as written compares by hand and does not consider this. The only cases it would not name are an array or an object as the `status` value, because Jackson fails before validation. No AC or EC tests an array or object (AC-22 uses a number, AC-23 a boolean), so the "only option" claim rests on a case no criterion checks. Either add this option and say why it loses, or add an AC or test for array and object values and restate the decisive reason. Whether Jackson coerces `5` and `true` to String for a String field is also unverified (see DR-3). | reviewer-agent (design) | Added Option E (String with `@NotNull`/`@Pattern` under `@Valid`, existing `handleValidation`) with pros and cons. Judged honestly: it meets every case except an array or object `status`, which gets the shared message. Because FR-6 lists non-text values and the human's Q-D reading names `status` for any readable body with a bad value, E fails that case and A is kept. This ADR adds a test with array and object values to the AC-22 test group, and says that E would win if FR-6 were narrowed. The decision text no longer says "only option" without that qualifier. The Option A body rule changed from an optional to a required body (AC-9 then needs no hand-written handling of a missing body). | Closed |
| DR-3 | Context and Confirmation, "Premise tests" | Major | Two library claims are marked unverified, which is correct: Jackson reads a number as an enum ordinal by default (the reason Option B fails), and an empty body arrives as null when the body is optional. The Confirmation describes the tests but gives them no names or IDs. `Adr005JacksonPremiseTest` is the precedent for a named premise test; please name the tests and the task that owns them. Premises that the design and the options also rely on, with no test named: (a) `{"status": 1}` selects `COMPLETED` for an enum field under the Boot `ObjectMapper` (use a value that is in range, since AC-22 uses 5, which only tests the out-of-range case); (b) a number and a boolean are coerced to String for a String field (Option C); (c) unknown properties are ignored, which EC-10 and AC-29 depend on (AC-29 covers it, but state it as a premise); (d) an empty body with and without a `Content-Type` header arrives as null for an optional body. Also add `{"status": 1}` or `{"status": 0}` to the AC-22 test so the Option A rule is exercised on a value that Option B would accept. | reviewer-agent (design) | Confirmation now names five premise tests in `Adr017JacksonPremiseTest`: `numberSelectsEnumByDefault` (uses `{"status": 1}`), `numberAndBooleanCoerceToStringField` (also array and object), `unknownPropertiesAreIgnored`, `emptyBodyIsRejectedAsUnreadable` (with and without `Content-Type`), `nullLiteralBodyIsRejectedAsUnreadable`. Premise (d) is restated for a required body, since the design now uses a required body. The plan owns the tasks (`T-v…`). `{"status": 1}` and `{"status": 0}` are added to the AC-22 test. | Closed |
| DR-4 | Decision Outcome, rule 1 ("jobId declared before the body parameter") | Minor | Spring resolves handler arguments in declaration order, so a `jobId` type mismatch is raised first. I could not confirm this from the repo: no existing test sends a bad path variable together with a bad body. AC-26 covers a bad `jobId` with a well-formed but invalid body. FR-9 also puts a bad `jobId` before unreadable JSON; add a test with `abc` plus a malformed body, or state that AC-26 is enough. Verified in code that the type-mismatch handler returns "Invalid value for parameter 'jobId'", which meets FR-7 and AC-10. | reviewer-agent (design) | Confirmation adds `PatchStatusErrorOrderTest` with `badJobIdWithInvalidStatusNamesJobId` (AC-26) and `badJobIdWithMalformedBodyNamesJobId` (`abc` plus `{"status":`). AC-26 alone is not treated as enough. | Closed |
| DR-5 | Context, "Unreadable body" handling; Consequences | Major | `ApiExceptionHandler` has no handler for `HttpMediaTypeNotSupportedException`. A `PATCH` that has a body but no `Content-Type: application/json` (for example `curl -d` sends form encoding) gets Spring's 415 with its default body, not an `ApiError`. `api-error-contract.md` requires an `ApiError` on every 4xx and forbids Spring's default body on a new endpoint. FR-6 and AC-9 do not list this case, and Option A does not address it. Adding a 415 handler would change a shared handler (the ADR's NFR-4 argument), so the choice needs stating: add it (with a Feature 1 and Feature 2 regression), consume only JSON and accept the gap with a recorded reason, or treat missing content type as a 400. Add a test for it either way. | reviewer-agent (design) | Human decision 2026-12-10: the 415 default body for a wrong or missing `Content-Type` is a known gap, as on the existing POST endpoints, and is not fixed in Feature 3. Recorded in Consequences with the reason (shared handler change, NFR-4). Confirmation adds the characterisation test `WrongContentTypeIsKnownGapTest` (asserts 415 only). | Closed |
| DR-6 | Context, last paragraph; Consequences, first Bad bullet | Minor | Compatibility with accepted ADRs checked. ADR-004: no conflict. `InvalidRequestException`, `NotFoundException` and `ConflictException` exist in `com.serviceforge.exception`, and `ApiExceptionHandler` maps them to 400, 404 and 409 with the exception message (`messageOr`); nothing there changes. ADR-005: no conflict, since its scope is the reservation quantity field. NFR-4: the shared handler and Jackson settings stay as they are. One wording point: ADR-005 rejected its Option C (manual type check) for weakening type safety, and ADR-017 chooses a manual check. Say why the answer differs here (the driver is naming `status`, not the number format), so the two decisions read as consistent. | reviewer-agent (design) | Decision Outcome adds "Why this differs from ADR-005": there the driver was the number format and the shared message was good enough; here the driver is naming `status` for every wrong type, the value is a closed set of two words, and the check is confined to one endpoint. | Closed |
| DR-7 | Consequences, follow-up | Minor | `ServiceForgeApplication.corsConfigurer` allows only GET, POST, PUT, DELETE and OPTIONS for `/api/**`, so a browser at `http://localhost:4200` cannot call `PATCH` (security baseline rule 6 keeps CORS narrow). Not needed now (G-3, no frontend change), but record it in Consequences as a follow-up for D-3 so the later frontend feature adds `PATCH` deliberately. | reviewer-agent (design) | Recorded in Consequences as a follow-up for D-3: the later frontend feature adds `PATCH` to the CORS configuration deliberately, keeping CORS narrow. | Closed |
| DR-8 | Decision Outcome, "Rules that follow" (required body); Confirmation, `nullLiteralBodyIsRejectedAsUnreadable`; spec 1.0 FR-6, AC-9, EC-3 | Major | Re-review check against spec 1.0. FR-6 now splits cases by "readable JSON". Two body shapes sit on the boundary and neither FR-6, AC-9 nor EC-3 says which side they are on: a top-level value that is not an object (`[]`, `"x"`, `5`), and the literal `null`. Verified in code and Spring 6.1 behaviour: with a required `@RequestBody` of a request class, `null` is rejected as "Required request body is missing" and a top-level array, string or number fails in Jackson, so all of them get the shared "Malformed request body" (handled by `handleUnreadableBody`, which exists and returns the fixed message). The ADR's test asserts that for `null`, so the design takes a position the spec does not. By FR-6's wording these are readable JSON with no `status`, which would name `status`. Likewise the new array and object `status` test (the case that separates A from E) traces to no AC or EC; it is justified only by "non-text" in FR-6. Resolve by stating in the ADR that top-level non-object bodies and `null` are treated as unreadable (AC-9 side), and ask the BA to say so in FR-6 or AC-9 (spec 1.0 is still in review, so now is cheap), and name FR-6 as the trace for the array and object test. | reviewer-agent (design) | Spec 1.1 FR-6, AC-9 and EC-3 now place the literal `null` and non-object top-level bodies (`[]`, `"x"`, `5`) on the shared-message side. The ADR states this in Context, Decision Drivers and the required-body rule, and cites FR-6, AC-9 and EC-3. A new premise test `nonObjectBodyIsRejectedAsUnreadable` covers `[]`, `"x"` and `5`; `nullLiteralBodyIsRejectedAsUnreadable` stays. The array and object `status` test traces to FR-6 ("not text") and EC-4 (non-text `status`; AC-22 and AC-23 are the number and boolean scenarios). No AC or EC names array or object specifically, so the ADR says it is an extra case under FR-6, not a new requirement. | Closed |
| DR-9 | Consequences, Known gap (415); spec 1.0 G-7 | Minor | Spec G-7 says "a wrong or missing `Content-Type`" gets the default 415. This ADR correctly says "a body but a wrong or missing `Content-Type`". With no body at all and no `Content-Type` (AC-9 "no body"), Spring returns null for the body and the shared 400 applies, which the ADR's `emptyBodyIsRejectedAsUnreadable` test asserts. G-7 read alone contradicts AC-9 for that request. Ask the BA to add "with a body" to G-7. Verified in code: `ApiExceptionHandler` has no `HttpMediaTypeNotSupportedException` handler, so the 415 gap itself is accurately described. | reviewer-agent (design) | Spec 1.1 G-7 now reads "A request with a body and a wrong or missing `Content-Type`" and says a request with no body gets 400 per AC-9. The ADR's Known gap bullet uses the same wording and cites G-7. `WrongContentTypeIsKnownGapTest` sends a form-encoded body (a body, wrong `Content-Type`) and asserts 415 only; the no-body case stays under AC-9 and `emptyBodyIsRejectedAsUnreadable`. | Closed |
| DR-10 | Context ("the BA is clarifying FR-6"); More Information, Q-D | Minor | The text says the BA "is clarifying" FR-6. Spec 1.0 now carries the change (FR-6, AC-9, EC-3, RV-21, G-6, G-7), awaiting human re-approval. Say "spec 1.0" so the ADR does not read as waiting on work that is done. Note for the human: the Product owner sign-off row still records approval of 0.2 only; acceptance of this ADR depends on spec 1.0 being re-approved. | reviewer-agent (design) | Context and More Information now say spec 1.1 already carries the FR-6 change (FR-6, AC-9, EC-3) and no longer say the BA "is clarifying". Both places state that spec 1.1 is In Review, that acceptance of this ADR depends on the human re-approving it, and that the Product owner sign-off row still records 0.2 only. The ADR does not edit the spec. | Closed |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-10 | Proposed | Architect agent |
| 2026-12-10 | Revised after design review DR-1 to DR-7 and human decisions (Q-D follows AC-9, 415 known gap). Added Option E. Body parameter changed to required. Still proposed. | Architect agent |
| 2026-12-10 | Revised after design review DR-8 to DR-10 (rework cycle 2, spec 1.1): `null` and non-object bodies get the shared message (FR-6, AC-9, EC-3); array/object `status` test traced to FR-6 and EC-4; 415 wording aligned to G-7 ("with a body"); spec 1.1 carries the FR-6 change and awaits re-approval. Added premise test `nonObjectBodyIsRejectedAsUnreadable`. Still proposed. | Architect agent |