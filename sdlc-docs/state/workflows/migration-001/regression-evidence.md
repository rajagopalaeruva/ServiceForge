# Regression evidence: migration-001, Java 17 to 21
Stage: validation, owner: tester-agent. Run 2026-12-14, code state: `f7fac320a2e8213cdbefdb0c0f100e133aa5063b` (= tag `migration-001-base`) plus the uncommitted transformation changes (`AGENTS.md`, `README.md`, `backend/pom.xml`, `stack-conventions.md`). Nothing was committed, tagged or pushed by this stage. No product code was changed.

## Verdict: parity shown with differences
Backend: 286 tests run, 0 failures, 0 errors, 0 skipped on JDK 21.0.2 (baseline 286/0/0/0 on 17.0.2), 24 test classes in both. Frontend build: exit 0. Rollback rehearsal on the base tag with JDK 17.0.2: 286/0/0/0, exit 0. The differences are one new warning (JEP 451) and timing, listed below. None changes a result.

## Parity table
| Check | Baseline (JDK 17.0.2, base commit) | Now (JDK 21.0.2) | Verdict |
|---|---|---|---|
| Backend tests (`mvn -B test`, Maven totals line) | exit 0; 286 run, 0 failures, 0 errors, 0 skipped; 24 classes; 45.1 s | exit 0 (captured); 286 run, 0 failures, 0 errors, 0 skipped; 24 classes with a result line; Maven total time 37.057 s (wall 39.0 s) | Pass (286 = 286, nothing skipped) |
| Frontend build (`npm run build`, cwd `frontend`) | exit 0; 6.2 s | exit 0 (captured); wall 4.56 s (Angular reports `Time: 2098ms`); `main.js` 2.37 MB, initial total 2.48 MB | Pass |
| Frontend tests | none | none: `frontend/package.json` has no `test` script (only `build`, line 6) and `frontend/src` has 0 `*.spec.ts` files | Not applicable, nothing to compare |
| End-to-end flows | not required | not run: `targets/java-21.md` lists no end-to-end check (the Angular flows belong to `migration-003`) | Not applicable |
| Rollback rehearsal (`migration-001-base`, JDK 17.0.2, fresh `mvn -B test`) | 286 | exit 0 (captured); 286 run, 0 failures, 0 errors, 0 skipped; 24 classes; Maven total time 47.231 s (wall 50.1 s) | Pass (286 = baseline) |
| REST contract | contract tests inside the 286 | same tests pass; no source, test or config file changed | Pass (see "REST contract") |

Baseline source: `sdlc-docs/state/workflows/migration-001/assessment.md` line 40 (backend: 0 exit, 45.1 s, 286/0/0/0, 24 classes, fresh run on JDK 17.0.2) and line 41 (`frontend-build`, 0, 6.2 s). Line 42 records that the earlier 888 figure was wrong (stale surefire reports); success measures are at lines 49 to 52.

## Commands (exact)
Deviation from `project.yaml` `validation_commands`: backend-tests there is `["mvn","-q","-B","test"]`. I ran `mvn -B test` without `-q` so the Maven `Tests run:` totals line prints. Same working folder (`backend`). `frontend-build` is run exactly as listed (`npm run build`, cwd `frontend`). `discovery run-commands` was not used.

1. JDK 21 shell (Run 1), before each build: 
   `$env:JAVA_HOME = "$env:USERPROFILE\.jdks\openjdk-21.0.2"; $env:Path = "$env:JAVA_HOME\bin;$env:Path"; mvn -v`
   Output: `Apache Maven 3.10.0 (c43a36b8d67be7e0805a411bc0898af1a51f5472)`, `Java version: 21.0.2, vendor: Oracle Corporation`.
2. Forced recompile (F5-8): the 62 files under `backend/target/classes` and `backend/target/test-classes` (git-ignored) were removed file by file (`Get-ChildItem ... -Recurse -File | Remove-Item -Force`; a recursive folder delete was not tried; no `mvn clean`). Count before 62, after 0.
3. Backend, in `backend`, output to `%TEMP%\mig001-be21.txt`, run detached, exit code appended with `"EXIT=$LASTEXITCODE" | Add-Content`: `mvn -B test`.
   Log lines: `Changes detected - recompiling the module! :source`, `Compiling 24 source files with javac [debug release 21] to target\classes`, `Compiling 25 source files with javac [debug release 21] to target\test-classes`. Totals: `Tests run: 286, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Total time: 37.057 s`, `EXIT=0`. The 24 per-class lines were counted in the log; no file under `target/surefire-reports` was read or summed.
4. `javap -v backend/target/classes/com/serviceforge/ServiceForgeApplication.class` (JDK 21): `major version: 65`.
5. Frontend, in `frontend`, same capture method: `npm run build`; `EXIT=0`, wall 4.56 s.
6. Rollback rehearsal, run after Run 1 had finished (the two runs did not overlap, because `Feature2RestartHttpTest` binds 8080):
   - `git worktree add --detach %TEMP%\mig001-rollback-wt migration-001-base` (outside the repo folder). Worktree HEAD `f7fac320a2e8213cdbefdb0c0f100e133aa5063b`; `backend/pom.xml:21` `<java.version>17</java.version>`; `backend/target` absent before the run.
   - Separate shell: `$env:JAVA_HOME = "$env:USERPROFILE\.jdks\openjdk-17.0.2"; $env:Path = "$env:JAVA_HOME\bin;$env:Path"; mvn -v` gave `Java version: 17.0.2, vendor: Oracle Corporation`.
   - In `<worktree>\backend`: `mvn -B test`. Log: `Compiling 24 source files with javac [debug release 17]`, `Compiling 25 source files with javac [debug release 17]`, `Tests run: 286, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Total time: 47.231 s`, `EXIT=0`.
   - `git worktree remove <folder>` worked without `--force`. `git worktree list` afterwards shows only the main folder (`f7fac32 [demo/migration-java21]`); the worktree folder no longer exists.
7. Tracked files unchanged by my runs: `git status --porcelain` before and after Run 1 and again after the rehearsal is identical:
   ```
    M AGENTS.md
    M README.md
    M backend/pom.xml
    M sdlc-docs/knowledge/development/stack-conventions.md
   ?? sdlc-docs/state/workflows/migration-001/
   ```
   `git diff --stat`: 4 files changed, 4 insertions, 4 deletions (the same four transformation files; one line each). `backend/target/` is git-ignored (`!!`).

## REST contract
The contract evidence is the REST tests inside the 286. Test classes that assert HTTP status (`status().is...`) or JSON fields/`ApiError` message (`jsonPath`), found by grep in `backend/src/test`: `Feature2PartsHttpPart1Test` (131 status/jsonPath hits), `PartsReservationAtomicityHttpTest` (26), `JobTimeRangeRegressionTest` (18), `ValidationErrorContractRegressionTest` (18), `Feature3CompatibilityHttpTest` (12), `ApiExceptionHandlerNotFoundConflictTest` (10), `BookingOverlapRegressionTest` (9), `ReserveRequestTest` (9), `Adr017JacksonPremiseTest` (8). `ApiError` or `$.message` is referenced in those plus `Feature3HttpSupport`, `Feature3StatusChangeStateHttpTest`, `Feature3StatusChangeValidationHttpTest` and `WrongContentTypeIsKnownGapTest`. All passed. `git diff --stat` shows no file under `backend/src` or any config file changed; the only backend change is `pom.xml:21`.

## Differences in behaviour found
1. **JEP 451 warning (new on 21).** The 21 test log contains `WARNING: A Java agent has been loaded dynamically (...byte-buddy-agent-1.14.13.jar)` and `WARNING: Dynamic loading of agents will be disallowed by default in a future release`. Found by searching the log for `Java agent has been loaded|Dynamic loading`. The JDK 17 rehearsal log has neither line. Cause (from the PoC): Mockito 5.7.0 / Byte Buddy 1.14.13 inline mocking. No test result changed. Acceptance is the human's (success measure 5).
2. **CDS warning is not a Java 21 difference.** `OpenJDK 64-Bit Server VM warning: Sharing is only supported for boot loader classes because bootstrap classpath has been appended` appears in both the 21 log and the 17 rehearsal log. The PoC attributed it to the agent load; the 17 log shows it also appears without that warning, so that attribution is not right.
3. **Timing.** Maven total time: baseline 45.1 s (17), now 37.057 s (21), rehearsal 47.231 s (17, fresh worktree). Earlier 21 runs: PoC 55.3 s, transformation 47.95 s. Found by reading `Total time` in each log. One sample each on a shared machine with other Java processes running (three `java` processes were present during Run 1); no performance difference is claimed.
4. **Stale compiled classes.** After the `java.version` change the compiler plugin does not recompile by itself (F5-8, PoC run 1: classes stayed major 61). I deleted the compiled files first; the log then shows `release 21` and `javap` shows major 65.
5. Frontend build: 4.56 s wall against 6.2 s baseline; same exit, same artefact names. Timing only.

## Not covered
- Port 8080: I started nothing on 8080. `Feature2RestartHttpTest` binds 8080 by its own code (known F1-7, exempt in the run plan) in each backend run. I did not check that 8080 was free before the runs, so whether the owner's server was running is unknown. A listener check after all runs showed no listener on 8080 (that holds for that moment only). The application was not started as a server on JDK 21 on another port (success measure 5, first half); the Spring context tests that start Tomcat on random ports passed.
- Frontend tests and end-to-end flows: none exist or none are required (see table).
- Contract parity beyond what the 286 tests assert (for example responses from endpoints no test calls; no live request/response comparison between 17 and 21 was made).
- Flakiness of timing-sensitive tests (NFR-3, F-0158): one run per JDK gives no information.
- Compiler warnings: I searched the log for the totals, `BUILD`, `javac` and the warning lines above, not every compile line.
- Rollback rehearsal covered the backend only (JDK 17, no `npm` in the worktree). The frontend baseline comes from `assessment.md`.
- Runs were checked by reading the output file more than the "three checks per run" limit set in the brief (about five reads for each of the two backend runs, no loops and no sleeps); one blocking wait call I tried was interrupted by the shell and returned nothing.

## Problems with the guide
- `validation.md` step 2 says to use the same argument lists as `project.yaml`, which has `-q`; with `-q` the Maven totals line does not print, and the assessment says to count from that line. The guide and `project.yaml` conflict; I removed `-q` and said so.
- `targets/java-21.md` does not mention the stale-classes problem (F5-8) or the need to delete compiled classes before the validation run.
- The same file's "Parity checks" has no rule for the JEP 451 warning or for what counts as a difference in timing.
- `validation.md` step 2 requires "duration" but gives no way to compare runs on a machine with other load.
