GATE CARD  feature-005  stage requirements  attempt 2  version v4 (1e057e1c)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (5):
- RV-25 FR-19, A-9, AC-24, AC-25: FR-19 holds three obligations (allowed `sortBy` values, ordering by the field, direction from `sortDir`), a...
- RV-26 A-9, EC-32, FR-19, DEP-1: `Job` fields are not null-checked in the model (all constructor arguments are accepted as given) and the sp...
- RV-27 AC-24, AC-25, AC-27, A-1: The store can hold more than 100 jobs (A-1). AC-27 compares a page walk with "one request with `size=100`",...
- RV-28 FR-25, FR-9, FR-6, AC-31, AC-11, EC-2, EC-30, section 13: Compared with v0.3, `size=101` already returned 400 (FR-6 maximum 100, FR-9, AC-11, EC-2, all unchanged in ...
- RV-30 FR-12, AC-15, FR-13, AC-16, FR-19: AC-15 checks that the store "contents" are identical after a `GET /api/jobs`. A sort that reorders the shar...
Open Questions (6):
- RV-20 v2.0 change request: sorting (FR-19 to FR-24) and size ab...: The owner approved the sort and size changes in chat. Review the new requirements and the changed FR-2, FR-...
- RV-21 Q-12, FR-21, AC-28, EC-28: `sortDir` without `sortBy`: owner to choose (A) sort by `id` in that direction, (B) 400 naming `sortBy`, (C...
- RV-22 Q-13, A-9, FR-19, EC-32: Owner to confirm sort meaning for `customerName`, `status` and null values.
- RV-23 Q-12, FR-21, FR-2, FR-11, AC-28, EC-28: Q-12 lists options A, B and C with no effect and no recommendation, so the owner cannot judge them. State t...
- RV-24 Q-13, A-9, FR-19, AC-24, AC-25: Q-13 bundles three decisions (`customerName` order, `status` order, null placement) behind one default, so ...
- RV-29 FR-19, FR-20, FR-17, FR-24, section 7: The spec does not say what happens to a query parameter it does not define. A caller who writes `sort=start...
Minors: 3 open, 7 resolved (not listed)
Changed since last gate (v3): spec.md +71 -15
    --- v3/spec.md
    +++ now/spec.md
    @@ -5,7 +5,7 @@
     | **Status** | In Review |
    -| **Version** | 0.3 |
    -| **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician and returned one page at a time. |
    +| **Version** | 2.0 |
    +| **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician, sorted by a chosen field, and returned one page at a time. |
     | **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Upstream Feature 3 decision headings are cited in DEP-1 and DEP-2. |
    -| **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
    -| **Out of scope** | Changing the per-technician route or its response shape. Sorting options and a configurable or different size cap (deferred, D-1 and D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, authentication or access control, a frontend work-order list screen. |
    +| **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `sortBy`, `sortDir`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
    +| **Out of scope** | Changing the per-technician route or its response shape. Sorting by more than one field, sorting the per-technician route, and a configurable or different size cap (deferred, D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, authentication or access control, a frontend work-order list screen. |
     | **Definition of Done** | Every Must AC passes, and every test that was green in the recorded baseline run (A-6) is still green with unchanged assertions, run as in A-3. |
    @@ -31,3 +31,6 @@
     | A-3 | Backend test runs use `-Dserver.port=0` (random free port), use the full Spring context, and exclude `Feature2RestartHttpTest`. Port 8080 is never used. (Process rule, formerly NFR-3.) | Confirmed (owner instruction) |
    -| A-4 | Order is by job `id` ascending (Q-4, answered A). | Confirmed |
    +| A-4 | Order is by job `id` ascending (Q-4, answered A). From v2.0 this is the default order when neither `sortBy` nor `sortDir` is supplied (FR-2) and the tie-break for every `sortBy` (FR-22). | Confirmed |
    +| A-7 | v2.0 change request (D-1 and D-2 of the owner's change, recorded in chat by Rajagopal Aeruva): add `sortBy` and `sortDir`; keep `size` default 20 and maximum 100 with no clamping. Recorded by the assistant on the owner's instruction. | Confirmed (owner instruction) |
    +| A-8 | The `sortBy` allowed values are exactly the fields of the `Job` model read from `backend/.../model/Job.java`: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`. If a field is added to `Job` later, it is not sortable until the spec is changed. | Confirmed (read from the model) |
    +| A-9 | Meaning of each sort, pending Q-13: `id` and `technicianId` numeric; `startTime` and `endTime` chronological; `customerName` by Java `String` natural order (case-sensitive, by UTF-16 code unit); `status` by `JobStatus` declaration order (`SCHEDULED`, `COMPLETED`, `CANCELLED`); a null value sorts last in both directions. | Proposed (Q-13) |
     | A-5 | Access: no authentication or access control exists in the application. `GET /api/jobs` has the same open access as every existing endpoint: any caller can read all jobs, including customer names. This follows `ai-sdlc/config/security-baseline.md` item 5, which asks a new endpoint that returns other users' data to say who may call it. Access control is out of scope until an authentication feature exists. Owner: Rajagopal Aeruva. | Confirmed (stated on the owner's instruction; owner may correct) |
    @@ -76,2 +79,3 @@
     | US-5 | As a maintainer I want the per-technician list and its consumers unchanged so that nothing existing breaks. | Must |
    +| US-6 | As a dispatcher I want to sort work orders by a field in ascending or descending order so that I can find the earliest, latest or grouped work orders without reading every page. | Must |
     
    @@ -82,3 +86,3 @@
     | FR-1 | The system shall provide `GET /api/jobs` that returns work orders as a paged object with fields `items`, `page`, `size`, `totalItems`, `totalPages`. | US-1, US-3 | Must | Confirmed |
    -| FR-2 | The system shall return the items of `GET /api/jobs` ordered by `id` ascending. | US-3 | Must | Confirmed |
    +| FR-2 | The system shall return the items of `GET /api/jobs` ordered by `id` ascending when neither `sortBy` nor `sortDir` is supplied. (v2.0: condition added; it was unconditional in v0.3.) | US-3 | Must | Confirmed |
    ... full diff: gates/requirements-4.diff
Waivers needing owner sign-off: none
