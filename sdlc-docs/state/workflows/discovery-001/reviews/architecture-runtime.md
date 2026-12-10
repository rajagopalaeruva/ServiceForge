# Review: architecture-runtime (discovery-001)

Reviewer: reviewer-agent (discovery checklist from the orchestrator brief). Maker: architect-agent. Date: 2026-12-10.

Checked: `current-architecture.md`, `component-diagram.md`, `service-dependencies.md`, `data-flow.md`, `integration-map.md`; facts F-0115 to F-0129 and the facts they cite; stage guide `architecture-runtime.md`; ledger format; stage 2 inventories (`module-inventory.md`, `api-inventory.md`, `database-inventory.md`). Code opened: `ServiceForgeApplication`, all three controllers, `ApiExceptionHandler`, both services, `MockDataStore`, `application.properties`, `pom.xml`, the three DTOs read for validation, `Job`, `ConflictException`, the frontend module, root component, both screen components and their templates, both services, `environment.ts`, `package.json`, `angular.json`. Nothing was run. `discovery check` was not re-run by me.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | `component-diagram.md`, backend diagram, edge `AEH -.-> PC` (cites F-0122, F-0058) | The diagram draws `ApiExceptionHandler` acting on `PartsController` only. F-0029 says it is a global `@RestControllerAdvice` for every controller. In code it also produces the 400 for `POST /api/jobs` (bean validation, unreadable body, and `InvalidRequestException` thrown by `TechnicianAvailabilityService.bookJob`, F-0052) and the type-mismatch 400 on `/api/technicians/{id}`. Edges to `JC` and `TC` are missing. | Add `AEH` edges to `JC` and `TC` (or one edge to the controller group) with citations F-0029, F-0052. |
| RV-2 | Major | `data-flow.md` reserve sequence and read-flow table; F-0120 | `TechnicianCalendarComponent.startReserve` calls `PartsService.getParts` (`GET /api/parts`) to fill the part dropdown. The reserve sequence omits it. The read-flow table and F-0120 say the parts list is read from `StockViewComponent` only. A real HTTP call and flow are missing. | Add the `startReserve` call to the reserve sequence and a row to the read-flow table. Restate F-0120 in a new fact (set `superseded_by`) that names both callers. |
| RV-3 | Minor | `data-flow.md`, startup diagram node C (cites F-0121) | The node reads "seed(): 3 technicians, 3 jobs, then seedParts(): 5 parts". In `MockDataStore.seed()`, `seedParts()` is the first statement, before the technicians and jobs. F-0121 states no order, so the diagram adds a wrong one. | Say "seed(): seedParts() (5 parts), then 3 technicians and 3 jobs", or drop the order. |
| RV-4 | Minor | `integration-map.md` diagram edge label "7 endpoints"; `api-inventory.md` "six of the seven endpoints" | Three counts of frontend-called endpoints: the edge label says 7, the integration table says five (F-0057, correct for components), and the stage 2 inventory says six (counts service methods, including the unused `PartsService.getJobReservations`). | Make the edge label "5 of 7 endpoints" and state in the table that services expose six and components call five, so the two documents agree. |
| RV-5 | Minor | `current-architecture.md`, Shape bullet 1 (cites F-0030, F-0031, F-0032, F-0038 for port 4200) | None of those facts states port 4200. It comes from the README (F-0013) and the `ng serve` default; `angular.json` sets no port. The documents also never say how the browser reaches the API. The frontend root has no proxy configuration and `angular.json` serve options have none, so the browser calls `http://localhost:8080/api` directly, cross-origin. This is the runtime claim a reader needs and it is only implied. | Cite F-0013/F-0115 for 4200. Add one fact (Inferred, derived from F-0033, F-0036, F-0017) that no dev-server proxy is configured and calls are direct and cross-origin, and state it in `current-architecture.md` or `integration-map.md`. |
| RV-6 | Minor | `component-diagram.md` backend diagram; F-0116 "no other runtime component" | `ServiceForgeApplication` holds the `WebMvcConfigurer` bean that applies the CORS policy to `/api/**` (F-0016, F-0017). It is not a node, although it is a runtime configuration component and the policy appears in the runtime diagram. F-0116 says there is no other runtime component. | Add a node for `ServiceForgeApplication` (CORS config) with F-0016, F-0017, or reword F-0116. |
| RV-7 | Minor | `data-flow.md`, Errors section | The section lists 405, 415 and unknown routes as Unknown but omits two other unmapped paths: the defensive `IllegalArgumentException` in `PartsReservationService.reserve` (F-0060, F-0061) and the `IllegalStateException` from `MockDataStore.applyReservation` (F-0089). `PartsController` does not catch either and `ApiExceptionHandler` has no handler for them (F-0058), so their response is not an `ApiError` by the code read. | Add both as Unknown or Inferred pointers to F-0061, F-0089 and F-0102. |
| RV-8 | Minor | F-0124; `current-architecture.md` assumption 3 | F-0124 claims "the only file the backend reads is application.properties", but its own evidence says explicit file I/O calls were not searched. The claim is stronger than the evidence. | Reword F-0124's claim to "no file read or write was found in the main classes read; file I/O calls were not searched for". |
| RV-9 | Minor | F-0126 | F-0126 says the frontend joins the two features "in AppComponent". `TechnicianCalendarComponent` itself uses both `TechnicianService` and `PartsService` (F-0110); `AppComponent` only relays the `reserved` event to the stock view (F-0039). | Reword the joining point (calendar component for the workflow, `AppComponent` for the stock refresh). |
| RV-10 | Minor | `data-flow.md` startup text "Reservations start empty [F-0069]" | F-0069 is a rule-versus-code fact; it mentions empty reservations only in passing. F-0088 or F-0121 say it directly. | Cite F-0121 and F-0088. |

No Blocker. No target-architecture file exists and `architecture/decisions/` was not touched (checked directory listing).

## Edge and flow check against code

* Confirmed: `TC`/`JC` to `TAS`; `PC` to `PRS`; `TAS`/`PRS` to `MDS`; `PRS` reads jobs through `MDS.findJob`; `PRS` single `ReentrantLock` on `listStock`, `reserve`, `getJobReservations`; `bookJob` has no lock.
* Confirmed frontend edges: `AppComponent` hosts both screen components, `(reserved)` handler calls `stockView.loadParts()`; calendar uses both services; stock view uses `PartsService`; both services use `HttpClient` and `environment.apiBaseUrl`. All five HTTP calls map to existing endpoints. `GET /api/technicians/{id}` and `GET /api/jobs/{jobId}/reservations` have no caller (templates also checked).
* Missing or wrong: RV-1 (handler edges), RV-2 (calendar to `GET /api/parts`), RV-3 (startup order).
* Booking sequence order (technician, time range, conflict, save) matches code. Reserve validation order matches code.

## Facts spot-checked

| Fact | Status | Result |
|---|---|---|
| F-0017 | Discovered | Confirmed: mapping `/api/**`, origin `http://localhost:4200`, methods GET, POST, PUT, DELETE, OPTIONS, in code. |
| F-0018 | Discovered | Confirmed: name and port 8080. |
| F-0033 | Discovered | Confirmed: `apiBaseUrl` `http://localhost:8080/api`, only environment file in the listing. |
| F-0036 | Discovered | Confirmed; no port or proxy option in `angular.json` (basis for RV-5). |
| F-0044 | Discovered | Confirmed for the files I read (no `@Value`, `@ConfigurationProperties` or `Environment`); I did not open model and exception files. |
| F-0032 | Inferred | Confirmed: no router import in `AppModule`, no `router-outlet`; both component templates also have none. |
| F-0057 | Discovered | Confirmed, including templates. |
| F-0066 / F-0067 | Inferred | Confirmed: no lock in `bookJob` or `save`; `jobs` is an `ArrayList`; `findJob` runs under the PRS lock while `save` runs unguarded. |
| F-0113 | Discovered | Confirmed on the files read: no scheduler, listener or messaging annotation; seven endpoints; one `@PostConstruct`. |
| F-0114 | Inferred | Confirmed on the files read: no security annotation, dependency or filter. |
| F-0115 | Inferred | Confirmed; port 4200 rests on the README only (RV-5). Two processes and the `/api` address are correct. |
| F-0116 | Inferred | Partly confirmed (RV-6). |
| F-0118 | Inferred | Confirmed against code. |
| F-0119 | Inferred | Confirmed against code. |
| F-0120 | Inferred | Not confirmed: incomplete (RV-2). |
| F-0121 | Inferred | Claim confirmed; the diagram order is wrong (RV-3). |
| F-0122 | Inferred | Confirmed, including `InvalidRequestException` from `bookJob`. |
| F-0123 | Inferred | Confirmed on the main files read (no outbound client); medium confidence is fair. |
| F-0124 | Inferred | Confirmed on the files read; wording too strong (RV-8). |
| F-0125 | Inferred | Confirmed: in-memory lists and maps, lock inside one process. |
| F-0126 | Inferred | Store coupling confirmed; frontend part imprecise (RV-9). |
| F-0127 | Inferred | Confirmed: fixed API URL and fixed CORS origin, both in code. |
| F-0128, F-0129 | Unknown | Appropriate. Nothing in the repository shows load or monitoring behaviour. |
| F-0074, F-0075 | Discovered | Confirmed against the three DTOs and `StrictIntegerDeserializer`. |
| F-0086, F-0089 | Discovered | Confirmed against `reserve` and `applyReservation`. |

## Assumptions and Unknowns

Runtime and absence claims (F-0115, F-0123 to F-0127) are Inferred with the evidence stated and "not run". Load, logging, deployment, Node version, ownership and status changes are Unknown with notes. No target architecture is described. This part meets the checklist.

## Guide content and consistency with stage 2

All five required documents exist with the header and citations. Components, flows, integrations, queues and files, and unknowns are covered. Consistent with the module, API and database inventories on packages, seven endpoints, the in-memory store and the rule differences. Inconsistency: the frontend-called endpoint count (RV-4). Flow completeness: RV-2, RV-7.

Verdict: NEEDS_CHANGES


## Round 2

Reviewer: reviewer-agent (discovery checklist). Date: 2026-12-10. Re-read the five documents, F-0116 to F-0132 in the ledger, `api-inventory.md`, and opened `ServiceForgeApplication`, `PartsController`, `MockDataStore` (seed order), `TechnicianCalendarComponent`, `angular.json`, `package.json` and the frontend root listing. Nothing was run. `discovery check` was not re-run by me.

| ID | Status | Why |
|---|---|---|
| RV-1 | Resolved | `component-diagram.md` now has `AEH` edges to `PC`, `JC` and `TC` (F-0029, F-0052, F-0058), and the note names the `bookJob` and type-mismatch 400s. Matches the code. |
| RV-2 | Resolved | The reserve sequence now has `getParts` (`GET /api/parts`) from `startReserve`, and the read-flow table has a row for it. F-0120 carries `superseded_by: F-0130`. F-0130 names both callers and cites `startReserve`, which calls `partsService.getParts()` in the source. |
| RV-3 | Resolved | Startup node reads "seedParts() (5 parts) first, then 3 technicians and 3 jobs". `seed()` calls `seedParts()` first. |
| RV-4 | Resolved | The edge label is "5 of 7 endpoints". The integration table explains that services expose six methods and components call five. `api-inventory.md` says six from services, which agrees. |
| RV-5 | Resolved | Port 4200 now cites F-0013 and F-0115. New F-0131 (Inferred, medium) says no proxy is configured and calls are direct and cross-origin. Confirmed: the `angular.json` serve block has no `proxyConfig` or port, the `start` script is plain `ng serve`, and the frontend root has no proxy file. It is stated in `current-architecture.md` and `integration-map.md`. |
| RV-6 | Resolved | A `ServiceForgeApplication` node with CORS edges to all three controllers was added (F-0016, F-0017). F-0116 now says the class holds the `WebMvcConfigurer` bean. Matches the code. |
| RV-7 | Resolved | The Errors section lists the defensive `IllegalArgumentException` and the `IllegalStateException` from `applyReservation` as unmapped with Unknown body. New F-0132 cites F-0058, F-0060, F-0061, F-0089, F-0102. `PartsController` has no catch block, so this holds. |
| RV-8 | Resolved | F-0124 and assumption 3 now say file I/O calls were not searched for. |
| RV-9 | Resolved | F-0126 and assumption 4 now name the calendar component as the workflow join and `AppComponent` as the refresh relay. |
| RV-10 | Resolved | The startup text cites F-0121 and F-0088. |

## New findings

None. No Blocker, Major or Minor items open. Re-read all five documents for new problems: edges, citations and counts agree with each other and with the code read. New facts F-0130 to F-0132 carry the required fields, status, confidence, evidence and a source with the commit.

Counts: 10 resolved, 0 open; new findings 0 (Blocker 0, Major 0, Minor 0).

Verdict: APPROVED
