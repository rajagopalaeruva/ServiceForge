# Feature 6 (tech-jobs-paging): change summary for review

Scope: `GET /api/technicians/{id}/jobs` is paged (`page`, `size`) with an optional `status` filter, and the calendar loads all pages.
`git diff ee4e97c --stat` over `backend`, `frontend` and `README.md`: 12 files changed, 1072 insertions, 21 deletions. Tracked files only; new files are untracked.

## 1. What changed

| Area | Change | Tied to |
|---|---|---|
| Backend dto | New `PageResponse<T>` (`items`, `page`, `size`, `totalItems`, `totalPages`) | T-1; FR-1, FR-2; ADR-020 |
| Backend controller | `TechnicianController` reads `page` and `size` with `getParameterValues`, checks the technician first (404), then parses; `status` read by a second private method `parseStatusParam` | T-4, T-23; FR-1 to FR-4, FR-13, FR-16, FR-17, FR-31 to FR-34; ADR-021, ADR-024 |
| Backend service | `TechnicianAvailabilityService.getJobsPageForTechnician(id, page, size, status)`: sort, slice, optional status filter (T-3 version replaced in T-22) | T-3, T-22; FR-5, FR-6, FR-14, FR-31, FR-35; ADR-022, ADR-024 |
| Backend seed | `MockDataStore`: 44 jobs for technician 2 (2040-03-01 to 2040-04-13, 09:00 to 10:00) | T-2; FR-20 |
| Frontend service and model | `technician.service.ts`: `getJobsPage` plus a loader over all pages; new `models/page.model.ts` | T-15; FR-21, FR-22, FR-36; ADR-023 |
| Frontend component | `technician-calendar.component.ts`: on load error, no jobs and "Could not load jobs."; message cleared on success | T-16; FR-22, FR-25 |
| Frontend test setup | `angular.json` test target, new `tsconfig.spec.json`, `package.json` and `package-lock.json` devDependencies | T-12, T-13, T-14; FR-27 to FR-30, NFR-4 |
| Docs | `README.md` line 16 says the endpoint is paged (`page`, `size`, `status`) | T-28; FR-1 |
| Backend tests (new) | `F6TechnicianJobsPagingHttpTest`, `...PagingPristineHttpTest`, `...StatusFilterPristineHttpTest`, `...StatusFilterChangingHttpTest`, `F6PagingSupport`, `PagingParameterProbeHttpTest`, `service/F6TechnicianJobsPagingOwnStoreTest` | T-6, T-24, T-25; AC-1 to AC-20, AC-25 to AC-30, AC-38 to AC-48 |
| Existing tests edited (3) | `Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport` (read `items`; helper uses `size=100`) | T-5, T-9; FR-24, FR-26; exception F3-10 |
| Frontend tests (new) | `f6-calendar-paging.spec.ts`, `f6-calendar-errors.spec.ts` | T-17, T-18; AC-21, AC-22, AC-31 to AC-33 |

Also untracked or changed outside the stat: ADR-020 to ADR-024 and `_index.md` (Architect, T-0) and the feature-006 workflow folder.

## 2. Tests run

- Backend, plain `mvn test`: 342 run, 0 failures (log t25b).
- Frontend Karma: 8 of 8.
- `npm run build`: exit 0.

## 3. Not verified

- EC-1, EC-2: signed off unverified by the owner.
- EC-18: accepted risk R-2.
- `python ai-sdlc/scripts/pipeline.py traceability --feature 6` exits 1: 42 tagged of 88 (finding F3-13).

## 4. Accepted exceptions

- F3-10 (FR-26, AC-34 b and c): `Feature3HttpSupport.jobFromListing` requests `size=100`.
- F3-12 (AC-37 e): `node_modules/ws` 8.22.2 to 8.23.2 in `package-lock.json`.

## 5. Known open items

- `F6TechnicianJobsPagingOwnStoreTest` javadoc line 15 still names the old three-argument method; the method now takes four arguments.
- The status 400 message is a fixed string ("status must be one of SCHEDULED, COMPLETED, CANCELLED").
- A late in-flight load in the calendar component could overwrite a booking error. Not reachable in the UI today.
- T-25 uses a nested `TestExecutionListener` (`DirtyAfterClassListener`) for the AFTER_CLASS context drop, because `@DirtiesContext` is not repeatable on one class.
