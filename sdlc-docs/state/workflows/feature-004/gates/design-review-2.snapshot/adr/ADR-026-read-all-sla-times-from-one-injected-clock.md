---
status: accepted
date: 2026-12-18
decision-makers: Rajagopal Aeruva
feature: 4
drivers: [FR-4, FR-9, FR-10, NFR-1, AC-5, AC-12, AC-16, AC-17, AC-28, AC-32, A-1]
supersedes:
---

# ADR-026: Read every SLA time from one injected `java.time.Clock`

Spec: `sdlc-docs/state/workflows/feature-004/spec.md` · Related: ADR-025 (what is derived, and the mapper that reads "now"), ADR-016 (lock), `sdlc-docs/knowledge/development/stack-conventions.md`

## Context and Problem Statement

Three values need the current time: `createdAt` at booking (FR-4), `closedAt` at status change (FR-10) and "now" when `slaState` is computed (FR-9). NFR-1 requires one time source for all three, and tests must be able to fix it so every response is the same on every run, and move it between two reads (AC-16). Today the code calls `LocalDateTime.now()` directly, only in `MockDataStore` seeding (6 calls; no other call in `backend/src/main`). There is no clock abstraction. Times are server local, with no time zones (A-1), and are truncated to whole seconds (spec section 6).

AC-28 and the Definition of Done allow the Feature 1 to 3 suites to change only in assertions that compare a whole job body. The classes that will read the clock are built directly by existing tests. Search of `backend/src/test` shows:

* `new PartsReservationService(store)`: PartsReservationServiceStatusChangeTest (2), PartsReservationServiceTest (2), ReserveReadsStatusUnderLockTest, StatusChangeAndReserveSerialisedTest, JobStatusControllerTest (inside `new JobStatusController(...)`).
* `new TechnicianAvailabilityService(dataStore)`: TechnicianAvailabilityServiceTest, BookingOverlapRegressionTest (inside `new JobController(...)`).
* `new JobController(...)`: BookingOverlapRegressionTest. `new JobStatusController(...)`: JobStatusControllerTest. `new TechnicianController(` appears in no test.
* `new Job(` with six arguments: 8 test call sites, decided in ADR-025.
* `new MockDataStore()` appears in many tests and is not changed.

## Decision Drivers

* NFR-1 / AC-5, AC-12: one source for `createdAt`, `closedAt` and "now"; a fixed value gives identical responses.
* AC-16: a test moves the clock between two reads of the same job.
* AC-17, AC-32: the time stored in `closedAt` is the time at the status change, read inside the locked step.
* AC-28: the existing tests above compile and pass unchanged.
* `AGENTS.md` and stack conventions: constructor injection only, no field injection; no new dependency.
* A-1: server local date and time, as the existing job times are.

## Considered Options

The time source:

* Option A: Inject a `java.time.Clock` bean (system default zone in production) into the classes that need the time, by constructor; tests supply a fixed or adjustable `Clock`.
* Option B: Define a project interface (for example `SlaClock` with `now()`), with a system implementation and a test implementation.
* Option C: Keep calling `LocalDateTime.now()` where needed and let tests override it through a static setter or system property.
* Option D: Let the request carry the time (a test-only header or field).

How the existing tests keep compiling (DR-1), given Option A:

* Option K1: Make `Clock` a required constructor parameter and edit the existing tests. Not allowed by AC-28.
* Option K2: Keep each current constructor and add a second constructor with the `Clock`. The old one delegates with the one system clock; the new one is the single `@Autowired` constructor for Spring.
* Option K3: Give the clock to `MockDataStore` and let the services read it from the store (`new MockDataStore()` keeps a default clock). Needs one old constructor instead of four, but makes the data store a time source.
* Option K4: Field or setter injection of the clock, with a system default. Breaks the constructor-injection rule.

## Decision Outcome

Chosen: **Option A** for the time source, and **Option K2** for existing-test compatibility.

Option A, because it meets NFR-1 and AC-16 with a type the JDK already provides, needs no new dependency, and follows the constructor-injection rule. Option K2, because it is the only one that keeps AC-28 and the injection rule and leaves the design of each class unchanged.

Details for the Developer:

* One `Clock` bean, declared once in a `@Configuration` class (placed with the application class, since the repo has no config package). It returns the constant `SlaCalculator.SYSTEM_CLOCK`, which is `Clock.systemDefaultZone()` and keeps times server local (A-1). `SlaCalculator` (package `model`, ADR-025) is the only class that calls `Clock.systemDefaultZone()`.
* Classes that read the clock take it by constructor: `PartsReservationService`, `TechnicianAvailabilityService` and `SlaJobMapper` (ADR-025). Each has one `@Autowired` constructor with the `Clock` (the mapper has only that one). Spring uses it.
* **Old constructors (DR-1).** `PartsReservationService(MockDataStore)`, `TechnicianAvailabilityService(MockDataStore)`, `JobController(TechnicianAvailabilityService)` and `JobStatusController(PartsReservationService)` stay. Each delegates to the new one with `SlaCalculator.SYSTEM_CLOCK` (the controllers build a mapper from it). `TechnicianController` is built by no test, so it just takes the mapper. `MockDataStore` and the six-argument `Job` constructor are unchanged (ADR-025). With these, every test call site listed above compiles and passes unchanged.
* **Owner acceptance needed.** The old constructors exist only so that existing tests compile; Spring never uses them. Production code that carries test-only constructors needs the owner's acceptance. An earlier feature did the same (ADR-018, on another branch, not read here). If the owner declines, the alternative is a spec change to AC-28, or Option K3. This is open question 1 below.
* Every read of the time goes through `SlaCalculator.now(Clock)`, the one place that truncates to whole seconds (`LocalDateTime.now(clock).truncatedTo(SECONDS)`). Booking uses it for `createdAt` and `slaDueAt`; `changeJobStatus` uses it for `closedAt`; the mapper uses it for "now". The state method truncates its `now` argument again, so a direct call with sub-second values behaves the same (ADR-025 DR-9).
* In `changeJobStatus` the clock is read inside the existing lock, after the status checks pass and before `closedAt` is written, so `closedAt` is the time of the winning change (AC-32, EC-10). A rejected change (already closed, not found, bad target) does not read the clock.
* No class reads the time except `SlaCalculator.now(Clock)`. The only other time calls in `backend/src/main` are the no-argument `LocalDateTime.now()` in `MockDataStore` seeding of `startTime` and `endTime` (unchanged), and `SlaCalculator.SYSTEM_CLOCK`. `createdAt` and `closedAt` for mock jobs derive from `startTime` and `endTime` (FR-12), so seeding does not read the clock for them.
* **Test replacement (DR-3).** Spring Boot is 4.0.10 (`backend/pom.xml`, `spring-boot-starter-parent`). Bean-definition overriding is off by default, so a test bean with the same name as the production `Clock` bean can fail at startup. The mechanism: a `@TestConfiguration` that declares a `Clock` bean under a different name, marked `@Primary`, imported by the full-context test. The services take the primary one by constructor. Production code has no test-only switch. **This is unverified for Boot 4.0.10**; I have not run it. Task `T-v` in the plan must prove it: a full-context test (the style of `Feature3HttpSupport`, which uses `@Autowired`) with a fixed `Clock` checks `createdAt` on a booking, `closedAt` on a status change and `slaState` on a listing, all from the fixed value. If it fails, the fallback is a `@SpringBootTest(properties = "spring.main.allow-bean-definition-overriding=true")` with a same-named test bean; the Developer reports which one worked.

### Consequences

* Good: a fixed clock makes AC-5, AC-12 and AC-16 deterministic; moving the clock between reads is a test-side change only.
* Good: the calculator in ADR-025 stays pure: it takes `now` as a value, so unit tests need no Spring context.
* Good: no existing test file is edited for the clock.
* Bad: `java.time.Clock` is an abstract class; an adjustable test clock needs a small test subclass, since `Clock.fixed` cannot move. That class lives under `backend/src/test`.
* Bad: four test-only-in-effect constructors stay in production code, and each delegates to the system clock. A reader can build a service with the wrong clock by using them; production wiring never does. Needs owner acceptance.
* Bad: rules out a time source that tests cannot replace; any later feature that needs the current time uses the same bean, not `LocalDateTime.now()`.
* Neutral / follow-up: daylight-saving, holidays and time zones stay out of scope (A-1, D-1); the system default zone is the only zone used.

### Confirmation

* NFR-1, AC-5 (fixed 2026-12-17T10:00 gives `createdAt` 10:00:00), AC-12 and AC-16 (same job, two clock values), AC-17 (`closedAt` equals the clock at the change, for `COMPLETED` and for `CANCELLED`), AC-32 (concurrent changes, `closedAt` equals T).
* Clock read inside the lock: a test with a ticking clock (each read moves it on by one second and counts reads) runs one successful change and then a rejected change. The successful change reads the clock once and `closedAt` equals that one value; the rejected change reads it zero times and leaves `closedAt` unchanged. A review item confirms the read sits between lock acquisition and the `closedAt` write.
* AC-28: the Feature 1 to 3 suites compile and pass with no edit except whole-body assertions; `git diff` of `backend/src/test` for those files shows none.
* DR-3 check (task `T-v`): the `@TestConfiguration` and `@Primary` mechanism works on 4.0.10 through the real context for booking, status change and listing.
* Review items: a search of `backend/src/main` finds `Clock.systemDefaultZone(` once (`SlaCalculator`) and `LocalDateTime.now(` without argument only in `MockDataStore` seeding of `startTime`/`endTime`; `LocalDateTime.now(clock)` only in `SlaCalculator.now`; no `@Autowired` field; the `Clock` bean is declared once; each of the four old constructors only delegates.

## Pros and Cons of the Options

### Option A: Injected `java.time.Clock`

* Good, because it is standard, needs no dependency, and `Clock.fixed` covers the AC-5 and AC-12 cases.
* Good, because one bean serves all three uses (NFR-1).
* Bad, because moving the clock needs a small test subclass, and the constructors of the touched classes change.

### Option B: Project interface `SlaClock`

* Good, because a test double is trivial to write and adjustable without a `Clock` subclass; the name says its purpose.
* Bad, because it adds a project type for something the JDK already has, in a codebase with no other such abstraction. Decided on the JDK type and no new abstraction; the cost is the test subclass named under Option A. No library takes a `Clock` here, so conversion is not a cost.

### Option C: Static `now()` with a test override

* Good, because it changes no constructor.
* Bad, because the shared mutable static leaks between tests and between parallel test classes (the repo runs concurrency tests, ADR-001), and it breaks the constructor-injection convention for a dependency.

### Option D: Time from the request

* Good, because a live check could set the time without a test double.
* Bad, because it adds an input to the public API the spec does not allow (FR-17), lets a caller choose `createdAt`, and cannot supply "now" on a read of the job list without another input.

### Option K1: Required `Clock` parameter, edit the tests

* Good, because there is one constructor per class and no way to build the wrong clock.
* Bad, because it edits 11 test call sites in 7 files, against AC-28.

### Option K2: Keep old constructors, add the `Clock` one (chosen)

* Good, because tests compile and pass unchanged and Spring has one `@Autowired` constructor.
* Bad, because four constructors exist for tests and need owner acceptance.

### Option K3: Clock held by `MockDataStore`

* Good, because only `MockDataStore` needs a default-clock constructor, so fewer old constructors remain (one, instead of four).
* Bad, because the data store becomes a time source, the controller test constructors (`new JobController(service)`) still have no clock to give the mapper, and the layer reads upward from services to the store for time.

### Option K4: Setter or field injection

* Good, because no constructor changes.
* Bad, because it breaks the constructor-injection rule in `AGENTS.md`, and a service can run with no clock set.

## More Information

* Revisit when: the application needs more than one time zone, holidays or daylight-saving rules (D-1); or an end-to-end test (Playwright) has to fix the time of a running server, which a bean replacement does not reach.
* Open questions: (1) For the owner: do you accept four old constructors (and the six-argument `Job` constructor of ADR-025) kept in production code so that existing tests compile, as an earlier feature did with ADR-018? Proposed default: yes. If no, AC-28 needs a spec change or the design moves to Option K3.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Consequences, third Bad bullet ("existing tests ... must pass a clock") | Blocker | Conflicts with the Approved spec: AC-28 and the Definition of Done require the Feature 1 to 3 suites to pass unchanged except whole-body response assertions. Today `new PartsReservationService(store)` appears in 5 test files, `new TechnicianAvailabilityService(dataStore)` in 2, and `new JobController(...)`, `new JobStatusController(new PartsReservationService(store))` in others. Adding a required `Clock` parameter edits them all. Resolve by keeping the current constructors (and say where their clock comes from, given the rule that only the configuration calls `Clock.systemDefaultZone()`), or by proposing a spec change to the owner. Not resolvable by the Developer later. | reviewer-agent (design) | Searched `backend/src/test` (listed in Context). Decided Option K2: keep the four current constructors (`PartsReservationService(MockDataStore)`, `TechnicianAvailabilityService(MockDataStore)`, `JobController(TechnicianAvailabilityService)`, `JobStatusController(PartsReservationService)`), each delegating to a new `@Autowired` constructor with the `Clock`; `Job` keeps its six-argument form (ADR-025 DR-3); `MockDataStore` unchanged. Their clock is `SlaCalculator.SYSTEM_CLOCK`, so `SlaCalculator` is the only caller of `Clock.systemDefaultZone()`. Options K1, K3, K4 are compared. The removed Bad bullet is replaced by "old constructors need owner acceptance", asked as open question 1. | Resolved |
| DR-2 | Decision Outcome, "No class other than the configuration calls LocalDateTime.now()" | Minor | Self-contradicting: the next sentence keeps `LocalDateTime.now()` in `MockDataStore` seeding (verified: 6 calls in `MockDataStore.java`, no other main-code call). Reword to "no class except the configuration and the `MockDataStore` seeding of `startTime`/`endTime`", as the Confirmation search already does. A fallback constructor from DR-1 would add another exception. | reviewer-agent (design) | Reworded: only `SlaCalculator.now(Clock)` reads the clock; the no-argument `LocalDateTime.now()` stays only in `MockDataStore` seeding of `startTime`/`endTime`; `Clock.systemDefaultZone()` is called once, in `SlaCalculator`, so the old constructors add no extra call site. Confirmation search updated. | Resolved |
| DR-3 | Decision Outcome, "Tests replace the bean" | Minor | Unverified framework claim (Spring Boot 4): a test bean of the same name as the production `Clock` bean can fail on bean-definition overriding unless the test uses `@Primary` in a test configuration or another named mechanism. Name the mechanism and add a test task that proves a fixed clock reaches the booking, status-change and listing paths through the real context (Feature3HttpSupport uses `@Autowired` full-context tests). | reviewer-agent (design) | Mechanism named: `@TestConfiguration` with a differently named `@Primary` `Clock` bean; fallback `spring.main.allow-bean-definition-overriding=true`. Spring Boot version from `pom.xml`: 4.0.10. Stated as unverified; task `T-v` must prove a fixed clock reaches booking, status change and listing in a full-context test. | Resolved |
| DR-4 | Decision Outcome, truncation to whole seconds | Minor | Says the time is truncated "where it is stored or returned" but not who truncates or that "now" for the state comparison is truncated too. Without it AC-12 boundaries (14:00 AT_RISK, 14:01 BREACHED) depend on sub-second clock values. Name the single place that truncates and add it to Confirmation (see ADR-025 DR-9). | reviewer-agent (design) | Single place named: `SlaCalculator.now(Clock)`, used for `createdAt`, `closedAt` and the mapper's "now"; the state method also truncates its argument. Confirmation in ADR-025 has the sub-second case; the review item here checks `LocalDateTime.now(clock)` appears only in that helper. | Resolved |
| DR-5 | Pros and Cons, Option B | Minor | Option B is rejected because "every use converts between the two", which names no driver and is not a cost here (no library takes a `Clock`). Its real trade-off is the opposite of Option A: a project interface gives an adjustable test double without a `Clock` subclass (the chosen option lists that as its Bad). State the driver that decides (JDK type, no new abstraction) or the cost honestly. | reviewer-agent (design) | Option B text rewritten: its real benefit (adjustable double with no subclass) is stated; the deciding driver is the JDK type with no new project abstraction, and the cost of Option A is the test subclass. The "conversion" claim is removed. | Resolved |
| DR-6 | Confirmation | Minor | AC-32 with a fixed clock passes even if the clock is read outside the lock, so "read inside the locked step" (Decision Outcome) has no check. Add a review item or a test with an adjustable clock that advances during the change. Also name a test for AC-17 on `CANCELLED` as well as `COMPLETED`. | reviewer-agent (design) | Rule made precise: the clock is read after the status checks and before the `closedAt` write, under the lock; a rejected change does not read it. Confirmation adds a ticking-clock test (read counts: one for a success, zero for a rejection) and a review item, and names AC-17 for both `COMPLETED` and `CANCELLED`. | Resolved |
| DR-7 | More Information, open question about end-to-end tests | Question | Not a real open question for this decision: the spec fixes no server clock for e2e and `Revisit when` already covers it. Judged as closed with default "none needed"; the human can confirm at acceptance. | reviewer-agent (design) | Removed from More Information; `Revisit when` already covers an end-to-end test that must fix the server clock. | Resolved |
| DR-8 | More Information, open question 1; Option K3 | Minor | The stated fallback is wrong in part: "If no, AC-28 needs a spec change or the design moves to Option K3", but Option K3 (own Cons) still leaves `new JobController(service)` and `new JobStatusController(service)` with no clock for the mapper, so K3 alone does not keep AC-28. Say what the owner gets if the answer is no: a spec change, or K3 plus another way for the controllers to get a mapper. The owner decision itself (Q-F in the index) stays open for the human; I do not close it. | reviewer-agent (design) | Design-review 2026-12-18: Q-F is answered by the owner decision in chat, recorded in audit.md stage adr 2026-12-18T07:35:01Z (Rajagopal Aeruva) : Q-F = yes (old constructors and six-argument Job stay in production code, test-only). The fallback wording (K3 alone does not keep AC-28) is therefore not decisive, but it stays wrong in the text. Carried to ADR text clean-up at acceptance. | Carried |
| DR-9 | Decision Outcome and More Information, precedent "ADR-018, on another branch, not read here" | Minor | The ADR and index row Q-F rely on a precedent that is not in this tree and was not read, so the owner cannot check it. Drop the precedent or cite an accepted ADR present under `decisions/`. | reviewer-agent (design) | Design-review 2026-12-18: verified: no ADR-018 exists under sdlc-docs/knowledge/architecture/decisions/ and the other-branch ADR was not read. The precedent stays unverifiable. Carried to ADR text clean-up: drop the precedent; the owner decision stands on its own. | Carried |
| DR-10 | More Information, open question 1; _index.md row Q-F | Minor | The owner answered Q-F (yes, 2026-12-18, audit.md stage adr), but the ADR still lists open question 1 and the index row Q-F still reads Open. Record the answer in both (Architect, on the human's instruction); the reviewer does not edit the index. | reviewer-agent (design) | | Open |
## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | Proposed | Architect agent |
| 2026-12-18 | Revised for DR-1 to DR-7: old constructors kept (Option K2) so existing tests compile unchanged, with owner-acceptance question; one truncation helper; clock read inside the lock after the checks; bean-override mechanism named and marked unverified (task `T-v`); Option B text corrected; end-to-end question removed. Status stays `proposed`. | Architect agent |
| 2026-12-18 | Accepted by the owner (design-review gate approved; recorded by the product session on the owner's instruction); carried: see Design review table and feature-004/design/design-review.md | Rajagopal Aeruva |
