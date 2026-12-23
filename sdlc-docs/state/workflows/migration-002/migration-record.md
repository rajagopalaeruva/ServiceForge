# migration-002 migration record (cutover stage)
Stage: cutover. Owner: orchestrator-agent. Written 2026-12-14. Nothing is merged into the base branch by this stage.

## Source and target
- Source: Spring Boot 3.2.5 on Java 21 (state of tag `migration-002-base`).
- Target: Spring Boot 4.0.10 (Spring Framework 7.0.11, Jackson 3.1.8, Tomcat 11.0.27, Hibernate Validator 9.0.3.Final, JUnit Jupiter 6.0.3, Mockito 5.20.0, Byte Buddy 1.17.8). Source for the versions: `transformation-notes.md` and `regression-evidence.md`.

## Branch and commits
| Item | Value |
|---|---|
| Branch | `demo/migration-boot4` (pushed; HEAD equals `git ls-remote origin demo/migration-boot4` = 16efc38 at cutover start) |
| Base branch of the PR | `demo/migration-java21` (not `origin/HEAD`) |
| Base (rollback) tag | `migration-002-base` = 4bb82436720bc296e5222184dfc22e42355800ba (local tag) |
| Content commit C | 577b4c5fbf5dac5cf78f46564c6efe14dac9f436 (`state.json` `delivery.commit`) |
| Record commit R1 | 9881874 |
| Record commit R2 | 16efc38 |
| Record commit R3 | the commit that adds this file (hash given after the commit; the tag `migration-002-done` goes on it) |
| Pull request | https://github.com/rajagopalaeruva/ServiceForge/pull/6, status `opened`, not merged |

## Parity verdict (from `regression-evidence.md`)
Parity shown with differences.
- Backend tests: baseline 286 / 0 / 0 / 0 (44.339 s); now 289 / 0 / 0 / 0, BUILD SUCCESS (56.121 s). The 3 extra tests pin F5-15.
- Rollback rehearsal (worktree of `migration-002-base`, JDK 21): 286 / 0 / 0 / 0, BUILD SUCCESS (54.319 s).
- Frontend build: completed (exit code not read). Frontend unchanged. No frontend tests are in `validation_commands`.
- No skipped or disabled tests.

## Known differences and risks
1. F5-15, accepted by the owner: valid JSON followed by trailing content (for example `POST /api/jobs` with a body plus ` xyz`) returned 201 on 3.2.5 and returns 400 `Malformed request body` on 4.0.10. Affects malformed clients only. Pinned by `Boot4TrailingContentBehaviourTest` (3 tests).
2. Not pinned by any test (assessment R-10): `startTime`/`endTime` text of `Job` and some field names of `GET /api/parts`, `POST /api/jobs/{id}/reservations`, `PATCH /api/jobs/{id}/status`. Covered by the 63-request hand check only (3.2.5 vs 4.0.10 identical apart from F5-15 and its knock-on id shifts).
3. The JEP 451 dynamic agent warning is unchanged (Byte Buddy 1.14.13 to 1.17.8). Accepted in block 1.
4. No `spring-boot-properties-migrator` was used (owner decision: accept the gap, 3 keys).
5. Timing is single samples with about 10 s run-to-run variation.
6. Open: RV-8 (ADR addendum question) was answered by note only, with no ADR edit.
7. `rollback.md` section "State now" still describes the state during the PoC (uncommitted `pom.xml` edit). The commands in it remain valid. The tag is local only unless the owner pushes it.

## How to roll back
See `rollback.md` in this folder. The pushed branch is not reset: use a new branch from `migration-002-base` or `git revert` of the migration commits, run by the owner.

## Merge
Not done. The merge of PR 6 into `demo/migration-java21` stays with the owner.
