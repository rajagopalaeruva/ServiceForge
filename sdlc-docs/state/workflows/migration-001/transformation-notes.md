# Transformation notes: migration-001, Java 17 to 21
Stage: transformation, owner: developer-agent. Base tag migration-001-base = f7fac320a2e8213cdbefdb0c0f100e133aa5063b. Nothing committed, tagged or pushed.

## Step 1: build setting (done in the PoC, kept)
- File: `backend/pom.xml:21` `<java.version>21</java.version>`. No further build edit was needed (no plugin or parent change).
- Command: `mvn -B test` in `backend` (detached to a temp file), JAVA_HOME = `~/.jdks/openjdk-21.0.2` set in that shell only.
- `mvn -v`: Apache Maven 3.10.0 (c43a36b8d67be7e0805a411bc0898af1a51f5472); Java version: 21.0.2, vendor: Oracle Corporation.
- Stale classes: the 62 files in `backend/target/classes` and `backend/target/test-classes` (git-ignored) were removed one by one (the guard blocks recursive delete; no `mvn clean`). Output shows "Changes detected - recompiling the module!" and "Compiling 24 source files with javac [debug release 21] to target\classes" and "Compiling 25 source files with javac [debug release 21] to target\test-classes".
- Result: Tests run: 286, Failures: 0, Errors: 0, Skipped: 0 (Maven totals line); BUILD SUCCESS; total time 47.950 s (baseline 45.1 s on JDK 17 fresh run). 24 test classes reported. Exit code: 0 inferred from BUILD SUCCESS (the wrapper's EXIT line was not captured because the detached process was written without it).
- Feature2RestartHttpTest binds port 8080 itself (known F1-7, exempt). I started nothing on 8080.
- Warning recorded, not addressed (the assessment says to record and accept it, measure 5): "WARNING: A Java agent has been loaded dynamically (.../byte-buddy-agent-1.14.13.jar)" and "WARNING: Dynamic loading of agents will be disallowed by default in a future release" (JEP 451, Mockito inline mocking). Tests still pass. Acceptance is the human's.

## Step 2: fix what the build reports
- The build reported nothing. No edit.

## Step 3: files that name Java 17 (assessment.md lines 22-27, compatibility row 10)
Confirmed with `git grep` (Java 17, JDK 17, java.version). Edited (one line each):
- `AGENTS.md:5`: "Java 17" to "Java 21" (outside the ai-sdlc generated block).
- `README.md:9`: "(Java 17 + Spring Boot 3)" to "(Java 21 + Spring Boot 3)".
- `sdlc-docs/knowledge/development/stack-conventions.md:4`: "Backend (Java 17 + Spring Boot 3)" to "Backend (Java 21 + Spring Boot 3)".
Not edited, by the assessment (stale discovery-002 snapshot, next plan's job): `sdlc-docs/knowledge/technology-stack.md:10`, `development/build-instructions.md:8,14`, `architecture/current-architecture.md:12`, `architecture/service-dependencies.md:32`, `security/dependency-risks.md:24`, and the discovery files (`facts.jsonl`, `confidence-and-gaps.md`, history, verdicts).
No other file names Java 17 (the other grep hits are AC-17, FR-17, Angular 17 and package-lock hashes). No refusals from protected files.
- The frontend was not touched; no doc step needed `npm run build`.

## Step 4: no new language features
- No source or test file was changed.

## Changed files by category
- build: `backend/pom.xml`
- source: none
- test: none
- config: none
- docs: `AGENTS.md`, `README.md`, `sdlc-docs/knowledge/development/stack-conventions.md`
- workflow records (untracked): `sdlc-docs/state/workflows/migration-001/`

### git status --porcelain
~~~
 M AGENTS.md
 M README.md
 M backend/pom.xml
 M sdlc-docs/knowledge/development/stack-conventions.md
?? sdlc-docs/state/workflows/migration-001/
~~~
### git diff --stat
~~~
warning: in the working copy of 'backend/pom.xml', LF will be replaced by CRLF the next time Git touches it
 AGENTS.md                                            | 2 +-
 README.md                                            | 2 +-
 backend/pom.xml                                      | 2 +-
 sdlc-docs/knowledge/development/stack-conventions.md | 2 +-
 4 files changed, 4 insertions(+), 4 deletions(-)
~~~

## Review
Reviewed by reviewer-agent in code mode, with `ai-sdlc/stages/migration/transformation.md` as the checklist. Checked against: `targets/java-21.md`, `assessment.md`, `compatibility-report.md`, `poc-result.md`, `api-error-contract.md` (as the contract that must stay unchanged), `backend/pom.xml`.
Checked and correct (by reading and text search): `backend/pom.xml` holds `<java.version>21</java.version>` at line 21, with no compiler, surefire, parent or dependency change; `AGENTS.md:5` reads "Java 21" and sits outside the `ai-sdlc` generated block; `README.md:9` and `stack-conventions.md:4` read "Java 21"; a search for Java 17 and JDK 17 across the repository (excluding `ai-sdlc/`, `node_modules`, `target`, lock files and the workflow state) finds only the stale discovery files and the five documents the assessment names as deferred; the counts (286 / 0 / 0 / 0, 24 classes) equal the 286/0/0 baseline; "javac [debug release 21]" is shown for main (24 files) and test (25 files), after the stale classes were removed; the JEP 451 warning is recorded with acceptance left to the human; the notes list changed files by category and contain no source, test, config or contract change.
Not run (no shell): `git status`, `git diff`, `git grep`, Maven, `javap`. "Four modified files and one-line diffs" rests on the orchestrator's check and the pasted output. The REST contract was not re-tested; its parity rests on the 286 tests (which include the contract tests) and on no source file being changed.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Step 1, exit code "inferred from BUILD SUCCESS" | Minor | Judgement: the inference is sound. Maven ends with exit 0 on BUILD SUCCESS and non-zero on BUILD FAILURE, and the notes label it as inferred, so the figure is not invented. It is still not a captured exit code, which `transformation.md` step 2 asks for. Accept it as is, or have `validation` record a real exit code from its own run. State which in the Resolution. | reviewer-agent (code) | | Open |
| RV-2 | Step 3, "No other file names Java 17" | Minor | The sentence contradicts the "Not edited" list two lines above it (technology-stack, build-instructions, current-architecture, service-dependencies, dependency-risks, discovery files). Reword to "no other live file outside the stale snapshot named above". | reviewer-agent (code) | | Open |
| RV-3 | `sdlc-docs/knowledge/development/build-instructions.md:8,14` (not edited) | Question | The Prerequisites table still says "JDK 17" while the pom needs 21. The assessment defers it as part of the stale `discovery-002` snapshot, and that is documented, so this is not a defect of the notes. Someone reading it as setup guidance gets the wrong JDK until discovery reruns. The human should confirm that deferral stands, or add a one-line edit here. | reviewer-agent (code) | | Open |
| RV-4 | Step 1, forced recompile evidence | Minor | The recompile is shown by the log lines "Changes detected" and "javac [debug release 21]" for 24 main and 25 test files. These are quoted, not shown as output, and the notes give no run date. The PoC recorded `javap` major version 65; the transformation run has no such check. Cite the PoC `javap` result or add one line. Also, "62 files" removed is not reconciled with 24 + 25 sources (nested classes may explain it); say so or drop the number. | reviewer-agent (code) | | Open |
| RV-5 | Step 1, "I started nothing on 8080" | Minor | `Feature2RestartHttpTest` binds 8080 itself during `mvn -B test`, so the statement is true only for the maker's own actions. Reword (for example "no server of mine; the test binds 8080 by its own code, F1-7, state of the owner's server not known"), as in the PoC review RV-4 and RV-11. | reviewer-agent (code) | | Open |
| RV-6 | Step 1, warnings | Minor | The JEP 451 agent warning is recorded. The PoC also saw "Sharing is only supported for boot loader classes" (class data sharing, from the agent load); this run's notes do not say whether it appeared. Add a line, or say it was not looked for. | reviewer-agent (code) | | Open |
| RV-7 | Scope, contract, protected files | n/a | Checked that no source, test, config or contract file changed (the notes and the pom agree), that `ai-sdlc/` was not edited, that the AGENTS.md generated block was left alone (line 5 is above the `ai-sdlc:begin` marker), that counts are at least the 286/0/0 baseline, and that Step 2 and Step 4 record "no edit" without any build that needed a result. Nothing to resolve. | reviewer-agent (code) | | Open |
