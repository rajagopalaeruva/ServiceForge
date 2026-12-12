GATE CARD  feature-005  stage requirements  attempt 1  version v2 (0b93d934)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (1):
- RV-9 FR-9, EC list: Missing boundary and wrong-type cases. (a) `technicianId` is a `Long` in the existing code; a value beyond ...
Open Questions (2):
- RV-3 Q-9, DEP-1, DEP-2: Cite upstream decision headings
- RV-4 A-3, R-3: Confirm that excluding `Feature2RestartHttpTest` is acceptable
Minors: 0 open, 3 resolved (not listed)
Changed since last gate (v1): spec.md +99 -59
    --- v1/spec.md
    +++ now/spec.md
    @@ -5,8 +5,8 @@
     | **Status** | In Review |
    -| **Version** | 0.1 |
    +| **Version** | 0.2 |
     | **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician and returned one page at a time. |
    -| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Specific upstream decision headings were not re-read in this session; see Q-7. |
    +| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Upstream decision headings are not yet cited; see Q-9. |
     | **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
    -| **Out of scope** | Changing the per-technician route or its response shape. Sorting options and a configurable or different size cap (deferred, D-1 and D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, a frontend work-order list screen. |
    -| **Definition of Done** | Every Must AC passes, and every test that was green before this feature is still green with unchanged assertions (AC-12). |
    +| **Out of scope** | Changing the per-technician route or its response shape. Sorting options and a configurable or different size cap (deferred, D-1 and D-2). Free-text search, date-range filters, multi-value filters, editing or deleting jobs, authentication or access control, a frontend work-order list screen. |
    +| **Definition of Done** | Every Must AC passes, and every test that was green in the recorded baseline run (A-6) is still green with unchanged assertions, run as in A-3. |
     
    @@ -28,6 +28,8 @@
     |---|---|---|
    -| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime, so test expectations are relative to jobs the test creates, not absolute totals. | Confirmed (from question file) |
    +| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime into a shared store, so the store can hold more than 100 jobs and test expectations are relative to jobs the test creates, not absolute totals. | Confirmed (from question file) |
     | A-2 | A test needs jobs in other statuses (for example `COMPLETED`, `CANCELLED`) to exercise the `status` filter. Tests create them through the store, since this feature adds no endpoint to do so. | Confirmed |
    -| A-3 | Test runs use `-Dserver.port=0` (random free port) and exclude `Feature2RestartHttpTest`. Port 8080 is never used. | Confirmed (owner instruction) |
    +| A-3 | Backend test runs use `-Dserver.port=0` (random free port), use the full Spring context, and exclude `Feature2RestartHttpTest`. Port 8080 is never used. (Process rule, formerly NFR-3.) | Confirmed (owner instruction) |
     | A-4 | Order is by job `id` ascending (Q-4, answered A). | Confirmed |
    +| A-5 | Access: no authentication or access control exists in the application. `GET /api/jobs` has the same open access as every existing endpoint: any caller can read all jobs, including customer names. This follows `ai-sdlc/config/security-baseline.md` item 5, which asks a new endpoint that returns other users' data to say who may call it. Access control is out of scope until an authentication feature exists. Owner: Rajagopal Aeruva. | Confirmed (stated on the owner's instruction; owner may correct) |
    +| A-6 | A baseline run of the full backend suite (as in A-3) is recorded before the first code change of this feature. "Passed before" in AC-12 and in the Definition of Done means passed in that run. (Process rule, formerly FR-16.) | Confirmed |
     
    @@ -44,10 +46,22 @@
     
    -Consumers of the bare per-technician list (found by reading code in an earlier session; the grep was **not** run, see Q-7 and RV-1):
    -1. `frontend/src/app/services/technician.service.ts` `getJobsForTechnician(): Observable<Job[]>`
    ... full diff: gates/requirements-2.diff
Waivers needing owner sign-off: none
