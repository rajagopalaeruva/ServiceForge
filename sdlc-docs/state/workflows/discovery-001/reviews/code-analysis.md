# Review: discovery-001, stage code-analysis

Reviewer: reviewer-agent (checker). Maker: architect-agent. Static review against source at the working tree; `discovery check` was not re-run by me (the brief says it exits 0). Nothing was edited.

Read: `code-analysis.md` and `ledger-format.md` (stage guides); the five documents; facts F-0001 to F-0112; every backend main class except `ConflictException`, `JobStatus`, `ReservationLineRequest` tests; the frontend components, services and models; `application.properties`, `pom.xml`; the rule files `stack-conventions.md`, `data-model-conventions.md`, `api-error-contract.md`, `booking-conflicts.md`; two test files.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | `coding-standards.md` "Tests" bullet; F-0079 | The bullet says "developer tests are prefixed `F2U_ADR004_`" and "controller tests use MockMvc". F-0079 rests on two files, and one of them, `TechnicianAvailabilityServiceTest`, has test methods with no such prefix (`booksAJobForAnAvailableTechnician`, `throwsForAnUnknownTechnician`). The claim is contradicted by its own evidence. 11 of 13 test files were not read. | Restate F-0079 (and the bullet) as scoped: the prefix appears in the ADR-004 handler test, Feature 1 service tests use plain names. Or read the other test files first. Drop "developer tests are prefixed" as a general rule. |
| RV-2 | Major | `coding-standards.md` "Where code and rules differ" rows 3 and 4; `database-inventory.md` "Rule versus code"; F-0067, F-0069 | Both facts carry a caveat that the documents drop. `stack-conventions.md` says "(see ADR-001 for Feature 2)", so the rule itself names Feature 2 as its example. `data-model-conventions.md` says "`Technician`, `Job`, `JobStatus`, **and any model added later**", so three extra models are already covered by the rule. Listing them as differences overstates the gap. | State these as "possible difference" with the caveat from the facts, or remove the model row. Keep the concurrency row but say the rule's example is Feature 2. |
| RV-3 | Minor | `module-inventory.md`, "No message handler or scheduled job was found" cites F-0020, F-0103, F-0104 | None of those facts says anything about message handlers or schedulers; they list packages and classes. The sentence is true (no `@Scheduled`, listener or similar in the files I read) but has no supporting fact. The stage guide asks for these interfaces explicitly. | Add an absence fact (medium confidence, with the method used) and cite it. |
| RV-4 | Minor | F-0029, F-0044, F-0046, F-0047, F-0048 | `timestamp` is `2026-12-10T10:40:00Z`. The current time is 10:45 +05:30, which is 05:15Z, so these are in the future. The local time looks to have been written with a `Z`. F-0049 to F-0112 use 05:09Z. | Correct to `05:10:00Z` (or the real time). |
| RV-5 | Minor | Facts F-0006 to F-0048 versus F-0049 to F-0112 | Two different commits are recorded: `08c07dfce2` and `526aa8ddd5`. `api-inventory.md` names only 526aa8dd. | Confirm nothing in the discovery roots differs between the commits, or restate on one commit. |
| RV-6 | Minor | `api-inventory.md` | No statement on access control. `security-baseline.md` item 5 expects data-changing endpoints to say who may call them. I found no authentication in the code, but the inventory is silent. | Add a fact and a line: no authentication or authorization found on any of the seven endpoints (state the method of the check), or list it under Unknown. |

Counts: Blocker 0, Major 2, Minor 4.

## Checklist results

1. Citations: every sentence I read has a citation. Citations match the claim except RV-3, and RV-1 and RV-2 where the doc says more than the fact.
2. API inventory: all three controllers opened. Seven endpoints in code, seven in the inventory (GET technicians, GET technicians/{id}, GET technicians/{id}/jobs, POST jobs, GET parts, POST jobs/{jobId}/reservations, GET jobs/{jobId}/reservations). Methods, paths, request and response types, status codes, error order (400, 404 job, 404 part, 409 status, 409 stock) and the handler's six mappings are correct. No invented endpoint. See RV-6 for the one gap.
3. Spot-checks: 31 facts, below.
4. Status and confidence: Inferred facts carry `derived_from`; Unknown facts have notes and low confidence. Rule files are compared and never described as product code. Over-reach: RV-1, RV-2.
5. Required content: the five documents are present with the `<!-- discovery: discovery-001 -->` header. Entry points, packages, data model, relations, seed data, patterns and rule differences are covered. Gaps are RV-3 and RV-6.

## Facts spot-checked

| Fact | Result |
|---|---|
| F-0049, F-0050, F-0051 | Confirmed against `TechnicianController`. |
| F-0052 | Confirmed (`JobController` catches, handler gives 400 for `InvalidRequestException`). |
| F-0053, F-0054, F-0056 | Confirmed against `PartsController` and service. |
| F-0055 | Confirmed; order of checks matches `reserve`. |
| F-0058 | Confirmed: six `@ExceptionHandler` methods, none for the listed types. |
| F-0059 | Confirmed as Inferred, medium; honest that nothing was run. |
| F-0060 | Confirmed. |
| F-0061 | Confirmed: no catch in `PartsController`; DTO annotations reject the same inputs. |
| F-0062 | Confirmed against `api-error-contract.md`. |
| F-0063 | Confirmed. |
| F-0064 | Confirmed; predicate and 45-minute buffer match `booking-conflicts.md`. |
| F-0065 | Confirmed: technician lookup precedes the time-range check. |
| F-0066 | Confirmed: no lock or synchronized in service or store. |
| F-0067 | Fact is accurate and caveated; the documents drop the caveat (RV-2). |
| F-0068 | Confirmed: rule lists five packages, code has six. |
| F-0069 | Fact accurate and caveated; documents overstate (RV-2). |
| F-0070 | Confirmed: links point to `../decisions/adr/`, `../decisions/feature-1-decisions.md`, `../bugs/`. |
| F-0073 | Confirmed from signatures. |
| F-0074, F-0075 | Confirmed against the three DTOs and the deserializer. |
| F-0076 | Confirmed for `Part`, `Reservation`, `ReservationResult`, `Job`, `Technician`. |
| F-0079 | Contradicted in part (RV-1). |
| F-0083 | Confirmed: `canReserve`, sort in `loadJobs`, success message in the component. Judgement call is disclosed in the fact. |
| F-0084 | Confirmed against the model files. |
| F-0086, F-0089 | Confirmed. |
| F-0093 | Confirmed (ids 1 to 3 seeded, first booking gets 4). |
| F-0095, F-0100 | Confirmed. |
| F-0101 | Confirmed: nothing in the services or store calls `setStatus`. |
| F-0103 to F-0108 | Package contents match the directory listing. |
| F-0109 | Consistent with imports in the files read. |
| F-0110, F-0111, F-0112 | Confirmed. |
| F-0040 | Confirmed: controller 10, service 2, dto 1. |

Not checked: `ConflictException` Javadoc (F-0077, partly), F-0091 for files outside the model package, anything that needs a run.

Verdict: NEEDS_CHANGES



## Round 2

Reviewer: reviewer-agent (checker). Static review; nothing edited except this section. `discovery check` was not re-run by me (the brief says exit 0). RV-5 rests on the orchestrator's `git diff --stat 08c07df 526aa8d -- backend frontend README.md` (empty); I did not run git.

Read again: the five documents (`coding-standards.md`, `module-inventory.md`, `database-inventory.md`, `api-inventory.md`, `design-patterns.md`), `facts.jsonl` in full (F-0006 to F-0114), and the source behind every changed or new fact: `TechnicianAvailabilityServiceTest`, `ApiExceptionHandlerNotFoundConflictTest`, `ServiceForgeApplication`, `MockDataStore`, the three controllers, both services, `pom.xml`, `stack-conventions.md`, `data-model-conventions.md`, and the backend source listing.

### Earlier findings

| ID | Status | Why |
|---|---|---|
| RV-1 | Resolved | F-0079 now says two of 13 test files were read, gives plain names for the Feature 1 service test and the `F2U_ADR004_` prefix for the ADR-004 handler test only, and says the other eleven are unknown. Both claims match the two test files (method names, standalone MockMvc with a probe controller, "Developer's own unit test" Javadoc). The `coding-standards.md` Tests bullet matches the fact, with no general rule. |
| RV-2 | Resolved | F-0067 now carries the caveat (rule names Feature 2 / ADR-001 as its example; gap "may be accepted") and the row in `coding-standards.md` says "Possible difference". F-0069 now says "probably no difference", the model row is gone from the differences table and replaced by a note, and `database-inventory.md` says "No difference found". Matches `stack-conventions.md` ("see ADR-001 for Feature 2") and `data-model-conventions.md` ("and any model added later"). The unguarded `bookJob`/`save` against `findJob` under the Feature 2 lock is as stated. |
| RV-3 | Resolved | F-0113 added (Discovered, medium, absence claim, method stated, scope limits stated). `module-inventory.md` cites it and says "absence check, not a proof". In the files I opened there is no `@Scheduled`, `@EventListener`, `@Async` or messaging annotation, and `pom.xml` has only web, validation and test starters. The only non-HTTP entry points are `main` and the `@PostConstruct` `seed()`. |
| RV-4 | Resolved | F-0029, F-0044, F-0046, F-0047 and F-0048 now carry `2026-12-10T05:02:00Z`. No timestamp in the ledger is later than 05:18Z, which is before the current time (05:20Z). |
| RV-5 | Resolved | `api-inventory.md` names both commits and states that the product code is identical, citing the empty diff. Remaining gap: see RV-7. |
| RV-6 | Resolved | F-0114 added (Inferred, medium, derived from F-0009, F-0017, F-0103, method and limits stated) and an "Access control" section added to `api-inventory.md`. Checked: no security annotation in the three controllers or `ServiceForgeApplication`, no security dependency in `pom.xml`, the only `WebMvcConfigurer` bean is the CORS mapping, and the two data-changing POST endpoints are named. |

### New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-7 | Minor | `api-inventory.md` intro | The sentence "the second commit only added `sdlc-docs` files" is not supported by the diff that was run, which was limited to `backend frontend README.md`. Files elsewhere (`ai-sdlc`, `.kiro`, `.github`) are outside it. The conclusion (same product code) holds; the parenthetical does not. The commit equivalence has no fact ID either. | Drop the parenthetical or back it with a diff over the whole tree. Optionally record the equivalence as a fact. |
| RV-8 | Minor | F-0114 | "no filter or interceptor class exists" is a project-wide claim, but `derived_from` lists only F-0103 (the controller package). The other package listings (F-0104 to F-0108) are what support it. The claim is true by those listings. | Add F-0104 to F-0108 to `derived_from`. |
| RV-9 | Minor | `module-inventory.md` ("Services also import the DTOs and exceptions"); `design-patterns.md` ("Services import the request DTOs") | Only `PartsReservationService` imports DTOs (`ReserveRequest`, `ReservationLineRequest`). `TechnicianAvailabilityService` imports `data`, `exception` and `model` only. F-0109 says this correctly; the two documents generalise it to all services. | Say "`PartsReservationService` imports the request DTOs". |
| RV-10 | Minor | `api-inventory.md`, "Reserve endpoint errors", item 1 | The 400 list omits a non-numeric `jobId`, which F-0055 includes. The two GET rows state the non-numeric case, so the POST section is inconsistent with them. | Add "non-numeric jobId" to item 1. |

Counts: earlier items resolved 6, open 0. New findings: Blocker 0, Major 0, Minor 4.

Checked and found fine on re-read: endpoint count, methods, paths, status codes and error order against the three controllers and `PartsReservationService.reserve`; the 45-minute interval predicate against `bookJob`; seed data, ids and part catalogue against `MockDataStore`; structure of the package and model tables; no document describes a rule file as product code.

Not checked: frontend source beyond what the first round covered, `ApiExceptionHandler` (not reopened this round), anything that needs a run.

Verdict: APPROVED
