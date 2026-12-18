---
status: accepted
date: 2026-12-18
decision-makers: Rajagopal Aeruva
feature: 4
drivers: [FR-1, FR-2, AC-1, AC-2, AC-3, AC-28, AC-29, AC-31, A-5, NFR-1]
supersedes:
---

# ADR-027: Carry `priority` in the booking body as an untyped value with a "was sent" flag

Spec: `sdlc-docs/state/workflows/feature-004/spec.md` · Related: ADR-004 (errors mapped in one place), ADR-017 (status body checked by hand), ADR-025 (what `priority` is used for)

## Context and Problem Statement

`POST /api/jobs` must accept an optional `priority` (FR-1): a missing key gives `P3`, the texts `P1`, `P2` and `P3` are stored, and everything else is a 400 with the message `priority must be P1, P2 or P3` (FR-2). "Everything else" includes `null`, wrong case, empty text, leading space, numbers, arrays and objects (AC-3). A missing key and a `null` value must therefore give different results. A 400 for a bad `priority` is reported like any other body validation failure: before a 404 or 409, with no job created, and a bad `customerName` or other existing field error is reported first (A-5, AC-31).

Facts about the code today: `BookJobRequest` is a typed bean (`technicianId`, `customerName`, `startTime`, `endTime`) under `@Valid` in `JobController.bookJob`. `ApiExceptionHandler` maps `MethodArgumentNotValidException` and `InvalidRequestException` to 400 (ADR-004). ADR-017 reads the `status` of a different endpoint as an untyped `Object` and checks it in the controller, but there a missing key and `null` are both 400, so ADR-017 does not settle the missing-versus-`null` case.

## Decision Drivers

* FR-1 / AC-2: a missing key gives `P3`.
* FR-2 / AC-3: `null` and every non-conforming value give the exact 400 message, never echoing the value.
* A-5, AC-31: an existing field error comes first; the priority error comes before any 404 or 409.
* ADR-004: the 400 is produced centrally, not by a new per-controller handler.
* AC-28: existing tests that call `JobController` and `bookJob` still pass; the four-field body stays valid.
* No new dependency.

## Considered Options

* Option A: `BookJobRequest` gets `priority` as an untyped `Object` plus a boolean "was sent" set by its setter; `JobController` checks it by hand after `@Valid` and before the service.
* Option B: `priority` typed as an enum `Priority` (or `String`) with bean validation.
* Option C: `priority` as a `JsonNode`, where an absent key leaves the field `null` and a JSON `null` becomes a null node.
* Option D: Read the body as a raw map in the controller and validate every field by hand.
* Option E: Use a nullable wrapper type from a library (for example `JsonNullable`).

## Decision Outcome

Chosen option: "A: untyped `Object` plus a 'was sent' flag, checked by hand in the controller after `@Valid`", because it is the only option that separates missing from `null` and from every wrong type with the repo's existing tools, follows the ADR-017 pattern, and keeps the order of A-5 and AC-31.

Details for the Developer:

* `BookJobRequest` gets a `priority` property of type `Object` (a plain getter) and a second property that records whether the key was present. The setter for `priority` sets that flag. Jackson calls a setter only when the key is in the body, and calls it with `null` for a JSON `null`, so missing leaves the flag false and `null` sets it true with a null value. No bean-validation constraint is put on `priority`.
* `JobController.bookJob` keeps `@Valid @RequestBody`. Bean validation runs first, so a blank `customerName` with `"priority": "P4"` gives the existing `customerName` message (AC-31). A static helper in the controller (as `JobStatusController.parseTarget` does) then maps the request to a `Priority` value: flag false gives `P3`; the text `P1`, `P2` or `P3` (exact, case-sensitive) gives that value; anything else, including `null`, throws `InvalidRequestException("priority must be P1, P2 or P3")`. `ApiExceptionHandler` already maps it to 400 (ADR-004).
* The helper runs before the service call, so the priority 400 comes before a 404 for an unknown technician and before a 409 for a conflict (A-5), and no job is created.
* `Priority` is an enum in `model` with the values `P1`, `P2`, `P3`. `TechnicianAvailabilityService` keeps the four-argument `bookJob` (it gives `P3`, so existing tests compile unchanged) and gets an overload with a `Priority` that the controller calls.
* Unreadable JSON is unchanged: the shared "Malformed request body" 400 (ADR-017 Q-D).

### Consequences

* Good: missing, `null`, wrong case, empty text and non-text values all behave as FR-1, FR-2 and AC-3 say, with one message that never repeats the sent value.
* Good: no new dependency, no new handler, and no change to the existing four fields or their messages.
* Bad: `BookJobRequest` holds an untyped field and a flag, so the type no longer states the contract; the helper and its tests do.
* Bad: the order against other fields depends on `@Valid` running before the helper. A later change that moves the check into a bean-validation constraint would have to keep AC-31.
* Neutral / follow-up: the claim that Jackson in Spring Boot 4.0.10 (Jackson 3) calls the setter with `null` for an explicit JSON `null` and does not call it for a missing key is unverified; I have not run it. The plan must carry a verification task (`T-v`) before the Developer relies on it (see Confirmation).

### Confirmation

* AC-1, AC-2: `P1`, `P2`, `P3` stored; a missing key gives `P3`.
* AC-3: a test for each of `"P4"`, `"p1"`, `" P1"`, `""`, `null`, `1`, `["P1"]`, `{}` expects 400, the exact message and an unchanged job list. This includes the `null` and missing-key pair, which is the `T-v` check on the Jackson claim.
* AC-31: blank `customerName` plus `"priority": "P4"` gives the `customerName` message.
* A-5: an invalid `priority` with an unknown technician gives 400, not 404; with a conflicting time gives 400, not 409.
* AC-28: `BookingOverlapRegressionTest` and the other Feature 1 to 3 suites pass unchanged.
* Review items: no constraint annotation on `priority`; the helper runs before `bookJob`; the message is one constant and does not contain the sent value.

## Pros and Cons of the Options

### Option A: Untyped `Object` plus "was sent" flag

* Good, because it tells missing from `null` from wrong type and matches ADR-017's approach.
* Good, because bean validation still reports other fields first.
* Bad, because the request type is loose and carries a flag.

### Option B: Typed enum or `String` with bean validation

* Good, because the type states the contract.
* Bad, because a missing key and `null` both leave the field `null`, so they cannot be told apart (FR-1 versus FR-2), and a number or array gives Jackson's own "Malformed request body" 400 instead of the required message (AC-3).

### Option C: `JsonNode`

* Good, because absent and `null` can differ without a flag.
* Bad, because it ties the request class to the JSON tree type and relies on an unverified null-node behaviour in the Jackson version of Boot 4; Option A relies on a simpler unverified fact (setter called with `null`) and keeps the plain-Java shape of `JobStatusRequest`.

### Option D: Raw map, hand validation of every field

* Good, because full control of order.
* Bad, because it replaces the `@Valid` messages of existing fields and risks breaking AC-28 and AC-31.

### Option E: Nullable wrapper library

* Good, because it models absent versus `null` directly.
* Bad, because it adds a dependency, which needs its own recorded decision.

## More Information

* Revisit when: more optional body fields need missing versus `null` handling (then a shared approach is worth its own ADR).
* Open questions: none for the owner.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Decision Outcome, "The helper runs before the service call"; A-5 | Major | A-5 says that when another body field is also invalid, the existing field error is reported first. That holds for the bean-validation fields (`@Valid`, AC-31). The check `endTime must be after startTime` is made inside `TechnicianAvailabilityService.bookJob` (an `InvalidRequestException`, after the technician lookup), so a body with `endTime` not after `startTime` and `"priority": "P4"` returns the priority message, and an unknown technician with a valid time range and bad priority returns 400 (AC-29) while today it is 404. Say which order is intended for the time-range error (priority first, or time range first), whether A-5 covers it, and add a Confirmation case. If the owner meant "existing errors first", the helper must run after the time check, which the ADR does not allow today. | reviewer-agent (design) | Design-review 2026-12-18: resolved by the owner decision in chat, recorded in audit.md stage adr 2026-12-18T07:35:01Z (Rajagopal Aeruva) : the priority 400 comes before the endTime check (after @Valid field errors). Checked in code: the endTime check is TechnicianAvailabilityService.java lines 58-59, inside bookJob after the technician lookup; JobController.bookJob calls the service directly after @Valid, so a helper placed before the service gives the decided order. Not yet in the ADR text or Confirmation: see DR-6. | Resolved |
| DR-2 | Decision Outcome, reason; Neutral bullet on Jackson | Minor | The decisive reason says Option A is "the only option" that separates missing from `null`, but Option C also does, and the ADR rejects C on the same unverified Jackson behaviour that A relies on. Reword to the real reason. Also name a fallback if the setter-with-`null` claim fails in Jackson 3 (for example a `@JsonSetter` annotation or Option C), since A has none. `Adr017JacksonPremiseTest` already proves a similar premise for `status`; say whether the `T-v` check extends it. | reviewer-agent (design) | Design-review 2026-12-18: verified: Adr017JacksonPremiseTest (backend/src/test/java/com/serviceforge/controller) uses a public field on an untyped body class and a PATCH probe, not a setter, so it does not prove that a setter is called with null on Boot 4.0.10 (Jackson 3, tools.jackson). It cannot simply be extended; the check needs a setter-based body class. Carried to plan verification task T-v-jackson (see design/design-review.md); the Developer picks the fallback if it fails. The 'only option' wording stays for ADR text clean-up. | Carried |
| DR-3 | Decision Outcome, "second property that records whether the key was present" | Minor | If the flag has a public setter, a client can send it in the body (for example `"prioritySent": true` with no `priority`) and get a 400 or skip the default. Say the flag has a getter only (or is ignored by Jackson), and add a Confirmation case that such a key in the body is ignored, as extra fields are ignored for the status body (Feature 3 EC-10). | reviewer-agent (design) | Design-review 2026-12-18: verified: BookJobRequest has plain public setters and no Jackson annotation, so a flag setter would be bindable from the body. Carried to the Developer under T-v-jackson: the flag is not settable by Jackson, and a test sends the flag key in the body and expects it ignored. | Carried |
| DR-4 | Front matter `drivers` and index Drivers cell | Minor | `drivers` lists NFR-1 (the clock; not a driver of this decision) and the index cell does not, so the two disagree. NFR-2 (never repeat the sent value) and EC-6 drive the message rule and Confirmation but are not listed. Make front matter and index agree and list NFR-2, EC-6; remove NFR-1. All other IDs exist in the spec (checked: FR-1, FR-2, AC-1 to AC-3, AC-28, AC-29, AC-31, A-5). | reviewer-agent (design) | Design-review 2026-12-18: verified: front matter lists NFR-1 and not NFR-2 or EC-6; the index cell lists none of NFR-1, NFR-2, EC-6. Carried to ADR text clean-up at acceptance. | Carried |
| DR-5 | Confirmation `T-v`; `_index.md` intro line | Minor | ADR-026 and this ADR both name a plan task `T-v` for different checks; use distinct IDs. The intro line of `_index.md` lists "ADR-025 and ADR-026 from Feature 4" and omits ADR-027 (the table row exists). | reviewer-agent (design) | Design-review 2026-12-18: verified: ADR-026 and ADR-027 both name 'T-v'; _index.md line 2 still reads 'ADR-025 and ADR-026 from Feature 4'. Carried: the plan uses distinct IDs (T-v-clock, T-v-jackson); the index line is an Architect fix at acceptance (the reviewer may not edit _index.md). | Carried |
| DR-6 | Decision Outcome, Confirmation; spec A-5 | Minor | The owner's order decision (priority 400 before the endTime check, after @Valid) is not in the ADR text, and Confirmation has no case for it: a body with endTime not after startTime and priority P4 gives the priority message; the same body with a valid priority still gives the endTime message. A-5 says 'existing field error first' and does not mention the endTime check (BA wording; spec not edited here). Add the case to the plan test task and the sentence to the ADR at clean-up. | reviewer-agent (design) | | Open |
## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | Proposed, split out of ADR-025 (its DR-4) | Architect agent |
| 2026-12-18 | Accepted by the owner (design-review gate approved; recorded by the product session on the owner's instruction); carried: see Design review table and feature-004/design/design-review.md | Rajagopal Aeruva |
