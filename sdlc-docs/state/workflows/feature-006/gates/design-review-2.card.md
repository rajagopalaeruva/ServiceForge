GATE CARD  feature-006  stage design-review  attempt 2  version v2 (81432897)
Result: ready for the owner to review
Script checks:
- state check: PASS
Review of this version: 1 run(s), limit 1 (advisory)
Open Blockers (0):
Open Majors (0):
Open Questions (1):
- ADR-022/DR-7 Approved spec v0.8, EC-18, R-2, NFR-2 against the accepte...: The owner accepted a possible 500 on a read that races a booking. Spec v0.8 (Approved) says in EC-18 that e...
Minors: 1 open, 35 resolved (not listed)
Changed since last gate (v1): adr/ADR-020-return-jobs-as-a-dedicated-page-dto.md +5 -4, adr/ADR-021-parse-page-and-size-by-hand-and-reuse-the-shared-400-mapping.md +5 -4, adr/ADR-022-sort-and-slice-in-the-service-at-read-time-without-locking.md +5 -4, adr/ADR-023-load-all-calendar-pages-in-the-service-one-page-at-a-time.md +8 -7, adr/ADR-024-add-an-optional-status-filter-to-the-paged-jobs-endpoint.md +147 -0
    --- v1/adr/ADR-020-return-jobs-as-a-dedicated-page-dto.md
    +++ now/adr/ADR-020-return-jobs-as-a-dedicated-page-dto.md
    @@ -1,5 +1,5 @@
     ---
    -status: proposed
    +status: accepted
     date: 2026-12-13
    -decision-makers:
    +decision-makers: Rajagopal Aeruva (recorded by the assistant on the owner's instruction, 2026-12-13)
     feature: 6
    @@ -9,3 +9,3 @@
     
    -# ADR-020: Return the paged jobs as one generic page DTO in the `dto` layer
    +# ADR-020: Return jobs as a dedicated page DTO
     
    @@ -83,3 +83,3 @@
     | DR-8 | Re-check 1 of DR-1 to DR-4 (Consequences, Context, Decision Outcome, Option A; `backend/pom.xml`; `backend/src/test`; spec FR-24, R-5, A-18, D-5) | n/a | Confirmed. DR-1: the four FR-24 files named in Consequences are the only test files under `backend/src/test` that call `/api/technicians/{id}/jobs` (search), and match spec FR-24; the MCP break is recorded with R-5, A-18, D-5; AC-24 is in Confirmation. DR-2: `backend/pom.xml` has only the web, validation and test starters, as the Context says. DR-3: D-3 is stated as the one separating driver and as deferred. DR-4: Option A names `TechnicianAvailabilityService` and keeps `getJobsForTechnician(Long)` unchanged (it is read at `TechnicianAvailabilityService` line 62 by the booking check). No new problem found in the revision. DR-5 stays Open (see its Resolution); `_index.md` rows for ADR-020 to ADR-023 now match the file names, and the Developer-gate paragraph for Feature 6 is still absent, which is correct until acceptance. | reviewer-agent (design) | | Resolved |
    -| DR-9 | Title (H1) against file name and `_index.md` row | Minor | The H1 reads "Return the paged jobs as one generic page DTO in the `dto` layer". The file name and the index title say "dedicated page DTO". The owner chose to align the index with the file names (DR-5a); the H1 of this file was not aligned. Make the H1 and the index title say the same thing. | reviewer-agent (design) | | Open |
    +| DR-9 | Title (H1) against file name and `_index.md` row | Minor | The H1 reads "Return the paged jobs as one generic page DTO in the `dto` layer". The file name and the index title say "dedicated page DTO". The owner chose to align the index with the file names (DR-5a); the H1 of this file was not aligned. Make the H1 and the index title say the same thing. | reviewer-agent (design) | H1 changed to "Return jobs as a dedicated page DTO", which equals the file name and the `_index.md` title. The generic `PageResponse<T>` in `dto` is still the chosen option (Option A, Decision Outcome). | Resolved |
     
    @@ -91 +91,2 @@
     | 2026-12-13 | Revised for design review DR-1 to DR-5 (owner decision 2026-12-13, Rajagopal Aeruva); still proposed | Architect agent |
    +| 2026-12-13 | H1 aligned with file name and index title (DR-9, owner decision 2026-12-13, Rajagopal Aeruva); DR-5 (b) left open; still proposed | Architect agent |
    --- v1/adr/ADR-021-parse-page-and-size-by-hand-and-reuse-the-shared-400-mapping.md
    +++ now/adr/ADR-021-parse-page-and-size-by-hand-and-reuse-the-shared-400-mapping.md
    @@ -1,5 +1,5 @@
     ---
    -status: proposed
    +status: accepted
     date: 2026-12-13
    ... full diff: gates/design-review-2.diff
Waivers needing owner sign-off: none
