# Architecture Decision Records (product) - index
Product ADRs of ServiceForge (ADR-001 to ADR-005 from Feature 2, ADR-016 and ADR-017 from Feature 3, ADR-025 and ADR-026 from Feature 4), moved here by stage S2 (ADR-012). Framework ADRs stay in `pipeline/decisions/adr/_index.md` until S3. The text below is the one the combined index had.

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
| [ADR-025](ADR-025-derive-sla-state-when-a-job-is-read.md) | Derive `slaState` from stored times each time a job is read | Store `priority`, `createdAt`, `slaDueAt` and `closedAt` on `Job`; compute `slaState` on every read in one pure `SlaCalculator` (package `model`) that takes `now`; one `SlaJobMapper` returns a `JobView` (subclass of `Job`) for all three paths; `closedAt` is set before `status` inside the ADR-016 lock and readers use a one-read snapshot rule; the six-argument `Job` constructor stays. | accepted | 4 | FR-5 to FR-12, NFR-1, NFR-4, AC-12 to AC-14, AC-16, AC-17, AC-19 to AC-22, AC-28, AC-32, AC-33, EC-9, A-3, A-4 |
| [ADR-026](ADR-026-read-all-sla-times-from-one-injected-clock.md) | Read every SLA time from one injected `java.time.Clock` | One `Clock` bean, constructor-injected, supplies `createdAt`, `closedAt` and `now` through one truncating helper; the current service and controller constructors stay and default to the system clock so existing tests compile (needs owner acceptance); tests use a `@Primary` test bean (unverified on Boot 4.0.10). | accepted | 4 | FR-4, FR-9, FR-10, NFR-1, AC-5, AC-12, AC-16, AC-17, AC-28, AC-32, A-1 |
| [ADR-027](ADR-027-carry-priority-in-the-booking-body-as-an-untyped-value.md) | Carry `priority` in the booking body as an untyped value with a "was sent" flag | `BookJobRequest.priority` is an `Object` plus a flag set by the setter; `JobController` checks it by hand after `@Valid` and before the service: missing gives `P3`, `null` or invalid gives 400. | accepted | 4 | FR-1, FR-2, AC-1 to AC-3, AC-28, AC-29, AC-31, A-5 |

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

## Considered but not written as ADRs (Feature 4)

| Item | Why no ADR |
|---|---|
| Writing `closedAt` in the same step as `status` (FR-10, AC-32) | Settled by ADR-016: it is one more write inside `changeJobStatus` under the existing lock. The write order (`closedAt` before the volatile `status`) is recorded in ADR-025. |
| Weekend and business-hour rules (FR-5 to FR-7) | The rules are fixed by the spec; how the arithmetic is coded is an implementation choice. Where it lives is recorded in ADR-025. |
| 400 for an invalid `priority` (FR-2, AC-29, AC-31) | Not settled by ADR-017 (it treats a missing key and `null` the same). Decided in ADR-027, with ADR-004 for the central 400. The order against 404 and 409 is fixed by A-5. |
| Priority select and badge (FR-13 to FR-16) | Settled by `AGENTS.md` (one component per screen area, HTTP in `services/`). |

## Open questions for the human reviewer
| ID | ADR | Question | Status |
|---|---|---|---|
| Q-A | ADR-002 | Wording of the 409 message when more than one part is short | **Resolved 2026-11-17:** name the first short part by ascending id, with requested and available quantities |
| Q-B | ADR-004 | Is BUG-003 Option A (central error handler) approved? | **Resolved 2026-11-17: yes, approved.** ADR-004 stands with Option A. |
| Q-C | ADR-016 | Is it acceptable that a status change and a reservation for one job are now serialised, though the spec leaves that pair unspecified (EC-12)? Proposed default: yes. | **Resolved 2026-12-10: yes** (Rajagopal Aeruva; recorded by the Architect agent on the human's instruction). Serialised; EC-12 stays untested. The human also read ADR-016 as extending ADR-001's lock to job status (no superseding ADR) and deferred the RV-46 fix. |
| Q-D | ADR-017 | FR-6 says unreadable JSON gets a 400 naming `status`; AC-9 requires only an `ApiError`. The ADR follows AC-9 (shared "Malformed request body"). Proposed default: accept. | **Resolved 2026-12-10:** follow AC-9. A malformed or empty body gets 400 with the shared "Malformed request body"; a readable body with a bad `status` value gets 400 naming `status`. Spec 1.1 carries the FR-6 clarification (awaiting human re-approval). |
| Q-E | ADR-025 | Should mock jobs get `slaDueAt` from the same rules as booked jobs (FR-12 does not say)? | **Owner default, 2026-12-18:** yes, same rules, from `createdAt` (owner replied "1"). A confirmation test is listed in ADR-025; the BA may add `slaDueAt` to FR-12. |
| Q-F | ADR-026 | Does the owner accept four old constructors (service and controller) and the six-argument `Job` constructor kept in production code so existing tests compile unchanged (AC-28), as an earlier feature did with ADR-018 on another branch? Proposed default: yes. If no: spec change to AC-28, or a clock held by `MockDataStore`. | Answered yes (owner, 2026-12-18) |

## Developer gate

The Developer may start Feature 2 only when every ADR above that applies to Feature 2 (ADR-001 to ADR-005) is `accepted` and the work plan `sdlc-docs/state/workflows/feature-002/plan.md` is `Approved`. ADR-000 is a process decision and does not gate a feature. Run `python scripts/pipeline.py gate --role Developer --feature 2` to check this.

The Developer may start Feature 3 only when ADR-016 and ADR-017 are `accepted` and the work plan `sdlc-docs/state/workflows/feature-003/plan.md` is `Approved`. Run `python ai-sdlc/scripts/pipeline.py gate --role Developer --feature 3` to check this.

## Traceability note

Approved specs are baselined and are not edited to add ADR links. The Drivers column above is the link between each ADR and the spec's requirement IDs until the BA next revises the spec under change control.
