<!-- discovery: discovery-001 -->
# Dependency risks

Commit read: 9d20279710f09c16a78b1683868b22a0dee4685f. Facts are cited as [F-nnnn]. Versions come from `backend/pom.xml` and `frontend/package.json`. Support and end-of-life statements come from the maker's general knowledge as of its training data. They are not in the repository, are marked Inferred, and should be checked against the vendors' support pages.

## Declared versions

| Item | Declared | Fact |
|---|---|---|
| Java | 17 (`java.version`) | [F-0009] |
| Spring Boot | parent `spring-boot-starter-parent` 3.2.5 | [F-0009] |
| Backend dependencies | `spring-boot-starter-web`, `spring-boot-starter-validation`, `spring-boot-starter-test` (test scope); no explicit versions, all managed by the parent | [F-0009], [F-0144], [F-0184] |
| Backend plugin | `spring-boot-maven-plugin`, version from the parent | [F-0133] |
| Angular | `^17.3.0` on all `@angular/*` packages | [F-0010] |
| Other frontend | rxjs `~7.8.0`, zone.js `~0.14.4`, TypeScript `~5.4.2`, tslib `^2.3.0` | [F-0037] |
| Lockfile | `frontend/package-lock.json` committed; content not read | [F-0163] |

## Risks

| Risk | Basis | Confidence | Fact |
|---|---|---|---|
| Spring Boot 3.2 line likely out of open-source support | General knowledge, not the repository | medium | [F-0180] |
| Angular 17 likely past its long-term support | General knowledge, not the repository | medium | [F-0181] |
| Java 17 is long-term support; remaining support depends on the vendor, which is not named | General knowledge, not the repository | low | [F-0182] |
| No dependency scanning is configured in either build or in CI | Build files read | medium | [F-0179] |
| `@angular/router` declared, appears unused | Reading of module and template | medium | [F-0185] |
| `@angular/animations` declared, appears unused | Reading of module and template | low | [F-0186] |

Out-of-support status raises the chance that a future vulnerability gets no fix on this line. It does not show that a vulnerability exists.

## Vulnerabilities (CVE)

Unknown. A dependency scan was not run and the repository holds no scan report [F-0178]. No vulnerability is claimed here.

## Versions that are not visible

The embedded web server, Jackson, Hibernate Validator and the other backend libraries take their versions from the Spring Boot parent [F-0184]. The installed frontend versions are in the lockfile, which this stage did not read. Neither set of versions is known [F-0183]. Tool versions (Maven, JDK vendor, Node, npm) are also unknown [F-0164].

## Unused or unexplained settings

Not a dependency, but related: the property `serviceforge.cors.allowed-origin` is defined and never read [F-0044].
