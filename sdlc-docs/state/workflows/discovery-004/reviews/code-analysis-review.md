VERDICT: Blocker 0, Major 0, Minor 3, Question 2

Review of stage code-analysis, workflow discovery-004 (refresh), HEAD e38fa37. Reviewer: reviewer-agent (checker). Read-only; no facts or documents edited; nothing run.

## Checked
- F-0316 to F-0319 against `BookJobRequest.java`, `JobView.java`/`Job.java`, the four constructors, and `useTechnicianCalendar.ts`. All four true.
- Every sentence of the five documents against `backend/src/main` (all controllers, services, `MockDataStore`, models, DTOs, `ApiExceptionHandler`, `ClockConfig`, `ServiceForgeApplication`) and `frontend/src` (services, hook, components, `lib/jobs.ts`, `types.ts`, `config.ts`, `App.tsx`), plus `e2e/` file list and backend test file counts.
- Citations: 128 distinct fact ids across the five documents. None is missing; none carries `superseded_by`. I read the claim of all 128, which includes more than 25 carried-over ids below F-0233.
- Counts: tests root 1 / controller 24 / dto 1 / model 2 / service 6 / testsupport 1 = 35 (matches). 32 names end in `Test`; `Feature3HttpSupport`, `Feature4HttpSupport`, `Feature4Clock` do not (matches). 34 of 35 import JUnit 5; `Feature4Clock` does not (matches). Controller package 5 classes, dto 6, exception 3, model 10, service 3, data 1 (match). Frontend test files 7, e2e specs 5 (match). Eight endpoints in four controllers (match).
- Endpoint rows, status codes, order of checks, caught exceptions, job response fields, locks (all match; see below).
- Frontend callers: five endpoints called (`technicianService.ts:4-14`, `partsService.ts:4-10`); no call for GET `/technicians/{id}`, GET `/jobs/{id}/reservations`, PATCH status. True. Only `http.ts:22` calls `fetch`.
- Stack mentions: no Angular, Java 17 or Spring Boot 3 as the current stack in the five documents. `coding-standards.md:33` says "old frontend framework" and "the frontend is React". `backend/pom.xml` has Java 21 and Spring Boot parent 4.0.10, which matches F-0009.

## Verified without finding
- `api-inventory.md` POST `/api/jobs`: `@Valid` first, then `parsePriority` (`JobController.java:41,58-73`, 400 through `InvalidRequestException`), then service: unknown technician `IllegalArgumentException` (`TechnicianAvailabilityService.java:72-73`) caught as 404 (`JobController.java:50-51`), then end-not-after-start `InvalidRequestException` (`:75-77`, not caught in the controller, so 400 from the handler), then conflict `IllegalStateException` as 409 (`:87-91`; `JobController.java:52-53`). Matches the row and the line "404, not 400, for an unknown technician".
- PATCH status: `jobId` declared before the body (`JobStatusController.java:40-41`), `parseTarget` runs before `changeJobStatus` (`:42`), so a bad value on an unknown job gives 400. 404 then 409 in `PartsReservationService.java:135-142`. The controller catches nothing. Matches.
- Reserve order matches `PartsReservationService.java:70-112`: 400, then 404 job, 404 part by ascending id, 409 status, 409 stock.
- `ApiExceptionHandler.java:37-72`: six handlers, none for `IllegalArgumentException`, `IllegalStateException`, 405, 415 or `Exception`. Matches.
- Locks (`database-inventory.md` Concurrency, design-patterns line 6): `PartsReservationService.java:35,132-149` (`changeJobStatus` under the one lock, writes `closedAt` then `status`); `TechnicianAvailabilityService.java:79-96` and `MockDataStore.java:147-150` (no lock); `SlaJobMapper.java:26-38` (no lock). Matches.
- `Job.java:13,17` (volatile `status`, `closedAt`), `Job.java:19-26` (short constructor defaults), `JobView.java:6-19`, `Technician.java:6-7` (mutable fields), `MockDataStore.java:29-37` (collection types). Match.
- No `@Autowired` except on four constructors; no controller imports `MockDataStore`; no scheduler, async, messaging or HTTP client annotations or classes in `backend/src/main`.

## Findings

### Minor
1. `design-patterns.md:11`: "One `Clock` bean ... is passed to the services and the mapper; each class also keeps a one-argument constructor on the system clock for existing tests." `SlaJobMapper.java:22` has only the `Clock` constructor. The one-argument constructor exists in `TechnicianAvailabilityService.java:40`, `PartsReservationService.java:38`, `JobController.java:29`, `JobStatusController.java:29`, not in the mapper (F-0318 lists exactly those four). "each class" is wrong for the mapper. Name the four classes.
2. `coding-standards.md:14` cites F-0078 for "Comments cite requirement and ADR IDs in Feature 2, 3 and 4 code". F-0078 says Feature 2 only. The code does cite ADR-017, ADR-025, ADR-026, ADR-027 in Feature 3 and 4 files (`JobStatusController.java:20`, `SlaJobMapper.java:13`, `JobController.java:57`), so the sentence is true but the citation does not cover it. `design-patterns.md:9` ("ADR-025 and ADR-026 are cited in the code comments [F-0286][F-0287]") has the same gap: neither fact's claim mentions an ADR.
3. `api-inventory.md`, section "Booking: how the SLA fields are set": "P3 three business days later" omits two rules in F-0284 and `SlaCalculator.java:115-126`. P3 keeps the time of day, and a weekend booking counts from 09:00 on the next business day. P2 and P3 are not shifted when booked outside hours, except that P2 counts from the next opening. The sentence is true but an imprecise summary of F-0284, which it cites.

### Question
4. `coding-standards.md:16`: "style is Unknown for all of them except the four files whose diff was seen [F-0305]". F-0305 says only that test contents are unknown. No fact records which four files were seen or what the diff showed. Either cite a fact or drop the exception.
5. Outside the five documents but in the same folder: `architecture/component-diagram.md:9`, `current-architecture.md:11-12`, `integration-map.md:8` and `service-dependencies.md:33` still say Angular 17, Spring Boot 3.2 / Java 17 as current. They cite superseded facts. They are not part of this review's scope; the orchestrator should check that another pass in the refresh covers them.
