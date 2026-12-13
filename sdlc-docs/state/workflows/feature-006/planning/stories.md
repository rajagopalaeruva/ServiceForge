# Feature 6 user stories (planning)

Source: `spec.md` v0.9 (Approved; redone after the status-filter change request, US-6). Status: Draft for review. No approval is recorded here.
Personas: see `personas.md` (P-1 dispatcher, P-2 API consumer, P-4 tester).
Rules: each story's acceptance criteria are existing spec ACs, cited by id. This file adds no requirement and no AC. Where the wording differs from the spec, the spec wins. Story ids `ST-n` are planning ids. `US-n` is the spec's story id that each ST refines.

All priorities are Must except where an FR or AC is Should in the spec (marked).

## API consumer (P-2)

### ST-1 Paged response with totals (refines US-1)
As an API consumer, I want a technician's jobs returned as a page with `page`, `size`, `totalItems` and `totalPages`, so that responses stay bounded and I know how many jobs exist.
- Note (v0.9): with no `status`, `totalItems` and `totalPages` count jobs of every status; with a `status` they count the matching jobs (see ST-14).
- FR: FR-1, FR-2, FR-3, FR-4, FR-5, FR-6
- Acceptance criteria: AC-1, AC-2, AC-3, AC-4, AC-5

### ST-2 Edge pages and totals (refines US-1)
As an API consumer, I want a page past the end, a technician with no jobs, and jobs of every status (when no `status` is sent) to give correct, non-error answers, so that I can walk pages without special cases.
- FR: FR-14, FR-15, FR-5
- Acceptance criteria: AC-12, AC-13, AC-25, AC-30 (no `status`: `totalItems` counts every status)

### ST-3 Limits on `page` and `size` (refines US-2)
As an API consumer, I want a `size` above 100 or below 1, and a negative `page`, rejected with a 400 `ApiError` that names the parameter, so that I can correct my request and nothing is silently clamped.
- FR: FR-7, FR-8, FR-9, FR-11
- Acceptance criteria: AC-6, AC-7, AC-8

### ST-4 Malformed, repeated and extra parameters (refines US-2)
As an API consumer, I want non-integer values and repeated `page` or `size` rejected with a 400 `ApiError` naming the parameter, and unknown parameters ignored, so that the accepted input is exact and predictable.
- FR: FR-10, FR-11, FR-12, FR-13 (FR-13 is Should; v0.9: parameters other than `page`, `size` and `status` are ignored)
- Acceptance criteria: AC-9, AC-10, AC-11 (Should), AC-28, AC-48 (Should; see ST-14)

### ST-5 Error precedence (refines US-2)
As an API consumer, I want an unknown technician to give 404 before any parameter check, and `page` to be reported before `size` and `size` before `status`, so that the same bad request always gives the same error.
- FR: FR-16, FR-17 (Should; v0.9 order `page`, `size`, `status`), FR-12
- Acceptance criteria: AC-14, AC-15, AC-16 (Should), AC-26, AC-27, AC-44, AC-45 (also in ST-14)

### ST-6 Stable order (refines US-3)
As an API consumer, I want jobs ordered by `startTime` ascending, then job `id` ascending, across all pages, so that pages never overlap or skip jobs.
- FR: FR-18, FR-5
- Acceptance criteria: AC-17, AC-18

### ST-7 Reads change nothing (refines US-2)
As an API consumer, I want every request to this endpoint, including rejected ones, to leave stored data unchanged, so that paging is safe to retry.
- FR: FR-19
- Acceptance criteria: AC-19

### ST-8 Other endpoints keep working (refines US-1)
As an API consumer, I want `GET /api/technicians`, `GET /api/technicians/{id}` and the job and parts endpoints to behave as before, so that only the jobs list changes shape.
- FR: FR-23
- Acceptance criteria: AC-29, AC-23

### ST-14 List only the jobs of one status (refines US-6)
As an API consumer, I want to send an optional `status` (`SCHEDULED`, `COMPLETED` or `CANCELLED`, exact case) and get only that technician's jobs of that status, paged, with `totalItems` and `totalPages` counting only those jobs, in the unfiltered order, so that I can page through scheduled, completed or cancelled work separately. An invalid, empty or repeated `status` gives a 400 `ApiError` naming `status`, checked after the 404, `page` and `size` checks, and other unknown parameters stay ignored.
- FR: FR-31, FR-32, FR-33, FR-34, FR-35, and FR-5, FR-6, FR-13, FR-14, FR-17 as they apply to a filtered request
- Acceptance criteria: AC-38, AC-39, AC-40, AC-41, AC-42, AC-43, AC-44, AC-45, AC-46, AC-47, AC-48 (Should)
- Edge cases: EC-29 to EC-37, EC-39, EC-40 (EC-38 is under ST-9)
- Test setup: AC-39, AC-40, AC-47 and the second part of AC-41 need technician 2 with one `COMPLETED` and one `CANCELLED` job. AC-38, AC-46, AC-48 and the first part of AC-41 need all jobs `SCHEDULED` (R-8; see gap 3).

## Dispatcher (P-1)

### ST-9 Calendar shows all jobs (refines US-4)
As a dispatcher, I want the calendar to load every page of a technician's jobs (size 100, from page 0 to the last page) and show them in the same positions as before for a technician whose jobs fit on one page, without sending a `status` parameter so that jobs of every status show, so that paging does not hide work.
- FR: FR-21, FR-22, FR-36
- Acceptance criteria: AC-21, AC-22 (both assert no `status` in the requests), AC-35

### ST-10 Calendar failed load (refines US-4)
As a dispatcher, I want a failed page request to show no jobs and the message "Could not load jobs.", and the message to clear when I select a technician or a later load succeeds, so that I never see a partial list or a stale error.
- FR: FR-25
- Acceptance criteria: AC-31, AC-32, AC-33, AC-35

## Tester (P-4)

### ST-11 Seed data that spans pages (refines US-5)
As a tester, I want technician 2 seeded to exactly 45 jobs, all `SCHEDULED` (technician 3 with none, jobs 1 to 3 unchanged), so that paging is verifiable against real data.
- FR: FR-20
- Acceptance criteria: AC-20 (also relied on by AC-1, AC-2, AC-4, AC-5, AC-17, AC-38, AC-41, AC-46, AC-48)

### ST-12 Existing backend tests follow the new shape (refines US-1)
As a tester, I want the existing tests that read the bare list changed only to read `items`, and tests hit by the seed change changed only in an expected count, total or id literal and listed by file and method, so that existing intent is kept and the change is auditable.
- FR: FR-24, FR-26 (FR-26 is Confirmed in v0.9)
- Acceptance criteria: AC-23, AC-24, AC-34

### ST-13 Frontend unit-test setup (refines US-4)
As a tester, I want the Angular default Karma and Jasmine setup added without any runtime dependency, so that the calendar specs run with `npm test` and the build still passes.
- FR: FR-27, FR-28, FR-29, FR-30
- Acceptance criteria: AC-35, AC-36, AC-37

## Coverage

| Check | Result |
|---|---|
| Stories | 14 (ST-1 to ST-14; ST-14 is new in v0.9, existing ids unchanged) |
| Spec stories covered | US-1 (ST-1, 2, 8, 12), US-2 (ST-3, 4, 5, 7), US-3 (ST-6), US-4 (ST-9, 10, 13), US-5 (ST-11), US-6 (ST-14) |
| FR-1 to FR-36 | Each appears in at least one story: FR-1 to 6 (ST-1), 7 to 9 (ST-3), 10 to 13 (ST-4), 14, 15 (ST-2), 16, 17 (ST-5), 18 (ST-6), 19 (ST-7), 20 (ST-11), 21, 22, 36 (ST-9), 23 (ST-8), 24, 26 (ST-12), 25 (ST-10), 27 to 30 (ST-13), 31 to 35 (ST-14) |
| AC-1 to AC-48 | Each appears in at least one story. AC-1 to 5 (ST-1), 6 to 8 (ST-3), 9 to 11 and 28 (ST-4), 12, 13, 25, 30 (ST-2), 14 to 16, 26, 27 (ST-5), 17, 18 (ST-6), 19 (ST-7), 20 (ST-11), 21, 22 (ST-9), 23 (ST-8, ST-12), 24, 34 (ST-12), 29 (ST-8), 31 to 33 (ST-10), 35 to 37 (ST-13), 38 to 48 (ST-14; AC-44, 45 also ST-5; AC-48 also ST-4) |
| Must FR and Must AC reachable | Yes |
| Not covered by a story | EC-18 and the NFRs, which the spec itself leaves outside the ACs or covers through ACs already cited. The MCP client (P-3) has no story on purpose (R-5, D-5). |

## Gaps found (reported, spec not changed)

1. FR-35 and FR-36 are not owner-confirmed (RV-73, Major). The spec marks them "Confirmed (RV-69)", but the owner's decisions 1A and 2A cover FR-31 to FR-34 only. ST-14 (FR-35, AC-47) and ST-9 (FR-36, AC-21, AC-22) rely on them. The owner needs to confirm both. (The v0.8 gap on FR-26 is closed: the spec records it as Confirmed.)
2. FR-27 to FR-30 and AC-35 to AC-37 are listed under US-4 (dispatcher) in the spec but are tester work. ST-13 puts them under the tester persona. The spec's US-4 text does not mention them, so a human may want US-4 or the persona link aligned.
3. RV-72 (carried to plan): a test that changes a job status through `PATCH /api/jobs/{jobId}/status` cannot restore it, because a `COMPLETED` or `CANCELLED` job has no transition back (as RV-72 states; R-8 says "restores the status", which cannot hold). This affects the test setup of ST-14 (AC-39, AC-40, AC-47, AC-41 second part), ST-2 (AC-30 if it uses the status change) and ST-12 (FR-26 tests that count technician 2 jobs by status). Those tests need their own Spring context or direct store inserts, and the all-`SCHEDULED` ACs (AC-38, AC-41 first part, AC-46, AC-48, AC-20) need a fresh context. The plan must decide this; the owner may need to rule on R-8's wording.
No other contradiction with the spec was found. Persona: ST-14 uses P-2 (API consumer); no persona was added.
