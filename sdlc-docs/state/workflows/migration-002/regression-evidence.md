# migration-002 regression evidence (validation stage)

Stage: validation. Owner: tester-agent. Run on 2026-12-14, branch `demo/migration-boot4`, JDK 21.0.2 (`mvn -v`: Apache Maven 3.10.0, Java 21.0.2 Oracle, Windows 11). Working tree uncommitted (commit is the next stage). No product code, ADR or framework file was edited. Test counts are from the Maven totals line, not from `surefire-reports`. Test command: `mvn -B test "-Dserver.port=0"` in `backend` (the `validation_commands` entry `backend-tests` is `mvn -q -B test`; I dropped `-q` because it hides the totals line, and added `-Dserver.port=0` as instructed). Output files: `$env:TEMP\m2-now.txt`, `m2-base.txt`, `fe.txt`.

## Parity table

| Check | Baseline (base tag `migration-002-base`) | Now (Boot 4.0.10, working tree) | Verdict |
|---|---|---|---|
| Backend tests | 286 / 0 / 0 / 0, BUILD SUCCESS, 44.339 s (`assessment.md` section 5) | 289 / 0 / 0 / 0, BUILD SUCCESS, 56.121 s | Pass (289 >= 286) |
| Frontend build (`npm run build` in `frontend`) | exit 0, 5.79 s (`assessment.md`) | Build completed, main.js 2.37 MB, `Time: 2080ms` reported by `ng build`. Exit code not measured (see Not done) | Pass on output, exit code not read |
| Frontend tests | not listed in `validation_commands`; none run | not listed; none run | Not applicable |
| Rollback rehearsal (fresh worktree of tag, JDK 21) | 286 / 0 / 0 / 0 | 286 / 0 / 0 / 0, BUILD SUCCESS, 54.319 s | Pass (equals baseline) |
| Skip list | none | no `@Disabled`, `@Ignore`, `skipTests`, `<skip>` or surefire `excludes` in `backend/src` or `backend/pom.xml` (grep, no match); diff of `backend` has no added line matching `Disabled|skip`. Totals show Skipped: 0 | Pass |
| REST contract checks | see next section | see next section | Pass with one accepted difference (F5-15) |

Exit codes: Maven `BUILD SUCCESS` was printed in both Maven runs (which means Maven exited 0), but my `Start-Process` exit-code capture did not return output in this shell, so I did not read the numeric exit code for any of the three runs. The ExitCode values are not claimed.

The frontend is unchanged by this migration (`git status` lists no path under `frontend/`). The build was run as a parity check only, with the `validation_commands` entry `npm run build` (`ng build`, Angular 17). The `ng build` output printed `Time: 2080ms`. The baseline 5.79 s is a wall time of the whole command; the two are not the same measure and I did not measure my own wall time.

## Rollback rehearsal

- `git worktree add $env:TEMP\sf-base-wt migration-002-base` (outside the repo). `git -C` HEAD there: `4bb8243` (detached), which is the tag `4bb82436720bc296e5222184dfc22e42355800ba` (abbreviated hash printed by `git worktree list`; the full hash was not printed by me, the short hash matches).
- `mvn -B test "-Dserver.port=0"` in `<worktree>\backend` on JDK 21, no carried `target` (new worktree has no `target`): `Tests run: 286, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Total time: 54.319 s`. Same as baseline.
- `git worktree remove --force` (forced because the build left untracked `target`). `git worktree list` afterwards shows only the main tree at `4bb8243 [demo/migration-boot4]`; the temp folder no longer exists. The working branch was never switched.

## REST contract

Existing tests that pin it (named in `transformation-notes.md`, "REST contract check"; all pass in the 289 run):
- `Feature2RegressionHttpTest` (job list, POST 201, technician fields, `ApiError` field set, 404 and 409 bodies)
- `Feature3CompatibilityHttpTest` (`F3_NFR_4_featureOneBookingAndListingKeepStatusCodesAndFieldNames`)
- `Feature2PartsHttpPart1Test` (`partId`, `quantity`, parts order)
- `ValidationErrorContractRegressionTest`, `PatchStatusErrorOrderTest`, `WrongContentTypeIsKnownGapTest`, `JobTimeRangeRegressionTest`, `ApiExceptionHandlerNotFoundConflictTest`, `Adr005JacksonPremiseTest`, `Adr017JacksonPremiseTest`, `ReserveRequestTest`, `Feature3StatusChange*HttpTest`, `PartsReservationAtomicityHttpTest`

I did not re-read these test bodies. I confirm that the full suite passes; I take the list of which tests cover which contract from `transformation-notes.md`.

Not pinned by any test (assessment R-10): `startTime`/`endTime` text of `Job`, and the field names of `GET /api/parts`, `POST /api/jobs/{id}/reservations`, `PATCH /api/jobs/{id}/status`. These are covered only by the hand check.

Hand check files (`sdlc-docs/state/workflows/migration-002/`): `hand-check-requests.ps1` (the request script), `hand-check-boot-3.2.5.txt` (baseline run, 453 lines), `hand-check-boot-4.0.10.txt` (453 lines; 63 request blocks). I did not re-run the hand check (it needs a running server; not part of the brief). I compared the two files with `Compare-Object`. The only differences are:
- `X03` and `X04` (`POST /api/jobs`, valid JSON followed by trailing text / a second object) and `X18` (`POST /api/jobs/2/reservations`, trailing text): 3.2.5 returns `201`, 4.0.10 returns `400 {"message":"Malformed request body"}`.
- Knock-on differences in job IDs and dates of later created jobs (ids 7 to 10 shift because X03/X04 no longer create jobs, and the `startTime`/`endTime` of those later bodies differ because of the shifted ids), and one missing `{"jobId":2,"reserved":[...]}` reservation response. These follow from the three differences above; I did not trace each one to its request.

Everything else in the two files is identical (status lines, `Content-Type`, field names, `LocalDateTime` text `2032-06-01T09:00:00`, `ApiError` bodies).

### Accepted difference F5-15

Trailing content after a valid JSON value: 201 on Boot 3.2.5, 400 `Malformed request body` on 4.0.10. Owner decision 2026-12-14, recorded by the assistant on the owner's instruction (Rajagopal Aeruva), per `transformation-notes.md`; not fixed. Pinned by 3 tests in `Boot4TrailingContentBehaviourTest` (new file), which passed in the 289 run:
- `F5_15_boot4_trailingTextAfterJobJsonReturns400MalformedRequestBody`
- `F5_15_boot4_secondObjectAfterJobJsonReturns400MalformedRequestBody`
- `F5_15_boot4_trailingTextAfterReservationJsonReturns400MalformedRequestBody`

## Warnings

In the 4.0.10 run (`m2-now.txt`), read from output:
- `WARNING: A Java agent has been loaded dynamically (...byte-buddy-agent-1.17.8.jar)` plus the three follow-on JEP 451 lines.
- `Mockito is currently self-attaching to enable the inline-mock-maker...`
- JVM notice `Sharing is only supported for boot loader classes because bootstrap classpath has been appended`.
- `WARN ... DefaultHandlerExceptionResolver: Resolved HttpMediaTypeNotSupportedException` (2 lines; expected by `WrongContentTypeIsKnownGapTest`-style tests, not a build warning).
Versions: Byte Buddy 1.17.8 (baseline 1.14.13), Mockito 5.20.0 per `transformation-notes.md` (baseline 5.7.0; I did not re-measure Mockito, I only read Byte Buddy from this log). The JEP 451 warning is not gone; it is recorded again (as the assessment acceptance criterion 5 allows) and was accepted by the owner in block 1. No `[WARNING]` compiler line was looked for by me beyond this grep.

## Differences found

| # | Difference | How found |
|---|---|---|
| 1 | F5-15: trailing content after JSON, 201 -> 400 | `Compare-Object` of the two hand-check files; test `Boot4TrailingContentBehaviourTest` |
| 2 | Test count 289 vs 286: the 3 F5-15 tests were added; no existing test was added, removed or disabled | Maven totals line; `transformation-notes.md` ("No test was deleted, disabled or had an expected value changed"; I did not verify that sentence by test-by-test diff) |
| 3 | Timing: 56.121 s now vs 44.339 s baseline (the rehearsal of the base tag on this machine and day took 54.319 s; transformation-notes recorded 46.474 s for the same 289 run). Run-to-run variation on this machine is about 10 s, so the timing difference is not attributed to the migration | three measured Maven totals lines |
| 4 | Dependency versions, base -> now: Boot 3.2.5 -> 4.0.10; Spring Framework 6.1 -> 7.0.11; Jackson databind 2.x -> 3.1.8 (package `tools.jackson`; `jackson-annotations` stays 2.21); Tomcat 10.1.20 -> 11.0.27; Hibernate Validator -> 9.0.3.Final; JUnit Jupiter 5.10.2 -> 6.0.3; Mockito 5.7.0 -> 5.20.0; Byte Buddy 1.14.13 -> 1.17.8 | `transformation-notes.md` (jar and log reads) and `assessment.md`; only Byte Buddy was re-read by me in this run |
| 5 | Source changes forced by the upgrade: `pom.xml`, `StrictIntegerDeserializer`, `ReservationLineRequest` (main); Jackson 3 and `@AutoConfigureMockMvc` imports in test files; `JsonMappingException` -> `DatabindException`; `MappingJackson2HttpMessageConverter` -> `JacksonJsonHttpMessageConverter` | `git status` (2 main and 17 test files modified plus 1 new test file, plus `pom.xml`), `transformation-notes.md` changes 1 to 12 |

## Review rows still open

- RV-8: whether ADR-005 and ADR-017 get an addendum for the renamed exception and converter classes (RV-8b) is an owner question; the reword of "original assertions" to "unchanged expected values" is a notes edit (not mine). Open.
- RV-9: the frontend build is carried to this stage. It has now been run (above), so the row can move to resolved once the owner accepts that the exit code was read from output rather than measured. Status change belongs to the owner or the stage that owns the row.
- RV-11: `compatibility-report.md` still reads "Status: Draft (no approval recorded)", and rows resolved in transformation (for example 5, 11, 14, 15, 16, 24, 25) still read Unknown. Status and these rows should be updated by the owner of that file; I did not edit it. Also noted by me: row 9 (Jackson default behaviour) should record F5-15 as the observed difference.

## Verdict: parity shown with differences

Count 289 >= 286, no skips (Skipped: 0, no skip markers found), rollback rehearsal reproduces 286/0/0/0 on the base tag, frontend build completes, the existing REST contract tests pass, and the hand check shows one behaviour difference (F5-15) that the owner accepted and a test pins.

## Not done

- Numeric exit codes of the three runs (Maven twice, `npm run build` once) were not read; `BUILD SUCCESS` and the `ng build` completion output are the evidence.
- The hand check was not re-run; the two stored files were compared.
- Frontend tests were not run (not in `validation_commands`; the frontend has no test runner in the pipeline).
- No guard refusals occurred.
