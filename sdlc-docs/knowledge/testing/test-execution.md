<!-- discovery: discovery-001 -->
# Test execution

Commit read: b640c4983bc7a080f54db18f1e83fb267d0aa1a6 (product code identical to 08c07df) for the test files described; the validation results are from 60f38fe [F-0220]; the test-file count is from 79d4ec08 [F-0207]. Facts are cited as [F-nnnn].

## Commands

The validated form comes from the validation run. The rule forms (`mvn -B test`, `-Dtest=ClassName`, the port 8089 start) are project rules in `sdlc-docs/knowledge/development/stack-conventions.md`, not content of `pom.xml`, the README or `package.json`.

| Purpose | Directory | Command | Source |
|---|---|---|---|
| All backend tests (validated form) | `backend/` | `mvn -q -B test` | [F-0218]; earlier run [F-0140] |
| All backend tests (rule form) | `backend/` | `mvn -B test` | [F-0135] |
| One backend test class | `backend/` | `mvn -B test "-Dtest=ClassName"` | [F-0136] |
| Frontend compile check (there are no frontend tests) | `frontend/` | `npm run build` | [F-0219], [F-0148]; earlier run [F-0141] |

There is no frontend test command [F-0037], [F-0146], [F-0147]. There is no CI that runs these commands [F-0134].

## Last recorded results

Run by the orchestrator at commit 60f38fe on 2026-12-13 (recorded at 16:14:51Z); results in `sdlc-docs/knowledge/discovery/validation-commands.json` [F-0220]:

| Command | Exit code | Time | Notes |
|---|---|---|---|
| `mvn -q -B test` (`backend/`) | 0 | 49.9 s | The recorded output tail has no test summary, so the number of tests run and their outcomes are Unknown [F-0218], [F-0221]. |
| `npm run build` (`frontend/`) | 0 | 8.7 s | 2.48 MB initial bundle; no warning or error lines in the recorded tail [F-0219], [F-0222]. Development build, as `ng build` defaults to development [F-0142]. |

The exit code is 0. The number of tests run and their individual outcomes are Unknown [F-0221]. The earlier run at 08c07df (45.0 s and 5.5 s) is replaced as the latest record [F-0140], [F-0141].

## Running safely

- Never use port 8080 for live checks; start the backend on a free port with `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=<port>"`, wait for `GET /api/technicians` to answer, then stop the process and confirm the port is closed [F-0139], [F-0137].
- Do not run `mvn clean` while a dev server runs from `backend/target/classes` [F-0138].
- The tests that start a server pick a random port (`server.port=0` or `RANDOM_PORT`), so they do not clash with a server on 8080 [F-0151], [F-0152].
- The suite includes concurrency tests and a timed test (95th percentile under 500 ms), so a heavily loaded machine can slow it or make the timed test fail [F-0150], [F-0154], [F-0158].
- Several tests start a fresh Spring context per test method [F-0150], [F-0151]. The 49.9 s is the whole `mvn -q -B test` run, including Maven start-up and compilation [F-0218]. What takes the time is Unknown.

## Unknown

- Number of test cases, and per-test outcomes, in the validation run [F-0143], [F-0221]. The scan counts 25 test files at 79d4ec08 [F-0007]. The run was at 60f38fe; `git diff 79d4ec0 60f38fe` on `backend/src/test` and `frontend/src` is empty (reported by the orchestrator), so the test tree at the run commit equals the counted tree.
- Coverage [F-0159].
- Maven, JDK, Node and npm versions used [F-0164].
