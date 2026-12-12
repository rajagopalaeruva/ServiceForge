GATE CARD  feature-005  stage requirements  attempt 2  version v5 (2f011e49)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (1):
- RV-43 AC-34, AC-37, A-11, FR-6: Both ACs run against "an isolated data set that no request to the shared application can reach", yet they a...
Open Questions (1):
- RV-49 FR-12, section 13 (2.1 and 2.2), RV-30, RV-38: FR-12 now reads "The system shall change no state on any request to `GET /api/jobs`, accepted or rejected."...
Minors: 5 open, 16 resolved (not listed)
Changed since last gate (v4): spec.md +87 -48
    --- v4/spec.md
    +++ now/spec.md
    @@ -5,3 +5,3 @@
     | **Status** | In Review |
    -| **Version** | 2.0 |
    +| **Version** | 2.2 |
     | **One-line intent** | Let dispatchers list work orders (jobs) across all technicians, filtered by status and technician, sorted by a chosen field, and returned one page at a time. |
    @@ -32,7 +32,9 @@
     | A-4 | Order is by job `id` ascending (Q-4, answered A). From v2.0 this is the default order when neither `sortBy` nor `sortDir` is supplied (FR-2) and the tie-break for every `sortBy` (FR-22). | Confirmed |
    -| A-7 | v2.0 change request (D-1 and D-2 of the owner's change, recorded in chat by Rajagopal Aeruva): add `sortBy` and `sortDir`; keep `size` default 20 and maximum 100 with no clamping. Recorded by the assistant on the owner's instruction. | Confirmed (owner instruction) |
    -| A-8 | The `sortBy` allowed values are exactly the fields of the `Job` model read from `backend/.../model/Job.java`: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`. If a field is added to `Job` later, it is not sortable until the spec is changed. | Confirmed (read from the model) |
    -| A-9 | Meaning of each sort, pending Q-13: `id` and `technicianId` numeric; `startTime` and `endTime` chronological; `customerName` by Java `String` natural order (case-sensitive, by UTF-16 code unit); `status` by `JobStatus` declaration order (`SCHEDULED`, `COMPLETED`, `CANCELLED`); a null value sorts last in both directions. | Proposed (Q-13) |
     | A-5 | Access: no authentication or access control exists in the application. `GET /api/jobs` has the same open access as every existing endpoint: any caller can read all jobs, including customer names. This follows `ai-sdlc/config/security-baseline.md` item 5, which asks a new endpoint that returns other users' data to say who may call it. Access control is out of scope until an authentication feature exists. Owner: Rajagopal Aeruva. | Confirmed (stated on the owner's instruction; owner may correct) |
     | A-6 | A baseline run of the full backend suite (as in A-3) is recorded before the first code change of this feature, together with the baseline commit: the git HEAD at build start, named in the plan. "Passed before" in AC-12 and in the Definition of Done means passed in that run. (Process rule, formerly FR-16.) | Confirmed |
    +| A-7 | v2.0 change request (the owner's items 1 and 2, recorded in chat by Rajagopal Aeruva): add `sortBy` and `sortDir`; keep `size` default 20 and maximum 100 with no clamping (a restatement of v0.3 behaviour, FR-25). Recorded by the assistant on the owner's instruction. | Confirmed (owner instruction) |
    +| A-8 | The `sortBy` allowed values are exactly the fields of the `Job` model read from `backend/.../model/Job.java`: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`. If a field is added to `Job` later, it is not sortable until the spec is changed. | Confirmed (read from the model) |
    +| A-9 | Reasoning behind FR-27 and FR-28 (the rules themselves are in those requirements): the owner chose Java `String` natural order for `customerName` and `JobStatus` declaration order for `status` because they are the plain defaults of the types already in the model, and null last so that missing values never hide real ones at the top of a page. Answered in Q-13. | Confirmed (owner instruction, recorded by the assistant) |
    +| A-10 | Query parameters that `GET /api/jobs` does not define are ignored, the same as the rest of the API. The owner confirmed this for `GET /api/jobs` in RV-29. Parameter names are case-sensitive, so a misspelt sort parameter such as `sort`, `sortby` or `order` is ignored and the request returns 200 in the default `id` order. This is stated in FR-29. | Confirmed (owner instruction, recorded by the assistant) |
    +| A-11 | A `Job` with a null field can be produced only by a test that puts it into the store directly (the same way as A-2); `POST /api/jobs` rejects a missing `technicianId`, `customerName`, `startTime` or `endTime` (`BookJobRequest` declares `@NotNull` and `@NotBlank`). The `Job` constructor accepts null for every argument. `id` is always set by the store and is never null. Owner decision (v2.2, RV-34, RV-35): no test puts a job with a null field into the shared store or application context. Null handling (FR-28, FR-30) is verified only against an isolated data set that no other test and no request to the shared application can reach (AC-34, AC-37). A leak is a risk (R-7). | Confirmed (read from `Job.java` and `BookJobRequest.java`; owner decision recorded by the assistant) |
     
    @@ -44,3 +46,3 @@
     |---|---|---|---|
    -| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set. Feature 3 log (`feature-003/decisions.md`), heading "Decision: a status change runs under the existing parts-service lock": status changes only through `changeJobStatus`; `Job.status` is `volatile`, so unlocked reads such as this list see completed changes; only `SCHEDULED` jobs can change status | Field names, JSON shape, status values; this feature reads status and never calls `setStatus(` |
    +| DEP-1 | `backend/.../model/Job.java`, `JobStatus` | Job fields and the `JobStatus` value set. Feature 3 log (`feature-003/decisions.md`), heading "Decision: a status change runs under the existing parts-service lock": status changes only through `changeJobStatus`; `Job.status` is `volatile`, so unlocked reads such as this list see completed changes; only `SCHEDULED` jobs can change status | Field names, JSON shape, status values; this feature reads status and never calls `setStatus(`. Sorting relies on the field types: `id` and `technicianId` `Long`, `customerName` `String`, `startTime` and `endTime` `LocalDateTime`, `status` `JobStatus`. The `Job` constructor accepts null for every argument (A-11); `Job` is not changed |
     | DEP-2 | `sdlc-docs/knowledge/development/api-error-contract.md`, ADR-004. Feature 3 log, heading "Decision: the request body is checked by hand in the controller": every 4xx goes through the central mapping in `ApiExceptionHandler` with no controller-built `ApiError`; 4xx messages name the field or parameter and do not echo the rejected value; 404 via `NotFoundException`, 409 via `ConflictException`. See also its "Observed behaviour: 415" and "Known gaps" (G-6: unguarded job list) | The existing `ApiError` shape and existing 404/409 mappings |
    @@ -86,3 +88,3 @@
     | FR-1 | The system shall provide `GET /api/jobs` that returns work orders as a paged object with fields `items`, `page`, `size`, `totalItems`, `totalPages`. | US-1, US-3 | Must | Confirmed |
    -| FR-2 | The system shall return the items of `GET /api/jobs` ordered by `id` ascending when neither `sortBy` nor `sortDir` is supplied. (v2.0: condition added; it was unconditional in v0.3.) | US-3 | Must | Confirmed |
    +| FR-2 | The system shall return the items of `GET /api/jobs` ordered by `id` ascending when neither `sortBy` nor `sortDir` is supplied. (v2.0: condition added; it was unconditional in v0.3.) | US-1, US-3 | Must | Confirmed |
     | FR-3 | The system shall accept an optional `status` parameter holding one exact upper-case `JobStatus` name and return only jobs with that status. | US-2 | Must | Confirmed |
    ... full diff: gates/requirements-5.diff
Waivers needing owner sign-off: none
