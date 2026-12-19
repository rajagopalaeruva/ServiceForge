<!-- discovery: discovery-004 -->
# Test execution
Commit read: e38fa3757a51ace0d4140bd1720fafbbd1ad818c. No command was run in this refresh [F-0300]. Facts are cited as [F-nnnn].
## Commands
The rule forms (`mvn -B test`, `-Dtest=ClassName`, the port 8089 start) are project rules in `sdlc-docs/knowledge/development/stack-conventions.md`, not content of `pom.xml`, the README or `package.json` [F-0135][F-0136][F-0137]. The npm and Playwright commands come from `package.json` and `project.yaml` [F-0257][F-0322].
| Purpose | Directory | Command | Source |
|---|---|---|---|
| All backend tests | `backend/` | `mvn -B test` | [F-0135][F-0322] |
| One backend test class | `backend/` | `mvn -B test "-Dtest=ClassName"` | [F-0136] |
| All frontend tests | `frontend/` | `npm test` (`vitest run`); `project.yaml` uses `npx vitest run` | [F-0257][F-0322] |
| Frontend type check and build | `frontend/` | `npm run build` (`tsc --noEmit && vite build`) | [F-0259][F-0322] |
| End-to-end specs | `e2e/` | `npx playwright test` (not `npm test`, which is a failing placeholder) | [F-0322][F-0323] |
There is no CI that runs these commands [F-0134].
## Last recorded results
The latest recorded results are from the discovery run at commit 60f38fe on 2026-12-13 (an earlier run at 08c07df is replaced as the latest record [F-0140][F-0141]), results in `sdlc-docs/knowledge/discovery/validation-commands.json` [F-0220]. They cover `mvn -q -B test` (exit 0, 49.9 s) and `npm run build` for the earlier frontend (exit 0, 8.7 s) [F-0218][F-0219]. The output tail has no test summary, so the number of tests and their outcomes are Unknown [F-0221]. No result exists for `frontend-unit-tests` or `e2e-playwright`, and none for this commit [F-0322][F-0300].
## Running safely
- Never use port 8080 for live checks; start the backend on a free port with `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=<port>"`, wait for `GET /api/technicians` to answer, then stop the process and confirm the port is closed [F-0139][F-0137].
- Do not run `mvn clean` while a dev server runs from `backend/target/classes` [F-0138].
- The backend tests that start a server pick a random port (`server.port=0` or `RANDOM_PORT`), so they do not clash with a server on 8080 [F-0151][F-0152].
- The e2e run uses ports 18080 and 4200, needs the backend jar built first, does not reuse a running server, and its restart helper and global teardown work only on Windows (`NO_RESTART=1` skips only the restart) [F-0238][F-0324][F-0320]. A Vite dev server already on 4200 blocks it (`--strictPort`) [F-0257][F-0238].
- The backend suite includes concurrency tests and a timed test (95th percentile under 500 ms), so a heavily loaded machine can slow it or make the timed test fail [F-0150][F-0154][F-0158].
## Unknown
- Number of test cases and per-test outcomes, backend and frontend, at this commit [F-0300][F-0143][F-0221].
- Coverage [F-0303].
- Maven, JDK, Node and npm versions used [F-0304].
