# Feature 005 (wo-list-filter): requirements questions

Raised by: BA agent. Status: answered (option A for Q1-Q6); `spec.md` written, In Review.

## Finding that drives Question 1

A work order is the `Job` class (`backend/src/main/java/com/serviceforge/model/Job.java`; fields id, technicianId, customerName, startTime, endTime, status). The code has **no endpoint that lists all jobs**.

| Route | Verb | Returns |
|---|---|---|
| `/api/jobs` (`JobController`) | POST only | the booked `Job`, 201 |
| `/api/jobs/{jobId}/status` (`JobStatusController`) | PATCH | the changed `Job` |
| `/api/technicians/{id}/jobs` (`TechnicianController.getJobsForTechnician`) | GET | bare `List<Job>`, 404 `ApiError` if the technician is unknown |

`MockDataStore.getAllJobs()` exists but nothing exposes it. The only bare-list "work order list" is the per-technician one. A "technician" filter on that route would be redundant, because the technician is already in the path.

Consumers of the current bare list found by reading (a full grep could not be run in this session; the Tester or orchestrator should run `grep -rn "technicians/.*jobs\|getJobsForTechnician\|listing(" backend/src frontend/src` to confirm the list before the spec is approved):
- `frontend/src/app/services/technician.service.ts` `getJobsForTechnician(): Observable<Job[]>`
- `frontend/src/app/technician-calendar/technician-calendar.component.ts` `loadJobs()` (sorts the array by `startTime`)
- `backend/src/test/java/com/serviceforge/controller/Feature3HttpSupport.java` `listing()`, `jobFromListing()`, `statusOf()`, `totalJobs()` (iterates the array). Every Feature 3 HTTP test that extends it depends on these helpers.
- Other backend tests that read `/api/technicians/{id}/jobs` directly are likely among the 25 test files (for example `Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `BookingOverlapRegressionTest`, `Feature2RestartHttpTest`). Not yet confirmed.
- `backend/src/test/java/com/serviceforge/service/TechnicianAvailabilityServiceTest.java` uses the service method, which does not change shape under any option.

## Question 1
Which endpoint gets filters and paging, and what happens to the existing per-technician list?

A) Add a new `GET /api/jobs` (all work orders) with `status`, `technicianId`, `page`, `size` and the paged response. Leave `GET /api/technicians/{id}/jobs` as a bare list. Effect: no existing test or frontend code breaks. The "bare list pinned by tests" concern becomes a regression requirement (the old route stays unchanged). Recommended.
B) Change `GET /api/technicians/{id}/jobs` itself to the paged shape, with a `status` filter only (technician comes from the path). Effect: matches your wording "response changes from a bare list". Breaks `Feature3HttpSupport` and every test built on it, plus the calendar component and `TechnicianService`. All must be updated in this feature. No technician filter is possible.
C) Do both: new `GET /api/jobs` and the paged per-technician route. Effect: largest change, two routes to keep consistent.
X) Other (describe after the tag).

[Answer]: A (owner replied "yes" = recommended defaults)

## Question 2
Paging parameters: base, default, limit and what happens beyond the limit.

A) `page` is 0-based, default 0. `size` default 20, maximum 100. A value outside the limits (`page` < 0, `size` < 1 or > 100) or a non-integer gives 400 with an `ApiError` that names the parameter. Recommended: it follows the existing 400 convention and never silently changes what was asked.
B) Same as A, but `page` is 1-based (default 1).
C) Same as A, but a `size` above 100 is reduced to 100 instead of rejected.
X) Other.

[Answer]: A (owner replied "yes" = recommended defaults)

## Question 3
Paged response shape (field names).

A) `{ "items": [Job...], "page": 0, "size": 20, "totalItems": 3, "totalPages": 1 }`. `page` and `size` echo the values applied. A page past the end returns 200 with empty `items` and the real totals. `totalPages` is 0 when `totalItems` is 0. Recommended.
B) Same as A without `totalPages` (client computes it).
X) Other.

[Answer]: A (owner replied "yes" = recommended defaults)

## Question 4
Order of items (needed so pages are stable and testable).

A) `id` ascending. Recommended: ids are unique and never change.
B) `startTime` ascending, then `id` ascending (matches what the calendar sorts by today).
X) Other.

[Answer]: A (owner replied "yes" = recommended defaults)

## Question 5
Filter rules for the new list.

A) `status`: one value, exact upper-case name of a `JobStatus`; an unknown value gives 400 naming `status`. `technicianId`: one number; a non-numeric value gives 400 naming `technicianId`; a well-formed id with no technician gives 404 `ApiError` "No technician with id N" (same as the existing route). Both filters given means both must match (AND). No filter means all jobs. Recommended.
B) As A, but an unknown technician id returns 200 with empty `items` (a filter that matches nothing).
C) As A, but an unknown or missing `status` value is also treated as "matches nothing" (200, empty).
X) Other.

[Answer]: A (owner replied "yes" = recommended defaults)

## Question 6
Combined invalid input: if several parameters are bad in one request, which error wins?

A) Fixed order: `status`, then `technicianId`, then `page`, then `size`; the first failure in that order is reported. Unknown technician (404) is checked after all 400 checks. Recommended.
B) Paging errors first, then `status`, then `technicianId`.
X) Other.

[Answer]: A (owner replied "yes" = recommended defaults)

## Recorded answers

Owner: Rajagopal Aeruva. Answer: "yes", which applies option A to Q1-Q6. Recorded by the assistant on the owner's instruction. The spec is `../spec.md`.

## Open point that needs no answer
Seed data has 3 jobs (technician 1 twice, technician 2 once, all SCHEDULED), and tests add jobs at runtime, so the spec will state test expectations as relative to jobs the test creates, not absolute totals. Tests will need a COMPLETED or CANCELLED job created through the store to exercise the `status` filter.

To answer, fill in the letter after each `[Answer]:` tag and tell me when done. Replying "yes" will apply all recommended options (A for every question).
