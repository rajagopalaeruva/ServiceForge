GATE CARD  feature-006  stage requirements  attempt 1  version v3 (94fa2f84)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review` after a reviewer run
Open Blockers (0):
Open Majors (2):
- RV-40 FR-26, R-3, FR-20, AC-34(b): FR-26 permits only an edit of "a changed expected count, total or id value" for tests that depend on techni...
- RV-41 DoD, FR-24, AC-23, AC-34(a): AC-34 compares changed files over `frontend/src` and `backend/src/test` with the FR-24 and FR-26 lists, and...
Open Questions (0):
Minors: 3 open, 29 resolved (not listed)
Changed since last gate (v2): spec.md +37 -24
    --- v2/spec.md
    +++ now/spec.md
    @@ -5,3 +5,3 @@
     | **Status** | In Review |
    -| **Version** | 0.2 |
    +| **Version** | 0.3 |
     | **One-line intent** | `GET /api/technicians/{id}/jobs` returns a page of jobs with totals instead of a bare list. |
    @@ -10,3 +10,3 @@
     | **Out of scope** | Paging `GET /api/technicians`; a `GET /api/jobs` list endpoint (does not exist); sort or filter parameters; cursor-based paging; next/previous page controls in the calendar UI; changing job booking, status or conflict rules; **the dispatcher MCP client under `tools/mcp-server` (`client.py` `technician_jobs` and `all_jobs`, its test fakes and README)**. The MCP client is out of scope by owner decision (2026-12-13, recorded by the product session): this feature does not touch `tools/`. It reads the bare list, so it **will break** when this feature ships, until a follow-up feature updates it (R-5, D-5). |
    -| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes, all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
    +| **Definition of Done** | Every Must AC passes, every listed existing test that pinned the bare list is updated to the paged shape and passes (FR-24), every existing test whose expectation depends on technician 2's job count or the next job id (4) has at most a narrow expectation edit caused only by the seed change, listed by file and method in the plan (FR-26), all other existing backend and frontend tests pass unchanged, and the calendar shows every job of a technician that has more than one page. The MCP client is not part of the Definition of Done; its known break is recorded in R-5. |
     
    @@ -44,6 +44,6 @@
     | A-12 | The bare-list shape is not kept; the old tests that pin it change (Q12). | Confirmed |
    -| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (placement on technician 2: Proposed, see RV-31) |
    -| A-14 | Unknown query parameters are ignored; a repeated `page` is rejected with 400 (Q14). The same rule for a repeated `size` is a BA inference, not covered by the owner's "yes". | Proposed, pending owner confirmation (RV-14) |
    +| A-13 | Seed data is extended so one technician spans at least 3 pages at the default size (Q13). The owner's default ("at least 3 pages") is narrowed in FR-20 to exactly 45 jobs, for deterministic page assertions. The 45 jobs belong to technician 2 (Priya Nair), who already has seeded job 3; technician 3 (Sam Okafor) keeps no jobs and is the "no jobs" technician (RV-18, RV-27, RV-31). | Confirmed (owner confirmed placement on technician 2, 2026-12-13, RV-31) |
    +| A-14 | Unknown query parameters are ignored; a repeated `page` or a repeated `size` is rejected with 400 (Q14), and `page` is checked before `size`. | Confirmed (owner, 2026-12-13, recorded by the product session; RV-14) |
     | A-15 | No response-time target is set for in-memory data. | Confirmed |
    -| A-16 | If any page request of the calendar fails (including page 0), the calendar shows no jobs and a failed-load message (Q-1, option A; owner decision 2026-12-13). | Confirmed (owner decision; see RV-32 on the missing existing state) |
    +| A-16 | If any page request of the calendar fails (including page 0), the calendar shows no jobs and a failed-load message (Q-1, option A; owner decision 2026-12-13). | Confirmed (owner decision; text "Could not load jobs." in the existing `errorMessage` line confirmed 2026-12-13, RV-32) |
     | A-17 | `page` and `size` accept only the integer form (optional `-`, then digits). `+1`, a value with spaces, and `1e2` are 400. `007` is accepted as 7. `-0` is accepted as 0 (RV-26; owner decision 2026-12-13). | Confirmed (owner decision) |
    @@ -61,4 +61,4 @@
     | DEP-4 | `feature-002` and `feature-003` decisions and tests that read this endpoint | Existing tests (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, users of `listing()`) read the bare list. | Their intent. They change only to read `items`. |
    +| DEP-5 | `stack-conventions.md` and `AGENTS.md` | No database; mock data seeded at startup. | The in-memory approach. |
     | DEP-6 | `tools/mcp-server` (`client.py` `technician_jobs`, `all_jobs`; fakes in `tests/test_logic.py` and `tests/smoke_stdio.py`; `README.md`) | Nothing. It is a downstream reader of this endpoint, read-only for this feature. | Every file under `tools/`. Not touched (owner decision 2026-12-13); it breaks until the follow-up in D-5 (R-5). |
    -| DEP-5 | `stack-conventions.md` and `AGENTS.md` | No database; mock data seeded at startup. | The in-memory approach. |
     
    @@ -89,3 +89,3 @@
     | FR-11 | The system shall name the offending parameter (`page` or `size`) in the `message` of every paging 400 response, without exception class names, stack traces or package names. | US-2 | Must | Confirmed |
    ... full diff: gates/requirements-3.diff
Waivers needing owner sign-off: none
