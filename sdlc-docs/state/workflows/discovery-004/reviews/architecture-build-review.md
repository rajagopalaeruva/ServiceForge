# Review: architecture-runtime and build-test-deploy (discovery-004, refresh)

Verdict: NOT READY. 1 Blocker, 0 Major, 9 Minor, 2 Question. The Blocker is one false sentence in `testing/test-strategy.md`. Facts F-0320 to F-0326 are true at HEAD e38fa37. No document presents Angular, Java 17 or Spring Boot 3 as current, and none presents an old validation result as current.

Raised by: reviewer-agent (checker). Status of every item: Open. Resolution: empty. Maker and checker are different agents. Read only; nothing was run (git grep, git diff, git show and file reads only).

## What was checked
- F-0320 to F-0326 against `e2e/support/backend.ts`, `e2e/package.json`, `e2e/playwright.config.ts`, `frontend/vite.config.ts`, `sdlc-docs/knowledge/development/project.yaml`, `JobStatusController.java`, `PartsReservationService.java`, and the 35 test file names from `git ls-files backend/src/test`.
- Every sentence of the nine documents against `backend/src/main` (all 33 files, read in full), `frontend/src` (App, hooks, components, services, config), `package.json`, `vite.config.ts`, `tsconfig.json`, `e2e/*`, `pom.xml`, `application.properties`, `project.yaml`, `stack-conventions.md`, `README.md`.
- Every Mermaid edge in `component-diagram.md`, and all sequence and flowchart steps in `data-flow.md` (call order, where exceptions are caught).
- All ids cited in the nine documents exist and none has `superseded_by`. About 85 citations to facts below F-0233 were read against their text (F-0007 to F-0232); the mismatches are listed below.
- Commands: `npm run dev`, `build` and `test` exist in `frontend/package.json:7-9`. `npx playwright test` and `npx vitest run` are in `project.yaml`. `mvn -B test`, `-Dtest=ClassName`, `mvn -q spring-boot:run` and the port 8089 start are in `stack-conventions.md:31-34`. `mvn spring-boot:run` is in `README.md:12`.
- Ports: 8080 (`application.properties:2`), 4200 (`package.json:7`, `ServiceForgeApplication.java:22`), 18080 (`playwright.config.ts:51,53`; `backend.ts:6`).
- Mermaid edges confirmed: TechnicianAvailabilityService -> SlaCalculator (`TechnicianAvailabilityService.java:93,95`), TechnicianAvailabilityService -> Clock (`:37,45`), PartsReservationService -> Clock (`PartsReservationService.java:34,43,143`), JobStatusController -> SlaJobMapper (`JobStatusController.java:26,42`), SlaJobMapper -> Clock and SlaCalculator (`SlaJobMapper.java:20,35-36`), ClockConfig -> SlaCalculator (`ClockConfig.java:14`).
- Layer rules confirmed by `git grep "import com.serviceforge"`: model imports no project package, data imports model only, and controller and service import only the layers stated.
- Counts confirmed: 8 endpoints, 5 called by the frontend; 5 controller classes, 3 services, 10 model types, 6 dto types, 3 exception types; 35 backend test files (1/24/1/2/6/1), 32 named `*Test`; 7 frontend test files; 5 e2e specs.

## Findings

### Blocker
**B-1. `testing/test-strategy.md:16`** says the four tests above "only changed import lines for the new Jackson package names [F-0305]". This is false in two ways.
- `PartsReservationAtomicityHttpTest.java` also changed a method call, `asText()` to `asString()`.
- The same file also changed the `AutoConfigureMockMvc` import to `org.springframework.boot.webmvc.test.autoconfigure`, which is a Spring Boot 4 package move, not a Jackson one.
- Evidence: `git diff 79d4ec08 HEAD -- backend/src/test/java/com/serviceforge/controller/PartsReservationAtomicityHttpTest.java`: 4 insertions and 4 deletions, covering the Jackson imports, the AutoConfigureMockMvc import and the `asText`/`asString` change. The other three files changed Jackson imports only.
- F-0305 is an Unknown fact ("what the test files assert"). It does not support the sentence.
- To resolve: delete the sentence, or restate it with the real diff and a Discovered fact that records it.

### Minor
- **m-1. `current-architecture.md:35` and `integration-map.md:23`.** Both say a search of the backend main code found no file I/O (integration-map says "a text search ... found none"), citing F-0123 and F-0124. F-0124 says "file I/O calls were not searched for", and F-0123 says "main code read". My `git grep` for java.io, java.nio, HttpClient, RestTemplate, WebClient, RestClient, Scheduled and Logger in `backend/src/main` found none, so the statement is true but no fact records that search. To resolve: add a Discovered fact with the search, or soften the sentence.
- **m-2. `current-architecture.md:11`** says the e2e package starts "both processes on other ports (backend 18080)". Only the backend moves. The frontend stays on 4200 (`playwright.config.ts:20,46`; `package.json:7`). Integration-map.md:18 and test-execution.md:20 state this correctly.
- **m-3. `service-dependencies.md:18`** says "The root package (`ClockConfig`, `ServiceForgeApplication`) uses the model's `SlaCalculator`". Only `ClockConfig` does (`ClockConfig.java:3,14`). `ServiceForgeApplication.java` has no model import.
- **m-4. `service-dependencies.md:12` and `component-diagram.md:67`** put `setStatus` and `setClosedAt` under the dependency on MockDataStore. They are methods of `Job` (`PartsReservationService.java:143-144`; `Job.java:66,86`). The store supplies the job through `findJob`, but the writes do not go through it. Also `PartsReservationService` uses `SlaCalculator.now` (`PartsReservationService.java:13,143`). This edge is missing from the diagram and the table, while `TechnicianAvailabilityService -> SlaCalculator` is present.
- **m-5. `integration-map.md:10-11`.** The edge E2E -> FE is labelled "starts the jar and the dev server". The edge ends at FE, and no edge goes to BE, although `playwright.config.ts:48-57` starts both.
- **m-6. `test-execution.md:15`** says "The only recorded results are from ... 60f38fe". `build-instructions.md:36` correctly names two commits (08c07df and 60f38fe), and F-0140 and F-0141 hold the 08c07df runs. The two documents disagree. This does not present either result as current.
- **m-7. `test-strategy.md:26`** says the 500 ms test was "Not observed to fail [F-0158]". The only observation is the old run (F-0158: "the whole suite exited 0 in the validation run"), and no run exists for this commit. Add "in the earlier run" or drop it.
- **m-8. Windows scope of the e2e run** (`build-instructions.md:30`, `test-strategy.md:31`, `test-execution.md:20`, `integration-map.md:18`, F-0320). The documents say only the restart helper is Windows-only. `global-teardown.ts:5` also calls `stopBackendOnPort`, which throws on any other platform (`backend.ts:11-12`), so a whole run on Linux or macOS fails at teardown. `fixtures.ts:37` skips the restart when `NO_RESTART=1`, and no document mentions it. Add the teardown and `NO_RESTART=1` to F-0320 or to the documents.
- **m-9. `service-dependencies.md:23-24`.** F-0272 does not list `lib/jobs` for `TechnicianCalendar` (the code does import it, `TechnicianCalendar.tsx:1`). The table also omits that `useTechnicianCalendar` and `useStock` import `errorMessageOf` from `services/http` (`useTechnicianCalendar.ts:4`; `useStock.ts:2`), so the hooks reach `http.ts` directly. The component diagram has no hook -> http edge either.

### Question
- **Q-1. `build-instructions.md:28`, `deployment.md:10`, F-0325.** "Where `vite build` writes its files is not stated in the repository". `project.yaml` (`discovery_exclude`) lists `frontend/dist`, and `vite.config.ts` has no `build` key, so Vite's default `dist` applies. Decide whether to say "default `dist`, not configured; named only in project.yaml" or keep Unknown.
- **Q-2. `deployment.md:12`, `build-instructions.md:33`, F-0263.** "The build has no switch of its own for the address". `VITE_API_BASE_URL` is read from the environment when `vite build` runs (`config.ts:5-6`), so a build can set it. `deployment.md:16` says "needs the frontend address set at build time". The two statements read as opposed. Which one is meant?

## Facts F-0320 to F-0326
- F-0320: true (`e2e/support/backend.ts:11-12,19`).
- F-0321: true (`JobStatusController.java:39-43,46-55`; `PartsReservationService.java:132-149`).
- F-0322: true (`project.yaml`, validation_commands).
- F-0323: true (`e2e/package.json:7`).
- F-0324: true (`playwright.config.ts:9-10,51`). Status Inferred is fitting.
- F-0325: true, but see Q-1.
- F-0326: true. All 17 named test files exist, and the Inferred / low confidence label is right.

## Not found
No document gives a result for HEAD. No Angular, Java 17 or Spring Boot 3 is presented as current. Where "Angular" appears (the CORS comment and the `FRONTEND=angular` config path), the text describes it as old or optional.
