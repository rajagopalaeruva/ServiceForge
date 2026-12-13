# Feature 6 (tech-jobs-paging): requirements questions

Status: awaiting owner answers. No spec.md written yet.
Endpoint: `GET /api/technicians/{id}/jobs` (`TechnicianController.java:37`). Today it returns a bare `List<Job>`, and 404 with `ApiError` for an unknown technician.
Reply with the option letter per question, or "yes" to accept every recommended default.

Facts found while reading (not questions):
- The Angular calendar (`technician.service.ts:19`, `technician-calendar.component.ts:63-66`) reads the endpoint as `Job[]` and sorts it by `startTime` on the client. A paged shape breaks it unless the frontend changes (see Q9).
- The backend has no defined ordering today: `MockDataStore.getJobsForTechnician` filters in insertion order.

## Q1. Response field names
- A (recommended): `{ "items": [...], "page": 0, "size": 20, "totalItems": 57, "totalPages": 3 }`. It matches the "items and totals" wording.
- B: Spring `Page` names (`content`, `number`, `size`, `totalElements`, `totalPages`). Familiar, but adds more fields.
- C: Minimal: `items`, `page`, `size`, `totalItems` only (no `totalPages`).
Effect: the names become the contract that tests and the frontend pin.

## Q2. Page numbering
- A (recommended): zero-based (`page=0` is the first page), as in Spring.
- B: one-based (`page=1` is the first page).
Effect: decides what `page=0` means (valid or rejected) and what the response echoes.

## Q3. Default `page` and `size` when omitted
- A (recommended): `page=0`, `size=20`.
- B: `page=0`, `size=10`.
- C: omitted parameters return everything (old behaviour in the new shape). This is the most compatible but leaves large responses unbounded.
Effect: decides whether existing callers that send no parameters still get all their jobs.

## Q4. Maximum `size`
- A (recommended): max 100. A larger value is rejected (see Q6).
- B: max 100. A larger value is clamped to 100.
- C: no maximum.
Effect: protects the endpoint from unbounded responses. A and B differ in whether the caller is told.

## Q5. Minimum `size`
- A (recommended): `size` must be at least 1. `size=0` is invalid.
- B: `size=0` is allowed and returns no items plus the totals (a count-only call).

## Q6. Invalid values (negative `page`, `size` below the minimum or above the maximum, non-numeric such as `page=abc`)
- A (recommended): `400` with an `ApiError` body and a message naming the parameter. This follows `api-error-contract.md`. No clamping.
- B: silently replace invalid values with the defaults.
- C: clamp numeric values into range and use defaults for non-numeric values.
Effect: A gives the tester one clear rule. B and C hide caller mistakes.

## Q7. Page beyond the last page (for example `page=99` when there are 3 pages)
- A (recommended): `200` with an empty `items` list and the true totals.
- B: `404` with an `ApiError`.
- C: `400` with an `ApiError`.
Effect: A is the usual paging contract. It also covers a technician with zero jobs: `page=0` returns `200`, empty `items`, `totalItems=0`.

## Q8. Error precedence when several things are wrong (unknown technician and a bad `page`)
- A (recommended): unknown technician returns `404` first, then parameter validation returns `400`. This keeps today's 404 behaviour for any request on a missing technician.
- B: parameter validation returns `400` first, then the technician check.

## Q9. Ordering of items
- A (recommended): ascending by `startTime`, with ties broken by job `id` ascending. This is stable across pages and matches what the calendar sorts by today.
- B: ascending by job `id` only.
- C: no stated order (not recommended, because pages can overlap or skip).
Also: should the caller be able to choose a sort (`sort` parameter)? Recommended: no. That would be a separate feature.

## Q10. Frontend calendar
- A (recommended): in scope as a minimal change. The `Job[]` type becomes the paged type, and the calendar requests enough to show a technician's jobs (see Q11) so it keeps working.
- B: backend only. The calendar breaks until a later feature. Not recommended.
Effect: decides whether this feature touches `frontend/`.

## Q11. How the calendar gets all jobs after paging (only if Q10 = A)
- A (recommended): the calendar requests pages in a loop until `totalPages` is reached, using `size` = the maximum.
- B: the calendar shows only the first page, with next/previous controls (a UI change).
- C: the calendar requests a single page at the maximum size and ignores any remainder (loses jobs beyond 100).

## Q12. Old tests that pin the bare list (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest`, `Feature3HttpSupport`, `Feature2PartsHttpPart1Test`, and users of `listing()`)
- A (recommended): this is a deliberate breaking change to the response shape. The spec lists these tests as expected to change, and they are updated to read `items`. The old shape is not kept.
- B: keep the bare list when no `page` or `size` is sent, and return the paged shape only when either is present. This leaves old tests untouched but the response shape then depends on the request. Not recommended.
Effect: B contradicts the intent ("the response changes from a bare list to a paged shape").

## Q13. Seed data for paging tests
- A (recommended): add enough seeded jobs for one technician to span at least 3 pages at the default size, so paging can be tested against real data. State this as a requirement.
- B: tests create their own jobs through `POST /api/jobs` and leave the seed data alone.
Effect: A changes seed data, so earlier tests that count jobs per technician may need a check. B avoids that.

## Q14. Other query parameter behaviour
- A (recommended): unknown parameters are ignored, and a repeated `page` (`?page=1&page=2`) is `400`.
- B: repeated parameters use the first value.

Out of scope (named so nobody drifts): paging `GET /api/technicians`; a `GET /api/jobs` list (does not exist); sorting or filtering parameters; cursor-based paging.
Non-functional note: the response time is not a concern for in-memory data. No target is proposed unless you want one.
