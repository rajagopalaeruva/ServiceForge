<!-- discovery: discovery-004 -->
# Test strategy
Commit read: e38fa3757a51ace0d4140bd1720fafbbd1ad818c, names and the files cited below; most test files were not read for content in this refresh [F-0305]. Facts are cited as [F-nnnn]. This document describes what the repository contains. It does not judge test quality.
## Summary
| Area | Test files | Runner | Automated checks |
|---|---|---|---|
| Backend | 35 [F-0007][F-0290] | JUnit 5 [F-0313] with spring-boot-starter-test and -webmvc-test [F-0237], run by Maven | `mvn -B test` [F-0135] |
| Frontend | 7 [F-0008][F-0266] | vitest with jsdom and Testing Library [F-0258][F-0260] | `npm test` runs `vitest run` [F-0257] |
| e2e | 5 specs [F-0231][F-0239] | Playwright, one worker [F-0238] | `npx playwright test` in `e2e/` [F-0322] |
## Backend
Test files are under `backend/src/test/java/com/serviceforge`: root (1), controller (24), dto (1), model (2), service (6) and testsupport (1) [F-0290]. 32 class names end in `Test`; `Feature3HttpSupport`, `Feature4HttpSupport` and `Feature4Clock` are helpers [F-0291].
Kinds of test seen in the files read in earlier passes, most of them read only in part [F-0305]:
1. **Unit tests, no Spring context.** `PartsReservationServiceTest` builds `MockDataStore` and the service directly and includes concurrency cases [F-0154].
2. **Controller tests with standalone MockMvc.** `BookingOverlapRegressionTest` uses a Mockito spy of `MockDataStore` and a parameterised JUnit test [F-0149].
3. **Full-context tests.** `PartsReservationAtomicityHttpTest` uses `@SpringBootTest` with MockMvc and a fresh context per test [F-0150]. `Feature2NonFunctionalHttpTest` uses a real server on a random port [F-0151]. `Feature2RestartHttpTest` starts two contexts in turn to check that state is not kept across restarts [F-0152].
4. **Jackson slice test (`@JsonTest`).** `Adr005JacksonPremiseTest` records how the default Jackson mapper treats `2.0` and `"2"`, the premise of ADR-005 [F-0153]. Since the last baseline four of the tests above changed by 9 lines in total: Jackson and Spring Boot 4 import changes and one `asText` to `asString` call [F-0305].
### Conventions seen
- Test method and class names carry requirement and decision IDs in the Feature 2 and ADR test files read [F-0155]. The other files were not checked for this.
- Tests that start a server use a random port and never 8080 [F-0151][F-0152]. The project rules require the same for live checks [F-0139].
- In the three full-context files read, tests get a fresh application context, through `@DirtiesContext` or by starting a new context [F-0150][F-0151][F-0152].
- 32 of the 35 class names end in `Test`, so the default Surefire pattern is expected to find them; the pom configures no Surefire plugin [F-0291].
### What the backend tests cover
From the headers read: booking overlap [F-0149], atomicity and concurrent requests [F-0150], two non-functional requirements (response time NFR-3 and stock invariant NFR-4) [F-0151], restart behaviour [F-0152], the Jackson premise of ADR-005 [F-0153] and reservation service concurrency [F-0154].
From file names only, not read, low confidence: the job status change, the SLA feature and its clock, further Jackson premises, and a known gap for a wrong content type [F-0326]. This is not a count of test cases.
### Risks
- The response-time check (NFR-3) asserts a wall-clock limit of 500 ms and may fail on a slow or busy machine. Not observed to fail in the earlier run [F-0158][F-0218].
- The number of test cases and their outcomes at this commit are Unknown [F-0300].
## Frontend
7 test files run by vitest: `App.test.tsx`, `SlaBadge.test.tsx`, `StockView.test.tsx`, `TechnicianCalendar.test.tsx`, `TechnicianCalendar.sla.test.tsx`, `lib/jobs.test.ts` and `services/services.test.ts` [F-0266]. The test setup is `src/setupTests.ts` with environment jsdom and no globals [F-0260]. The project rules name Vitest with Testing Library and Playwright [F-0314][F-0315]. What the tests assert was not read [F-0305]. Whether they pass is Unknown [F-0300].
## e2e
Five Playwright specs (booking, control, load, reserve, stock) and support files run the backend jar and the frontend together [F-0238][F-0239]. They need the jar built first and a free port 18080 and 4200 [F-0324][F-0233]. The e2e support code, the restart helper and the global teardown, works only on Windows [F-0320]. `npm test` in `e2e/` is a placeholder [F-0323].
## Coverage
Unknown [F-0303]. No coverage tool is configured for the backend [F-0145] or the frontend [F-0258], and no coverage report was found. `testing/test-coverage.md` is therefore not written.
## Not covered or Unknown
- The behaviour of failures that `ApiExceptionHandler` does not handle (405, 415, unknown route, unmapped exceptions) [F-0302][F-0059]. `WrongContentTypeIsKnownGapTest` exists by name; what it asserts is Unknown [F-0326][F-0305].
- Concurrent booking in Feature 1 is expected to be unguarded [F-0066]; whether any test covers it is Unknown [F-0305].
- Whether any test pins the CORS mapping: none contains the text CORS, Origin or Access-Control [F-0227].
- Test contents of all 35 backend and 7 frontend files [F-0305].
