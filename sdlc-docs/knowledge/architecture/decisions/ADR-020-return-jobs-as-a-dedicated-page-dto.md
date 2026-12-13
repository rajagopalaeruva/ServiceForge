---
status: accepted
date: 2026-12-13
decision-makers: Rajagopal Aeruva (recorded by the assistant on the owner's instruction, 2026-12-13)
feature: 6
drivers: [FR-1, FR-2, FR-5, FR-6, FR-23, NFR-2, NFR-4, AC-1, AC-3]
supersedes:
---

# ADR-020: Return jobs as a dedicated page DTO

Spec: `sdlc-docs/state/workflows/feature-006/spec.md` · Related: ADR-003 (`Job` and its JSON stay untouched), `stack-conventions.md`, D-3 in the spec (paging `GET /api/technicians` later)

## Context and Problem Statement

`GET /api/technicians/{id}/jobs` must return an object with exactly `items`, `page`, `size`, `totalItems`, `totalPages` (FR-1) instead of a bare `List<Job>`. `items` holds `Job` objects with the same six fields as today (FR-2, AC-3). The controller currently returns `ResponseEntity<?>` holding a list. Something must carry the five fields. Spring Data's `Page` is not available: `backend/pom.xml` lists only `spring-boot-starter-web`, `spring-boot-starter-validation` and `spring-boot-starter-test` (checked by search). Adding a library for five fields would be a new backend dependency, which `AGENTS.md` (in-memory data, no database or external service; NFR-4) does not call for and which would need its own recorded decision. FR-30 is a frontend rule and is not the basis here.

## Decision Drivers

* FR-1 / AC-1: the body has exactly these five keys and is not an array.
* FR-2 / AC-3: `Job` JSON unchanged, no field added to the `Job` model (ADR-003).
* D-3: paging `GET /api/technicians` is a likely later feature and should reuse the shape. This is the only driver that separates Option A from Option B, and it is a deferred item (speculative); the other drivers are met by both.
* Convention: DTOs live in `dto`, no business logic in controllers (`stack-conventions.md`).
* Typing: the key set must not depend on a hand-built map.

## Considered Options

* Option A: one generic `PageResponse<T>` class in `dto` (fields `items`, `page`, `size`, `totalItems`, `totalPages`), built by `TechnicianAvailabilityService` through a new paging method that returns `PageResponse<Job>`. The existing `getJobsForTechnician(Long)` keeps its `List<Job>` return and order, because the booking conflict check reads it (DEP-1, FR-23).
* Option B: a job-specific `JobPage` class in `dto`.
* Option C: build a `LinkedHashMap<String,Object>` in the controller.

## Decision Outcome

Chosen option: "Option A: generic `PageResponse<T>` in `dto`", because it fixes the five keys in one typed class and is reusable for D-3 at no extra cost to this feature. D-3 is the deciding driver and it is a deferred item, so the margin over Option B is small; both meet FR-1 and FR-2.

### Consequences

* Good: key names and types are checked by the compiler; `Job` is not touched.
* Good: a later paged endpoint reuses the class.
* Bad: a generic class carries a type parameter that only one endpoint uses today.
* Bad: no `Page` import from a library; `totalPages` arithmetic is ours (see ADR-022).
* Bad (rules out the bare-list response): the response of `GET /api/technicians/{id}/jobs` changes from a JSON array to an object. Existing backend tests that pin the bare list must change. They are exactly the FR-24 list under `backend/src/test/java/com/serviceforge/controller/`: `Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport` and `Feature2PartsHttpPart1Test`. FR-24 and AC-24 permit the edit (read `items`, intent unchanged), so this ADR does not need a spec change.
* Bad (known break): the dispatcher MCP client (`tools/mcp-server/src/serviceforge_mcp/client.py`) reads the bare list and breaks until the follow-up. This is owner decision R-5 / A-18 and deferred item D-5 in the spec; it is not changed by this feature.
* Neutral / follow-up: the Developer adds the class in `dto`; `TechnicianAvailabilityService` returns `PageResponse<Job>` from the new paging method (ADR-022); the controller only wraps it in `ResponseEntity`. The frontend mirrors it as a TypeScript interface (ADR-023).

### Confirmation

AC-1 (keys, not an array), AC-3 (`Job` field names), AC-2, AC-4, AC-5 (values); AC-24 (the four FR-24 test files read `items` and pass). Review item: no `Map` built in the controller; no field added to `Job`; `getJobsForTechnician(Long)` unchanged.

## Pros and Cons of the Options

### Option A: generic `PageResponse<T>`

* Good, because it meets FR-1 and FR-2 with typed fields and allows reuse (D-3).
* Bad, because generics add a small amount of abstraction for one use.

### Option B: `JobPage`

* Good, because it is the most direct reading of the spec.
* Bad, because it fails the D-3 driver: a second paged endpoint (paging `GET /api/technicians`) would need a second near-identical class or a refactor.

### Option C: map in the controller

* Good, because it is the least code.
* Bad, because the key set is unchecked, a typo changes the contract silently, and it puts response building in the controller.

## More Information

* Revisit when: a second endpoint needs a different paging shape (for example cursor paging, D-4).
* Open questions: None.

## Design review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Consequences (existing tests and consumers) | Major | The decision changes the response of `GET /api/technicians/{id}/jobs` from a JSON array to an object, but Consequences do not list the existing tests that pin the bare list or say whether the spec lets the task change them. Name the four FR-24 files (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, spec FR-24, AC-24) and state that FR-24 permits the edit. Also record the known break of the MCP client (spec R-5, A-18, D-5) as a consequence, so a later reader sees what this shape change rules out. | reviewer-agent (design) | Consequences now name the four FR-24 files, state that FR-24 and AC-24 permit the edit, and record the MCP client break (R-5, A-18, D-5). AC-24 added to Confirmation. | Resolved |
| DR-2 | Context, "a new dependency is not allowed (NFR-4, FR-30 ...)" | Minor | NFR-4 says "no database or external service", and FR-30 is a frontend rule (no runtime dependency in `frontend/`). Neither forbids a backend library. Cite the real basis (for example `AGENTS.md` minimal backend, or the spec's constraints) and mark "Spring Data `Page` is not on the classpath" as unverified or check it against `backend/pom.xml` (not checked by the reviewer). | reviewer-agent (design) | Context now cites `AGENTS.md` and NFR-4 and states that FR-30 is a frontend rule. Checked `backend/pom.xml` by search: no Spring Data dependency, only web, validation and test starters. | Resolved |
| DR-3 | Decision Outcome and Option B | Minor | Both A and B meet every listed driver (FR-1, FR-2, typed key set, `dto` layer). The only driver that separates them is D-3, a deferred item, so the chosen reason is speculative. Say so, or name the driver that decides, and tie Option B's disadvantage ("a second endpoint would need a second class") to a driver. | reviewer-agent (design) | Drivers and Decision Outcome now say D-3 is the only separating driver and that it is deferred, so the margin is small. Option B's disadvantage is tied to the D-3 driver. | Resolved |
| DR-4 | Decision Outcome, "built by the service" | Minor | The service is not named. The controller uses `TechnicianAvailabilityService` (`availabilityService`); there is no `TechnicianService` on the backend. State which class returns `PageResponse<Job>` and that the existing `getJobsForTechnician(Long)` list method stays unchanged (booking conflict code reads it, DEP-1, FR-23). | reviewer-agent (design) | Option A names `TechnicianAvailabilityService` and a new paging method returning `PageResponse<Job>`; `getJobsForTechnician(Long)` keeps its list return and order. Confirmation has a review item for it. | Resolved |
| DR-5 | `_index.md` rows for ADR-020 to ADR-023 and the "Developer gate" section | Minor | (a) The index title "Return the paged jobs as one generic page DTO" does not match the file name `ADR-020-return-jobs-as-a-dedicated-page-dto.md` ("dedicated"), and the file name of ADR-021 says "reuse the shared 400 mapping" while its title does not. Align names or titles. (b) "Developer gate" has a paragraph for Features 2 and 3 only; none says the Developer may start Feature 6 only when ADR-020 to ADR-023 are `accepted` and the plan is `Approved`. Add it when the ADRs are accepted. | reviewer-agent (design) | (a) Done: `_index.md` titles for ADR-020 to ADR-023 now match the file names (owner decision 2026-12-13). (b) Not done on purpose: the Feature 6 Developer-gate paragraph is added when the ADRs are accepted and the plan is Approved, as the finding itself says; this needs a human acceptance first. (b) Done: ADR-020 to ADR-024 are `accepted` and the Feature 6 plan is `Approved`; the Feature 6 Developer-gate paragraph is now in `_index.md` (plan task T-0 a). | Resolved |
| DR-6 | `_index.md` "Considered but not written as ADRs (Feature 6)" (3 rows) | n/a | Checked and acceptable: seed data (FR-20, AC-20 fix it, no open choice), Karma and Jasmine setup (owner decision Q-2 option A, FR-27 to FR-30, DEP-7), 400 and 404 mapping (ADR-004 handler, parsing in ADR-021). No row hides a decision with real alternatives. The MCP client (A-18, D-5) and the FR-26 test edits are decided in the spec, so their absence is acceptable. | reviewer-agent (design) | | Resolved |
| DR-7 | Checks that passed (ADR-020) | n/a | Checked: the ADR is one decision; Context states the problem; cited IDs FR-1, FR-2, FR-5, FR-6, FR-23, NFR-2, NFR-4, AC-1, AC-3 exist in spec v0.8; three options, none needs a database or external service; each option has a disadvantage; no conflict with ADR-003 (`Job` untouched), ADR-004 or `AGENTS.md` (DTO in `dto`, response wrapped in `ResponseEntity`); Confirmation names AC-1 to AC-5; a revisit trigger is stated; no open question. | reviewer-agent (design) | | Resolved |
| DR-8 | Re-check 1 of DR-1 to DR-4 (Consequences, Context, Decision Outcome, Option A; `backend/pom.xml`; `backend/src/test`; spec FR-24, R-5, A-18, D-5) | n/a | Confirmed. DR-1: the four FR-24 files named in Consequences are the only test files under `backend/src/test` that call `/api/technicians/{id}/jobs` (search), and match spec FR-24; the MCP break is recorded with R-5, A-18, D-5; AC-24 is in Confirmation. DR-2: `backend/pom.xml` has only the web, validation and test starters, as the Context says. DR-3: D-3 is stated as the one separating driver and as deferred. DR-4: Option A names `TechnicianAvailabilityService` and keeps `getJobsForTechnician(Long)` unchanged (it is read at `TechnicianAvailabilityService` line 62 by the booking check). No new problem found in the revision. DR-5 stays Open (see its Resolution); `_index.md` rows for ADR-020 to ADR-023 now match the file names, and the Developer-gate paragraph for Feature 6 is still absent, which is correct until acceptance. | reviewer-agent (design) | | Resolved |
| DR-9 | Title (H1) against file name and `_index.md` row | Minor | The H1 reads "Return the paged jobs as one generic page DTO in the `dto` layer". The file name and the index title say "dedicated page DTO". The owner chose to align the index with the file names (DR-5a); the H1 of this file was not aligned. Make the H1 and the index title say the same thing. | reviewer-agent (design) | H1 changed to "Return jobs as a dedicated page DTO", which equals the file name and the `_index.md` title. The generic `PageResponse<T>` in `dto` is still the chosen option (Option A, Decision Outcome). | Resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-13 | Proposed | Architect agent |
| 2026-12-13 | Revised for design review DR-1 to DR-5 (owner decision 2026-12-13, Rajagopal Aeruva); still proposed | Architect agent |
| 2026-12-13 | H1 aligned with file name and index title (DR-9, owner decision 2026-12-13, Rajagopal Aeruva); DR-5 (b) left open; still proposed | Architect agent |
