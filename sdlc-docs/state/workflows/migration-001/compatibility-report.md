# Compatibility report: migration-001, Java 17 to 21
Verdicts: `works`, `changes`, `blocked`, `Unknown`. A verdict without a source is `Unknown`. Rows 3 to 5 and 12 are what `poc` must prove on JDK 21.
| # | What | Where used | Verdict | Source |
|---|---|---|---|---|
| 1 | Spring Boot 3.2.5 on Java 21 | `backend/pom.xml:7-10` | Unknown for 3.2.5 itself; stated for 3.2.x | Spring Boot 3.2.x reference, "System Requirements" (page shows 3.2.12): "requires at least Java 17 and is compatible with versions up to and including Java 23", https://docs.spring.io/spring-boot/docs/3.2.x/reference/html/getting-started.html. The page for the 3.2.5 tag returned no matching text. |
| 2 | `java.version` property | `backend/pom.xml:21` | changes (17 to 21) | the change itself; whether the parent maps it to the compiler release is Unknown until the build |
| 3 | maven-compiler-plugin 3.11.0 (managed) | parent; no pom override | Unknown | version from `spring-boot-dependencies-3.2.5.pom:127` in the local Maven repository; no release note read |
| 4 | maven-surefire-plugin 3.1.2 (managed) | parent; no pom override | Unknown | version from `spring-boot-dependencies-3.2.5.pom:140`; no release note read |
| 5 | Byte Buddy 1.14.13, Mockito 5.7.0 (test mocks and agent) | tests via `spring-boot-starter-test` | Unknown | versions from `spring-boot-dependencies-3.2.5.pom:37,144`; no release note read; JEP 451 (dynamic agent warning) not read |
| 6 | Tomcat 10.1.20, JUnit Jupiter 5.10.2 (managed) | embedded server, tests | Unknown | versions from the same pom (`:206`, `:113`); no per-library source read |
| 7 | APIs deprecated for removal, used by the project | `backend/src` main and test | works | `jdeprscan --release 21 --for-removal` on `backend/target/classes` and `test-classes` with JDK 21.0.2: exit 0, no use reported (tool output, 2026-12-13) |
| 8 | Default charset UTF-8 from JDK 18 (JEP 400) | `backend/src`: one explicit `StandardCharsets.UTF_8` use at `Feature2NonFunctionalHttpTest.java:75`; two source files with non-ASCII bytes (`MockDataStore.java`, `TechnicianAvailabilityService.java`) | changes possible for source reading by javac; no runtime use of the default charset found | JEP 400, https://openjdk.org/jeps/400 (javac assumes the default charset for sources unless `-encoding` is set); `git grep` result in `assessment.md`. Whether the sources compile unchanged on 21: Unknown until the build |
| 9 | Frontend build (`npm run build`) | `frontend/` | works (does not use the JDK) | the build is an npm project (`frontend/package.json`); baseline passes (assessment) |
| 10 | Files naming "Java 17" | `AGENTS.md:5`, `README.md:9`, `sdlc-docs/knowledge/development/stack-conventions.md:4` | changes (text edit) | `git grep` result in the assessment |
| 11 | Maven 3.10.0 on JDK 21 | local build tool | works | `mvn -v` with JDK 21.0.2 prints "Java version: 21.0.2, vendor: Oracle Corporation" (run 2026-12-13) |
| 12 | Language level of the source | `backend/src` | works | no record, sealed or newer-language construct needed for 17; behaviour stays the same by guide step 4; the build on 21 is the proof (the guide forbids adopting new features) |
