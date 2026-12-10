# Review: build-test-deploy (discovery-001)

Reviewer: reviewer-agent (discovery checklist from the orchestrator brief). Maker: architect-agent. Date: 2026-12-10.

Checked: `development/build-instructions.md`, `testing/test-strategy.md`, `testing/test-execution.md`, `operations/deployment.md`; facts F-0133 to F-0165 and the facts they cite (F-0007, F-0008, F-0009, F-0010, F-0013, F-0017, F-0018, F-0033, F-0036, F-0037, F-0040, F-0043, F-0044, F-0045, F-0079, F-0090, F-0102, F-0114, F-0125, F-0127); stage guide `build-test-deploy.md`; `ledger-format.md`; `validation-commands.json`. Opened: `backend/pom.xml`, `frontend/package.json`, `frontend/angular.json`, `stack-conventions.md`, the listings of `backend/src/test`, `frontend/` and `sdlc-docs/knowledge/testing`, `.github/`, and the first 40 to 70 lines of `Adr005JacksonPremiseTest`, `Feature2RestartHttpTest`, `Feature2NonFunctionalHttpTest`, `BookingOverlapRegressionTest`, `PartsReservationAtomicityHttpTest`, `ReserveRequestTest`. The README was checked through its text in the brief context. Nothing was run. `discovery check` was not re-run by me.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | `test-execution.md`, "Running safely", bullet 5 (cites F-0150, F-0151) | "Several tests start a fresh Spring context per test method, which is the main reason the suite takes about 45 seconds." F-0150 and F-0151 say only that a fresh context is used; neither says anything about duration. The next sentence says the cause "was not measured", so the document contradicts itself. The 45.0 s in `validation-commands.json` also covers Maven start-up and compilation, and the recorded tail shows one context starting in 0.137 s. | Delete the causal claim. Say the 45.0 s is the whole `mvn -q -B test` run and its cause is Unknown. |
| RV-2 | Minor | `test-strategy.md`, Summary table, Backend row | "JUnit 5 with spring-boot-starter-test [F-0144]". F-0144 says only that `spring-boot-starter-test` is the one test dependency. "JUnit 5" is in F-0079. | Cite F-0079 for JUnit 5. |
| RV-3 | Minor | `test-strategy.md`, "What the backend tests cover" (cites F-0149 to F-0152) | The list includes "the time range", "request validation and the error contract" and "parts reservation behaviour", and calls the booking tests "Feature 1 bug regressions". F-0149 to F-0152 cover four read files and say none of this. The time-range and validation topics come from the names of unread files (`JobTimeRangeRegressionTest`, `ValidationErrorContractRegressionTest`). The document says "based on file names", but the citations do not support the claim. | Add an Inferred fact derived from F-0040 (names of the unread files) and cite it, or drop the claim for unread files. Drop "bug regressions" unless a fact says so. |
| RV-4 | Minor | `test-strategy.md`, "Levels seen in the eight files read" and "Not covered or Unknown" bullet 2 | Per F-0149, F-0150, F-0151, F-0152, F-0154 and F-0158 only the first 50 to 70 lines of most of the eight files were read, and the files run up to 26 KB. "Eight files read" overstates this. The reason given for "whether any test covers concurrent Feature 1 booking is Unknown" ("because five test files were not read") also leaves out that the eight are only partly read. | Say "the headers and set-up of eight files". Give both reasons for the Unknown. |
| RV-5 | Minor | `test-strategy.md`, "Conventions seen", bullets 1 and 3 | "Feature 1 tests use plain names" rests on one file, `TechnicianAvailabilityServiceTest` (F-0079). `BookingOverlapRegressionTest` (Feature 1) was read, but its method names are not cited. "Tests that change state get a fresh application context" is stated for all tests, but the evidence is three files, and other files were not read (F-0156). | Limit both to "in the files read", or cite more files. |
| RV-6 | Minor | `test-execution.md`, "Last recorded results", sentence after the table | "Exit code 0 from Maven means every test that ran passed." No fact cites it. It is framework knowledge, not shown in the repository. F-0158 and `test-strategy.md` build on it ("passed in the validation run"). | Cite it as framework knowledge in an Inferred fact derived from F-0140, or reword to "exit code 0; the number of tests is Unknown". |
| RV-7 | Minor | `build-instructions.md`, Backend table ("Run the tests, rule form"); `test-execution.md`, Commands table | `mvn -B test`, `mvn -B test "-Dtest=ClassName"` and the 8089 form are not in `pom.xml`, the README or `package.json`. They come from `stack-conventions.md` (F-0135 to F-0137). The column says only "rule form" and does not name the file. Working directories (`backend/`) are right. | Name `stack-conventions.md` in the document text, so the reader knows these are project rules, not build-file content. |
| RV-8 | Minor | `build-instructions.md`, Prerequisites table | "Maven: on PATH" and "Node.js and npm: on PATH" are not stated by any fact. F-0134 and F-0164 give only "no wrapper" and "versions Unknown". | Reword to "a Maven installation is needed (no wrapper)", or cite an Inferred fact derived from F-0134. |
| RV-9 | Minor | `deployment.md`, "What exists" (cites F-0134) | The document says there is no "infrastructure file". F-0134 lists CI definition, Dockerfile, compose file, Maven wrapper and `.nvmrc`, not infrastructure files. F-0165 gives the same attribution to F-0134. The brief's `git ls-files` check also names only those five. | Restate F-0134 to include the infrastructure-file search that was done, or drop "infrastructure file" from the document. |
| RV-10 | Minor | `deployment.md`, "Monitoring and recovery" (cites F-0129) | "No file shows monitoring, health checks, logging configuration, backup or recovery." F-0129 says a logback file and logging calls were "not looked for". F-0007 does show that the backend's only `.xml` file is `pom.xml`, so a logback file is absent, but the document does not cite it. | Cite F-0007 and F-0090 for the absence of a logging file. Say that logging calls in classes were not searched. |
| RV-11 | Minor | `deployment.md`, "Consequences", bullet 1 (cites F-0127, F-0162) | "Deploying elsewhere needs a code change on both sides [F-0162]". F-0162 covers only the frontend address. The backend side (origin written in code, property unused) is F-0017 and F-0044. | Cite F-0017 and F-0044 for the backend half. |

No Blocker.

## Check results

1. **Claims and citations.** Mostly consistent; see RV-1 to RV-11 for the exceptions. Unknown items (F-0143, F-0159, F-0164, F-0165) are stated as Unknown in all four documents.
2. **Commands.** `mvn spring-boot:run` (from `backend/`), `npm install`, `npm start` (from `frontend/`), `npm run build` and the ports match the README and `package.json` (`start` = `ng serve`, `build` = `ng build`). `mvn -q -B test` is the command in `validation-commands.json` with cwd `backend`. The `mvn -B test`, `-Dtest=` and 8089 forms are in `stack-conventions.md` with the same wording (RV-7). No command is invented. No frontend test command is given, which is correct.
3. **Counts and results.** Test files: 13 in `backend/src/test` (controller 10, service 2, dto 1; listing counted), 0 in `frontend/src`. All 13 names end in `Test`. Results match `validation-commands.json`: backend exit 0, 45.0 s, tail is Spring context log lines with no summary; frontend exit 0, 5.5 s, main.js 2.37 MB, polyfills 114.75 kB, runtime 5.92 kB, styles 1.33 kB, initial total 2.48 MB, no warning lines in the tail. Commit 08c07df matches.
4. **Unknown and absence.** Deployment, hosting, release, coverage, versions and test-case counts are marked Unknown without guessing. `angular.json` has only `build` and `serve` targets, `pom.xml` has only `spring-boot-maven-plugin`, `package.json` has no test runner or coverage tool. `.github/` holds prompts, agents, hooks and `copilot-instructions.md`, with no workflow file. Remaining wording problems are RV-9 and RV-10.
5. **Required content.** The three required documents and `deployment.md` exist and carry the discovery header. Build, run, test, results and Unknown sections are present. `testing/test-coverage.md` does not exist (listing of `testing/` shows only `test-strategy.md`, `test-execution.md` and `.gitkeep`), which is right because no coverage figure exists. Monitoring and recovery are Unknown, not invented.

## Facts spot-checked

| Fact | Result |
|---|---|
| F-0133 | Confirmed against `pom.xml`: one plugin, no version. |
| F-0134 | Consistent with the `.github/` and `frontend/` listings and the brief's `git ls-files` result. Scope of "infrastructure" is wider than the fact (RV-9). |
| F-0135 to F-0139 | Confirmed against `stack-conventions.md` (command table, `mvn clean` paragraph, live-check steps 1 and 2). |
| F-0140 | Confirmed: exit 0, 45.0 s, no summary in the tail. |
| F-0141 | Confirmed: exit 0, 5.5 s, sizes and total as listed. |
| F-0142 | Confirmed (Inferred): `ng build` has no flag, `defaultConfiguration` is `development`, optimization is false there. |
| F-0143 | Unknown is justified by the tail. The claim about `backend/target` reports cannot be checked from the repository. |
| F-0144, F-0145 | Confirmed against `pom.xml`. |
| F-0146, F-0147 | Confirmed against `package.json` and `angular.json`. |
| F-0149 to F-0153 | Confirmed against the opened file headers: standalone MockMvc with Mockito spy and `@CsvSource`; `@DirtiesContext` AFTER_EACH; RANDOM_PORT, BEFORE_EACH and `LIMIT_MS = 500`; `SpringApplicationBuilder` with `server.port=0`; `@JsonTest` premise test. |
| F-0154 | Not opened by me. Only checked against the file listing (name, size). |
| F-0155 | Confirmed for the two names opened (`F2_AC_22_...`, `ADR005_AC_9_EC_2_...`). Generalisation is RV-5. |
| F-0156 | Counts confirmed (8 read plus 5 unread = 13). Reading depth is RV-4. `ReserveRequestTest` is `@JsonTest` with a standalone MockMvc case, which the document does not claim either way. |
| F-0157 | Confirmed (Inferred): 13 class names end in `Test`, no Surefire plugin in `pom.xml`. |
| F-0158 | Plausible (Inferred, low): fixed 500 ms limit; "passed" rests on exit 0 (RV-6). |
| F-0159, F-0164, F-0165 | Unknown is justified; nothing contradicts it. |
| F-0160 | Confirmed (Inferred): artifactId `serviceforge-backend`, version 0.1.0, plugin present; repackage binding is framework knowledge, and the fact says so. |
| F-0161, F-0162 | Confirmed: the production block sets only `outputHashing`; `environment.ts` is the only environment file (F-0033). |
| F-0163 | Confirmed: `package-lock.json` present (438306 bytes), counted among the five `.json` files in F-0008. |
| F-0007, F-0008, F-0040 | Confirmed against the test listing and the `frontend/` listing. |
| F-0129 | Unknown is justified, but its note limits what `deployment.md` may say (RV-10). |

Verdict: NEEDS_CHANGES


## Round 2

Reviewer: reviewer-agent (discovery checklist). Date: 2026-12-10. Re-read the four documents in full, the ledger entries F-0133 to F-0166 and the facts cited by the changed text (F-0006, F-0007, F-0008, F-0017, F-0040, F-0044, F-0045, F-0079, F-0090). Opened `backend/src/test` and `backend/src/main/resources` listings to confirm the test file names and the absence of a logging file. Nothing was run. `discovery check` was not re-run by me.

| ID | Status | Why |
|---|---|---|
| RV-1 | Resolved | `test-execution.md` now says the 45.0 s is the whole `mvn -q -B test` run including start-up and compilation, and that what takes the time is Unknown. The causal claim is gone. |
| RV-2 | Resolved | `test-strategy.md` Summary row cites F-0079 for JUnit 5 and F-0144 for the dependency. F-0079 states JUnit 5. |
| RV-3 | Resolved | New fact F-0166 (Inferred, low, derived from F-0040 and F-0156) holds the file-name topics. The document separates "from the headers read" from "from file names only, not read, low confidence". "Bug regression" is now stated as Unknown. The five names in F-0166 match the test listing. |
| RV-4 | Resolved | The document says "headers and set-up of eight files (mostly the first 50 to 70 lines)" and gives both reasons for the Unknown on concurrent Feature 1 booking. |
| RV-5 | Resolved | Naming and fresh-context conventions are limited to the files read, with F-0079 and F-0156 cited. |
| RV-6 | Resolved | "Exit code 0 means every test passed" is replaced by "exit code is 0; number of tests and outcomes are Unknown [F-0143]". |
| RV-7 | Resolved | `build-instructions.md` and `test-execution.md` both name `stack-conventions.md` as the source of the rule forms and say they are not in `pom.xml`, the README or `package.json`. |
| RV-8 | Resolved | The Prerequisites rows now say a Maven installation is needed because there is no wrapper, and that Node and npm are needed to run the scripts, with versions Unknown. |
| RV-9 | Resolved | `deployment.md` lists only CI pipeline, Dockerfile and compose file (as F-0134 does) and says no search for other infrastructure files is recorded. |
| RV-10 | Resolved | `deployment.md` cites F-0007 (backend has one `.xml` file, taken to be `pom.xml`) and F-0090, and says logging calls in classes were not searched. The `resources` listing shows only `application.properties`, so no logging file exists. |
| RV-11 | Resolved | The consequences bullet cites F-0162 for the frontend half and F-0017 and F-0044 for the backend half. F-0044 confirms the property is unused by main code; it also says test files were not searched, which the document does not contradict. |

### New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-12 | Minor | `build-instructions.md`, Prerequisites, Node.js row (cites F-0045, F-0164) | The row says "no `.nvmrc`" and cites F-0045. F-0045 says a hidden `.nvmrc` could not be ruled out. F-0134 is the fact that replaces that doubt, and the row does not cite it. | Add F-0134 to the row's sources. |
| RV-13 | Minor | Ledger F-0156 (claim text) | The claim says "Eight of the 13 test files were read". The documents now say most of the eight were read only in part (first 50 to 70 lines). The fact's evidence field gives the 50 to 70 line depth for no file. The fact is the only citation for that depth in the document, and it does not state it. | Add the reading depth to F-0156's claim or evidence. The maker may do this in the ledger. |

No Blocker. No Major open.

Counts: Resolved 11, Open 0 from round 1. New: Blocker 0, Major 0, Minor 2.

Verdict: APPROVED
