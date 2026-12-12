# Architecture Decision Records (product) - index
Product ADRs of ServiceForge (ADR-001 to ADR-005 from Feature 2, ADR-016 and ADR-017 from Feature 3, ADR-018 and ADR-019 from Feature 5), moved here by stage S2 (ADR-012). Framework ADRs stay in `pipeline/decisions/adr/_index.md` until S3. The text below is the one the combined index had.

ADRs are written by the Architect agent (`.claude/agents/architect-agent.md`, skill `.claude/skills/adr-generation-skill/SKILL.md`) in MADR format, from `_template.md`. Only a human sets `accepted`. The Developer builds inside every `accepted` ADR for the feature.

Statuses: `proposed`, `accepted`, `rejected`, `deprecated`, `superseded by ADR-NNN`.

Read this index first. Open an ADR in full only when its one-line decision touches what you are building, and then read its Decision Outcome, Consequences and Confirmation.

Every new ADR goes through design review (Reviewer agent, design mode) before a human accepts it. ADR-000 to ADR-005 were accepted by the human before that step existed (2026-11-17), have no Design review table, and are not retrofitted.
## Index
| ADR | Title | Decision in one line | Status | Feature | Drivers (requirements) |
|---|---|---|---|---|---|
| [ADR-001](ADR-001-serialise-stock-changes-with-one-lock.md) | Serialise stock changes with one lock | One lock around check-and-apply and the stock read, private to one service operation; safe for a single instance only. | accepted | 2 | FR-14, FR-7, NFR-3, NFR-4, AC-17, EC-8 |
| [ADR-002](ADR-002-validate-everything-then-apply.md) | Validate the whole request first, then apply it in one step | Aggregate lines, run all checks in FR-12 order without changing state, then apply; 409 stock message names the first short part by ascending id. | accepted | 2 | FR-5, FR-6, FR-7, FR-11, FR-12, NFR-4, AC-5, AC-6, AC-12, AC-14, EC-3, EC-5, EC-11 |
| [ADR-003](ADR-003-store-reservations-separately-from-jobs.md) | Keep parts and reservations in their own structures, not on `Job` | Parts and per-job reserved quantities are separate maps in `MockDataStore`; `Job` and its JSON are untouched. | accepted | 2 | FR-1, FR-8, FR-9, FR-13, FR-17, NFR-1, NFR-4, NFR-8, AC-15, AC-16, AC-21, AC-22 |
| [ADR-004](ADR-004-map-errors-to-apierror-in-one-place.md) | Map Feature 2 errors to `ApiError` in one place | One `@RestControllerAdvice` (`ApiExceptionHandler`, from BUG-003) maps 400; Feature 2 uses its own exception types for 404 and 409. | accepted | 2 | FR-5, FR-11, FR-12, NFR-2, NFR-7, NFR-8, AC-9, AC-10, AC-11, AC-13, EC-9 |
| [ADR-005](ADR-005-parse-quantity-strictly-on-the-reservation-request-only.md) | Parse the reservation quantity strictly, on that request only | Strict whole-number parsing on the reservation quantity field only; Jackson's default leniency stays on for Feature 1. | accepted | 2 | FR-5, NFR-7, NFR-8, AC-9, EC-1, EC-2, EC-3 |
| [ADR-016](ADR-016-change-job-status-under-the-existing-service-lock.md) | Change job status under the existing parts-service lock | The status change is one more operation of `PartsReservationService`, run under its private lock (extends ADR-001's lock to job status; ADR-001's rules unchanged); `Job.status` becomes volatile. | accepted | 3 | FR-12, FR-10, FR-4, FR-8, FR-11, NFR-3, AC-13, AC-14, AC-27, EC-9, EC-12 |
| [ADR-017](ADR-017-validate-the-status-body-by-hand-before-the-service.md) | Validate the status body by hand in the controller, before the service | `status` is read as an untyped JSON value and checked in the controller (400 naming `status`) before the service runs; shared handler and Jackson settings unchanged. | accepted | 3 | FR-6, FR-7, FR-9, NFR-1, NFR-4, AC-7 to AC-10, AC-12, AC-19 to AC-26, AC-29, EC-3 to EC-6, EC-10 |
| [ADR-018](ADR-018-read-list-parameters-as-raw-text-and-validate-strictly-by-hand.md) | Read the list parameters as raw text and validate them strictly by hand | `GET /api/jobs` reads its query parameters as raw text and checks them in one strict reader in the FR-11 order (repeated, padded, signed, empty, out-of-range values are 400 naming the parameter); shared handler and Spring conversion unchanged. Other query parameters are ignored. The reader is its own class in `controller`. Number stays 018 on this branch and is renumbered at merge (`demo/sla-tracking` has a different ADR-018). | accepted | 5 | FR-3, FR-4, FR-6, FR-9, FR-10, FR-11, FR-17, FR-18, NFR-1, AC-10, AC-11, AC-12, AC-13, AC-14, AC-20, AC-21, AC-22, EC-1, EC-2, EC-3, EC-5, EC-6, EC-7, EC-8, EC-10, EC-11, EC-15, EC-16, EC-17, EC-18, EC-20, EC-21, EC-23 |
| [ADR-019](ADR-019-filter-and-page-one-unlocked-copy-of-the-job-list.md) | Filter and page one unlocked copy of the job list, in a new service class | A new `JobListService` copies `getAllJobs()` once, drops nulls, filters, sorts by id and slices the copy, takes no lock; the `GET` is in a new `JobListController` on `/api/jobs`; `MockDataStore`, `TechnicianAvailabilityService`, `JobController` and all existing tests are unedited; new `JobPage` response type. G-6 stays recorded and is accepted by the owner. Number stays 019 on this branch and is renumbered at merge (see ADR-018). | accepted | 5 | FR-1, FR-2, FR-5, FR-7, FR-8, FR-10, FR-12, FR-13, FR-14, FR-15, FR-18, NFR-2, AC-1, AC-2, AC-6, AC-7, AC-8, AC-12, AC-13, AC-15, AC-16, AC-17, AC-18, AC-19, AC-21, EC-12, EC-13, EC-19 |

## Features without ADRs

A feature appears here only when the Architect has recorded that it needs no ADR, with the reason. The Developer gate (`python scripts/pipeline.py gate`) accepts a feature with no ADR files only if it has a row here.

| Feature | Reason |
|---|---|
| 1 | Built before ADRs were adopted (ADR-000). Its decisions stay in `sdlc-docs/state/workflows/feature-001/decisions.md`; not retrofitted. |

## Considered but not written as ADRs (Feature 2)

| Item | Why no ADR |
|---|---|
| Permanent, in-memory reservations (A-6, D-1, D-2) | Already decided in the approved spec as an assumption and a deferred decision; no alternative is on the table for this build. Recorded as a consequence in ADR-003. |
| Constructor injection, `ResponseEntity<T>`, package-by-layer | Settled by `AGENTS.md` and `build-code-skill`. |
| Angular service for HTTP calls | Settled by `AGENTS.md` and `build-code-skill` (NFR-6). |

## Considered but not written as ADRs (Feature 3)

| Item | Why no ADR |
|---|---|
| Mapping the new 404, 409 and 400 outcomes to `ApiError` | Settled by ADR-004: existing `NotFoundException`, `ConflictException`, `InvalidRequestException` and the path-variable type-mismatch handler already produce them. No new type or mapping is needed. |
| Keeping reservations and stock when a job closes (FR-11) | Settled by ADR-003: parts and reservations live apart from `Job`, so changing `Job.status` cannot touch them. |
| Closed jobs still blocking a calendar slot (G-4) | A recorded scope decision (Q-4, D-4), not a design choice; booking-conflict code is unchanged. |
| Releasing parts on cancel, access control, frontend (G-1 to G-3) | Out of scope in the spec; each is a later feature. |
| Fixing the unguarded job list (RV-46, D-5) | Deferred, not done in Feature 3: it changes Feature 1's booking path (`MockDataStore.findJob` and `save`), outside the approved scope. ADR-016 records it as a known gap tied to D-5 (a status change running alongside a booking can return 500), which spec 1.1 carries as G-6. |
| Where the SCHEDULED-only transition rule lives, and the 409 message wording | The rule is decided in ADR-016 (validation order inside the lock: 404, then 409, then write); message text follows the existing `ConflictException` pattern and FR-4. |

## Considered but not written as ADRs (Feature 5)

| Item | Why no ADR |
|---|---|
| `GET /api/jobs` on the same path as `POST /api/jobs` and the PATCH base path (workflow plan point 1, R-2) | The `GET` is in a new controller class (`JobListController`) with the same class-level `/api/jobs` path as `JobController`; Spring routes by path plus HTTP method. Where the `GET` lives is decided in ADR-019 (controller placement). Proved by AC-18. |
| Paged response type and `page` times `size` arithmetic (point 4) | The fields are fixed by FR-1 and the behaviour by FR-8, FR-18, EC-19. They are rules, not decided options, and are recorded as such in ADR-019 so the Developer finds them in one place. |
| Check order `status`, `technicianId`, `page`, `size`, then 404 (point 5) | Fixed by FR-11. Where it is enforced is recorded in ADR-018. |
| Migration-safety check for the new paged type | Not applicable: `Job` is unchanged (DEP-1) and the new type is a response object, not stored. Stated in ADR-019. |
| Spec v2.2 additions: `sortBy`, `sortDir`, six-field comparator, null-last, tie-break, `size`>100 = 400, null filter fields, isolated data set for AC-34 and AC-37 | Rechecked against ADR-018 and ADR-019 on 2026-12-12: both still hold, no contradiction, so no ADR-020. The comparator shape, null placement, the one-time read of `status` and the test seam are binding rules, not decisions with real alternatives. Record: `sdlc-docs/state/workflows/feature-005/design/adr-recheck.md` (awaiting design review and the owner's acceptance). |

## Open questions for the human reviewer
| ID | ADR | Question | Status |
|---|---|---|---|
| Q-A | ADR-002 | Wording of the 409 message when more than one part is short | **Resolved 2026-11-17:** name the first short part by ascending id, with requested and available quantities |
| Q-B | ADR-004 | Is BUG-003 Option A (central error handler) approved? | **Resolved 2026-11-17: yes, approved.** ADR-004 stands with Option A. |
| Q-C | ADR-016 | Is it acceptable that a status change and a reservation for one job are now serialised, though the spec leaves that pair unspecified (EC-12)? Proposed default: yes. | **Resolved 2026-12-10: yes** (Rajagopal Aeruva; recorded by the Architect agent on the human's instruction). Serialised; EC-12 stays untested. The human also read ADR-016 as extending ADR-001's lock to job status (no superseding ADR) and deferred the RV-46 fix. |
| Q-D | ADR-017 | FR-6 says unreadable JSON gets a 400 naming `status`; AC-9 requires only an `ApiError`. The ADR follows AC-9 (shared "Malformed request body"). Proposed default: accept. | **Resolved 2026-12-10:** follow AC-9. A malformed or empty body gets 400 with the shared "Malformed request body"; a readable body with a bad `status` value gets 400 naming `status`. Spec 1.1 carries the FR-6 clarification (awaiting human re-approval). |
| ADR-018-Q-1 | ADR-018 | Are query parameters other than the four ignored? Spec is silent. | **Resolved 2026-12-12: yes, ignored** (Rajagopal Aeruva; recorded by the assistant on the owner's instruction; no clock, date is the latest in the repo records). Explicit rule in ADR-018. Spec gap: the BA may optionally add a requirement; the spec is not edited. |
| ADR-018-Q-2 | ADR-018, ADR-019 | Final ADR numbers: 018 and 019 collide with `demo/sla-tracking` (ADR-016 to ADR-018 there). | **Resolved 2026-12-12:** numbers stay 018 and 019 and are renumbered at merge (Rajagopal Aeruva; recorded as above). Citations of ADR-016 and ADR-017 mean this branch's feature 3 ADRs; the other branch has different ones. |
| ADR-019-Q-1 | ADR-019 | Accept that `GET /api/jobs` has the same unguarded-list exposure (G-6) as the per-technician route, recorded and not fixed here? | **Resolved 2026-12-12: yes, accepted** (Rajagopal Aeruva; recorded as above). |

## Developer gate

The Developer may start Feature 2 only when every ADR above that applies to Feature 2 (ADR-001 to ADR-005) is `accepted` and the work plan `sdlc-docs/state/workflows/feature-002/plan.md` is `Approved`. ADR-000 is a process decision and does not gate a feature. Run `python scripts/pipeline.py gate --role Developer --feature 2` to check this.

The Developer may start Feature 3 only when ADR-016 and ADR-017 are `accepted` and the work plan `sdlc-docs/state/workflows/feature-003/plan.md` is `Approved`. Run `python ai-sdlc/scripts/pipeline.py gate --role Developer --feature 3` to check this.

The Developer may start Feature 5 only when ADR-018 and ADR-019 are `accepted` and the work plan `sdlc-docs/state/workflows/feature-005/plan.md` is `Approved`. Run `python ai-sdlc/scripts/pipeline.py gate --role Developer --feature 5` to check this. If the two ADRs are renumbered at merge, this paragraph is updated with them.

## Traceability note

Approved specs are baselined and are not edited to add ADR links. The Drivers column above is the link between each ADR and the spec's requirement IDs until the BA next revises the spec under change control.
