# Pull request text, feature-005 (wo-list-filter)

Base: `framework/loop1-flow1`. Head: `demo/wo-list-filter`. Commits: `d2415aa` (content), `5c1d398` (workflow record).

## Title
Add GET /api/jobs with filter, sort and paging (feature-005)

## Body
### What changed
- New endpoint `GET /api/jobs` with filters `status` and `technicianId`, paging `page` and `size` (size 1 to 100, 400 above), sorting `sortBy` and `sortDir`, and a paged response (`JobPage`: items and totals).
- New classes only: `JobListController`, `JobListParameters`, `JobListService`, `JobPage`, `JobSortField`, `SortDirection`.
- ADR-018: query parameters are read as raw text and validated strictly by hand (repeated, empty, padded or out-of-range values give 400 `ApiError`).
- ADR-019: one unlocked copy of the job list is filtered, sorted and paged. The endpoint changes no state.
- No tracked file under `backend/` or `frontend/` is changed. Only `sdlc-docs/.../_index.md` is modified. ADR numbers 018 and 019 are to be renumbered at merge if they collide with `demo/sla-tracking`.

### How it was verified (spec section 14)
- 118 new tests (HTTP-level tests written independently of the implementation, plus service and reader unit tests). Full suite 402 green (284 baseline plus 118) with `Feature2RestartHttpTest` excluded. All 23 baseline classes have the same test counts.
- `npm run build` exit 0. `git diff --diff-filter=MDRT 1e95da3 -- backend frontend` is empty.
- Traceability OK with waivers AC-12, AC-19 and EC-12, which are covered by the review and the empty diff.

### Review result
Code review (`review/code-review.md`): 0 Blocker, 0 Major. Owner approved the review stage. Carried Minors: stale class comment in `JobListService` (lines 15-19), `END_TIME` sort test uses the same offsets as `START_TIME`, one reader unit test lacks the empty-list shape, and the new HTTP tests leave jobs in the shared store.

### Known limits
- FR-28 (nulls last) and FR-30 (null-field jobs) are proved at service level on a private store, not over HTTP.
- Baseline comparison is per test class, not per test.
- `Feature2RestartHttpTest` was not run (it binds port 8080).
- Raw invalid UTF-8 in a query string gives Tomcat's HTML 400, not an `ApiError` (DR-11).
- The list endpoint is unauthenticated, like the other endpoints (G-6, A-5).
