# migration-002 PoC result (step 1: Spring Boot 3.5.16)

Stage: poc. Owner: developer-agent. Tag `migration-002-base` = `4bb82436720bc296e5222184dfc22e42355800ba` (checked with `git rev-parse`; equals HEAD at the start).

## Change
One line: `backend/pom.xml:10`, parent `spring-boot-starter-parent` `<version>3.2.5</version>` -> `<version>3.5.16</version>`. Nothing else changed. Line endings kept (the file is LF). `git status --short` after the run: ` M backend/pom.xml` and the untracked workflow folder.

## Build and test
Environment: JDK 21.0.2 (`$env:USERPROFILE\.jdks\openjdk-21.0.2`), Apache Maven 3.10.0, Windows 11. `mvn -v` reported Java 21.0.2.
Command (in `backend`, detached, output to a log file outside the repo): `mvn -B test -Dserver.port=0`.
Forced recompile: the 62 files under `backend/target/classes` and `backend/target/test-classes` were deleted one by one (the guard blocks recursive delete; no `mvn clean`). The log shows `Compiling 24 source files` and `Compiling 25 source files` (main, test).

| | Baseline (assessment.md section 5) | 3.5.16 PoC |
|---|---|---|
| Tests run | 286 | 286 |
| Failures | 0 | 0 |
| Errors | 0 | 0 |
| Skipped | 0 | 0 |
| BUILD | SUCCESS | SUCCESS |
| Total time | 44.339 s | 01:09 min (about 69 s; the log prints minutes only) |

The counts are from the Maven totals line, not from `surefire-reports`. Raw lines from the log:
```
[INFO] Tests run: 286, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
[INFO] Total time:  01:09 min
```
The timing is not like for like with the baseline: this run recompiled 49 files and downloaded plugins and jars, and the baseline did not record doing either. Do not read 01:09 min against 44.339 s as a slowdown until a second run. The first Spring context startup took 5.0 s in `Adr005JacksonPremiseTest`; the cause was not analysed.
Port 8080: not checked as free before the run. `-Dserver.port=0` does not cover `Feature2RestartHttpTest`, which binds 8080 by its own code (known F1-7, exempt in the run plan); it ran and passed. So the run did use 8080, and the pass does not prove 8080 was untouched.
## Failures
None. No failure, no error, no first error line.

## Compile warnings (compatibility row 29)
Compile (24 main and 25 test files, `release 21`) printed 0 `[WARNING]` lines and no `Note: ... deprecated` line. So javac reports no use of deprecated API on 3.5.16 in the main and test sources. Limit: the build does not set `-Xlint:deprecation`; javac's default note would still appear when deprecated API is used, and it did not. Row 29 can move from Unknown to "no deprecation output on 3.5.16"; it does not say anything about the 4.0 removals.

## Test-phase warnings other than JEP 451
One grep of the test log for `WARNING` found only the JEP 451 block (next section) and `OpenJDK 64-Bit Server VM warning: Sharing is only supported for boot loader classes because bootstrap classpath has been appended` (class-data-sharing notice with the agent loaded). No deprecated-property message was seen in that grep. A grep for `deprecated` in the test log was not run, so row 28 stays not fully checked.
## Byte Buddy, Mockito and the agent warning
Versions: see the table in the next-but-one section (from `dependency:tree`).
JEP 451 warning: **still appears**. The log has `WARNING: A Java agent has been loaded dynamically (...byte-buddy-agent-1.17.8.jar)` with the three follow-up lines, and Mockito prints `Mockito is currently self-attaching to enable the inline-mock-maker. This will no longer work in future releases of the JDK. Please add Mockito as an agent to your build ...`. It is a warning, not a failure, on JDK 21. Not fixed (out of PoC scope).

## Framework versions managed by 3.5.16
Source: one run of `mvn -B dependency:tree "-Dincludes=org.springframework:spring-core,com.fasterxml.jackson.core:jackson-databind,org.apache.tomcat.embed:tomcat-embed-core,org.hibernate.validator:hibernate-validator,net.bytebuddy,org.mockito"` in `backend` on JDK 21.0.2 (`maven-dependency-plugin:3.8.1`, BUILD SUCCESS; online), output to a file outside the repo, read once. The 3.2.5 values come from `assessment.md` (section 1: migration-001 notes and the baseline warning) and were not re-measured; anything else is `not measured`.
| Library | 3.2.5 | 3.5.16 (dependency:tree) |
|---|---|---|
| Spring Framework (`spring-core`) | not measured | 6.2.19 |
| Jackson (`jackson-databind`) | not measured | 2.21.4 (still `com.fasterxml.jackson`, Jackson 2) |
| Tomcat (`tomcat-embed-core`) | 10.1.20 | 10.1.55 |
| Hibernate Validator | not measured | 8.0.3.Final |
| Byte Buddy (`byte-buddy`, `byte-buddy-agent`) | 1.14.13 | 1.17.8 |
| Mockito (`mockito-core`, `mockito-junit-jupiter`) | 5.7.0 | 5.17.0 |
| AssertJ | not measured | 3.27.7 (shown in the same tree) |
| JUnit Jupiter | 5.10.2 | Unknown (not in the filter) |
| Jackson annotations, Servlet API level | not measured | Unknown (not in the filter; the earlier "2.21", "5.12.2" and "Servlet 6.0" values had no recorded source and are withdrawn) |
| Jakarta EE level for Boot 4.0.10 | not measured | Unknown (4.0 step not run) |
## Not covered by this PoC
- The 4.0.10 step (the owner's order: not trialled in the working tree; transformation does it).
- The R-9 hand checks (endpoints the controller tests do not cover) and the R-10 hand check (JSON field names, null handling, `startTime` and `endTime` text; `assessment.md` section 7), and the API error body against a running server.
- Starting the application with a real server (only tests ran).
- The `validation_commands` `-q` variant (this run used `-B` with the totals line).
- Maven or JDK versions other than 3.10.0 and 21.0.2.
- The frontend build and tests.
- Any run on a second JDK, and a second run to check the timing.
- Row 29 for Boot 4.0 removals.
## Tree state before the change
Before the edit the product session's `git status --porcelain` showed only `?? sdlc-docs/state/workflows/migration-002/`, so tracked files were clean (poc.md step 1).
## Question for the owner (RV-12)
Q-1: the tag `migration-002-base` exists only in this local clone unless pushed. Options: (A) keep it local (recommended; agents never push, and the hash is also written in this file and in `rollback.md`); (B) the owner pushes the tag so the rollback point survives loss of the clone. Effect of A: losing the clone loses the tag. The owner decides; nothing is pushed.

## Review

Reviewer: reviewer-agent, design mode (no migration mode exists; `stages/migration/poc.md` steps 1-5 and Output, `stages/migration/rollback.md` and the approved `assessment.md` used as the checklist). Artifacts read: poc-result.md, rollback.md, assessment.md, `backend/pom.xml`, `.git/refs/tags/migration-002-base`, `.git/HEAD`, `.git/refs/heads/demo/migration-boot4`.

Not checked: the Maven log is outside the workspace, so I could not read it. Every number below is the developer's report, not re-measured. I have no shell, so I ran no `git diff`, `git rev-parse` or `git status`, and did not count the 24 and 25 compiled files.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Tag (poc.md step 1; check 1) | n/a | Passed. `.git/refs/tags/migration-002-base` holds `4bb82436720bc296e5222184dfc22e42355800ba`, equal to the hash in poc-result.md (line 3) and rollback.md. The branch ref `refs/heads/demo/migration-boot4` holds the same hash, so no commit exists after the tag. The tag is a loose ref, so `packed-refs` was not needed. | reviewer-agent (design) | No change needed (passed). | Open |
| RV-2 | Change (poc.md step 2; check 2) | n/a | Passed as far as a file read allows. `backend/pom.xml:10` is `<version>3.5.16</version>` in the `spring-boot-starter-parent` block. The rest of the file matches the lines cited in assessment.md section 1 (21 `java.version`, 27, 31, 35 starters, 44 plugin). Only the product session's `git diff` shows that no other line changed; I did not run one. | reviewer-agent (design) | No change needed (passed). Status after the run was ` M backend/pom.xml` only, plus the untracked workflow folder. | Open |
| RV-3 | Machine paths, lines 9 and 10 (check 7) | Major | Line 9 had a user-profile path and line 10 a temp-folder log path [redacted here by the developer]. `ai-sdlc/config/security-baseline.md` invariant 2 forbids local paths in the repo, and a temp path is named in this review's check. rollback.md has none. Replace with "JDK 21.0.2 (local install)" and "a log file outside the repo". | reviewer-agent (design) | Fixed: now `$env:USERPROFILE\.jdks\openjdk-21.0.2` and "a log file outside the repo" in the Environment and Command lines. The reviewer comment quoting the old strings was redacted too. | Open |
| RV-4 | "Byte Buddy, Mockito" and "Framework versions managed by 3.5.16" (check 5) | Major | Only the Byte Buddy, Mockito and AssertJ versions say how they were obtained (`mvn -B dependency:tree -Dincludes=...`). The list in "Framework versions" gives Spring Framework 6.2.19, Jackson 2.21.4 and 2.21, Tomcat 10.1.55 and "Jakarta Servlet 6.0 line" with no source. Only Hibernate Validator and JUnit say "seen in the resolution log". The `-Dincludes` filter named only Byte Buddy, Mockito and AssertJ, so `dependency:tree` cannot be the source of the others. State for each version whether it came from `dependency:tree`, the resolution log, or the parent POM, and drop or source the Servlet 6.0 claim. Also put the 3.2.5 values next to the new ones as poc.md step 3 asks (Byte Buddy 1.14.13, Mockito 5.7.0, JUnit Jupiter 5.10.2, Tomcat 10.1.20: assessment.md section 1). | reviewer-agent (design) | Fixed: versions re-read from `mvn -B dependency:tree "-Dincludes=..."` on JDK 21.0.2 (plugin ran); table with source added. 3.2.5 values from `assessment.md` section 1, else `not measured`. Unsourced Servlet, JUnit 5.12.2 and annotations values withdrawn (`Unknown`). | Open |
| RV-5 | Line 15, "Port 8080: not used by any command of mine" | Major | assessment.md section 5 requires every later measurement to record whether 8080 was checked and not to read a pass as proof 8080 was untouched. The sentence says no command used 8080, yet the same line says `Feature2RestartHttpTest` ran, and that test binds 8080 in its own code (assessment.md section 5; known F1-7), so the run did use 8080. It also does not say whether 8080 was checked as free before the run. Rewrite: whether 8080 was checked, and that this test binds 8080 despite `-Dserver.port=0`. | reviewer-agent (design) | Fixed: says 8080 was not checked beforehand and that `Feature2RestartHttpTest` binds 8080 by its own code (F1-7, exempt in the run plan). | Open |
| RV-6 | Numbers and timing table (check 3) | Minor | Counts are said to come from the Maven totals line and not `surefire-reports`, and they equal the baseline 286/0/0/0, so that part is as required. Three gaps. (a) The raw totals line and the `BUILD SUCCESS` line are not pasted; assessment.md quotes the baseline line verbatim, and the log is not kept in the repo, so a reader cannot check. Paste both lines. (b) The 01:09 min against 44.339 s is not like for like: this run recompiled 49 files and downloaded artifacts, the baseline did not say it did. The text mentions both but still states "about 25 s slower"; say the time comparison is not valid until a second run. (c) The table calls Maven's `01:09 min` "Total time"; correct, but the baseline is in seconds, so give seconds if the log has them. | reviewer-agent (design) | Fixed: raw `Tests run`, `BUILD SUCCESS` and `Total time` lines pasted; timing marked not like for like. The log prints minutes only, so 69 s is derived. | Open |
| RV-7 | "Failures" and "Compile warnings" (check 4) | Minor | The failure statement (none) and the deprecation limit are worded correctly: no `-Xlint:deprecation`, no javac note seen, and the sentence says it proves nothing about 4.0 removals (assessment.md row 29). Gap: "every failure/warning is reported" covers only the compile phase and the JEP 451 warning. Say whether the test-phase and plugin output held any other `[WARNING]` line or deprecated-property message (row 28), and give the first line of each, or state that there were none. | reviewer-agent (design) | Fixed: new section. One grep for `WARNING` found only the JEP 451 block and a JVM class-data-sharing notice. `deprecated` was not grepped; said so. | Open |
| RV-8 | rollback.md step 3 (check 6) | Major | `git switch -c <branch>-rollback migration-002-base` is run while the working tree may still hold the uncommitted PoC edit. Git carries an uncommitted change to a file across a switch when it can, so the "rollback" branch could keep `pom.xml` at 3.5.16, or the switch could fail once migration commits change `pom.xml`. Add a first action to step 3: clean tree required (`git status --porcelain` empty, else `git restore` or `git stash` as the owner chooses), and a check after the switch that `git rev-parse HEAD` equals the tag and `backend/pom.xml:10` reads 3.2.5. | reviewer-agent (design) | Fixed in `rollback.md` step 3 (clean tree first, checks after the switch). | Open |
| RV-9 | rollback.md steps 2, 4, 5 against `stages/migration/rollback.md` | Minor | Steps 1, 3 (new branch from the tag, owner runs it) and 4 (pushed work is not reset; new branch or `git revert`; owner pushes and handles the PR) match the stage guide, and "what would be lost" covers work after the tag, the JDK, Maven, `~/.m2`, ignored build output and the untracked workflow files, and says the PoC edit stays in the working tree. Gaps: (a) step 2 checks only `HEAD` against the tag; also check `git status --porcelain` shows no `backend/pom.xml`. (b) The "never force-push, never delete a branch or tag, never rewrite history" rule from the stage guide is not stated. (c) Step 5 does not say the human chooses between `state rework --to <stage>` (migration continues) and `state abandon` (it stops), and that `rework` changes state and no file. (d) "What would be lost" omits that the tag is local unless pushed (see RV-12). | reviewer-agent (design) | Fixed in `rollback.md` (a) to (d). | Open |
| RV-10 | "Not covered by this PoC" (poc.md step 3; check 6) | Minor | The list names the 4.0.10 step, REST hand checks, frontend, second JDK and row 29. Missing: the R-10 hand check (JSON field names, null handling, `startTime` and `endTime` text, assessment.md section 7) and the R-9 uncovered-endpoint list, by name; the `validation_commands` `-q` variant (the run used `-B` with totals); starting the application with a real server (only tests ran); and Maven or JDK versions other than 3.10.0 and 21.0.2. Also record the pre-change `git status --porcelain` (poc.md step 1 requires a clean tree; the file reports only the status after the run). | reviewer-agent (design) | Fixed: not-covered list extended; pre-change tree state recorded. | Open |
| RV-11 | Output and rollback commands (poc.md Output; check 6) | n/a | Passed. The Output items exist: `poc-result.md`, `rollback.md`, the tag. The commands in rollback.md match the stage guide (new branch from the tag, owner runs it; pushed work not reset), and the PoC edit staying in the working tree, with `git restore` as the owner's alternative, is stated in both files. | reviewer-agent (design) | No change needed (passed). | Open |
| RV-12 | rollback.md "The rollback point"; tag is local | Question | The tag lives only in the local clone unless pushed. If the owner wants the rollback point to survive loss of this clone, the owner must push it. Options: (A) keep it local, state so in rollback.md (recommended, the guide says agents never push); (B) the owner pushes the tag, and rollback.md says so. Effect: with A, losing the clone loses the tag, though the hash stays in rollback.md. Owner decides. | reviewer-agent (design) | Answered as Q-1 in this file, recommendation A (keep the tag local). Owner decides. | Open |

Counts: Blocker 0, Major 4 (RV-3, RV-4, RV-5, RV-8), Minor 4 (RV-6, RV-7, RV-9, RV-10), Question 1 (RV-12), n/a 3 (RV-1, RV-2, RV-11). No approval is set.
