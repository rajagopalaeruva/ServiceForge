GATE CARD  feature-006  stage requirements  attempt 1  version v4 (19294493)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 1 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (0):
Minors: 0 open, 46 resolved (not listed)
Changed since last gate (v3): spec.md +95 -50
    --- v3/spec.md
    +++ now/spec.md
    @@ -5,8 +5,8 @@
     | **Status** | In Review |
    -| **Version** | 0.3 |
    +| **Version** | 0.8 |
     | **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
     | **Depends on** | Feature 1 decisions log: *Decision: buffered interval detection* (a job occupies `[start, end + 45 min)`; read-only here, not changed); `api-error-contract.md` (every 4xx carries an `ApiError` body); `stack-conventions.md` (in-memory data only). |
    -| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, and updating the existing tests that pin the bare list. |
    -| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (2026-12-13, recorded by the product session): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    -| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test whose expectation depends on technician 2's job count or the next job id (4) has at most a narrow expectation edit caused only by the seed change, listed by file and method in the plan (FR-26), all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
    +| **In scope** | Paged response shape, `page` and `size` query parameters with defaults and limits, validation errors, ordering, seed data for paging tests, the minimal Angular calendar change so it still shows all of a technician's jobs, updating the existing backend tests that pin the bare list, and the Angular default unit-test setup (Karma and Jasmine, owner decision Q-2 option A: a `test` script, a `test` target in `angular.json`, a `tsconfig.spec.json` and the dev dependencies listed in FR-27) with NEW spec files only for the calendar (no existing frontend test exists to edit). |
    +| **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; end-to-end or browser-driven UI tests, coverage thresholds and any frontend test beyond the calendar and its service; a new runtime dependency; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    +| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test edited because of the seed change has only an expected count, total or id literal changed and is listed by file and method in the plan (FR-26, which is Proposed until a human approves it), all other existing backend tests pass unchanged, the frontend unit-test setup of FR-27 is in place and the new calendar spec files (AC-21, AC-22, AC-31 to AC-33) pass with the command in AC-35, the frontend still builds (AC-36) and the frontend diff matches FR-27 to FR-30 (AC-37) (the frontend has no existing test files, so there is no existing frontend test to keep or edit; Q-2 option A), and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
     
    @@ -17,3 +17,3 @@
     
    -The change is deliberately breaking: the response changes from a JSON array to a JSON object. There are two known consumers. The Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`) is changed in this feature so it keeps working. The dispatcher MCP server (`tools/mcp-server`, `client.py` `technician_jobs` and `all_jobs`) also reads the bare list; by owner decision (2026-12-13) it is out of scope and **will break** until a follow-up feature updates it (R-5, D-5).
    +The change is deliberately breaking: the response changes from a JSON array to a JSON object. There are two known consumers. The Angular calendar (`technician.service.ts`, `technician-calendar.component.ts`) is changed in this feature so it keeps working. The dispatcher MCP server (`tools/mcp-server`, `client.py` `technician_jobs` and `all_jobs`) also reads the bare list; by owner decision (Rajagopal Aeruva, 2026-12-13, recorded by the assistant on the owner's instruction) it is out of scope and **will break** until a follow-up feature updates it (R-5, D-5).
     
    @@ -29,2 +29,4 @@
     | Default size / maximum size | 20 / 100. |
    +| Calendar "displays" (in a spec file) | What a calendar spec file asserts: the content and order of the component's `jobs` array and the string in its `errorMessage` property. The rendered template (DOM rows) is not asserted. "Displays no jobs" means `jobs` is an empty array. "Shows the message" means `errorMessage` equals the message text. |
    +| Spec identification | The top-level `describe` of each new spec file that verifies AC-21, AC-22 or AC-31 to AC-33 has a name that contains the AC id in the form `F6_AC_<n>_` (for example `F6_AC_21_two_pages`); a name may carry more than one id. Other `describe` blocks (a service spec, a nested `describe`) are unconstrained. The specs of an AC are found by a text search of the spec files for `F6_AC_<n>_` (AC-35). |
     
    @@ -44,8 +46,8 @@
     | A-12 | The bare-list shape is not kept; the old tests that pin it change (Q12). | Confirmed |
    -| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (owner confirmed placement on technician 2, 2026-12-13, RV-31) |
    -| A-14 | Unknown query parameters are ignored; a repeated `page` or a repeated `size` is rejected with 400 (Q14), and `page` is checked before `size`. | Confirmed (owner, 2026-12-13, recorded by the product session; RV-14) |
    +| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (owner Rajagopal Aeruva confirmed placement on technician 2, 2026-12-13, recorded by the assistant on the owner's instruction, RV-31) |
    ... full diff: gates/requirements-4.diff
Waivers needing owner sign-off: none
