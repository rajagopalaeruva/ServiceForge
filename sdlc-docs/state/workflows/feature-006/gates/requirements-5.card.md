GATE CARD  feature-006  stage requirements  attempt 2  version v5 (f5f2860f)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: STALE, the artifact changed after v4 was reviewed; counts below may be from the older version
Open Blockers (0):
Open Majors (2):
- RV-72 R-8 (mitigation), AC-39, AC-40, AC-41, AC-47: R-8 says each status-changing test "uses its own Spring context or restores the status". Restoring is not p...
- RV-73 FR-35, FR-36, A-19, Section 1, change log 0.9: FR-36 is `Confirmed (owner decision 3, RV-69)` and FR-35 is `Confirmed (RV-69)`. No owner decision 3 is des...
Open Questions (2):
- RV-69 Change request v0.9 (status filter): FR-5, FR-6, FR-13, F...: Owner change request after approval of v0.8: optional `status` filter (decisions 1A, 2A), calendar sends no...
- RV-78 Header Status, Section 12 sign-off table, RV-69: The sign-off table records approval of v0.8 only. v0.9 needs the owner's re-approval after this review and ...
Minors: 4 open, 47 resolved (not listed)
Changed since last gate (v4): spec.md +86 -33
    --- v4/spec.md
    +++ now/spec.md
    @@ -4,12 +4,12 @@
     |---|---|
    -| **Status** | In Review |
    -| **Version** | 0.8 |
    -| **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
    +| **Status** | In Review (v0.9 is a change request after approval of v0.8; it needs re-approval, RV-69) |
    +| **Version** | 0.9 |
    +| **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list, and can be filtered by job status with an optional `status` parameter. |
     | **Depends on** | Feature 1 decisions log: *Decision: buffered interval detection* (a job occupies `[start, end + 45 min)`; read-only here, not changed); `api-error-contract.md` (every 4xx carries an `ApiError` body); `stack-conventions.md` (in-memory data only). |
    -| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, updating the existing backend tests that pin the bare list, and the Angular default unit-test setup (Karma and Jasmine, owner decision Q-2 option A: a `test` script, a `test` target in `angular.json`, a `tsconfig.spec.json` and the dev dependencies listed in FR-27) with NEW spec files only for the calendar (no existing frontend test exists to edit). |
    -| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; end-to-end or browser-driven UI tests, coverage thresholds and any frontend test beyond the calendar and its service; a new runtime dependency; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    -| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test edited because of the seed change has only an expected count, total or id literal changed and is listed by file and method in the plan (FR-26, which is Proposed until a human approves it), all other existing backend tests pass unchanged, the frontend unit-test setup of FR-27 is in place and the new calendar spec files (AC-21, AC-22, AC-31 to AC-33) pass with the command in AC-35, the frontend still builds (AC-36) and the frontend diff matches FR-27 to FR-30 (AC-37) (the frontend has no existing test files, so there is no existing frontend test to keep or edit; Q-2 option A), and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
    +| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, the optional `status` filter (v0.9: values, totals, validation, order of checks), validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, updating the existing backend tests that pin the bare list, and the Angular default unit-test setup (Karma and Jasmine, owner decision Q-2 option A: a `test` script, a `test` target in `angular.json`, a `tsconfig.spec.json` and the dev dependencies listed in FR-27) with NEW spec files only for the calendar (no existing frontend test exists to edit). |
    +| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort parameters and any filter other than `status`; cursor-based paging; next/previous page controls in the calendar UI; end-to-end or browser-driven UI tests, coverage thresholds and any frontend test beyond the calendar and its service; a new runtime dependency; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    +| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test edited because of the seed change has only an expected count, total or id literal changed and is listed by file and method in the plan (FR-26, which is Proposed until a human approves it), all other existing backend tests pass unchanged, the frontend unit-test setup of FR-27 is in place and the new calendar spec files (AC-21, AC-22, AC-31 to AC-33) pass with the command in AC-35, the frontend still builds (AC-36) and the frontend diff matches FR-27 to FR-30 (AC-37) (the frontend has no existing test files, so there is no existing frontend test to keep or edit; Q-2 option A), the status-filter ACs (AC-38 to AC-48) pass, and the calendar shows every job of a technician that has more than one page, without sending a `status` parameter (FR-36). The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
     
     ## 1. Business context
    -`GET /api/technicians/{id}/jobs` returns every job of a technician as a bare list. The response grows without limit as jobs accumulate. Feature 6 bounds the response by paging it and adds totals so a caller can tell how many jobs exist.
    +`GET /api/technicians/{id}/jobs` returns every job of a technician as a bare list. The response grows without limit as jobs accumulate. Feature 6 bounds the response by paging it and adds totals so a caller can tell how many jobs exist. From v0.9 (owner change request, Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction) a caller can also ask for only the jobs of one status with an optional `status` parameter, and the totals then count the matching jobs.
     
    @@ -25,3 +25,4 @@
     | Paged response | The JSON object `{ "items": [...], "page": n, "size": n, "totalItems": n, "totalPages": n }`. |
    -| totalItems | Number of jobs the technician has in total, of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED` and any other), independent of `page` and `size`. |
    +| totalItems | Number of the technician's jobs that match the `status` filter when one is given, or the number of jobs of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED` and any other) when no `status` is given, independent of `page` and `size`. |
    +| status filter | The optional `status` query parameter. Accepted values are exactly `SCHEDULED`, `COMPLETED` and `CANCELLED` (the names of the `JobStatus` enum), case-sensitive. |
     | Integer form | The accepted text form of `page` and `size`: an optional `-` followed by one or more ASCII digits, with a value in the 32-bit signed range. |
    @@ -37,3 +38,3 @@
     | A-3 | Defaults are `page=0`, `size=20` when omitted (Q3). | Confirmed |
    ... full diff: gates/requirements-5.diff
Waivers needing owner sign-off: none
