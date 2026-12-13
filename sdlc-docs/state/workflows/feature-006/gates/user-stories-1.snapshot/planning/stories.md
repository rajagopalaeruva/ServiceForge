# Feature 6 user stories (planning)

Source: `spec.md` v0.8 (Approved). Status: Draft for review. No approval is recorded here.
Personas: see `personas.md` (P-1 dispatcher, P-2 API consumer, P-4 tester).
Rules: each story's acceptance criteria are existing spec ACs, cited by id. This file adds no requirement and no AC. Where the wording differs from the spec, the spec wins. Story ids `ST-n` are planning ids. `US-n` is the spec's story id that each ST refines.

All priorities are Must except where an FR or AC is Should in the spec (marked).

## API consumer (P-2)

### ST-1 Paged response with totals (refines US-1)
As an API consumer, I want a technician's jobs returned as a page with `page`, `size`, `totalItems` and `totalPages`, so that responses stay bounded and I know how many jobs exist.
- FR: FR-1, FR-2, FR-3, FR-4, FR-5, FR-6
- Acceptance criteria: AC-1, AC-2, AC-3, AC-4, AC-5

### ST-2 Edge pages and totals (refines US-1)
As an API consumer, I want a page past the end, a technician with no jobs, and jobs of every status to give correct, non-error answers, so that I can walk pages without special cases.
- FR: FR-14, FR-15, FR-5
- Acceptance criteria: AC-12, AC-13, AC-25, AC-30

### ST-3 Limits on `page` and `size` (refines US-2)
As an API consumer, I want a `size` above 100 or below 1, and a negative `page`, rejected with a 400 `ApiError` that names the parameter, so that I can correct my request and nothing is silently clamped.
- FR: FR-7, FR-8, FR-9, FR-11
- Acceptance criteria: AC-6, AC-7, AC-8

### ST-4 Malformed, repeated and extra parameters (refines US-2)
As an API consumer, I want non-integer values and repeated `page` or `size` rejected with a 400 `ApiError` naming the parameter, and unknown parameters ignored, so that the accepted input is exact and predictable.
- FR: FR-10, FR-11, FR-12, FR-13 (FR-13 is Should)
- Acceptance criteria: AC-9, AC-10, AC-11 (Should), AC-28

### ST-5 Error precedence (refines US-2)
As an API consumer, I want an unknown technician to give 404 before any parameter check, and `page` to be reported before `size`, so that the same bad request always gives the same error.
- FR: FR-16, FR-17 (Should), FR-12
- Acceptance criteria: AC-14, AC-15, AC-16 (Should), AC-26, AC-27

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

## Dispatcher (P-1)

### ST-9 Calendar shows all jobs (refines US-4)
As a dispatcher, I want the calendar to load every page of a technician's jobs (size 100, from page 0 to the last page) and show them in the same positions as before for a technician whose jobs fit on one page, so that paging does not hide work.
- FR: FR-21, FR-22
- Acceptance criteria: AC-21, AC-22, AC-35

### ST-10 Calendar failed load (refines US-4)
As a dispatcher, I want a failed page request to show no jobs and the message "Could not load jobs.", and the message to clear when I select a technician or a later load succeeds, so that I never see a partial list or a stale error.
- FR: FR-25
- Acceptance criteria: AC-31, AC-32, AC-33, AC-35

## Tester (P-4)

### ST-11 Seed data that spans pages (refines US-5)
As a tester, I want technician 2 seeded to exactly 45 jobs (technician 3 with none, jobs 1 to 3 unchanged), so that paging is verifiable against real data.
- FR: FR-20
- Acceptance criteria: AC-20 (also relied on by AC-1, AC-2, AC-4, AC-5, AC-17)

### ST-12 Existing backend tests follow the new shape (refines US-1)
As a tester, I want the existing tests that read the bare list changed only to read `items`, and tests hit by the seed change changed only in an expected count, total or id literal and listed by file and method, so that existing intent is kept and the change is auditable.
- FR: FR-24, FR-26 (FR-26 is Proposed in the spec until formal approval)
- Acceptance criteria: AC-23, AC-24, AC-34

### ST-13 Frontend unit-test setup (refines US-4)
As a tester, I want the Angular default Karma and Jasmine setup added without any runtime dependency, so that the calendar specs run with `npm test` and the build still passes.
- FR: FR-27, FR-28, FR-29, FR-30
- Acceptance criteria: AC-35, AC-36, AC-37

## Coverage

| Check | Result |
|---|---|
| Stories | 13 (ST-1 to ST-13) |
| Spec stories covered | US-1 (ST-1, 2, 8, 12), US-2 (ST-3, 4, 5, 7), US-3 (ST-6), US-4 (ST-9, 10, 13), US-5 (ST-11) |
| FR-1 to FR-30 | Each appears in at least one story: FR-1 to 6 (ST-1), 7 to 9 (ST-3), 10 to 13 (ST-4), 14, 15 (ST-2), 16, 17 (ST-5), 18 (ST-6), 19 (ST-7), 20 (ST-11), 21, 22 (ST-9), 23 (ST-8), 24, 26 (ST-12), 25 (ST-10), 27 to 30 (ST-13) |
| AC-1 to AC-37 | Each appears in at least one story. AC-1 to 5 (ST-1), 6 to 8 (ST-3), 9 to 11 and 28 (ST-4), 12, 13, 25, 30 (ST-2), 14 to 16, 26, 27 (ST-5), 17, 18 (ST-6), 19 (ST-7), 20 (ST-11), 21, 22 (ST-9), 23 (ST-8, ST-12), 24, 34 (ST-12), 29 (ST-8), 31 to 33 (ST-10), 35 to 37 (ST-13) |
| Must FR and Must AC reachable | Yes |
| Not covered by a story | EC-18 and the NFRs, which the spec itself leaves outside the ACs or covers through ACs already cited. The MCP client (P-3) has no story on purpose (R-5, D-5). |

## Gaps found (reported, spec not changed)

1. FR-26 is still `Proposed` in an Approved spec (v0.8), while AC-23 and AC-34 (Must) depend on it. ST-12 carries that status. A human needs to confirm FR-26.
2. FR-27 to FR-30 and AC-35 to AC-37 are listed under US-4 (dispatcher) in the spec but are tester work. ST-13 puts them under the tester persona. The spec's US-4 text does not mention them, so a human may want US-4 or the persona link aligned.
No contradiction with the spec was found.
