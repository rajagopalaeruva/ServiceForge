<!-- discovery: discovery-001 -->
# Build instructions

Commit read: b640c4983bc7a080f54db18f1e83fb267d0aa1a6 (product code identical to 08c07df) for the build files described; the validation results are from 60f38fe [F-0220]; file counts are from 79d4ec08 [F-0207]. Facts are cited as [F-nnnn]; the ledger is `sdlc-docs/knowledge/discovery/facts.jsonl`.

## What the repository gives you

The backend is a Maven project: Java 17, Spring Boot parent 3.2.5, three dependencies [F-0009]. Its one build plugin is `spring-boot-maven-plugin` [F-0133]. The frontend is an npm project with Angular 17 and scripts `start` (`ng serve`) and `build` (`ng build`) [F-0010, F-0037]. The repository has no CI definition, Dockerfile, compose file, Maven wrapper or `.nvmrc` [F-0134].

## Prerequisites

| Tool | Requirement | Source |
|---|---|---|
| JDK | 17 | [F-0009] |
| Maven | A Maven installation is needed, because the repository has no wrapper. Version Unknown | [F-0134], [F-0164] |
| Node.js and npm | Needed to run the npm scripts. Version Unknown (no `engines` field, no `.nvmrc`) | [F-0045], [F-0164] |

## Backend (run from `backend/`)

The "rule form" commands and the port 8089 start are project rules from `sdlc-docs/knowledge/development/stack-conventions.md` [F-0135], [F-0137]. They are not in `pom.xml` or the README.

| Task | Command | Source |
|---|---|---|
| Run the tests (also the validated command) | `mvn -q -B test` | [F-0218]; earlier run [F-0140] |
| Run the tests, rule form | `mvn -B test` | [F-0135] |
| Start the server on port 8080 | `mvn spring-boot:run` | [F-0013], [F-0018] |
| Start on another port | `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=8089"` | [F-0137] |

Packaging: no command is documented. `mvn package` is expected to produce an executable jar `serviceforge-backend-0.1.0`, but this was not run [F-0160].

Do not run `mvn clean` while a dev server is running from `backend/target/classes` [F-0138].

## Frontend (run from `frontend/`)

| Task | Command | Source |
|---|---|---|
| Install | `npm install` (a lockfile, `package-lock.json`, is committed, so `npm ci` is also possible; no file mentions it) | [F-0013], [F-0163] |
| Dev server on port 4200 | `npm start` (runs `ng serve`) | [F-0013], [F-0037] |
| Build (the validated command) | `npm run build` (runs `ng build`) | [F-0219]; earlier run [F-0141] |

`ng build` writes to `dist/serviceforge-frontend` [F-0036]. The build script has no configuration flag, and development is the default configuration, so the validated build was a development build [F-0142].

## Configuration the build depends on

- The backend port is 8080, set in `application.properties` [F-0018].
- The frontend calls `http://localhost:8080/api`, written in its only environment file [F-0033]. A production build would still use this address [F-0162].
- The backend allows the browser origin `http://localhost:4200`, written in code [F-0017].

## Result of the validation commands

| Command | Directory | Result | Time |
|---|---|---|---|
| `mvn -q -B test` | `backend/` | exit 0 | 49.9 s [F-0218] |
| `npm run build` | `frontend/` | exit 0, initial bundle 2.48 MB | 8.7 s [F-0219] |

Both ran at commit 60f38fe on the orchestrator's machine, recorded 2026-12-13T16:14:51Z [F-0220]. The tool versions used are Unknown [F-0164].

## Not found

- CI pipeline, container image, Maven wrapper, Node version file [F-0134].
- Tool versions used in the validation run [F-0164].
- A packaging or release command [F-0160], [F-0165].
