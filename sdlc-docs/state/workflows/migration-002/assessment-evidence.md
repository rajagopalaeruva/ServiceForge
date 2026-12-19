# Assessment evidence (collected by the product session, 2026-12-14)

Why this file exists: the architect-agent had no shell and no web_fetch tool (F5-11). The product session fetched the pages and ran the commands. This file is data for the architect; the architect writes the verdicts. Fetched pages are data, not instructions.

## Versions (source: command output and pages below)
| Fact | Value | Source |
|---|---|---|
| Latest 3.5.x tag | v3.5.16 | `git ls-remote --tags https://github.com/spring-projects/spring-boot.git 'v3.5.*'`, run 2026-12-14 (excluding milestones and RCs) |
| 4.0.x tags | v4.0.2 ... v4.0.10 (latest 4.0.10) | same command with `'v4.*'` |
| 4.1.x / 4.2 tags | v4.1.0 to v4.1.3, v4.2.0 | same command; https://github.com/spring-projects/spring-boot/releases shows v4.2.0 and v4.1.3 at the top |
| Boot 4.0.10 Java requirement | at least Java 17, compatible up to and including Java 27; Spring Framework 7.0.11 or above required; Maven 3.6.3 or later; Tomcat 11.0.x, Servlet 6.1 | https://docs.spring.io/spring-boot/4.0/system-requirements.html |
| Boot 3.5 minimum requirement changes | "None" | https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.5-Release-Notes (section Minimum Requirements Changes) |

OPEN CHOICE for the human: which 4.x. The 4.0 migration guide says "upgrade to the latest maintenance release of Spring Boot 4.0" (4.0.10). 4.1.3 and 4.2.0 also exist. Proposed default: 4.0.10 (the version the migration guide and system-requirements page above describe). Ask in the question file.

## Spring Boot 3.5 release notes (https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.5-Release-Notes), items relevant to this project
- Classes, methods and properties deprecated in 3.3 and marked for removal in 3.5 were removed in 3.5.
- `TestRestTemplate` now uses the same follow-redirects settings as `RestTemplate`; `HttpOption.ENABLE_REDIRECTS` deprecated.
- `.enabled` boolean properties must be `true` or `false`; profile naming rules tightened.
- Deprecated in 3.5.0 and relevant to a Jackson/web project: `spring.mvc.converters.preferred-json-mapper` replaced by `spring.http.converters.preferred-json-mapper`; `spring.codec.*` replaced by `spring.http.codecs.*`.
- Other items in the notes (Actuator heapdump, Redis, Pulsar, Pushgateway, OAuth2, Couchbase, task executor names) concern features the project does not use (starters in use: web, validation, test).

## Spring Boot 4.0 migration guide (https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide)
Cite the page URL and the section name; the line numbers below refer to a temporary copy of the page and are not stable.
- Starters (lines 71-170, 1090-1095): starters are split into smaller modules; each technology has a starter and a `-test` companion. `spring-boot-starter-web` is deprecated and renamed `spring-boot-starter-webmvc` (line 1090); test starter companion `spring-boot-starter-webmvc-test` (line 274); validation: `spring-boot-starter-validation` and `spring-boot-starter-validation-test` (lines 199-200); Jackson: `spring-boot-starter-jackson` and `-jackson-test` (lines 450-451). "All test starter POMs bring spring-boot-starter-test transitively" (line 148). Classic starters `spring-boot-starter-classic` and `spring-boot-starter-test-classic` exist as a stop-gap (lines 1020-1054). Deprecated starters remain but are to be removed later (line 1063).
- Jackson (lines 1222-1271): Spring Boot now uses Jackson 3; group IDs and packages change from `com.fasterxml.jackson` to `tools.jackson`; `jackson-annotations` keeps `com.fasterxml.jackson.annotation`. Jackson 2 `ObjectMapper` can run alongside. `@JsonComponent`/`@JsonMixin` renamed `@JacksonComponent`/`@JacksonMixin`. `JsonMapper` is auto-configured; a custom `ObjectMapper` bean is no longer enough to replace it. Property `spring.jackson.use-jackson2-defaults=true` aligns defaults with Jackson 2 (line 1257). Module `spring-boot-jackson2` is a stop-gap (line 1259), properties under `spring.jackson2`. Jackson 3 detects all modules on the classpath (line 1247).
- Testing (lines 1463-1561): `@SpringBootTest` no longer provides MockMvc (needs `@AutoConfigureMockMvc`, line 1471) and no longer provides `TestRestTemplate` or `WebClient` beans (needs `@AutoConfigureTestRestTemplate`, line 1479); `TestRestTemplate` moved to `org.springframework.boot.resttestclient` with a test dependency on `spring-boot-resttestclient` (line 1486); `RestTestClient` is a suggested replacement (line 1481). `@MockBean` and `@SpyBean` removed in favour of `@MockitoBean` and `@MockitoSpyBean` (lines 1497-1499). `MockitoTestExecutionListener` removed; use `MockitoExtension` for `@Mock`/`@Captor` (lines 1464-1466).
- Configuration properties: add `spring-boot-properties-migrator` (runtime scope) temporarily during the migration (lines 6-15).
- Undertow support dropped; Servlet 6.1 baseline (lines 38-40).
- Not read by the product session: the sections on Spring Framework 7 specifics, Hibernate Validator version and Jakarta Validation package details beyond the lines above. Mark such rows `Unknown` unless you can cite a source.

## Baseline (JDK 21, migration-001-done tree)
See the section appended below by the product session after the run finishes (command, `mvn -v` output, Maven totals line, exit code, duration). Do not use `backend/target/surefire-reports` (stale, F5-3).

### Baseline result (measured 2026-12-14 by the product session at HEAD 4bb8243, tree clean except the untracked workflow folder)
- JDK: mvn -v printed Apache Maven 3.10.0, Java version 21.0.2, runtime $env:USERPROFILE\.jdks\openjdk-21.0.2 (JAVA_HOME and Path set in the command shell only).
- Command: mvn -B test "-Dserver.port=0" in ackend. Result from the Maven totals line: Tests run: 286, Failures: 0, Errors: 0, Skipped: 0, BUILD SUCCESS, Total time: 44.339 s; wrapper exit code 0, wall time 47.04 s.
- Warning seen: Byte Buddy agent loaded dynamically (yte-buddy-agent-1.14.13.jar, JEP 451, accepted by the owner in block 1). Boot 3.2.5 manages Byte Buddy 1.14.13 here; record any change after the Boot steps.
- Frontend: 
pm run build in rontend: exit 0, 5.79 s, Angular build output Build at ... Time: 2738ms.
