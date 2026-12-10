<!-- discovery: discovery-001 -->
# Test execution

Commit read: b640c4983bc7a080f54db18f1e83fb267d0aa1a6 (product code identical to 08c07df). Facts are cited as [F-nnnn].

## Commands

The validated form comes from the validation run. The rule forms (`mvn -B test`, `-Dtest=ClassName`, the port 8089 start) are project rules in `sdlc-docs/knowledge/development/stack-conventions.md`, not content of `pom.xml`, the README or `package.json`.

| Purpose | Directory | Command | Source |
|---|---|---|---|
| All backend tests (validated form) | `backend/` | `mvn -q -B test` | [F-0140] |
| All backend tests (rule form) | `backend/` | `mvn -B test` | [F-0135] |
| One backend test class | `backend/` | `mvn -B test "-Dtest=ClassName"` | [F-0136] |
| Frontend compile check (there are no frontend tests) | `frontend/` | `npm run build` | [F-0141], [F-0148] |

There is no frontend test command [F-0037], [F-0146], [F-0147]. There is no CI that runs these commands [F-0134].

## Last recorded results

Run by the orchestrator at commit 08c07df, results in `sdlc-docs/knowledge/discovery/validation-commands.json`:

| Command | Exit code | Time | Notes |
|---|---|---|---|
| `mvn -q -B test` (`backend/`) | 0 | 45.0 s | The recorded output tail has no test summary, so the number of tests run and their outcomes are Unknown [F-0140], [F-0143]. |
| `npm run build` (`frontend/`) | 0 | 5.5 s | Development build, 2.48 MB initial bundle, no warning or error lines in the tail [F-0141], [F-0142]. |

The exit code is 0. The number of tests run and their individual outcomes are Unknown [F-0143].

## Running safely

- Never use port 8080 for live checks; start the backend on a free port with `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=<port>"`, wait for `GET /api/technicians` to answer, then stop the process and confirm the port is closed [F-0139], [F-0137].
- Do not run `mvn clean` while a dev server runs from `backend/target/classes` [F-0138].
- The tests that start a server pick a random port (`server.port=0` or `RANDOM_PORT`), so they do not clash with a server on 8080 [F-0151], [F-0152].
- The suite includes concurrency tests and a timed test (95th percentile under 500 ms), so a heavily loaded machine can slow it or make the timed test fail [F-0150], [F-0154], [F-0158].
- Several tests start a fresh Spring context per test method [F-0150], [F-0151]. The 45.0 s is the whole `mvn -q -B test` run, including Maven start-up and compilation [F-0140]. What takes the time is Unknown.

## Unknown

- Number of test cases, and per-test outcomes, in the validation run [F-0143].
- Coverage [F-0159].
- Maven, JDK, Node and npm versions used [F-0164].
