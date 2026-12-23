# Migration record: migration-001 (java-21)

Stage: cutover. Owner: orchestrator-agent. Workflow type `migration` 0.3.0.

**Nothing was merged.** The pull request is open and not merged. `framework/loop1-flow1` and `main` are unchanged by this migration. The merge stays with the human.

## Change
- Source: Java 17 (JDK 17.0.2). Target: Java 21 (JDK 21.0.2).
- The only code change is `backend/pom.xml` line 21, `java.version` 17 to 21. Three documentation lines were updated: `AGENTS.md:5`, `README.md:9`, `sdlc-docs/knowledge/development/stack-conventions.md:4`.
- No file under `backend/src` or any config file changed.

## Branch and commits
| Item | Value |
|---|---|
| Branch | `demo/migration-java21` (cut from `fw-run7`, `f7fac32`) |
| Base for the pull request | `framework/loop1-flow1` |
| Content commit C | `4e8ac499643976d4fdabfb56f35cc18d0e6c70d1` |
| Record commit R1 | `4fd8691638399a9bd5734caaebc84703624a69ff` |
| Record commit R2 | `c4d6adb02b91d7275ada74b098c9b718c101e854` (pushed; `ls-remote` equals `HEAD`) |
| Record commit R3 | this record and the cutover audit and metrics entries; hash known after the commit |
| Pull request | https://github.com/rajagopalaeruva/ServiceForge/pull/5, status opened, not merged |
| Rollback tag | `migration-001-base` = `f7fac320a2e8213cdbefdb0c0f100e133aa5063b` (checked with `git rev-parse`) |
| Cutover tag | `migration-001-done`, to be run by the owner on the pushed R3 commit |

## Parity verdict
`parity shown with differences` (source: `regression-evidence.md`).
| Check | JDK 17 baseline | JDK 21 now |
|---|---|---|
| Backend tests (`mvn -B test`, Maven totals line) | 286 run, 0 failures, 0 errors, 0 skipped | 286 run, 0 failures, 0 errors, 0 skipped |
| Frontend build | exit 0 | exit 0 |
| Rollback rehearsal (worktree of `migration-001-base`, JDK 17) | not applicable | 286/0/0/0, exit 0, worktree removed |

## Known differences and risks
- JEP 451: on JDK 21 the test log shows a Byte Buddy agent warning (Mockito 5.7.0 with Byte Buddy 1.14.13 inline mocking). Dynamic agent loading will be disallowed by default in a future JDK. No test result changed. The owner accepted this warning on 2026-12-14 (recorded by the assistant on the owner's instruction, Rajagopal Aeruva). It is a risk for a later JDK upgrade.
- The CDS warning appears on both JDK 17 and 21, so it is not a Java 21 difference.
- Timings are single samples and are not a performance claim.
- Not shown: responses from endpoints no test calls, and a live request and response comparison between 17 and 21. The application was not run as a server on JDK 21.
- `sdlc-docs/knowledge/discovery/build-instructions.md` still says JDK 17. It is the stale `discovery-002` baseline, and the owner confirmed the deferral.

## How to roll back
See `rollback.md` in this folder. The point is the tag `migration-001-base`. Rollback is run only when the human orders it.
