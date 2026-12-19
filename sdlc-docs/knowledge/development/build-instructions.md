<!-- discovery: discovery-004 -->
# Build instructions
Commit read: e38fa3757a51ace0d4140bd1720fafbbd1ad818c, from the files only. No command was run in this refresh (`run-commands` is off), so nothing here is a validated result for this commit [F-0300]. Facts are cited as [F-nnnn]; the ledger is `sdlc-docs/knowledge/discovery/facts.jsonl`.
## What the repository gives you
The backend is a Maven project: Java 21, Spring Boot parent 4.0.10, four dependencies [F-0009][F-0234]. Its one build plugin is `spring-boot-maven-plugin` [F-0236]. The frontend is an npm project with React and Vite and the scripts `dev`, `build` and `test` [F-0257]. `e2e/` is a second npm project for Playwright [F-0238][F-0239]. The repository has no CI definition, Dockerfile, compose file, Maven wrapper or `.nvmrc` [F-0134].
## Prerequisites
| Tool | Requirement | Source |
|---|---|---|
| JDK | 21 | [F-0009] |
| Maven | A Maven installation is needed, because the repository has no wrapper. Version Unknown | [F-0134][F-0304] |
| Node.js and npm | Needed to run the npm scripts. Version Unknown (no `engines` field, no `.nvmrc`) | [F-0301][F-0304] |
## Backend (run from `backend/`)
The rule-form commands and the port 8089 start are project rules from `sdlc-docs/knowledge/development/stack-conventions.md` [F-0135][F-0137]. They are not in `pom.xml` or the README.
| Task | Command | Source |
|---|---|---|
| Run the tests | `mvn -B test` (also the command in `project.yaml`) | [F-0135][F-0322] |
| Start the server on port 8080 | `mvn spring-boot:run` | [F-0233][F-0018] |
| Start on another port | `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=8089"` | [F-0137] |
Packaging: no command is documented. `mvn package` is expected to produce an executable jar `serviceforge-backend-0.1.0`, which the e2e config expects under `backend/target`; this was not run [F-0241][F-0324].
Do not run `mvn clean` while a dev server is running from `backend/target/classes` [F-0138].
## Frontend (run from `frontend/`)
| Task | Command | Source |
|---|---|---|
| Install | `npm install` (a lockfile, `package-lock.json`, is committed, so `npm ci` is also possible; no file mentions it) | [F-0233][F-0163] |
| Dev server on port 4200 | `npm run dev` (runs `vite --port 4200 --strictPort`) | [F-0233][F-0257] |
| Build | `npm run build` (runs `tsc --noEmit && vite build`) | [F-0259][F-0322] |
| Tests | `npm test` (runs `vitest run`) | [F-0257] |
Where `vite build` writes its files is not stated in the repository; `project.yaml` excludes `frontend/dist` and `vite.config.ts` sets no output folder [F-0325].
## End-to-end (run from `e2e/`)
`npx playwright test` is the command in `project.yaml`; `npm test` in `e2e/` is the npm placeholder and fails [F-0322][F-0323]. The run starts the backend jar on 18080 and the frontend on 4200 with the API address set to 18080; it needs the jar to be built first and it does not build it [F-0238][F-0324]. The README says the end-to-end runs use port 18080 [F-0233].
## Configuration the build depends on
- The backend port is 8080, set in `application.properties` [F-0018].
- The frontend calls `VITE_API_BASE_URL`, or `http://localhost:8080/api` when it is not set (`src/config.ts`); no `.env` file is tracked [F-0246]. The address is read from `VITE_API_BASE_URL` when the build runs; there is no per-environment file [F-0263].
- The backend allows the browser origin `http://localhost:4200`, written in code [F-0017].
## Results of earlier validation runs (not this commit)
`project.yaml` lists four commands [F-0322]. Recorded results exist only for `mvn -q -B test` and `npm run build`, from commits 08c07df and 60f38fe, when the frontend was another framework; they exited 0 [F-0218][F-0219][F-0220]. They say nothing about this commit. Whether the backend tests pass, the frontend builds and its tests pass, and the e2e specs pass at this commit is Unknown [F-0300].
## Not found
- CI pipeline, container image, Maven wrapper, Node version file [F-0134].
- Tool versions used in any validation run [F-0304].
- A packaging or release command [F-0241][F-0165].
