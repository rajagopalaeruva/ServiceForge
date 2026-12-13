# Assessment: Spring Boot 3.2.5 to 3.5.16 to 4.x (migration-002, slug spring-boot-4)

Stage: assessment. Owner: architect-agent. Status: Draft. No approval or sign-off is recorded. Branch `demo/migration-boot4` at tag `migration-001-done` (4bb8243), as given in the brief. Second pass: evidence taken from `sdlc-docs/state/workflows/migration-002/assessment-evidence.md`.

## Limits of this run

- The architect agent has file read, search and write tools only. The product session fetched the pages and ran the commands; their output is in `assessment-evidence.md`. I rely on that file and did not read the Spring pages myself.
- Repo facts (usages with file:line) were re-verified in this pass with search.
- Items the evidence does not cover stay `Unknown` in the compatibility report. Nothing is taken from memory.

## 1. Source stack

| Item | Value | Source |
|---|---|---|
| Spring Boot parent | 3.2.5 | `backend/pom.xml:10` |
| Java | 21 | `backend/pom.xml:21` |
| Starters | `spring-boot-starter-web`, `-validation`, `-test` (test scope) | `backend/pom.xml:27,31,35` |
| Maven plugin | `spring-boot-maven-plugin`, version from parent | `backend/pom.xml:44` |
| Managed by the 3.2.5 parent (as recorded in migration-001) | Mockito 5.7.0, JUnit Jupiter 5.10.2, maven-surefire-plugin 3.1.2, Tomcat 10.1.20 | `sdlc-docs/state/workflows/migration-001/assessment.md:11` (not re-measured) |
| Byte Buddy | 1.14.13 | Baseline run, `byte-buddy-agent-1.14.13.jar` in the JEP 451 warning (evidence file) |
| Maven and JDK used for the baseline | Apache Maven 3.10.0; JDK 21.0.2 (Oracle OpenJDK build 21.0.2), installed under `$env:USERPROFILE\.jdks\openjdk-21.0.2` | `mvn -v`, evidence file |
| Frontend (context only, not migrated) | Angular `^17.3.0`, TypeScript `~5.4.2`, build script `ng build` | `frontend/package.json:13,26,6` |
| Properties | `spring.application.name`, `server.port=8080`, custom `serviceforge.cors.allowed-origin` | `backend/src/main/resources/application.properties:1,2,5` |

## 2. Target stack and path

- Path: **3.2.5 to 3.5.16 to a 4.x version.** Each step builds and passes its tests before the next one starts.
- Step 1 target: 3.5.16, the latest 3.5.x tag (`git ls-remote --tags https://github.com/spring-projects/spring-boot.git 'v3.5.*'`, excluding milestones and RCs, run 2026-12-14).
- Step 2 target: a 4.x version. **Which 4.x is an open owner question** (assessment-questions.md, Question 1). Tags that exist: 4.0.2 to 4.0.10, 4.1.0 to 4.1.3, 4.2.0. Default and recommendation: 4.0.10, because the Migration Guide says to upgrade to the latest 4.0 maintenance release and the system-requirements page describes it. The compatibility report is written against 4.0.10.
- Sources used (all from the evidence file): `https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.5-Release-Notes`, `https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide`, `https://docs.spring.io/spring-boot/4.0/system-requirements.html`, `https://github.com/spring-projects/spring-boot/releases`.
- Requirements facts (Boot 4.0.10, system-requirements page): at least Java 17, compatible up to Java 27; Spring Framework 7.0.11 or above; Maven 3.6.3 or later; Tomcat 11.0.x; Servlet 6.1. Java 21 works. Boot 3.5 has no minimum-requirement changes (3.5 release notes).

## 3. Scope

In scope:
- `backend/pom.xml` parent version and the starter changes the guides require (`spring-boot-starter-web` to `spring-boot-starter-webmvc`, test starters).
- Backend source and test changes forced by the new versions: Jackson 3 imports in `StrictIntegerDeserializer`, `ReservationLineRequest` and twelve test files; `@JsonTest` / `@AutoConfigureMockMvc` / `@LocalServerPort` imports if their packages move; `ApiExceptionHandler` exception types if they change.

Out of scope:
- Frontend code and dependencies (Angular 17). The frontend build is only a parity check.
- REST contract: status codes, field names and the `ApiError` body stay unchanged.
- New features, a database, new dependencies not required by the migration.

## 4. Success measures

1. Backend tests: run at least 286 with failures 0, errors 0, skipped 0 after step 1 (3.5.16) **and** after step 2 (4.x). Baseline below.
2. REST contract unchanged: same status codes, field names, `LocalDateTime` text format and `ApiError` body for the existing endpoints (risk R-10). Existing controller tests cover most of them; endpoints they do not cover are listed and checked by hand (risk R-1).
3. Frontend `npm run build` still passes (exit 0).
4. Counts recorded after each step in `transformation-notes.md`.
5. The JEP 451 warning is either gone or recorded again with the Byte Buddy and Mockito versions; it is not hidden.

## 5. Baseline numbers (measured)

This is a **fresh measurement** by the product session on 2026-12-14 at HEAD 4bb8243 (tag `migration-001-done`; tree clean except the untracked workflow folder). It is not the block 1 number (migration-001 recorded 286 / 0 / 0 / 0, `migration-001/regression-evidence.md:5`); the two agree.

| Check | Command and environment | Result |
|---|---|---|
| JDK and Maven | `mvn -v` with `JAVA_HOME` set to `$env:USERPROFILE\.jdks\openjdk-21.0.2` in the command shell only | Apache Maven 3.10.0, Java 21.0.2 |
| Backend tests | in `backend`: `mvn -B test "-Dserver.port=0"`, JDK 21 | Maven totals line, verbatim from the evidence file: `Tests run: 286, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Total time:  44.339 s`. Wrapper exit code 0, wall time 47.04 s. |
| Frontend build | in `frontend`: `npm run build` | exit 0, 5.79 s |
| Warning seen | same run | Byte Buddy agent loaded dynamically (`byte-buddy-agent-1.14.13.jar`, JEP 451). Accepted by the owner in block 1. |

The backend command differs from `validation_commands` backend-tests in `sdlc-docs/knowledge/development/project.yaml` (`mvn -q -B test`). That command is quiet and prints no totals line (F5-9), so the baseline adds `-B` without `-q` to get the totals, and adds `-Dserver.port=0` to keep the tests off port 8080. The test set is the same. The measured command is the one to repeat after each step.

Port 8080: the product session did not check at the time whether anything was listening on 8080, so this report does not claim it was free. `-Dserver.port=0` does not cover `Feature2RestartHttpTest`, which binds 8080 in its own code (known F1-7; `migration-001/regression-evidence.md:57`; exempt in the run plan). Every later measurement carries the same note: record whether 8080 was checked, and do not read a pass as proof that 8080 was untouched.

Totals come from the Maven totals line of a run on the `migration-001-done` tree, not from `backend/target/surefire-reports` (stale). Later measurements use the same command, the JDK 21 location above, never port 8080 on purpose, and no `mvn clean`.

## 6. Findings from the repository search (re-verified this pass)

- Jackson 2 imports (`com.fasterxml.jackson`) in two main files, `StrictIntegerDeserializer.java:3-6` and `ReservationLineRequest.java:3`, and twelve test files (compatibility report row 8). Boot 4 uses Jackson 3 with `tools.jackson` packages (Migration Guide, section "Jackson"). This is the main source of code change.
- Test annotations: `@SpringBootTest` with `@AutoConfigureMockMvc` in ten classes; `@SpringBootTest(webEnvironment = RANDOM_PORT)` with `@LocalServerPort` in `Feature2NonFunctionalHttpTest`; `@JsonTest` in three classes; standalone `MockMvc` in four; Mockito `spy`/`doReturn` in `BookingOverlapRegressionTest`; `Feature2RestartHttpTest` starts its own context. Not used: `TestRestTemplate`, `@MockBean`, `@SpyBean`, `@WebMvcTest`, `MockitoExtension`. The Guide's `TestRestTemplate` and `@MockBean` changes do not apply.
- Jakarta: only `jakarta.annotation.PostConstruct` (`MockDataStore.java:8`) and `jakarta.validation.*`. No `javax.*` and no `jakarta.servlet` import in `backend/src`.
- `serviceforge.cors.allowed-origin` (`application.properties:5`) has no reader in `backend/src/main`; the origin is hard-coded at `ServiceForgeApplication.java:22`. Not changed (Question 2).
- None of the properties renamed or tightened in 3.5 is used (compatibility row 28).

## 7. Risks and open points

| # | Risk or open point | Effect and check |
|---|---|---|
| R-1 | Jackson 3 changes could alter the `ApiError` body or the validation and malformed-body error text, and so the REST contract. Not sourced either way (compatibility rows 10, 12). | Check: the existing controller tests (for example `ValidationErrorContractRegressionTest`, `Feature2RegressionHttpTest`) plus a hand check of the endpoints they do not cover, with the endpoint list recorded in `transformation-notes.md`. |
| R-10 | Jackson 3 could change the response JSON shape, not only the error body: property names, null handling, and the format of the `LocalDateTime` fields `startTime` and `endTime` (`model/Job.java`, `dto/BookJobRequest.java:17,20`; requests send `2031-05-01T09:00`). No source says either way (compatibility row 31, Unknown). | Pinned today: field names `id, technicianId, customerName, startTime, endTime, status` of `Job` by `Feature2RegressionHttpTest` (job list and POST 201) and `Feature3CompatibilityHttpTest.F3_NFR_4_featureOneBookingAndListingKeepStatusCodesAndFieldNames`; technician fields `id, name, region` and the `ApiError` field set `message` by `Feature2RegressionHttpTest`; reservation `partId` and `quantity` by `Feature2PartsHttpPart1Test`. Not pinned (search of `backend/src/test` found no assertion on the serialised text of `startTime` or `endTime`, so the date format is unprotected): the date format of `Job` responses, and the field names of `GET /api/parts`, the `ReservationResult` from `POST /api/jobs/{jobId}/reservations`, and the `Job` returned by `PATCH /api/jobs/{jobId}/status`. Hand check on 3.2.5 and after each step: save the JSON of `GET /api/technicians/{id}/jobs`, `POST /api/jobs`, `PATCH /api/jobs/{jobId}/status`, `GET /api/parts` and `POST /api/jobs/{jobId}/reservations`, compare field names, null handling and the `startTime`/`endTime` text byte for byte, and record the result in `transformation-notes.md`. Do not use port 8080 for the hand check. |
| R-2 | `StrictIntegerDeserializer` is custom Jackson code. Imports must move to `tools.jackson`; class names and signatures in Jackson 3 are Unknown. | The strict behaviour (rejects `2.0`, `"2"`, out of range) must stay; `ReserveRequestTest` and `Adr005JacksonPremiseTest` pin it. |
| R-3 | `Adr005JacksonPremiseTest` and `Adr017JacksonPremiseTest` pin Jackson 2 default coercions. Migration Guide, section "Jackson": `spring.jackson.use-jackson2-defaults=true` aligns defaults with Jackson 2. | A fix touching a premise test needs the ADR owner (Question 3), not a silent edit. |
| R-4 | `ApiExceptionHandler` maps `HttpMessageNotReadableException` to 400 (`:49-52`). Behaviour under Jackson 3 is Unknown. | If it changes, malformed-body requests could stop returning 400. Existing tests are the check. |
| R-5 | Test annotation packages and test starters in Boot 4 are partly Unknown (`@JsonTest`, `@AutoConfigureMockMvc`, `@LocalServerPort`; which `-test` starter provides them). | Settle in the poc stage; the first compile shows it. |
| R-6 | JEP 451 warning: Byte Buddy 1.14.13 today; the Boot 3.5.16 and 4.x versions are Unknown. | Record versions and warning state after each step. |
| R-7 | Spring Framework 7 API changes (MockMvc, message converter, exception types) are not in the evidence. | Unknown rows 11, 13, 18 resolve at compile and test time in the poc stage. |
| R-8 | The evidence covers 4.0.10 only. Choosing 4.1.3 or 4.2.0 needs another evidence pass. | Question 1. |
| R-9 | Endpoint coverage by controller tests is not measured. | List uncovered endpoints during the poc stage and check them by hand. |

Questions for the human (1 to 5) are in `sdlc-docs/state/workflows/migration-002/assessment-questions.md`.

## Review

Reviewer: reviewer-agent, design mode (no migration mode exists; `stages/migration/assessment.md` steps 1-4 and Output and `targets/spring-boot-4.md` used as the checklist). Artifacts read: assessment.md, compatibility-report.md, assessment-questions.md, assessment-evidence.md.

Checked and passed (Severity n/a):
- `backend/pom.xml` lines 10, 21, 27, 31, 35, 44 and `frontend/package.json` lines 6, 13, 26 hold the cited values.
- The baseline 286/0/0/0 and 44.339 s trace to the "Baseline result" section of the evidence file, which names the Maven totals line, not `surefire-reports`. 286/0/0/0 agrees with `migration-001/regression-evidence.md:5`.
- Grep: 2 main and 12 test files import `com.fasterxml.jackson` (list in row 8 is complete); 10 classes carry `@AutoConfigureMockMvc`; 1 `@LocalServerPort` (`Feature2NonFunctionalHttpTest.java:45`, import `:7`); 3 `@JsonTest`; no `TestRestTemplate`, `@MockBean`, `@SpyBean`, `@WebMvcTest` or `MockitoExtension`; only `BookingOverlapRegressionTest` uses `org.mockito`; `application.properties` keys at lines 1, 2, 5; `migration-001/assessment.md:11` and `migration-record.md:34` match.
- All 30 compatibility rows carry a verdict in {works, changes, blocked, Unknown}. The count table (7/7/0/16) matches the rows. No works/changes row lacks a source; see RV-4 for weak ones.
- Open questions 1 to 3 have options, a recommendation and the effect.
- Not checked: the Spring pages, `git ls-remote` output and the saved guide file (reviewer has no shell or web tool and the file is outside the workspace).

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Section 1 (Maven and JDK row) and section 5 (JDK and Maven row); also `assessment-evidence.md` | Major | The text contains the machine path of the JDK install under the user profile (path omitted here), which `ai-sdlc/config/security-baseline.md` invariant 2 forbids in the repo. Replace it with "JDK 21.0.2 (local install)" in both files. The evidence file is not the architect's, so the product session must fix it. (Path quoted in the original row is shortened here so the file holds no machine path.) | reviewer-agent (design) | Fixed. Both rows (section 1 and section 5) now say "JDK 21.0.2 (Oracle OpenJDK build 21.0.2)" and `$env:USERPROFILE\.jdks\openjdk-21.0.2`. Search of assessment.md, compatibility-report.md and assessment-questions.md for `C:\Users`, `AppData` and `%TEMP%` finds none. The evidence file was cleaned by the product session; its `$env:USERPROFILE` form was seen. | Resolved, awaiting reviewer check |
| RV-2 | Compatibility report, rows 2, 4, 6 to 9, 15; "Guide lines N" | Major | Guide verdicts cite line numbers of a temporary copy of the guide, which the evidence file says may be removed. A reader cannot check them, and I could not open the file. Cite the page section heading, or commit the extracts used into the evidence file, so the sourced verdicts stay verifiable. | reviewer-agent (design) | Fixed. compatibility-report.md rows 2, 3, 4, 6, 7, 8, 9, 15, 16, 17 now cite the Migration Guide URL and a section name ("Starters", "Jackson", "Testing"), with no line numbers. assessment.md section 6 and R-3 likewise. Row 1's Notes 3.5 citation names its section ("Minimum Requirements Changes"; row 28 "Deprecations"). The evidence file still holds line numbers (product session's file). | Resolved, awaiting reviewer check |
| RV-3 | Section 7 risks R-1 to R-9; target guide step 3 (REST contract) | Major | The risks cover the `ApiError` body (R-1) and status codes (R-4), but not response field names and formats. `Job` and the DTOs serialize `LocalDateTime` fields (`startTime`, `endTime`; `model/Job.java`, `dto/BookJobRequest.java:17,20`), and the compatibility table has no row for Jackson 3 serialization of them, of property names, or of null handling. Add a row (verdict Unknown if unsourced) and name field names and date format in a risk, with the check (for example a JSON field-name and date-format comparison on 3.2.5 and on each step). | reviewer-agent (design) | Fixed. New compatibility row 31 (Unknown) and new risk R-10; success measure 2 now names the date format. R-10 names the tests that pin field names (`Feature2RegressionHttpTest`, `Feature3CompatibilityHttpTest.F3_NFR_4_...`, `Feature2PartsHttpPart1Test` for `partId`/`quantity`). Search of `backend/src/test` found no assertion on the serialised `startTime`/`endTime` text, so the date format is unpinned. Hand check named for `GET /api/technicians/{id}/jobs`, `POST /api/jobs`, `PATCH /api/jobs/{jobId}/status`, `GET /api/parts`, `POST /api/jobs/{jobId}/reservations`. The search output was capped, so the list of pinning tests may be incomplete; the poc stage should re-check. | Resolved, awaiting reviewer check |
| RV-4 | Compatibility rows 26 and 30 (works) | Minor | Row 26's source is a repo search only, and row 30's is the evidence file with no version source. Row 26 is a project key, so no external source is needed, but say so. For row 30 state that Angular is untouched by the migration and the verdict reflects the build result only. | reviewer-agent (design) | Fixed. Row 26 states it is a project key and needs no external source. Row 30 states Angular is untouched by the migration and the verdict rests on the baseline `npm run build` (exit 0) only. | Resolved, awaiting reviewer check |
| RV-5 | Compatibility row 29 and target guide "Deprecated items of 3.x that Boot 4 removes" | Minor | The row searches for four names that are not taken from a source (`getStatusCodeValue`, `getRawStatusCode`, `MockitoAnnotations`, `jakarta.servlet`). The evidence file says the removal sections were not read. Record that the search list is unsourced and that the 3.5.16 deprecation output (poc stage) is the real check. | reviewer-agent (design) | Fixed. Row 29 now says the four searched names are not taken from a source (the removal sections were not read), that a miss proves nothing, and that the 3.5.16 deprecation output from `mvn -B test-compile` in the poc stage is the real check. | Resolved, awaiting reviewer check |
| RV-6 | Compatibility row 12, "Risk R-3" | Minor | The handler for `HttpMessageNotReadableException` is risk R-4 in assessment.md section 7. R-3 is the premise tests. Fix the cross-reference. | reviewer-agent (design) | Fixed. Row 12 now points to R-4. | Resolved, awaiting reviewer check |
| RV-7 | Compatibility row 27 and section 6; `ServiceForgeApplication.java:23` | Minor | `allowedOrigins("http://localhost:4200")` is at line 22; line 23 is `allowedMethods`. Correct the citation (also in assessment-questions.md, Question 2). | reviewer-agent (design) | Fixed to `:22` in assessment.md section 6, compatibility row 26, and Question 2. Row 27 cites the range `:6-7,17-23`, which still covers line 22 and was left. Line 22 taken from the reviewer's check; not re-read by me (no shell, line read not repeated). | Resolved, awaiting reviewer check |
| RV-8 | Section 5 baseline, evidence file lines 38 to 40 | Minor | The evidence has dropped characters (`in ackend`, `yte-buddy-agent`, `pm run build`, `rontend`) from PowerShell escapes, and the Maven totals line is paraphrased, not pasted. Paste the raw totals line and fix the text. Also state whether the command equals `validation_commands` in `sdlc-docs/knowledge/development/project.yaml` (assessment step 2), or why it differs (`-Dserver.port=0`). | reviewer-agent (design) | Fixed in assessment.md section 5: the Maven totals line is quoted verbatim from the evidence file (`Tests run: 286, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Total time:  44.339 s`), and the text says the command (`mvn -B test "-Dserver.port=0"`) differs from `validation_commands` backend-tests (`mvn -q -B test`, no totals, F5-9). I did not open project.yaml; the `validation_commands` value is as given in the request. The garbled characters (`in ackend` etc.) are in the evidence file, which is the product session's; assessment.md has them correct. | Resolved, awaiting reviewer check |
| RV-9 | Section 5 and the "never port 8080" rule | Minor | `migration-001/regression-evidence.md:57` says `Feature2RestartHttpTest` binds 8080 by its own code, so `-Dserver.port=0` does not cover it. The baseline does not say whether 8080 was checked or free. State it, and carry the same note into later measurements. | reviewer-agent (design) | Fixed in section 5. States that the product session did not check port 8080 at the time (so it is not claimed free), that `Feature2RestartHttpTest` binds 8080 despite `-Dserver.port=0` (known F1-7, exempt in the run plan), and that later measurements carry the same note. | Resolved, awaiting reviewer check |
| RV-10 | Question file; compatibility rows 2, 6 to 9 | Question | The report rejects the stop-gaps `spring-boot-starter-classic` (row 2) and offers `spring-boot-jackson2` and `use-jackson2-defaults` (rows 8, 9) without a human decision. Question 3 covers only the defaults property. Should the owner decide in the question file whether stop-gap modules are allowed in the 4.x step, with options, a recommendation and the effect? | reviewer-agent (design) | Answered by a new owner question: assessment-questions.md Question 4 (options A not allowed unless a step cannot pass without one, recommended; B allowed, temporary; C allowed to stay). Awaiting the owner's answer. | Resolved, awaiting owner answer |
| RV-11 | Compatibility rows 5, 22 and target guide "Spring Framework 7 and the Jakarta EE level" | Question | Row 5 is Unknown for the Jakarta EE level, while row 22 sources Servlet 6.1 and Tomcat 11 from Sysreq 4.0. Can the Jakarta EE level be taken from the same page or another sourced page before approval, or is Unknown accepted until the poc stage? The owner decides. | reviewer-agent (design) | Evidence does not allow an answer: the Sysreq 4.0 extract gives Servlet 6.1, Tomcat 11 and Framework 7.0.11 or above, not the Jakarta EE level, and I did not read other pages. Row 5 stays Unknown. Owner question: assessment-questions.md Question 5 (recommended: keep Unknown, settle in poc against the Spring Framework 7 reference if wanted). Awaiting the owner's answer. | Resolved, awaiting owner answer |

Counts (as raised): Blocker 0, Major 3 (RV-1, RV-2, RV-3), Minor 6 (RV-4 to RV-9), Question 2 (RV-10, RV-11). Resolutions are recorded above by the architect; the Status column says "awaiting reviewer check" or "awaiting owner answer". No approval is set.
