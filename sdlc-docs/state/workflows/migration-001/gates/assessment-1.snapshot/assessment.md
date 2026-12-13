# Assessment: migration-001, Java 17 to 21
Stage: assessment, owner: architect-agent. Written 2026-12-13 (product session, run 5). Target guide: `ai-sdlc/stages/migration/targets/java-21.md`. No product file was changed in this stage.

## Source stack (read from the build files)
| Item | Value | Cite |
|---|---|---|
| Java level | 17 | `backend/pom.xml:21` (`<java.version>17</java.version>`) |
| Spring Boot parent | 3.2.5 | `backend/pom.xml:7-10` |
| Dependencies | `spring-boot-starter-web`, `-validation`, `-test` | `backend/pom.xml:27,31,35` |
| Plugin | `spring-boot-maven-plugin` only; no compiler, surefire or toolchain setting in the pom | `backend/pom.xml:44` |
| Managed by the parent (from `spring-boot-dependencies-3.2.5.pom` in the local repository) | Byte Buddy 1.14.13, Mockito 5.7.0, JUnit Jupiter 5.10.2, maven-compiler-plugin 3.11.0, maven-surefire-plugin 3.1.2, Tomcat 10.1.20 | `spring-boot-dependencies-3.2.5.pom:37,113,127,140,144,206` |
| Frontend | Angular `^17.3.0`, TypeScript `~5.4.2`; not touched by this migration | `frontend/package.json:13,26` |
| Build tools used here | Maven 3.10.0 | `mvn -v` output below |

## Target stack and path
Java 21 (OpenJDK 21.0.2 under `~/.jdks`). One step: `java.version` 17 to 21. Spring Boot stays 3.2.5; the Spring Boot 3.2.x reference (System Requirements; the page shows 3.2.12) says Boot 3.2.12 "requires at least Java 17 and is compatible with versions up to and including Java 23". The reference page for the 3.2.5 tag returned no matching text when fetched, so the claim for 3.2.5 itself is `Unknown`; the JDK 21 build and tests are the proof. No intermediate version is planned.

## Scope
In: `backend/pom.xml` `java.version`; the files that name Java 17 (list below); test and build on JDK 21.
Out: Spring Boot upgrade (block 2), the Angular frontend (block 3), new Java 21 language features, any code change not reported by the build.

Files that name the Java version (from `git grep`, state and framework folders excluded):
- `AGENTS.md:5` ("Java 17, Spring Boot 3")
- `README.md:9` ("Backend (Java 17 + Spring Boot 3)")
- `sdlc-docs/knowledge/development/stack-conventions.md:4`
- Also naming Java 17 and part of the stale `discovery-002` snapshot, not edited here: `sdlc-docs/knowledge/discovery/facts.jsonl`, `confidence-and-gaps.md`, `history/scan-20261210T045239Z.jsonl`, `verdicts/discovery-001-*.jsonl` (found with `git grep -l`; the `README.md` and `backend/pom.xml` hits are the live ones).
- Discovery baseline documents under `sdlc-docs/knowledge/` (`technology-stack.md:10`, `development/build-instructions.md:8,14`, `architecture/current-architecture.md:12`, `architecture/service-dependencies.md:32`, `security/dependency-risks.md:24`): these describe the `discovery-002` snapshot and are stale after the run by design (run plan: discovery is the next plan). Not edited in this migration.
- There is no CI definition, Dockerfile, Maven wrapper, `.mvn`, `.tool-versions`, `.sdkmanrc` or `.nvmrc` tracked in git (`git ls-files` search).

## Source use of APIs removed or deprecated for removal between 17 and 21
Searched `backend/src` (main and test) with `git grep` for: `SecurityManager`, `Thread.stop/suspend/resume/getId`, `finalize(`, `new Locale(`, boxed-type constructors (`new Integer(`, `new Long(`, ...), `sun.*`, `javax.annotation/xml/ws`, `Runtime.`, `ThreadGroup`, `.stop()`. Result: no hit in main. Test code uses `Executors.newFixedThreadPool`, `Thread`, `Thread.currentThread()` only; none is removed or deprecated for removal. (`.getId()` hits are domain getters on `Job`/`Part`, not `Thread.getId`.) Tool check: `jdeprscan --release 21 --for-removal backend\target\classes backend\target\test-classes` (JDK 21.0.2, class path of the Maven repository jars) exit 0, no use of an API deprecated for removal reported. It scans the compiled classes in `target` (which may include classes of deleted tests), so it is a superset. The JDK 21 build in `transformation` is the final proof.

Default charset (JEP 400, UTF-8 default from JDK 18): `git grep` for `getBytes(`, `new String(`, `FileReader`, `FileWriter`, `InputStreamReader`, `OutputStreamWriter`, `Scanner(`, `PrintStream`, `PrintWriter`, `Files.read/write`, `Charset` in `backend/src` gives 2 hits, both in one test: an import of `StandardCharsets` and `Files.writeString(..., StandardCharsets.UTF_8, ...)` at `Feature2NonFunctionalHttpTest.java:14,75` (explicit charset, no change). Two main/test source files contain non-ASCII bytes (`MockDataStore.java`, `TechnicianAvailabilityService.java`); javac reads sources with the default charset unless `-encoding` is set, so the build on 21 must show those files compile unchanged (`Unknown` until then; the surefire properties show this machine runs Cp1252 on JDK 17).

## Baseline numbers (measured at commit `f7fac32`, JDK 17.0.2, 2026-12-13)
JDK evidence: `mvn -v` with `JAVA_HOME` set to `~/.jdks/openjdk-17.0.2`: "Apache Maven 3.10.0 (c43a36b8d67be7e0805a411bc0898af1a51f5472)", "Java version: 17.0.2, vendor: Oracle Corporation" (runtime path left out on purpose). On JDK 21 the same command prints "Java version: 21.0.2, vendor: Oracle Corporation". Command: `python ai-sdlc/scripts/aisdlc.py discovery run-commands --root .` run in that shell (the `mvn -v` line is shown separately: the chained output is lost, see FINDINGS F4-6).
| Command | Exit | Duration | Counts |
|---|---|---|---|
| `backend-tests`: `mvn -q -B test` in `backend` (via `discovery run-commands`) | 0 | 59.0 s | `-q` prints no totals; see the next row |
| same tests, fresh run `mvn -B test` in `backend` on JDK 17.0.2 (Maven totals line) | 0 | 45.1 s | **286 tests, 0 failures, 0 errors, 0 skipped**, 24 test classes (the 24 `TEST-*.xml` files written by that run sum to 286) |
| `frontend-build`: `npm run build` in `frontend` | 0 | 6.2 s | build passes |
Correction made in this stage (F5-3): a first count of 888 tests (13 skipped) was summed from the whole `backend/target/surefire-reports` folder, which also holds 41 stale reports of deleted test classes (546 tests, dated 2026-11-26 to 2026-12-11). That number is wrong and is not used. The baseline is 286, taken from the Maven totals line of a fresh run. Later runs must count the same way (Maven totals line, or only the report files written by the run).
Note: `Feature2RestartHttpTest` uses port 8080 (known issue F1-7).

## Compatibility report
`compatibility-report.md` in this folder.

## Success measures
1. `mvn -B test` on JDK 21: exit 0, tests at least 286 (Maven totals line), failures 0, errors 0, skipped 0 (the baseline has none), duration reported against 45.1 s.
2. `npm run build` unchanged and passing.
3. REST contract unchanged (the contract tests are in the 286; no endpoint file changes).
4. Rollback rehearsal on `migration-001-base` with JDK 17 reproduces 286 tests.
5. The backend starts on JDK 21 on a port other than 8080, and the JEP 451 agent warning, if printed, is recorded and accepted.
6. Every file in the "names the Java version" list that is not a stale discovery snapshot says 21 after the change.

## Risks and open points
- Mockito 5.7.0 / Byte Buddy 1.14.13 on JDK 21: Mockito inline mocking attaches a Java agent; JDK 21 prints a warning for dynamic agent loading (JEP 451) and 21 does not block it. Source for JEP 451 not fetched in this stage: `Unknown` in the report. Evidence comes from the JDK 21 test run.
- The 13 skipped tests of the first (wrong) count belonged to a deleted test class; the real baseline has 0 skipped.
- Tracked file `sdlc-docs/knowledge/discovery/validation-commands.json` was rewritten by `discovery run-commands` (see FINDINGS F5-1). It must not be committed by accident as part of the content commit without the owner knowing.
- Compiler plugin 3.11.0, surefire 3.1.2 and Mockito 5.7.0 / Byte Buddy 1.14.13 are the components most likely to fail a JDK 21 build and are `Unknown` in the report. The `poc` stage must prove them by a build and test run on JDK 21.
- Spring Boot 3.2.x is likely out of open-source support (`dependency-risks.md:23`, F-0180), so staying on 3.2.5 gets no patches; block 2 addresses it. The JDK vendor is unnamed (F-0182). The NFR-3 timing test (F-0158) and the port 8080 test (`Feature2RestartHttpTest`) can fail a parity run for reasons unrelated to Java 21.
- Not examined: Node and resolved Angular versions used for `npm run build` (Angular is a `^17.3.0` range, `frontend/package.json:13`); the frontend is out of scope.
- Question for the human: none is open; the three `Unknown` rows go to `poc`, not to a decision.

## Review
Reviewed by reviewer-agent in design mode with the migration checklist (`stages/migration/assessment.md`, `targets/java-21.md`). Checked and found correct: the `pom.xml` cites (`:7-10`, `:21`, `:27,31,35`, `:44`) and the `package.json` cites (`:13`, `:26`); JDK 17.0.2 in the surefire properties (`java.version`, `java.home`); 13 skipped, all in `TW2PartsHttpTest` (97 tests); `validation-commands.json` (commit `f7fac32`, exit 0, 59.0 s and 6.2 s); the `AGENTS.md:5`, `README.md:9`, `stack-conventions.md:4` and the five discovery-document cites. Not checked: the 888 total (71 report files, not summed), and the lines cited in `spring-boot-dependencies-3.2.5.pom` (not in the workspace).

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Baseline numbers, JDK evidence line | Major | The quoted `mvn -v` line contains a personal machine path (`C:\Users\<name>\.jdks\openjdk-17.0.2`). `ai-sdlc/config/security-baseline.md` invariant 2 forbids machine paths in the repo. Replace it with `~/.jdks/openjdk-17.0.2` or the version and vendor only. | reviewer-agent (design) | Personal path removed from the baseline evidence. | Open |
| RV-2 | Target stack and compatibility row 1 (Boot 3.2.5 on Java 21) | Major | This is the claim the whole migration rests on. The source is the reference page for 3.2.12, and the report admits 3.2.5 is not verified. Read the reference for the 3.2.5 tag (or the 3.2.5 release notes) and cite its stated Java range, or change the verdict to `Unknown`. | reviewer-agent (design) | Verdict for 3.2.5 changed to Unknown; the 3.2.5 reference page returned no text; proof is the JDK 21 build. | Open |
| RV-3 | Removed-API search and row 7 | Major | The list of searched APIs has no source. The cited Oracle page is described as a language-changes page, so it does not support "no removed API is used". The `git grep` output is not recorded either. Name the source of the list (JDK 18 to 21 removals and deprecations for removal, for example the Oracle migration guide or `jdeprscan`) and record the hits or the empty result. | reviewer-agent (design) | Source is now a tool: jdeprscan --release 21 --for-removal, exit 0, no hits; the text search stays as a second check. | Open |
| RV-4 | Compatibility report, missing row: default charset | Major | JDK 18 made UTF-8 the default charset (JEP 400). The surefire properties show this machine runs with Cp1252 (`sun.jnu.encoding`). Code or tests that read, write or convert bytes without naming a charset can change behaviour on 21. The report has no row and the search list has no such pattern (`getBytes()`, `new String(byte[])`, `FileReader`, `Scanner`, `PrintStream`). Add a row with a source and the search result. | reviewer-agent (design) | Row 8 added with JEP 400; search result (2 hits, explicit UTF-8) and non-ASCII source files recorded. | Open |
| RV-5 | Compatibility rows 3, 4, 5 are `Unknown`; Risks, "No question for the human is open" | Major | Compiler plugin, surefire and Mockito/Byte Buddy are the components most likely to fail a JDK 21 build, and all three are `Unknown`. `Unknown` is allowed, but the risk list should say these three are what `poc` must prove, and the last line should not say no question is open. Fetch the release notes for the three versions, or record the question in a question file. | reviewer-agent (design) | Risks name the three Unknown components as the poc proof; the question line now says none is open and why. | Open |
| RV-6 | Rows 2 and 6 | Minor | Row 2's source is the target guide, which says its own statements are claims to check. Row 6 ("covered by row 1") is not one of `works`, `changes`, `blocked`, `Unknown`, and Tomcat and JUnit have no source of their own. Use `Unknown` or a source per row. | reviewer-agent (design) | Rows 2 and 6 now use Unknown or the change itself; no row says covered by another row. | Open |
| RV-7 | Rows 8 and 9 | Minor | Row 8 searches for records and sealed types, which are valid in 17 and 21 alike, so it says nothing about compatibility. Row 9's source is the baseline run, which says nothing about the JDK. Drop row 8 or restate it; for row 9 the source is the absence of any link to Java. | reviewer-agent (design) | Row 8 (records) replaced by row 12 with an honest source; row 9 source is the npm build file. | Open |
| RV-8 | Row 11 and Source stack, "Maven 3.10.0" | Minor | I could not confirm from the repository that Maven 3.10.0 exists. Quote the whole `mvn -v` line for both JDKs (without the path, see RV-1). Row 11 quotes only the Java version part. | reviewer-agent (design) | mvn -v line quoted in full for 17 (version and commit id) and the JDK 21 Java line. | Open |
| RV-9 | Baseline, 888 tests | Minor | `validation-commands.json` holds the exit code, durations and commit, but no counts. The 888 comes from `backend/target/surefire-reports`, which Maven does not clear and which has no link to commit `f7fac32`. State the report timestamps, or add the Maven totals line. I did not re-sum the 71 files. | reviewer-agent (design) | The 888 was wrong (stale reports, F5-3). New baseline 286 from the Maven totals line of a fresh run; the 24 fresh report files sum to 286. | Open |
| RV-10 | Success measure 1 and the 13 skipped tests | Minor | 888 includes the 13 skipped, so 875 tests execute. "At least 888" should say whether it counts skipped. All 13 skips are in `TW2PartsHttpTest`; if they depend on the JDK or the environment, the parity bar changes. Read the skip reason before `poc`. | reviewer-agent (design) | The 13 skipped belonged to a deleted class; baseline is 0 skipped; measure 1 says skipped 0. | Open |
| RV-11 | Success measures, missing | Minor | There is no measure for starting the backend on JDK 21 (on a port other than 8080), for the accepted JEP 451 warning, or for test duration against the 59.0 s baseline. Add them or state why not. | reviewer-agent (design) | Measure 5 added (start on JDK 21 off 8080, JEP 451 warning); duration reported against 45.1 s. | Open |
| RV-12 | Scope, file list for measure 5 | Minor | The search is truncated here but at least `sdlc-docs/knowledge/discovery/facts.jsonl` and `confidence-and-gaps.md` also name Java 17 and are not in the list. `build-instructions.md:14` was not checked. Measure 5 depends on a complete list. | reviewer-agent (design) | Added facts.jsonl, confidence-and-gaps.md, history and verdicts files, found with git grep -l. | Open |
| RV-13 | Source stack, Frontend | Minor | `^17.3.0` is a range. The resolved Angular version and the Node version used for `npm run build` are not recorded, so the frontend baseline cannot be repeated exactly. | reviewer-agent (design) | Recorded as not examined in Risks (frontend out of scope). | Open |
| RV-14 | Risks and open points | Minor | Missing: Spring Boot 3.2 is probably out of open-source support (`dependency-risks.md:23`, F-0180), so staying on 3.2.5 gets no patches; the JDK vendor is unnamed (F-0182); the NFR-3 timing test (F-0158) and the port 8080 test can fail the parity run for reasons unrelated to Java 21. | reviewer-agent (design) | Added to Risks: Boot 3.2 support, JDK vendor, NFR-3 timing test and port 8080 test. | Open |
