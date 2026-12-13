<!-- discovery: discovery-002 -->
# Dependency risks

Facts are cited as [F-nnnn]. Versions come from `backend/pom.xml` and `frontend/package.json`. The backend declarations were read at commit 08c07dfce2f64e023c1b1a4ee497620b360074f9 [F-0009]; the frontend `package.json` was re-read by the rescan (discovery-002) at 79d4ec08c53aad517333c698db7573699118e639 [F-0010]. No fact says that `pom.xml` was re-read at the later commit. Build results are from the validation run at 60f38fe [F-0220]. Support and end-of-life statements come from the maker's general knowledge as of its training data. They are not in the repository, are marked Inferred, and should be checked against the vendors' support pages.

## Declared versions

| Item | Declared | Fact |
|---|---|---|
| Java | 17 (`java.version`) | [F-0009] |
| Spring Boot | parent `spring-boot-starter-parent` 3.2.5 | [F-0009] |
| Backend dependencies | `spring-boot-starter-web`, `spring-boot-starter-validation`, `spring-boot-starter-test` (test scope); no explicit versions, all managed by the parent | [F-0009], [F-0144], [F-0184] |
| Backend plugin | `spring-boot-maven-plugin`, version from the parent | [F-0133] |
| Angular | `^17.3.0` on all `@angular/*` packages | [F-0010] |
| Frontend package counts | 11 `dependencies` and 4 `devDependencies` | [F-0010] |
| Other frontend | rxjs `~7.8.0`, zone.js `~0.14.4`, TypeScript `~5.4.2`, tslib `^2.3.0` (read at the earlier commit) | [F-0037] |
| Lockfile | `frontend/package-lock.json` committed at the earlier commit; content not read, and no fact records a change to it in the rescan | [F-0163], [F-0183] |

## Build evidence from the latest validation run

| Result | Fact |
|---|---|
| `mvn -q -B test` in `backend/` exited 0 after 49.9 s. The number of tests and their outcomes are Unknown | [F-0218], [F-0221] |
| `npm run build` in `frontend/` exited 0 after 8.7 s with an initial total of 2.48 MB | [F-0219] |
| The recorded tail of the frontend build holds no warning or error line; only the tail is recorded | [F-0222] |
| Both commands ran at commit 60f38fe; the results file was committed afterwards | [F-0220] |

These results show that both builds ran to exit 0 at that commit. They do not show the dependency versions that were installed, a vulnerability scan or deprecation output [F-0178], [F-0183], [F-0198].

## Risks

| Risk | Basis | Confidence | Fact |
|---|---|---|---|
| Spring Boot 3.2 line likely out of open-source support | General knowledge, not the repository | medium | [F-0180] |
| Angular 17 likely past its long-term support | General knowledge, not the repository | medium | [F-0181] |
| Java 17 is long-term support; remaining support depends on the vendor, which is not named | General knowledge, not the repository | low | [F-0182] |
| No dependency scanning is configured in either build or in CI | Build files read at the earlier commit | medium | [F-0179] |
| No security library is declared, and no authentication stands in front of the three data-changing endpoints | Dependency list and controller read | medium | [F-0009], [F-0228] |
| `@angular/router` declared, appears unused | Reading of module and template | medium | [F-0185] |
| `@angular/animations` declared, appears unused | Reading of module and template | low | [F-0186] |

Out-of-support status raises the chance that a future vulnerability gets no fix on this line. It does not show that a vulnerability exists.

## Vulnerabilities (CVE)

Unknown. A dependency scan was not run and the repository holds no scan report [F-0178]. No vulnerability is claimed here.

## Versions that are not visible

The embedded web server, Jackson, Hibernate Validator and the other backend libraries take their versions from the Spring Boot parent [F-0184]. The installed frontend versions are in the lockfile, which no stage has read. Neither set of versions is known [F-0183]. Tool versions (Maven, JDK vendor, Node, npm) are also unknown [F-0164]; the validation results record none.

## Deprecated API use

A text search of `backend/src` and `frontend/src` found no `Deprecated`, `deprecat` or `SuppressWarnings` text [F-0225], [F-0226]. Whether the code calls a deprecated API of Spring Boot, Angular or another dependency is still Unknown, because no compiler deprecation output is recorded [F-0198].

## Unused or unexplained settings

Not a dependency, but related: the property `serviceforge.cors.allowed-origin` is defined and never read [F-0044].
