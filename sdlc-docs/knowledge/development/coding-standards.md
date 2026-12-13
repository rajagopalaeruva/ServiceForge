<!-- discovery: discovery-002 -->
# Coding standards (as practised in the code)

The rules belong to people: [`stack-conventions.md`](stack-conventions.md), [`api-error-contract.md`](api-error-contract.md), [`booking-conflicts.md`](booking-conflicts.md), [`data-model-conventions.md`](data-model-conventions.md) and `AGENTS.md`. This file records what the code does and where it differs. It does not restate the rules.

## Backend
- Package by layer [F-0020].
- Constructor injection; no field injection [F-0072].
- Every endpoint returns `ResponseEntity`; the ones that return either a body or an `ApiError` use `ResponseEntity<?>` [F-0073].
- Request DTOs use Jakarta bean validation and the POST bodies are `@Valid` [F-0074]. The reservation `quantity` is read strictly as a whole number [F-0075].
- Feature 2 signals 404 and 409 with `NotFoundException` and `ConflictException`, mapped by `ApiExceptionHandler`; Feature 1 uses the local mapping the rule says to leave [F-0063][F-0062][F-0077][F-0029].
- Feature 3 (`JobStatusController`) catches no exception and leaves 404 and 409 to `ApiExceptionHandler`; it returns `ResponseEntity<Job>` [F-0206][F-0210].
- Models are immutable where Feature 2 added them; `Job.status` and `Technician` fields are mutable [F-0076]. `Job.status` is now changed by `changeJobStatus` [F-0213].
- Comments cite requirement and ADR IDs in Feature 2 and Feature 3 code [F-0078][F-0206][F-0210]. Some comments cite `pipeline/` paths that were not checked [F-0071]. One comment in `TechnicianController` ("paged job list") does not match the code [F-0208][F-0209].
- No database, no persistence annotations [F-0090][F-0091].
- Tests: JUnit 5. The tree now holds 25 backend test files [F-0207]. Only two of the first 13 test files were read for style in the first pass. The Feature 1 service test builds the store by hand and uses plain method names; the ADR-004 handler test uses standalone MockMvc and prefixes its methods `F2U_ADR004_` [F-0079]. None of the 12 files added since (Feature 3 and status tests) was read for style, so 23 of the 25 files are unread for style. Test layout by package: controller 18, service 5, model 1, dto 1 [F-0207].

## Frontend
- Services are `providedIn: 'root'`, use constructor-injected `HttpClient` and read the base URL from `environment.apiBaseUrl` [F-0080][F-0033].
- Components use services, not `HttpClient` [F-0082].
- Components show `err?.error?.message` with a fallback text [F-0081].
- Model interfaces use the backend field names (inferred) [F-0084].
- No test files or test script [F-0008][F-0037].

## Where code and rules differ
| Rule | Code |
|---|---|
| Every 4xx carries an `ApiError` (`api-error-contract.md`) | 405, 415 and unknown routes have no handler [F-0059] |
| Package list in `stack-conventions.md` | extra `exception` package [F-0068] |
| Concurrent state goes through one guarded component (`stack-conventions.md`, which gives ADR-001 for Feature 2 as its example) | Possible difference: Feature 1 job state is unguarded, which the rule may accept [F-0067][F-0066] |
| No business logic in components (`AGENTS.md`) | `canReserve` and form logic in the calendar component [F-0083] |
| Rule links to `../decisions/adr/`, `../bugs/` | targets not under `sdlc-docs/knowledge` [F-0070] |

The three Feature 2 models are not listed as a difference: `data-model-conventions.md` covers "any model added later" [F-0069].

Booking-conflict code matches `booking-conflicts.md` [F-0064].
