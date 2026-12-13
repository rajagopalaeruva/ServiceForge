GATE CARD  feature-006  stage requirements  attempt 1  version v2 (373eb6c4)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (1):
- RV-35 DoD, AC-23, FR-24, R-3, FR-20: The seed change (45 jobs for technician 2) can break existing backend tests that count technician 2's jobs ...
Open Questions (0):
Minors: 7 open, 21 resolved (not listed)
Changed since last gate (v1): spec.md +87 -54
    --- v1/spec.md
    +++ now/spec.md
    @@ -5,3 +5,3 @@
     | **Status** | In Review |
    -| **Version** | 0.1 |
    +| **Version** | 0.2 |
     | **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
    @@ -9,4 +9,4 @@
     | **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, and updating the existing tests that pin the bare list. |
    -| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules. |
    -| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes, all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. |
    +| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (2026-12-13, recorded by the product session): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    +| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes, all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
     
    @@ -17,3 +17,3 @@
     
    -The change is deliberately breaking: the response changes from a JSON array to a JSON object. The only known consumer, the Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`), is changed in this feature so it keeps working.
    +The change is deliberately breaking: the response changes from a JSON array to a JSON object. There are two known consumers. The Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`) is changed in this feature so it keeps working. The dispatcher MCP server (`tools/mcp-server`, `client.py` `technician_jobs` and `all_jobs`) also reads the bare list; by owner decision (2026-12-13) it is out of scope and **will break** until a follow-up feature updates it (R-5, D-5).
     
    @@ -25,3 +25,4 @@
     | Paged response | The JSON object `{ "items": [...], "page": n, "size": n, "totalItems": n, "totalPages": n }`. |
    -| totalItems | Number of jobs the technician has in total, independent of `page` and `size`. |
    +| totalItems | Number of jobs the technician has in total, of every status (`SCHEDULED`, `COMPLETED`, `CANCELLED` and any other), independent of `page` and `size`. |
    +| Integer form | The accepted text form of `page` and `size`: an optional `-` followed by one or more ASCII digits, with a value in the 32-bit signed range. |
     | totalPages | `ceil(totalItems / size)`; 0 when `totalItems` is 0. |
    @@ -43,5 +44,8 @@
     | A-12 | The bare-list shape is not kept; the old tests that pin it change (Q12). | Confirmed |
    -| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). | Confirmed |
    -| A-14 | Unknown query parameters are ignored; a repeated `page` or `size` is rejected with 400 (Q14; the same rule is applied to `size`, which Q14 does not name). | Confirmed (the extension to `size` is a BA inference, see RV-15) |
    +| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (placement on technician 2: Proposed, see RV-31) |
    ... full diff: gates/requirements-2.diff
Waivers needing owner sign-off: none
