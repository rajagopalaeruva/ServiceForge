---
status: accepted
date: 2026-12-13
decision-makers: Rajagopal Aeruva (recorded by the assistant on the owner's instruction, 2026-12-13)
feature: 6
drivers: [FR-21, FR-22, FR-25, AC-21, AC-22, AC-31, AC-32, AC-33, EC-20, EC-26, EC-27]
supersedes:
---

# ADR-023: Load all calendar pages in `TechnicianService`, one page at a time, and fail the whole load on any error

Spec: `sdlc-docs/state/workflows/feature-006/spec.md` · Related: `stack-conventions.md` (HTTP in `services/`, no business logic in components), ADR-020, A-11, A-16. "The service" here is the Angular class `TechnicianService` in `frontend/src/app/services/technician.service.ts`; the backend has no class of that name.

## Context and Problem Statement

The calendar must still show every job of a technician. It requests pages of size 100 starting at page 0 until `totalPages` pages are read (FR-21), shows the same jobs as before when they fit on one page (FR-22), and on any failed request, including page 0, shows no jobs and "Could not load jobs." without the jobs of pages already read (FR-25). AC-21 requires exactly the requests `page=0&size=100` and `page=1&size=100` and no more; AC-22 requires exactly one request when the jobs fit on one page; AC-32 requires no further request after a page 0 failure. Where the loop lives and how pages are chained is open.

## Decision Drivers

* FR-21 / AC-21 / AC-22: the exact requests, no extra.
* FR-25 / AC-31 / AC-32: all-or-nothing result and no further request after a failure.
* `AGENTS.md`: HTTP is isolated in `services/`; components render and delegate.
* AC-35: specs use an `HttpClient` test double and assert the component's `jobs` array and `errorMessage` only.
* The calendar needs the totals that page 0 reports, so the number of pages is known only after the first response.
* Which `totalPages` counts: the first response fixes the page count (see the decision below), so the number of requests is the same however the data changes during the load.

## Considered Options

A loop in the component (HTTP calls in a component) is not an option: `AGENTS.md` requires HTTP calls in `services/` and no business logic in components, and `_index.md` already records "Angular service for HTTP calls" as settled. The choice left is how the service chains the pages.

* Option A: in `TechnicianService`, `getJobsForTechnician(technicianId)` keeps its name and becomes the loading method returning `Observable<Job[]>`. It uses a new method `getJobsPage(technicianId, page, size)` returning `Observable<PageResponse<Job>>` (the interface mirrors ADR-020). It reads page 0, then each following page in sequence (an RxJS `expand`-style loop, unverified until the `F6_AC_` specs run), up to the `totalPages` of the first response. The component calls it and handles one error.
* Option B: the service reads page 0, then requests the remaining pages in parallel (`forkJoin`).

## Decision Outcome

Chosen option: "Option A: sequential loading in the service", because the requests leave in a fixed order (page 0, then 1, then 2) that the `HttpClient` test double can assert directly for AC-21 and AC-22, and the extra latency is accepted for in-memory data (R-4). Option B would also meet AC-21, AC-22, AC-31 and AC-32 (page 0 is read first in both, and `forkJoin` is recalled to error on the first failure and cancel the rest, unverified), so the difference is test simplicity against speed, not correctness.

Count rule: page 0 is always requested. The `totalPages` of page 0 then fixes how many pages are requested, so the number of requests is `max(1, totalPages)`. A technician with no jobs has `totalPages` 0 (FR-6) and costs exactly one request (page 0). A later response that reports a different `totalPages` does not change the count, and the loop never requests a page index at or above `max(1, totalPages)`. This makes the number of requests exact for AC-21 and AC-22.

Callers: `getJobsForTechnician` is called only by `frontend/src/app/technician-calendar/technician-calendar.component.ts` (searched), and its call and return type stay the same, so no caller change is needed beyond the error handling and the clearing of the message (FR-25).

### Consequences

* Good: the all-or-nothing rule is in one place (the error ends the stream, so no partial result reaches the component); no business logic in the component.
* Good: the number of requests is exactly `max(1, totalPages)` (one request when there are no jobs), with no request after a failure.
* Bad: pages are requested one after another, so a technician with many pages loads more slowly than with parallel requests (R-4, accepted).
* Neutral / follow-up: `getJobsForTechnician` keeps its name and type but now loads all pages; a new `getJobsPage` returns one page; the models gain a page interface mirroring ADR-020. `selectTechnician()` already clears the message; `loadJobs()` must clear it on success (FR-25).

### Confirmation

The spec files `F6_AC_21_`, `F6_AC_22_`, `F6_AC_31_`, `F6_AC_32_`, `F6_AC_33_` (AC-35 command); they also show that the sequential loop works as described. A spec where a later page reports a different `totalPages` checks the count rule. It is named `F6_AC_21_totalPages_changes_between_pages`, is a second `it` in the `F6_AC_21_two_pages` describe, carries AC-21 ("no further request") and counts toward N in AC-35 (the plan commits to N = 8, `plan.md` section 2.4). The no-jobs case is an `it` under `F6_AC_22_one_page` and carries AC-22 (exactly one request). Review items: no `HttpClient` call in the component; `getJobsPage` and `getJobsForTechnician` are in `technician.service.ts`.

## Pros and Cons of the Options

### Option A: sequential in the service

* Good, because the request order is fixed, so the test double asserts it simply (AC-21, AC-22), and it stops on the first error.
* Bad, because latency adds up per page (R-4, accepted).

### Option B: parallel after page 0

* Good, because it is faster for many pages.
* Bad, because the requests for pages 1 and up go out together, so the test double has to assert a set of requests rather than a fixed order and a failing page leaves other requests started; it breaks no AC (recalled `forkJoin` behaviour, unverified), so this is a cost in test and reasoning effort, not a failure of a driver.

## More Information

* Revisit when: the calendar is changed to show a table with page controls (D-1), or technicians have so many jobs that load time matters (measure first).
* Open questions: None.

## Design review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Decision Outcome reason and Option B disadvantages | Major | The stated reason does not separate A from B. With B, page 0 is requested first, so a page 0 failure makes no further request (AC-32 holds). An RxJS `forkJoin` errors on the first failure and unsubscribes the other requests, so AC-31 (no jobs, one message) holds too. "Several requests in flight" breaks no AC. The "stale `totalPages`" argument applies equally to A, which uses the latest response. Name the decisive driver (for example request order that a test double can assert, or R-4 accepted) or correct the Option B disadvantage. The RxJS behaviour is the reviewer's recollection and is unverified. | reviewer-agent (design) | Decision Outcome now names the decisive driver (fixed request order that the test double asserts simply, plus accepted latency, R-4) and says B also meets AC-21, AC-22, AC-31 and AC-32. Option B's "in flight" and "stale `totalPages`" arguments are removed; its disadvantage is now test and reasoning cost. `forkJoin` behaviour is marked unverified. | Resolved |
| DR-2 | Decision Outcome, "using `totalPages` of the latest response" | Minor | FR-21 says "until `totalPages` pages are read" and AC-21 says "no further request", without saying which response's `totalPages` counts. If it changes between pages, the number of requests differs between "first response" and "latest response". State the rule and add a stop guard, or state that the first response fixes the count. | reviewer-agent (design) | Count rule stated: the `totalPages` of page 0 fixes the count, a later different value is ignored, and no page index at or above the count is requested. Option A and Context updated ("latest response" removed); Confirmation adds a spec for it. | Resolved |
| DR-3 | Considered Options, Option C, and the significance test | Minor | Option C (HTTP loop in the component) conflicts with `AGENTS.md` ("HTTP calls isolated in `services/`; no business logic in components"), so it is not a compatible option. `_index.md` (Feature 2) already records "Angular service for HTTP calls" as settled by `AGENTS.md`. What remains is A against B, a small choice. Question for the human: keep this as an ADR, or move it to the "Considered but not written as ADRs (Feature 6)" table with the sequential loop as a consequence of FR-21 and AC-21. | reviewer-agent (design) | Owner decision 2026-12-13 (Rajagopal Aeruva): keep as an ADR and drop option C. Option C is removed and Considered Options says why (`AGENTS.md`, `_index.md`); the choice is now A against B. | Resolved |
| DR-4 | Title, Consequences, "`TechnicianService`" and "`getJobsForTechnician` changes" | Minor | The Angular class is not checked here. The backend has no `TechnicianService`, so the name can mislead. Cite the file `frontend/src/app/services/technician.service.ts` and the class name. State the new method names and that the other callers of `getJobsForTechnician` (not searched by the reviewer) are updated, or say there are none. Mark the RxJS `expand` approach as unverified; the `F6_AC_` specs are the check. | reviewer-agent (design) | Related line cites the Angular class `TechnicianService` in `frontend/src/app/services/technician.service.ts`. New method `getJobsPage`; `getJobsForTechnician` keeps its name and becomes the loader. Search found one caller, `technician-calendar.component.ts`. The `expand`-style loop is marked unverified, with the `F6_AC_` specs as the check. | Resolved |
| DR-5 | Checks that passed (ADR-023) | n/a | Checked: the cited IDs FR-21, FR-22, FR-25, AC-21, AC-22, AC-31 to AC-33, EC-20, EC-26, EC-27 exist in spec v0.8; the request sequences in Context match AC-21, AC-22 and AC-32; no backend or runtime dependency is added (FR-30); the `F6_AC_` naming in Confirmation matches the AC-35 search rule; A has a real disadvantage (latency, R-4); the `loadJobs()` clearing rule matches FR-25 and AC-33; a revisit trigger is stated; no open question. | reviewer-agent (design) | | Resolved |
| DR-6 | Re-check 1 of DR-1 to DR-4 (Considered Options, Decision Outcome, Count rule, Callers; `frontend/src/app/services/technician.service.ts`, `technician-calendar.component.ts`) | n/a | Confirmed. DR-1: the decisive driver (fixed request order for the test double, plus accepted latency) is named and B is acknowledged to meet the ACs. DR-2: the count rule (page 0's `totalPages` fixes the count) is stated. DR-3: option C is removed per the owner decision, with the reason. DR-4: the single-caller claim is correct: a search of `frontend/src` finds `getJobsForTechnician` only in `technician.service.ts` (definition, `Observable<Job[]>`) and one call in `technician-calendar.component.ts` line 63. `getJobsPage` does not exist yet, so the new name collides with nothing. | reviewer-agent (design) | | Resolved |
| DR-7 | Count rule and Consequences, "the number of requests is exactly `totalPages`" | Minor | When the technician has no jobs (technician 3), `totalPages` is 0 (spec FR-6) but page 0 is still requested, so the loader makes one request, not 0. The rule "never requests a page index at or above that count" would then forbid the page 0 request. State the count as `max(1, totalPages)` or say that page 0 is always requested, and give the zero-jobs case. | reviewer-agent (design) | Count rule now says page 0 is always requested and the count is `max(1, totalPages)`; a technician with no jobs costs one request. The Consequences bullet is aligned. | Resolved |
| DR-8 | Confirmation, "a spec where a later page reports a different `totalPages`" | Minor | This extra spec verifies the ADR's own count rule, which no spec requirement or EC states. AC-35 and the spec-identification rule tie each spec to an AC id (`F6_AC_<n>_`). Say how this spec is named and counted toward N (AC-35), or state that it is an ADR confirmation spec outside the AC list. | reviewer-agent (design) | Confirmation names the spec `F6_AC_21_totalPages_changes_between_pages`, a second `it` of `F6_AC_21_two_pages`, carrying AC-21, counted toward N (N = 8 in the plan). The no-jobs `it` under `F6_AC_22_one_page` carries AC-22. | Resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-13 | Proposed | Architect agent |
| 2026-12-13 | Revised for design review DR-1 to DR-4 (owner decision 2026-12-13, Rajagopal Aeruva: keep as an ADR, drop option C); still proposed | Architect agent |
| 2026-12-13 | Revised for DR-7 (count `max(1, totalPages)`) and DR-8 (name and count of the extra spec); owner decision 2026-12-13, Rajagopal Aeruva; still proposed | Architect agent |
