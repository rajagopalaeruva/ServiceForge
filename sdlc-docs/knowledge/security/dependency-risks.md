<!-- discovery: discovery-003 -->
# Dependency risks

Refresh of baseline v2 for workflow discovery-003. Facts are cited as [F-nnnn]. Versions come from `backend/pom.xml`, `frontend/package.json` and `e2e/package.json`, read at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Build and test results are from the validation run at f584974dbd5f85eb0350369f5aecba803e41c682 [F-0343]. The earlier version listed Java 17, Spring Boot 3.2.5 and Angular 17.3; those no longer apply and the risks that rested on them are withdrawn [F-0272]. No vulnerability is claimed and no end-of-life date is stated, because neither can be shown from the repository.

## Declared versions

| Item | Declared | Fact |
|---|---|---|
| Java | 21 (`java.version`) | [F-0009] |
| Spring Boot | parent `spring-boot-starter-parent` 4.0.10 (exact, not a range) | [F-0009], [F-0237] |
| Backend dependencies | `spring-boot-starter-webmvc`, `spring-boot-starter-validation`; test scope: `spring-boot-starter-test`, `spring-boot-starter-webmvc-test`. No version element on any; all come from the parent | [F-0009], [F-0237], [F-0238] |
| Backend plugin | `spring-boot-maven-plugin`, no version or configuration of its own | [F-0236] |
| Frontend runtime | react `^19.3.1`, react-dom `^19.3.1` | [F-0241] |
| Frontend dev | @testing-library/dom `^10.4.2`, @testing-library/react `^16.3.3`, @testing-library/user-event `^14.6.15`, @types/react `^19.3.3`, @types/react-dom `^19.3.0`, @vitejs/plugin-react `^6.3.1`, jsdom `^31.3.0`, typescript `^7.0.2`, vite `^8.4.2`, vitest `^5.1.2` | [F-0241], [F-0010] |
| e2e | @playwright/test `^1.66.0` as the only dev dependency; its `test` script is the npm placeholder that exits 1 | [F-0275], [F-0232] |
| Lockfile | `frontend/package-lock.json` is committed (it is one of the five non-source files at the frontend root); content not read. No fact records a lockfile for `e2e` | [F-0305], [F-0183] |
| Node and tool versions | no `engines` field, no `.nvmrc`; Maven, JDK vendor, Node and npm versions are Unknown | [F-0271] |

## Build and test evidence from the validation run

| Result | Fact |
|---|---|
| `mvn -B test` in `backend/` exited 0 after 47.2 s: 352 tests, 0 failures, 0 errors, 0 skipped | [F-0330] |
| `npm run build` in `frontend/` exited 0 after 1.9 s (`tsc --noEmit && vite build`, vite v8.4.2); no warning or error line in the recorded tail | [F-0331] |
| `npx vitest run` in `frontend/` exited 0 after 9.2 s: 7 files, 46 tests passed (vitest v5.1.2) | [F-0332] |
| `npx playwright test` in `e2e/` exited 0 after 45.3 s: 14 passed | [F-0333] |
| The results file records no JDK, Maven, Node or npm version | [F-0343] |

These results show that the builds and tests passed at that commit. They do not show the installed dependency versions, a vulnerability scan or compiler deprecation output.

## Risks

| Risk | Basis | Confidence | Fact |
|---|---|---|---|
| No dependency vulnerability scanning is configured: the pom has no plugin besides `spring-boot-maven-plugin`, `package.json` has only dev, build and test scripts, and the repository has no CI definition | Build files read in full | medium | [F-0268], [F-0236], [F-0239], [F-0336] |
| All frontend packages use caret ranges, so an install without the lockfile can resolve newer versions than the ones tested; the lockfile is committed, so an install from it is reproducible, but its content was not read | `package.json` ranges; lockfile listed, not read | low | [F-0241], [F-0305], [F-0183] |
| The declared frontend versions (TypeScript 7, Vite 8, Vitest 5, jsdom 31) place their Node requirement outside what the repository states; `engines` is absent | `package.json` read in full | low | [F-0241], [F-0271] |
| No security library is declared and no authentication stands in front of the three data-changing endpoints | Dependency list and controller search | medium | [F-0235], [F-0293] |
| The e2e suite runs only on Windows/PowerShell (the backend restart uses `Get-NetTCPConnection`), and `npm test` in `e2e/` fails by design; the real command is `npx playwright test` | Config comment, `package.json`, run command | high | [F-0274], [F-0275], [F-0335] |
| Support status and end-of-life dates of Spring Boot 4.0.10, Java 21, React 19, Vite 8 and TypeScript 7 are not stated in the repository; none is written here | Absence of evidence | n/a | [F-0272] |

## Vulnerabilities (CVE)

Unknown. A dependency scan was not run and the repository holds no scan report [F-0178]. No vulnerability is claimed here.

## Versions that are not visible

The embedded web server, Jackson, Hibernate Validator and the other backend libraries take their versions from the Spring Boot parent. The installed frontend and e2e versions are in lockfiles that no stage has read [F-0183]. Backend test files import `tools.jackson` packages, which is Jackson 3 as used by Spring Boot 4 (framework knowledge, not shown in the repository), and `StrictIntegerDeserializer` uses the same packages [F-0291], [F-0322].

## Deprecated API use

A text search of `backend/src` and `frontend/src` found no `Deprecated`, `deprecat` or `SuppressWarnings` text [F-0303], [F-0304]. Whether the code calls a deprecated API of Spring Boot 4, React 19 or another dependency is Unknown: no compiler deprecation output is recorded [F-0198].

## Stale version text

The Javadoc of `Adr005JacksonPremiseTest` says "Spring Boot 3.2" while the pom declares 4.0.10 [F-0338]. `Boot4TrailingContentBehaviourTest` names 3.2.5 on purpose, as the earlier behaviour [F-0338]. `application.properties` still comments the CORS property as for the "Angular dev server" [F-0337]. Comments in the frontend source refer to the former Angular app as parity notes [F-0342].

## Unused or unexplained settings

The property `serviceforge.cors.allowed-origin` is defined and never read [F-0044], [F-0337].
