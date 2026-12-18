<!-- discovery: discovery-003 -->
# Test execution

Repository ServiceForge, branch final/discovery-003, commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Facts are cited as [F-nnnn]. This replaces the earlier version, which listed only a backend run and an Angular build.

## Commands

| Purpose | Directory | Command | Source |
|---|---|---|---|
| All backend tests | `backend/` | `mvn -B test` | [F-0135], [F-0330] |
| One backend test class | `backend/` | `mvn -B test "-Dtest=ClassName"` | [F-0136] |
| Frontend type check and build | `frontend/` | `npm run build` | [F-0239], [F-0331] |
| Frontend unit tests | `frontend/` | `npm test` (runs `vitest run`) | [F-0239], [F-0332] |
| End-to-end tests | `e2e/` | `npx playwright test` | [F-0335], [F-0333] |

The backend forms are project rules in `stack-conventions.md` [F-0135], [F-0136]. There is no CI that runs these commands [F-0336].

## Last recorded results

Run by the orchestrator at commit 1434933c2f33, recorded at 2026-12-18T14:46:51Z, in `sdlc-docs/state/workflows/discovery-003/commands.json` [F-0343]:

| Command | Exit code | Time | Result |
|---|---|---|---|
| `mvn -B test` (`backend/`) | 0 | 47.2 s | 352 tests, 0 failures, 0 errors, 0 skipped; BUILD SUCCESS [F-0330] |
| `npm run build` (`frontend/`) | 0 | 1.9 s | 29 modules; no warning or error line in the tail [F-0331] |
| `npx vitest run` (`frontend/`) | 0 | 9.2 s | 7 files, 46 tests passed [F-0332] |
| `npx playwright test` (`e2e/`) | 0 | 45.3 s | 14 passed [F-0333] |

The 35 backend test files, 7 frontend test files and 5 e2e spec files are the scan and listing counts [F-0007], [F-0299], [F-0231]. The results file was not committed when this was written, so the facts citing it depend on the owner committing it.

## Running safely

- Never use port 8080 for live checks. Use a free port, wait for `GET /api/technicians` to answer, then stop the process and confirm the port is closed [F-0139], [F-0137].
- Do not run `mvn clean` while a dev server runs from `backend/target/classes` [F-0138].
- The e2e config sets its own ports: backend 18080, frontend 4200, with `reuseExistingServer` false, so port 4200 must be free when it starts [F-0273].
- The e2e suite is written for Windows and PowerShell [F-0274].

## Unknown

- Coverage: no coverage tool is configured and no report exists [F-0269], [F-0270].
- JDK, Maven, Node and npm versions used in the run [F-0271], [F-0343].
- The first six e2e test names and results: the recorded tail shows only tests 7 to 14 and the total of 14 [F-0333].
- How the backend jar for the e2e run was built [F-0278].
