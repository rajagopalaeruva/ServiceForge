# Target guide: Java 17 to 21 (migration-001)
> Used by the stages of `migration/*.md` when the run plan names this migration. Every statement about the target is a claim to check against the official release notes during `assessment`; nothing here replaces that check.
## Facts to read from the repository (cite `file:line`)
- `backend/pom.xml`: `java.version`, the Spring Boot parent version, plugins that read the Java level (compiler, surefire).
- Any file that names a Java version: Docker files, CI definitions, `README.md`, `AGENTS.md`, scripts.
- Source use of APIs removed or deprecated for removal between 17 and 21 (search the source and the test folders; the report lists the result even when it is empty).
## JDK handling
- The JDK 21 lives under `~/.jdks`. `JAVA_HOME` and `PATH` are set only in the shell used on the migration branch, never globally. Show `mvn -v` (Java version line) before every build and test run, so the evidence names the JDK used.
- To force a recompile before counting a build, delete the compiled class files named by the build one at a time (the guard blocks a recursive delete, rule IR-2), or build in a fresh worktree. Do not count from an old `surefire-reports` folder.
- Run the baseline on JDK 17 (at the base tag) and the migrated build on JDK 21, with the same commands.
## Steps (transformation)
1. Set `java.version` to 21 in `backend/pom.xml`. Build and test.
2. Fix only what the build reports (removed APIs, plugin versions that do not support 21).
3. Update the other places that name the Java version (found in the assessment).
4. Do not adopt new language features; behaviour stays the same.
## Parity checks (validation)
Backend tests: counts equal or higher than the JDK 17 baseline; the frontend build is unchanged and still passes; the REST contract is unchanged.