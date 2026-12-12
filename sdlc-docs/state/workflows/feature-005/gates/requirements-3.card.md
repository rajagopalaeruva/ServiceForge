GATE CARD  feature-005  stage requirements  attempt 1  version v3 (e9541520)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 7 resolved (not listed)
Changed since last gate (v2): spec.md +37 -32
    --- v2/spec.md
    +++ now/spec.md
    @@ -5,5 +5,5 @@
     | **Status** | In Review |
    -| **Version** | 0.2 |
    +| **Version** | 0.3 |
     | **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician and returned one page at a time. |
    -| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Upstream decision headings are not yet cited; see Q-9. |
    +| **Depends on** | Feature 3 job status model (`JobStatus` on `Job`); `sdlc-docs/knowledge/development/api-error-contract.md` (`ApiError`, central 400 mapping, ADR-004); `sdlc-docs/knowledge/development/stack-conventions.md` (in-memory data only). Upstream Feature 3 decision headings are cited in DEP-1 and DEP-2. |
     | **In scope** | New `GET /api/jobs` with `status`, `technicianId`, `page`, `size` and a paged response. Explicit non-regression of `GET /api/technicians/{id}/jobs` (bare list) and of every consumer of it. |
    @@ -28,3 +28,3 @@
     |---|---|---|
    -| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime into a shared store, so the store can hold more than 100 jobs and test expectations are relative to jobs the test creates, not absolute totals. | Confirmed (from question file) |
    +| A-1 | Seed data has 3 jobs (technician 1: two, technician 2: one, all `SCHEDULED`). Tests add jobs at runtime into a shared store, so the store can hold more than 100 jobs and test expectations are relative to jobs the test creates, not absolute totals. No other writer changes the store while AC-2 runs (for example tests in the suite do not run in parallel against the shared store); a flaky AC-2 run is traced to this assumption first. | Confirmed (from question file) |
     | A-2 | A test needs jobs in other statuses (for example `COMPLETED`, `CANCELLED`) to exercise the `status` filter. Tests create them through the store, since this feature adds no endpoint to do so. | Confirmed |
    @@ -33,3 +33,3 @@
     | A-5 | Access: no authentication or access control exists in the application. `GET /api/jobs` has the same open access as every existing endpoint: any caller can read all jobs, including customer names. This follows `ai-sdlc/config/security-baseline.md` item 5, which asks a new endpoint that returns other users' data to say who may call it. Access control is out of scope until an authentication feature exists. Owner: Rajagopal Aeruva. | Confirmed (stated on the owner's instruction; owner may correct) |
    -| A-6 | A baseline run of the full backend suite (as in A-3) is recorded before the first code change of this feature. "Passed before" in AC-12 and in the Definition of Done means passed in that run. (Process rule, formerly FR-16.) | Confirmed |
    +| A-6 | A baseline run of the full backend suite (as in A-3) is recorded before the first code change of this feature, together with the baseline commit: the git HEAD at build start, named in the plan. "Passed before" in AC-12 and in the Definition of Done means passed in that run. (Process rule, formerly FR-16.) | Confirmed |
     
    @@ -41,4 +41,4 @@
     |---|---|---|---|
    -| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set | Field names, JSON shape, status values |
    -| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md`, ADR-004 | Every 4xx has an `ApiError` `{ "message": ... }`; 400 mapped centrally; 404 via its own exception type | The existing `ApiError` shape and existing 404/409 mappings |
    +| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set. Feature 3 log (`feature-003/decisions.md`), heading "Decision: a status change runs under the existing parts-service lock": status changes only through `changeJobStatus`; `Job.status` is `volatile`, so unlocked reads such as this list see completed changes; only `SCHEDULED` jobs can change status | Field names, JSON shape, status values; this feature reads status and never calls `setStatus(` |
    +| DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md`, ADR-004. Feature 3 log, heading "Decision: the request body is checked by hand in the controller": every 4xx goes through the central mapping in `ApiExceptionHandler` with no controller-built `ApiError`; 4xx messages name the field or parameter and do not echo the rejected value; 404 via `NotFoundException`, 409 via `ConflictException`. See also its "Observed behaviour: 415" and "Known gaps" (G-6: unguarded job list) | The existing `ApiError` shape and existing 404/409 mappings |
     | DEP-3 | `GET /api/technicians/{id}/jobs` (`TechnicianController.getJobsForTechnician`) and its consumers | The route returns a bare `List<Job>`, 404 `ApiError` for an unknown technician | The path, response shape, ordering, status codes and message. Consumers listed below. |
    @@ -95,6 +95,5 @@
     | FR-14 | The system shall leave `POST /api/jobs` and `PATCH /api/jobs/{jobId}/status` unchanged when `GET /api/jobs` is added on the same path. | US-5 | Must | Confirmed |
    -| FR-15 | The change for this feature shall require no edit to the code or assertions of any consumer in the section 3 list. (Adds to FR-13: FR-13 fixes the route's behaviour, FR-15 fixes that no consumer file is modified.) | US-5 | Must | Confirmed |
    ... full diff: gates/requirements-3.diff
Waivers needing owner sign-off: none
