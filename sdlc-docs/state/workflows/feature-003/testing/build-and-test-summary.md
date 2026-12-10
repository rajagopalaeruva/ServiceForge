# Build and test summary: feature-003 (job-status-change)

Stage: test. Owner: tester-agent. Code state: commit 81a1d1e plus the uncommitted working tree. Full evidence is in `spec.md` section 14.

## Commands run

| Where | Command | Result |
|---|---|---|
| `backend/` | `mvn -B test-compile` | BUILD SUCCESS (25 test files compiled) |
| `backend/` | `mvn -B test` | BUILD SUCCESS. Run 286, failures 0, errors 0, skipped 0 |
| repo root | `git diff --name-only --diff-filter=MDRT 81a1d1e -- backend/src/test` | Printed nothing: no existing test was modified, deleted, renamed or type-changed |
| repo root | `python ai-sdlc/scripts/pipeline.py traceability --feature 3 --waive EC-12` | IDs 45, with a tagged test 44, EC-12 WAIVED, TRACEABILITY OK |
| `backend/` | `mvn.cmd -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=8089"` plus requests | 13 requests, all as expected (spec section 14). Server stopped: yes |

## Tests added by the Tester (T-6)

`backend/src/test/java/com/serviceforge/controller/Feature3CompatibilityHttpTest.java` (3 tests, full Spring context, fresh context per method):
- `F3_AC_16_` reservation for a job created as COMPLETED gives 409 with an `ApiError`; stock and reservations unchanged.
- `F3_AC_16_` the same for a job created as CANCELLED.
- `F3_NFR_4_` Feature 1 `POST /api/jobs` (201, 409, 400) and `GET /api/technicians/{id}/jobs` (200, 404) keep status codes and JSON field names.

Existing tests that already cover the rejection and passed: `F2_AC_13` (`Feature2PartsHttpPart1Test`), `F2_EC_7` (`PartsReservationAtomicityHttpTest`), `F2U_AC_13` (`PartsReservationServiceTest`).

## Gaps and observations

- EC-12 is not tested, by the spec's decision (G-5). It is waived in traceability and needs the human's sign-off.
- Live check: an empty body with a form Content-Type, and a form body, both give 415 (known gap G-7, T-v3 observation). A 415 body is Spring's default, not an `ApiError`. The empty-body response body was not captured.
- Not run by the Tester: plan section 4 rows for T-v6 (RI-3, RI-4) and the T-8 item (g). They belong to the Reviewer.
- Frontend untouched, so no UI check and no `npm` step (G-3).
- Known gaps G-1, G-4, G-6 and G-7 are not built.

## Instruction files in the stage guide

`build-instructions.md`, `unit-test-instructions.md` and `integration-test-instructions.md` are skipped: the commands are in plan section 2.3 and `stack-conventions.md`. `performance-test-instructions.md` is skipped: no performance requirement exists.

## Recommendation

Every `Must` acceptance criterion and edge case passes except the waived EC-12. The Tester recommends the human approve the evidence and set the spec Status to `Verified`. The Tester has not set `Verified` or `Done`.
