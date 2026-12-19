<!-- discovery: discovery-004 -->
# Dependency risks
Facts are cited as [F-nnnn]. Versions come from `backend/pom.xml` and `frontend/package.json` at commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c. Nothing was run, and no scan was made. The earlier statements about support and end of life of Spring Boot 3.2, Angular 17 and Java 17 came from the maker's general knowledge, described the earlier stack and are withdrawn. The repository states nothing about the support status of the current versions [F-0306].
## Declared versions
| Item | Declared | Fact |
|---|---|---|
| Java | 21 (`java.version`) | [F-0009] |
| Spring Boot | parent `spring-boot-starter-parent` 4.0.10 | [F-0009] |
| Backend dependencies | `spring-boot-starter-webmvc`, `spring-boot-starter-validation`, and `spring-boot-starter-test` and `spring-boot-starter-webmvc-test` (test scope); no explicit versions, all managed by the parent | [F-0234][F-0235][F-0237] |
| Backend plugin | `spring-boot-maven-plugin`, version from the parent | [F-0236] |
| Backend JSON | Jackson 3 package names (`tools.jackson`) in `StrictIntegerDeserializer` | [F-0242] |
| Frontend runtime | `react` and `react-dom` `^19.3.1`; 2 `dependencies` | [F-0257][F-0010] |
| Frontend dev | 10 `devDependencies`: Testing Library (dom, react, user-event), `@types/react`, `@types/react-dom`, `@vitejs/plugin-react`, `jsdom`, `typescript`, `vite`, `vitest` | [F-0258][F-0010] |
| e2e | 1 `devDependency` | [F-0232] |
| Lockfile | `frontend/package-lock.json` committed; content not read | [F-0163][F-0183] |
## Build evidence
No build or test result exists for this commit [F-0300]. The recorded results (`mvn -q -B test` and `npm run build`, both exit 0) are from commits 08c07df and 60f38fe, when the frontend was another framework [F-0140][F-0141][F-0218][F-0219][F-0220]. They do not show the dependency versions that were installed, a vulnerability scan or deprecation output [F-0178][F-0183][F-0300].
## Risks
| Risk | Basis | Confidence | Fact |
|---|---|---|---|
| Support status and known vulnerabilities of the current versions are Unknown | The repository states none and no scan was run | n/a | [F-0306][F-0178] |
| No dependency scanning is configured in either build or in CI | Build files and scripts read | medium | [F-0265] |
| No security library is declared, and no authentication stands in front of the three data-changing endpoints | Dependency list and controllers read | medium | [F-0234][F-0228][F-0283] |
| Compatibility of the declared versions with each other and with the Node and JDK in use was not checked | Declared ranges (`^`), no `engines` field, tool versions unknown | low | [F-0257][F-0301][F-0304] |
Not having a scan does not show that a vulnerability exists.
## Vulnerabilities (CVE)
Unknown. A dependency scan was not run and the repository holds no scan report [F-0178]. No vulnerability is claimed here.
## Versions that are not visible
The embedded web server, Jackson, Hibernate Validator and the other backend libraries take their versions from the Spring Boot parent [F-0235]. The installed frontend versions are in the lockfile, which no stage has read [F-0183]. Tool versions (Maven, JDK vendor, Node, npm) are also unknown [F-0304].
## Deprecated API use
A text search of `backend/src` and `frontend/src` found no `Deprecated`, `deprecat` or `SuppressWarnings` text [F-0225][F-0226]. Whether the code calls a deprecated API of Spring Boot, React or another dependency is Unknown, because no compiler deprecation output exists for this commit [F-0300].
## Unused or unexplained settings
Not a dependency, but related: the property `serviceforge.cors.allowed-origin` is defined and never read, and its comment names the old frontend framework [F-0044][F-0299].
