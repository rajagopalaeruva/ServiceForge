# PoC result: migration-001, Java 17 to 21
Stage: poc, owner: developer-agent. Run 2026-12-14. Base tag `migration-001-base` = `f7fac320a2e8213cdbefdb0c0f100e133aa5063b` (equals `git rev-parse HEAD`; checked). Tree was clean apart from the untracked `sdlc-docs/state/workflows/migration-001/`. `sdlc-docs/knowledge/discovery/validation-commands.json` is tracked and does not appear in `git status`: it was rewritten by `discovery run-commands` during the assessment and restored afterwards (owner option A, F5-1).

## What changed
| File | Line | Before | After |
|---|---|---|---|
| `backend/pom.xml` | 21 | `<java.version>17</java.version>` | `<java.version>21</java.version>` |

Nothing else was edited (no frontend, no source, no plugin or parent version). The other files that name Java 17 (`AGENTS.md:5`, `README.md:9`, `sdlc-docs/knowledge/development/stack-conventions.md:4`) are `transformation` work and were not touched. Nothing is committed; the change is in the working tree.

## JDK evidence (shown before each run)
`mvn -v` with `JAVA_HOME` set to `~/.jdks/openjdk-21.0.2` in the run's shell only:
- `Apache Maven 3.10.0 (c43a36b8d67be7e0805a411bc0898af1a51f5472)`
- `Java version: 21.0.2, vendor: Oracle Corporation`

## Build and test results
Command: `mvn -B test "-Dserver.port=0"` in `backend` (not `-q`; run detached, output to a temp file). Counts come from the Maven totals line.

| Measure | JDK 17.0.2 baseline | JDK 21.0.2 PoC (valid run, run 2) |
|---|---|---|
| Tests run | 286 | 286 |
| Failures / errors / skipped | 0 / 0 / 0 | 0 / 0 / 0 |
| Result | exit 0 | BUILD SUCCESS, exit 0 |
| Duration (Maven "Total time") | 45.1 s | 55.3 s |
| Test classes with a result line | 24 | 24 |
| Compile | n/a | `Compiling 24 source files with javac [debug release 21]` (main) and `Compiling 25 source files with javac [debug release 21]` (test); `javap` on `ServiceForgeApplication.class` reports major version 65 (Java 21), see "Command evidence" |

Run 1 (not a valid compile proof): the first run also gave 286 / 0 / 0 / 0, BUILD SUCCESS, 54.6 s, but Maven printed `Nothing to compile - all classes are up to date` for both compile steps, and the classes in `target` were still major version 61 (Java 17). That run only proved Java 17 bytecode running on the 21 JVM. To get a real compile on 21 I deleted `backend/target/classes` and `backend/target/test-classes` (git-ignored build output; `target/surefire-reports` untouched; no `mvn clean`) and ran again. Run 2 is the result above. Cause: maven-compiler-plugin 3.11.0 did not treat the changed `java.version` as a change. Consequence for later stages: after a version change, remove the compiled classes (or run `mvn clean` when no dev server is running) before counting a build as proof.

The compile on 21 needed no `-encoding` change: the two sources with non-ASCII bytes (`MockDataStore.java`, `TechnicianAvailabilityService.java`) compiled without error (the pom sets the encoding through the Boot parent; see "Not covered" for the output warnings I did not inspect).

## Failures
None. 0 failures, 0 errors, 0 skipped in both runs.

## Warnings seen in the test output (not failures)
- `WARNING: A Java agent has been loaded dynamically (...byte-buddy-agent-1.14.13.jar)`, followed by three more lines saying dynamic agent loading will be disallowed by default in a future release. This is the JEP 451 warning predicted in the assessment (Mockito 5.7.0 / Byte Buddy 1.14.13 inline mocking). It does not fail the run on 21. Success measure 5 asks for it to be recorded and accepted: recorded here, acceptance is the human's.
- `OpenJDK 64-Bit Server VM warning: Sharing is only supported for boot loader classes because bootstrap classpath has been appended` (class data sharing; from the agent load).

## Answers to the three `Unknown` rows of the assessment (by this build and test run)
- maven-compiler-plugin 3.11.0 with `release 21`: compiled 24 main files and 25 test files (same as the Compile row; counting `*.java` under `backend/src/main/java` and `backend/src/test/java` now gives 24 and 25).
- maven-surefire-plugin 3.1.2: ran all 24 test classes on JDK 21.
- Mockito 5.7.0 / Byte Buddy 1.14.13: all mock-using tests passed; only the agent warning above appeared.
- Spring Boot 3.2.5 on Java 21: context-loading tests passed (this does not make the vendor support claim for 3.2.5 any firmer; it is a test result).

## What the PoC did not cover
- `npm run build`: not run, frontend not touched (success measure 2 stays for `validation`).
- Starting the backend as an application on JDK 21 on a port other than 8080 (success measure 5, first half). `Feature2RestartHttpTest` binds 8080 by its own code; `-Dserver.port=0` did not change that and The test sets its own port (8080) and `-Dserver.port=0` does not change it. It passed, so nothing blocked the bind during the run. Whether the owner's server was running at the time is not known. This is known issue F1-7, exempt in the run plan. A check made without binding any port (see "Command evidence") is valid for the time of that check only.
- Rollback rehearsal on the base tag with JDK 17 (success measure 4): not done; the human orders it.
- The files that name Java 17 (success measure 6): not updated; `transformation` does it.
- Timing-sensitive tests (NFR-3, F-0158): passed on this run; one run gives no information on flakiness. The 55.3 s versus 45.1 s difference is one sample on a machine with other work running.
- Compiler warnings: I looked only at the Maven result and the lines matching `WARNING|ERROR`, not at every line of the compile output.
- REST contract parity beyond the contract tests inside the 286.

## Command evidence (run 2026-12-14, after the PoC runs; read-only commands, from the repo root)
`git diff --stat`:
```
warning: in the working copy of 'backend/pom.xml', LF will be replaced by CRLF the next time Git touches it
 backend/pom.xml | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```
`git status --porcelain`:
```
 M backend/pom.xml
?? sdlc-docs/state/workflows/migration-001/
```
`git rev-parse migration-001-base`:
```
f7fac320a2e8213cdbefdb0c0f100e133aa5063b
```
`git ls-files sdlc-docs/knowledge/discovery/validation-commands.json` prints the path (tracked; not in the status output above).
So the only tracked change is `backend/pom.xml` (one line), and the only other entry is the untracked workflow folder.
`javap` (JDK 21.0.2, read-only) on the current `backend/target/classes`:
```
javap -v backend/target/classes/com/serviceforge/ServiceForgeApplication.class | Select-String "major"
  major version: 65
```
This shows the state after run 2. The `major version 61` seen after run 1 was read before the classes were deleted; I have no saved output for it, so treat that figure as reported, not shown.
Port 8080, `Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue` at 2026-12-14 00:13 +05:30: no output (no listener). This holds at the time of this check only; it says nothing about the time of the test runs.
## Review
Reviewed by reviewer-agent in design mode, with `ai-sdlc/stages/migration/poc.md` as the checklist (no migration mode exists). The seven-column design-review rows fit without change. Checked against: `poc.md`, `rollback.md` (stage guide), `targets/java-21.md`, `assessment.md`, `compatibility-report.md`, `rollback.md` (workflow), `backend/pom.xml`.
Checked and correct: `.git/refs/tags/migration-001-base` and `.git/refs/heads/demo/migration-java21` both hold `f7fac320a2e8213cdbefdb0c0f100e133aa5063b` (read from the ref files, so the tag equals the branch head; `git rev-parse` itself not run); `backend/pom.xml:21` reads `<java.version>21</java.version>`; results sit next to the 286/0/0/0 baseline from `assessment.md` (45.1 s, 24 classes); run 1 is stated as not a valid compile proof; the rollback steps 1 to 5 follow the stage guide in order; the only 8080 statements are the F1-7 test.
Not run (no shell): `git rev-parse`, `git diff` and `git status`, so "pom.xml line 21 is the only product change" is not confirmed; I only confirmed that line 21 holds 21. Also not re-run: Maven, `javap`, the test counts, the compile-line counts.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | `rollback.md`, "What would be lost" and Commands step 2 | Major | `git switch -c <branch>-rollback migration-001-base` carries an uncommitted edit to `backend/pom.xml` into the new branch, because that file is identical at the tag. The new branch would still say Java 21, and step 5 expects the 17 baseline. Step 2 names `git restore backend/pom.xml` only as an alternative, and "What would be lost" lists the one-line change as lost after a switch. Order the commands so the working-tree change is discarded (or committed) before the switch, and say which. | Fixed by developer-agent: `rollback.md` rewritten with the uncommitted pom edit handled before the switch (options A to D with commands); says plainly that `git switch -c` carries the edit into the new branch; "What would be lost" corrected. Awaiting reviewer. | | Resolved |
| RV-2 | "Only product change is `pom.xml:21`" | Major | The claim rests on the author's statement. No `git diff --stat` or `git status --porcelain` output is recorded, and the reviewer had no shell. Paste both outputs (after the run) or have the orchestrator run them. | Fixed by developer-agent: real outputs of `git diff --stat`, `git status --porcelain`, `git rev-parse migration-001-base` pasted in "Command evidence". | | Resolved |
| RV-3 | Header, "Tree was clean apart from the untracked `migration-001/` folder" | Question | `assessment.md` (Risks) says the tracked file `sdlc-docs/knowledge/discovery/validation-commands.json` was rewritten by `discovery run-commands`. Was it restored or committed before the tag, or was the tree not clean? `poc.md` step 1 requires a clean tree, and `rollback.md` says the tag is the commit before the first change. The answer decides whether `git status --porcelain` showed a modified file. | Answered by developer-agent: `validation-commands.json` is tracked, not in `git status`; restored after the assessment (owner option A, F5-1). Header text updated. | | Resolved |
| RV-4 | "What the PoC did not cover", port 8080 | Major | `Feature2RestartHttpTest` bound 8080 in both runs, and the guide says no port 8080. The text states the known F1-7 and the unproven `-Dserver.port=0`, which is fine. But "The test passed, so port 8080 was free" is an inference. A passing test does not show that the owner's server was not up, and the working agreement forbids 8080 for checks. Record whether the owner confirmed it, or reword to "not known". Also: "`-Dserver.port=0` did not change that" is stated without evidence. | Fixed by developer-agent: "port 8080 was free" removed. Now: test sets its own port, `-Dserver.port=0` does not change it, it passed, owner server state not known, F1-7 exempt. Listener check at 00:13 recorded for that time only: no output. | | Resolved |
| RV-5 | Success measure 5 (start the backend on JDK 21 off 8080) | Minor | Listed as not covered, which is honest. The stage guide step 2 is "build and tests"; this is acceptable, but `validation` must pick it up. The same applies to measure 4 (rollback rehearsal), which also stays with the human. | reviewer-agent (design) | | Open |
| RV-6 | Build results, "Compile" row and Run 1 paragraph | Minor | The claims `major version 61` for run 1 and `major version 65` for run 2 come from `javap`, but no command or output line is shown. "24 source files" and "25 source files" are given in the table while the Unknowns paragraph says "24 main and 25 test files"; make the labels agree (which is main, which is test). | Fixed by developer-agent: `javap` command and output shown in "Command evidence" (major 65); 24 = main, 25 = test, labels aligned in both places and confirmed by counting `*.java` files (24 main, 25 test). Run 1 figure (61) has no saved output; stated as reported. | | Resolved |
| RV-7 | Encoding paragraph | Minor | "No `-encoding` change needed ... the pom sets the encoding through the Boot parent" has no source (`compatibility-report.md` row 8 left it `Unknown`). A successful compile does not show that non-ASCII text in `MockDataStore.java` and `TechnicianAvailabilityService.java` was decoded the same on JDK 21; a wrong charset can compile and change string literals. Cite the parent property (`project.build.sourceEncoding`) or mark it not verified, and say whether any test reads those strings. | reviewer-agent (design) | | Open |
| RV-8 | Duration row | Minor | "a machine with other work running" is not evidenced anywhere. 55.3 s and 54.6 s against 45.1 s is about 20 % slower in both runs; say that it is two samples, both slower, without the explanation. | reviewer-agent (design) | | Open |
| RV-9 | `rollback.md`, step 5 and the "baseline commands" | Minor | The stage guide says to run the baseline commands from `assessment.md`. The assessment's baseline command is `mvn -q -B test` via `discovery run-commands`, plus the fresh `mvn -B test` row. The rollback uses `mvn -B test`, which matches the counting rule, so this is consistent; add "same as the fresh-run row in `assessment.md`" so the link is explicit. The `target/classes` removal added in step 5 is a good addition. | Fixed by developer-agent: `rollback.md` step 5 names the fresh-run row of `assessment.md` and quotes the command and 286/0/0 baseline. | | Resolved |
| RV-10 | Compatibility rows 3, 4, 5, 8, 12 | n/a | Checked that `poc-result.md` answers the three `Unknown` rows named in `assessment.md` (compiler plugin, surefire, Mockito/Byte Buddy) by the build and test run, and records the JEP 451 warning with acceptance left to the human. Row 8 (charset) is covered only partly, see RV-7. No item to resolve beyond that. | reviewer-agent (design) | | Open |
| RV-11 | "What the PoC did not cover", port 8080 bullet | Minor | The reworded sentence is garbled: "`-Dserver.port=0` did not change that and The test sets its own port (8080) and `-Dserver.port=0` does not change it." Two versions of one statement are joined. Keep one. The claim that `-Dserver.port=0` has no effect still has no output behind it; say "not shown". | reviewer-agent (design) | | Open |
| RV-12 | Review table, columns "Raised by" and "Resolution" in RV-1, RV-2, RV-3, RV-4, RV-6, RV-9 | Minor | The maker's replies are written in the Raised by cell and the Resolution cell is empty. The gate card reads columns by header name, so these rows will show the wrong raiser and no resolution. Move each reply into Resolution and restore `reviewer-agent (design)` in Raised by. | reviewer-agent (design) | | Open |

Re-check (design mode, second pass). Resolved: RV-1, RV-2, RV-3, RV-4, RV-6, RV-9. Carried on purpose, not fixed by the maker: RV-5 (Minor, measures 4 and 5 go to `validation`/human), RV-7 (Minor, encoding unsourced), RV-8 (Minor, timing explanation unevidenced), RV-10 (n/a, partly tied to RV-7). New: RV-11 and RV-12, both Minor.

Checked this pass: `.git/HEAD` is `refs/heads/demo/migration-java21`; that branch ref and `.git/refs/tags/migration-001-base` both hold `f7fac320a2e8213cdbefdb0c0f100e133aa5063b`, as the pasted `git rev-parse` output says; `backend/pom.xml:21` reads 21. The rollback commands are correct git usage: `git restore <file>` discards the edit; `git stash push -m ... -- <path>` stashes one file; `git switch -c <new> <tag>` carries an uncommitted change when the file is the same at both commits (true here, tag = HEAD); committing first then switching loses nothing; `git worktree add <folder> <tag>` checks out detached and `-b` makes a branch (the option must precede the folder). "What would be lost" is accurate, including that untracked `migration-001/` files are untouched by these commands.
Not run (no shell): `git diff --stat`, `git status --porcelain`, `git ls-files`, so the pasted outputs, the "restored" state of `validation-commands.json` and the 286/0/0/0 results are checked only against the refs and the pom, not reproduced. `javap` and Maven not re-run. RV-3's restore claim rests on the maker and the owner's option A.

Verdict: ready for human approval at this stage. No Blocker and no Major open. Open items are Minor (RV-5, RV-7, RV-8, RV-11, RV-12) plus RV-10 (n/a). RV-12 should be fixed first if the gate card needs readable rows.
