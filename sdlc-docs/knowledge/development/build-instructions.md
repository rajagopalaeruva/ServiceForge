<!-- discovery: discovery-003 -->
# Build instructions

Repository ServiceForge, branch final/discovery-003, commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Facts are cited as [F-nnnn]; the ledger is `sdlc-docs/knowledge/discovery/facts.jsonl`. This replaces the earlier version, which described Java 17, Spring Boot 3.2.5 and Angular.

## What the repository gives you

The backend is a Maven project: Java 21, parent spring-boot-starter-parent 4.0.10, four dependencies [F-0009], [F-0237]. Its one build plugin is `spring-boot-maven-plugin` [F-0236]. The frontend is an npm ES-module project with React ^19.3.1, Vite ^8.4.2, TypeScript ^7.0.2 and Vitest ^5.1.2 [F-0241]. A third npm project, `e2e/`, holds Playwright tests and declares only `@playwright/test` ^1.66.0 [F-0275]. No CI definition, Dockerfile or infrastructure file was found [F-0336].

## Prerequisites

| Tool | Requirement | Source |
|---|---|---|
| JDK | 21 (`java.version` in the pom) | [F-0009] |
| Maven | Needed; the repository has no Maven wrapper. Version Unknown | [F-0134], [F-0271] |
| Node.js and npm | Needed to run the npm scripts. Version Unknown (no `engines` field, no `.nvmrc`) | [F-0271] |
| Browsers for Playwright | Not stated in the files read. Unknown | [F-0275] |

## Backend (run from `backend/`)

| Task | Command | Source |
|---|---|---|
| Run all tests | `mvn -B test` (ran: exit 0, 352 tests, 0 failures) | [F-0135], [F-0330] |
| Run one test class | `mvn -B test "-Dtest=ClassName"` | [F-0136] |
| Start the server on port 8080 | `mvn spring-boot:run` | [F-0233] |
| Start on another port | `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=8089"` | [F-0137] |
| Package | No command is documented. `mvn package` is expected to give `target/serviceforge-backend-0.1.0.jar`; this was not run by discovery | [F-0278] |

The test, single-class and port-8089 commands are project rules in `sdlc-docs/knowledge/development/stack-conventions.md` [F-0135], [F-0137], not content of `pom.xml` or the README. Do not run `mvn clean` while a dev server is running from `backend/target/classes` [F-0138].

## Frontend (run from `frontend/`)

| Task | Command | Source |
|---|---|---|
| Install | `npm install`; a lockfile `package-lock.json` is committed, so `npm ci` is also possible, but no file mentions it | [F-0233], [F-0163] |
| Dev server on port 4200 | `npm run dev` (runs `vite --port 4200 --strictPort`) | [F-0233], [F-0239] |
| Build | `npm run build` (runs `tsc --noEmit && vite build`; ran: exit 0, 1.9 s, 29 modules) | [F-0239], [F-0331] |
| Unit tests | `npm test` (runs `vitest run`); `npx vitest run` ran: exit 0, 46 tests | [F-0239], [F-0332] |

There is no `start` script [F-0239]. Vitest uses the jsdom environment and the setup file `src/setupTests.ts` [F-0240].

## End-to-end tests (run from `e2e/`)

`npx playwright test` runs the suite (ran: exit 0, 14 passed). The config starts the backend jar on port 18080 and the frontend dev server itself, with `VITE_API_BASE_URL=http://localhost:18080/api`; the jar must already exist at `backend/target/serviceforge-backend-0.1.0.jar` or at the path in `BACKEND_JAR` [F-0273], [F-0335], [F-0333]. The `test` script in `e2e/package.json` is only npm's placeholder [F-0275]. The suite is written for Windows and PowerShell [F-0274]. How the jar is built for this run is not documented [F-0278].

## Configuration the build depends on

- The backend port is 8080 [F-0263].
- The frontend calls `http://localhost:8080/api` unless `VITE_API_BASE_URL` is set [F-0246].
- The backend allows the browser origin `http://localhost:4200`, written in code; the property `serviceforge.cors.allowed-origin` is not read, so serving the frontend from another origin needs a Java edit [F-0265].

## Result of the validation commands

| Command | Directory | Result | Time |
|---|---|---|---|
| `mvn -B test` | `backend/` | exit 0, 352 tests, no failures, errors or skips [F-0330] | 47.2 s |
| `npm run build` | `frontend/` | exit 0, js 229.14 kB (71.54 kB gzip) [F-0331] | 1.9 s |
| `npx vitest run` | `frontend/` | exit 0, 7 files, 46 tests [F-0332] | 9.2 s |
| `npx playwright test` | `e2e/` | exit 0, 14 passed [F-0333] | 45.3 s |

All four ran at this commit, recorded at 2026-12-18T14:46:51Z, in `sdlc-docs/state/workflows/discovery-003/commands.json` [F-0343]. The results file records no tool versions [F-0343].

## Not found

- CI pipeline, container image, Maven wrapper, Node version file [F-0134], [F-0336].
- Tool versions used in the run [F-0271], [F-0343].
- A packaging or release command [F-0278].
