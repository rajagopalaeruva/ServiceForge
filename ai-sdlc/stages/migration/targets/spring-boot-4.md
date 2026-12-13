# Target guide: Spring Boot 3.2.5 to 4.x (migration-002)
> Used by the stages of `migration/*.md` when the run plan names this migration. The facts about Spring Boot 4 below are from memory and are only prompts for the assessment: each one needs a source (the official Spring Boot 4.0 migration guide and release notes) before it becomes a row in the compatibility report.
## Path (owner decision)
3.2.5 to the latest 3.5.x first, then to 4.x. Each step builds and passes its tests before the next one starts. `transformation-notes.md` records the counts after each of the two steps.
## Facts to read from the repository (cite `file:line`)
- `backend/pom.xml`: parent version, starters (today `web`, `validation`, `test`), the Maven plugin, Java level (21 after `migration-001`).
- The source use of framework classes and annotations: controllers, `ResponseEntity`, validation, the JSON mapper, test annotations (search the source and test folders).
## Things to check in the assessment (each needs a source)
- Spring Framework 7 and the Jakarta EE level required by Boot 4.
- The JSON library change (Jackson major version, package names) and its effect on the DTOs and on the API error body.
- Starter changes (starters split into smaller modules; the names of the starters the project uses).
- Removed or renamed test annotations and test support (for example mock bean annotations).
- Deprecated items of 3.x that Boot 4 removes: fix them in the 3.5.x step.
- The Java baseline of Boot 4 against Java 21.
## Steps (transformation)
1. Move to 3.5.x; clear deprecation warnings; build and test; record counts.
2. Move to 4.x following the verified list from the compatibility report; build and test; record counts.
3. No change to the REST contract: status codes, field names and the `ApiError` body stay the same.
## Parity checks (validation)
Backend tests: counts equal or higher than the baseline of `migration-002` (measured at its base tag, after `migration-001`); the API error body and status codes of the existing endpoints are unchanged (the existing controller tests cover them; list any endpoint they do not cover and test it by hand); the frontend build still passes.