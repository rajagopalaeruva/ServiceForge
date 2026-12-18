<!-- discovery: discovery-001 -->
# Test strategy

Commit read: b640c4983bc7a080f54db18f1e83fb267d0aa1a6 for the file contents described below; file counts and the validation run were refreshed by discovery-002 at 79d4ec08c5 and 619b818. Facts are cited as [F-nnnn]. This document describes what the repository contains. It does not judge test quality.

## Summary

| Area | Test files | Runner | Automated checks |
|---|---|---|---|
| Backend | 25 [F-0007] | JUnit 5 [F-0079] with spring-boot-starter-test [F-0144], run by Maven | yes, `mvn -B test` [F-0135] |
| Frontend | 0 [F-0008] | none [F-0146], [F-0147] | none; only `npm run build` compiles it [F-0219]; earlier run [F-0141] |

## Backend

Test files are under `backend/src/test/java/com/serviceforge` in four packages: controller (18), service (5), model (1) and dto (1) [F-0207]. The only test dependency is `spring-boot-starter-test` [F-0144].

Kinds of test seen in eight of the earlier 13 files, most of them read only in part (the first 50 to 70 lines); the 12 files added since were not read for this document [F-0204], [F-0207]. Seven fit three levels; the eighth is a Jackson slice test, a fourth kind [F-0204]:

1. **Unit tests, no Spring context.** `PartsReservationServiceTest` builds `MockDataStore` and the service directly and includes concurrency cases [F-0154]. `TechnicianAvailabilityServiceTest` does the same for Feature 1 [F-0079].
2. **Controller tests with standalone MockMvc.** `BookingOverlapRegressionTest` uses a Mockito spy of `MockDataStore` and a parameterised JUnit test [F-0149]. `ApiExceptionHandlerNotFoundConflictTest` uses a probe controller and the real `ApiExceptionHandler` [F-0079].
3. **Full-context tests.** `PartsReservationAtomicityHttpTest` uses `@SpringBootTest` with MockMvc and a fresh context per test [F-0150]. `Feature2NonFunctionalHttpTest` uses a real server on a random port [F-0151]. `Feature2RestartHttpTest` starts two contexts in turn to check that state is not kept across restarts [F-0152].
4. **Jackson slice test (`@JsonTest`).** `Adr005JacksonPremiseTest` records how the default Jackson mapper treats `2.0` and `"2"`, the premise of ADR-005. It does not fit the three levels above [F-0153], [F-0204].

Of the earlier 13, five files were not read and are not placed: `JobTimeRangeRegressionTest`, `Feature2RegressionHttpTest`, `Feature2PartsHttpPart1Test`, `ValidationErrorContractRegressionTest`, `ReserveRequestTest` [F-0204].

### Conventions seen

- Test method and class names carry requirement and decision IDs (`F2_AC_22_...`, `ADR005_AC_9_EC_2_...`) in the Feature 2 and ADR test files read. In the one Feature 1 test file whose method names were read, the names are plain [F-0155], [F-0079]. The other files were not checked for this.
- Tests that start a server use a random port and never 8080 [F-0151], [F-0152]. The project rules require the same for live checks [F-0139].
- In the three full-context files read, tests get a fresh application context, through `@DirtiesContext` or by starting a new context [F-0150], [F-0151], [F-0152]. The other files were not read for this [F-0204].
- The 13 earlier class names all end in `Test`, so the default Surefire pattern is expected to find them [F-0157]. Names of the 12 newer files were not checked for this.

### What the backend tests cover (by file name and headers read)

From the headers read: booking overlap [F-0149], atomicity and concurrent requests [F-0150], two non-functional requirements (response time NFR-3 and stock invariant NFR-4) [F-0151], restart behaviour [F-0152], the Jackson premise of ADR-005 [F-0153] and reservation service concurrency [F-0154].

From file names only, not read, low confidence: the job time range, request validation and the error contract, and further parts reservation HTTP behaviour [F-0166]. Whether any test was written as a bug regression is Unknown. This is not a count of test cases.

### Risks

- The response-time check (NFR-3) asserts a wall-clock limit of 500 ms and may fail on a slow or busy machine. Not observed to fail [F-0158].
- The number of test cases and their outcomes in the validation run are Unknown [F-0143], [F-0221]. The run exited 0 [F-0218].

## Frontend

There are no test files [F-0008], no test script [F-0037], no test runner or test library [F-0146] and no `test` target in `angular.json` [F-0147]. The project rule says UI criteria are reported as not verified until a runner is added by a recorded decision [F-0148]. The only automated frontend check is that `npm run build` compiles; it exited 0 in the latest validation run, at commit 60f38fe [F-0219], [F-0220].

## Coverage

Unknown [F-0159]. No coverage tool is configured for the backend [F-0145] or the frontend [F-0146], and no coverage report was found. `testing/test-coverage.md` is therefore not written.

## Not covered or Unknown

- The behaviour of failures that `ApiExceptionHandler` does not handle (405, 415, unknown route, unmapped exceptions) [F-0102]. A test class `WrongContentTypeIsKnownGapTest` exists and ran in the validation run: its log output is in the recorded tail of `sdlc-docs/knowledge/discovery/validation-commands.json` [F-0218], [F-0221]. What it asserts is Unknown, because the class was not read. It is not among the five unplaced files above, and it is not among the eight files read. Whether any test pins 405 or the other cases is Unknown.
- The test tree at the run commit 60f38fe equals the tree counted at 79d4ec08: `git diff 79d4ec0 60f38fe` on `backend/src/test` and `frontend/src` is empty (reported by the orchestrator) [F-0207], [F-0220].
- Concurrent booking in Feature 1 is expected to be unguarded [F-0066]; whether any test covers it is Unknown, because 17 of the 25 test files were not read and the other eight were read only in part [F-0204], [F-0207].
- No test exists for the Angular components or services [F-0008].
