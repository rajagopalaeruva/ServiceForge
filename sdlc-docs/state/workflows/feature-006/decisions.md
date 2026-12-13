# Feature 6 decisions

## Seed data for paging (FR-20, DEP-1)

- The 44 paging jobs belong to **technician id 2** (Priya Nair). Technician 3 stays without jobs; technician 1 and jobs 1 to 3 are unchanged.
- One job per day, 09:00 to 10:00, on each date from 2040-03-01 to 2040-04-13 (44 dates), all `SCHEDULED`. One job per day means no buffered-interval clash. Technician 2 has 45 jobs in total (job 3 plus these 44).
- Seeded in `MockDataStore.seedPagingJobs()`, called at the end of `seed()`. Job ids continue from the sequence (4 to 47).

## AC-34 (c) reading (Q-3, RV-10)
- Q-3: AC-34 (c) says "full suite run with the FR-20 seed and no test edit". The plan reads it as "with the FR-24 edits of T-5 and no other existing-test edit", because without them every FR-24 test fails on the shape change and says nothing about the seed.
- Owner decision: the owner accepted this default on 2026-12-13 (recorded in plan Q-3 and section 2.1). T-10 and T-27 judge AC-34 (c) with this reading; the BA may amend the AC text at the next spec revision.

## F3-10 exception to FR-26 / AC-34 (b), (c) (2026-12-13)
Owner Rajagopal Aeruva (recorded by the assistant on the owner's instruction): Feature3HttpSupport.jobFromListing requests size=100 (one helper edit, T-9). It is an accepted exception to the literal-only wording of FR-26 and AC-34 (b) and (c). Spec stays v0.9, not amended. T-10 and T-27 check AC-34 against the FR-24 list plus this one edit. Review rows: plan RV-43, RV-44.

## T-22: service paging method replaced, callers updated (ADR-024 DR-4; Q-9)
- `TechnicianAvailabilityService.getJobsPageForTechnician(Long, int, int)` is replaced by `getJobsPageForTechnician(Long, int, int, JobStatus)`. No overload remains. `null` means no filter. The list is built once per request (each job's `status` read once), filtered first, then sorted by `startTime` then `id`, then counted and sliced.
- Production caller: `TechnicianController.getJobsForTechnician` passes `null` until T-23. No status parsing in the controller yet.
- Tests that call the service directly and got `null` as the third argument (no other edit), all in `backend/src/test/java/com/serviceforge/service/F6TechnicianJobsPagingOwnStoreTest.java`:
  - `F6_AC_18_ac18_equalStartTimesAreOrderedByIdAscending` (3 calls)
  - `F6_AC_30_ac30_totalItemsCountsEveryStatus` (1 call)
- AC-19 and every other test file were searched and do not call the service method directly. No other test was edited.
