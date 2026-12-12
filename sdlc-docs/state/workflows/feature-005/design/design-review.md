# Feature 005 — Design review (ADR-018, ADR-019)

Stage: design-review, maker: reviewer-agent (design mode). Human gate: yes. This file approves and accepts nothing. Both ADRs stay `proposed`; only the owner sets `accepted`.

## 1. Subject and what was read

| Item | Read |
|---|---|
| `ADR-018-read-list-parameters-as-raw-text-and-validate-strictly-by-hand.md` | In full, with its Design review table (DR-1 to DR-9) |
| `ADR-019-filter-and-page-one-unlocked-copy-of-the-job-list.md` | In full, with DR-1 to DR-18 |
| `_index.md` | In full (Feature 5 rows, "Considered but not written", open-question table, Developer gate) |
| `spec.md` v0.3 | Sections 1 to 11 and the start of section 12 (the read was cut off inside the review table, so the later RV rows were not read) |
| `planning/workflow-plan.md` | In full |
| Source | `JobController.java`, `MockDataStore.java`, `TechnicianAvailabilityService.java`, `ApiExceptionHandler.java`, `InvalidRequestException.java`, `Job.java`, `BookingOverlapRegressionTest.java` lines 1 to 70 |

Orchestrator evidence taken as given, not re-run by me: gate Architect PASS, state check OK; `JobController` appears only in `JobController.java` and `BookingOverlapRegressionTest.java:43`; no test asserts 405; no frontend `api/jobs`.

## 2. Not run (no shell, no search tool)

`pipeline.py gate`, `aisdlc.py state check`, `pipeline.py plan`, any grep over `backend/src` or `frontend/src`, any compile or test, any Spring or JDK behaviour. Every framework claim below marked "unverified" is from reading and knowledge, not from a run. Files I did not open (for example the PATCH controller, the rest of the test tree) are not covered.

## 3. Verification of the existing DR resolutions

| Row | Claim in the Resolution | Checked against | Result |
|---|---|---|---|
| ADR-018 DR-1, DR-2 | Numbers stay 018/019, renumbered at merge; unknown parameters ignored; test `unknownQueryParametersAreIgnored` | Note under title, Decision Outcome last rule, Confirmation, `_index.md` questions | Confirmed present and consistent. |
| ADR-018 DR-3 to DR-6 | Premise values fixed (`010` → 10), Option E claim marked unverified, premise ownership and post-acceptance route, reader placed in `JobListParameters` | Confirmation, Option E text, Decision Outcome | Confirmed. See new DR-10 (harness for the decoding test). |
| ADR-018 DR-7 | Front matter and `_index.md` Drivers agree | Compared both lists | Identical. NFR-2 is a body driver but in neither list (new DR-12). |
| ADR-018 DR-8 | Index intro, Feature 5 gate paragraph, prefixed question IDs | `_index.md` | Confirmed. |
| ADR-018 DR-9 | First rule names the new controller | Decision Outcome, index first Feature 5 row | Confirmed. |
| ADR-018 (source claims) | `InvalidRequestException` and `handleInvalidRequest` give 400 with the message; "Invalid value for parameter 'x'" form exists | `ApiExceptionHandler.java`, `InvalidRequestException.java` | Confirmed. The handler does not echo values. |
| ADR-019 DR-1, DR-2, DR-5 to DR-7, DR-11 to DR-13 | Numbering, G-6 acceptance, rules labelled, drivers complete, null test via Mockito spy, lookup named | Text, front matter, index row, `BookingOverlapRegressionTest.setUp` (spy and `doReturn`) | Confirmed. `drivers` equals the index cell. `MockDataStore.findTechnician(Long)` exists and is read-only. |
| ADR-019 DR-3, DR-14 | Copy by `new ArrayList<>(getAllJobs())`/`toArray`; stream, spliterator, loop forbidden as the copy step; iterator claim unverified; null removed | Decision Outcome first two rules, Consequences, Confirmation review item | Confirmed in text. `getAllJobs()` returns `Collections.unmodifiableList(jobs)` over a plain `ArrayList`, and `save` adds without a guard (read). `getJobsForTechnician` streams the live list, so "no worse than the per-technician route" holds. The JDK claim (copy goes through `toArray`, no modification-count check) stays unverified; the ADR says so and names the Tester probe. |
| ADR-019 DR-4, DR-15 | New service class option A; A vs F restated under P1 | Options, Pros and Cons | Confirmed. |
| ADR-019 DR-8, DR-9, DR-10 | New `JobListController`; `JobController` and existing tests unedited | `JobController.java`: POST only, one constructor `JobController(TechnicianAvailabilityService)`; test line 43 builds it that way | Confirmed. Placement P1 leaves that test compiling. |
| ADR-019 Option C | The parts lock does not cover `POST /api/jobs` | `TechnicianAvailabilityService.bookJob` | Confirmed: no lock, calls `dataStore.save`. |
| ADR-019 DR-16 | 405-to-200 and search results recorded in the Decision Outcome | Decision Outcome | Partly. The effect is stated; the two search results are only in the DR row (new DR-19). I did not run the searches. |
| ADR-019 DR-17 | Fallback P2 via superseding ADR; AC-18 check before the controller task | Decision Outcome controller rule | Confirmed in text. The Spring routing premise is unverified (AC-18 is the check). Fallback also touches ADR-018's first rule (new DR-20). |
| ADR-019 DR-18 | Spec and plan do not place the `GET` on `JobController` | `spec.md` sections 1 to 11, `workflow-plan.md` | Partly. No such wording in what I read; the end of spec section 12 was not read. `workflow-plan.md` section 1 still says "one controller method, one service method", which is stale (carry-over below). |

I found no earlier resolution that is wrong. Two ADR-019 resolutions overstate where a result is recorded (DR-16 text, DR-17 reach).

## 4. New review rows

Added to the ADR Design review tables, `Raised by: reviewer-agent (design)`, Status Open, Resolution empty.

| ADR | Row | Severity | Item |
|---|---|---|---|
| ADR-018 | DR-10 | Minor | Premise test `percentEncodedPaddingArrivesDecoded`: asserted values depend on the harness. Name real HTTP on the random port, not MockMvc `.param`. |
| ADR-018 | DR-11 | Question | Malformed percent escapes, illegal characters or invalid UTF-8 are handled by the container before the controller. Known gap or add a case? Default: record observed behaviour, known gap. |
| ADR-018 | DR-12 | Minor | NFR-2 is a body driver but missing from `drivers` and the index cell. |
| ADR-019 | DR-19 | Minor | The 405 and frontend search results are not in the Decision Outcome, only in the DR-16 row. |
| ADR-019 | DR-20 | Minor | The P2 fallback needs a superseding ADR that also changes ADR-018's first rule. |

Counts: Blocker 0, Major 0, Minor 4, Question 1. No Blocker or Major is open on either ADR after the earlier rows (all Resolved) and these five.

## 5. Readiness for the owner to accept

Both ADRs are ready to accept. The decisions follow from the named drivers, each option has a real disadvantage, the two earlier Blockers (ADR-019 DR-8) are resolved by the owner's choice and the text is consistent with the source I read, and the unverified claims are marked with named checks. The open rows are wording and traceability. The Architect can resolve DR-10, DR-12, DR-19 and DR-20 in one pass without changing a decision. The owner can accept with them open if he records that choice.

Needs an owner answer:

* ADR-018 DR-11 (Question): malformed query text. Default: known gap, one observed-value record.
* Acceptance itself: both ADRs have an empty `decision-makers` and a date taken from the repo records because no clock was available. Record the real date and name at acceptance.
* Premises accepted unverified, to be checked in the build: Spring does not report "Ambiguous mapping" for two controllers on `/api/jobs` (AC-18), the five ADR-018 premise tests, and the `toArray` copy claim (Tester probe, not a gate).

## 6. Carry to plan and Developer

1. Verification tasks before the controller task, owned by the Tester: the five `Feature5ParameterBindingPremiseTest` tests (ADR-018) and the AC-18 context-start check (ADR-019). The controller task depends on all of them.
2. New files only: `JobListController`, `JobListService`, `JobPage` (package `dto`), `JobListParameters` (package `controller`, own unit-test class). No edit to `JobController`, `TechnicianAvailabilityService`, `MockDataStore`, `TechnicianController`, or any file under `backend/src/test` that exists at baseline (AC-12, AC-19; owner ruling on ADR-019 DR-9).
3. Copy step: `new ArrayList<>(store.getAllJobs())` or `toArray`; no `stream()`, `forEach` or loop over the live view; drop nulls; sort by `id`; slice with `long` arithmetic; no lock; no `setStatus(` or `save(`. Code review checks this by grep.
4. Check order and errors: reader first (FR-11 order, `InvalidRequestException`, name the parameter, no value echoed), then `NotFoundException` "No technician with id N" using `MockDataStore.findTechnician(Long)`. No change to `ApiExceptionHandler`. `JobListService` depends on `MockDataStore` only.
5. Tests to write (Tester, new files): `unknownQueryParametersAreIgnored` (no AC); null-tolerance unit test with `spy(new MockDataStore())` and `doReturn(...).when(store).getAllJobs()`; reader unit tests per FR-18 rule; best-effort concurrency probe (evidence only); one timed request for NFR-4 (non-gating).
6. Developer repeats the search for `JobController` before the build. A hit on a class this design changes goes back to the Architect.
7. Baseline run and baseline commit before the first code change (A-6, AC-12, AC-19). The workflow plan's open plan-review rows (RV-1 to RV-9, especially RV-6 on who records the baseline and when) are the planner's input. `workflow-plan.md` section 1 still reads "one controller method, one service method"; the planner should use the ADR file list above.
8. Renumbering at merge (ADR-018-Q-2): file names, H1s, `_index.md` rows, cross-references, and the Feature 5 Developer gate paragraph.
9. A later `sort` (D-1) changes the reader and the sort step only; the ignore-unknown-parameters rule has no spec row yet (optional BA change).

---

# Redo for spec v2.2 (ADR-018, ADR-019 rechecked)

Stage: design-review, redo after spec v2.2 (rework cycle 1 of 2). Maker: reviewer-agent (design mode). Human gate: yes. Sections 1 to 6 above are the first pass and stay as written. This section approves and accepts nothing. ADR-018 and ADR-019 are `accepted` already and are not edited. The owner decides acceptance of the recheck and the answers to the Questions at the gate. I did not run any state command and did not set `accepted` or `Approved`.

## R1. Subject and what was read

| Item | Read |
|---|---|
| `design/adr-recheck.md` | Sections 1 to 10 and its Design review table (DR-21 to DR-28 and the check rows) |
| `ai-sdlc/workflows/feature.yaml` | `adr` and `design-review` stages: maker reviewer-agent, `approval: true`, output kind `section` in `adr`, gate "adr stage done" |
| `ai-sdlc/stages/README.md` | Rules for guides. There is no `design-review.md` guide under `ai-sdlc/stages/design/` (only `solution-design.md` and `technical-design.md` are named for `adr` and `plan`), so this section follows the workflow definition and the first-pass layout |
| ADR-018, ADR-019 | Not re-read in this pass. Their content is taken as the recheck quotes it, and the earlier checks in sections 1 to 3 above still apply |
| Session evidence taken as given, not re-run by me | Gate Architect PASS, `state check` OK (product session) |

Not run: any command, search, test or state command. The recheck's own "not done" list (no grep, no `gate`, no JDK or Spring behaviour run) still applies.

## R2. Do the ADRs stand under spec v2.2

Yes, as the recheck finds and as the reviewer rows in `adr-recheck.md` confirm. No Blocker was raised against ADR-018 or ADR-019, and no ADR-020 is needed.

| ID | Item | Severity | Comment |
|---|---|---|---|
| — | ADR-018 under v2.2 | n/a | Stands. `sortBy` and `sortDir` are two more parameters of the kind it already decides (raw text map, one strict reader, repeat then value check, 400 naming the parameter, FR-11 order). The "four" wording is v0.3 wording; the rule behind it is unchanged. |
| — | ADR-019 under v2.2 | n/a | Stands. The sort is one more step on the private copy, after the filter and before the slice. No lock, no store edit, no edit to `JobController` or an existing test. Null element versus null field is distinguished. |
| — | Binding rules (recheck section 4) | n/a | The comparator, null-last, status read-once, null-safe filters and the AC-34/AC-37 seam are binding rules, not ADRs. This depends on the owner's answer to DR-22. |
| — | Verified by the reviewer | n/a | Comparator, parameters, null filter fields, AC-34/AC-37 seam facts, RV-13 route and carried items were checked against source and spec in `adr-recheck.md`. Findings are in the rows below. |

## R3. Carried rows (owner decision: carry all to plan, no architect fix now)

The owner decided to carry every open row below to the plan stage. The Architect does not change `adr-recheck.md` or `_index.md` now. "Carried" does not mean resolved. Each row stays Open in `adr-recheck.md` until its answer is recorded.

| ID | Item | Severity | Comment |
|---|---|---|---|
| DR-21 | Named types for `sortBy` and `sortDir` not specified (recheck 4.1 (2), 4.4) | Major | Open, carried to plan. The closed type has no name or package. The Tester's contract in 4.4 cannot be used until it does, and an enum in `controller` imported by `JobListService` in `service` breaks package-by-layer. The plan's interface task must fix the type names and packages (for example in `model` or `dto`), or state that the service takes validated text and resolves it, and must put the signature in 4.4 terms before the Tester's task. No build task may start before that. |
| DR-22 | Status read once: binding rule or ADR-020 (recheck 4.3 (3), OQ-A) | Question | Open, carried. Owner answer needed at the gate. Default in the recheck: rule, no ADR-020. If the owner answers ADR-020, the architect writes it before the plan is approved. |
| DR-23 | AC-34 and AC-37 proved on the service, not through `GET /api/jobs` (recheck 4.4, OQ-B) | Question | Open, carried. Owner answer needed. The gap applies to AC-37 only ("requested as a filter"); AC-34 itself allows a separate store or a unit-level test. Default: accept, spec text unchanged. Reject sends the spec to v2.3, the last rework cycle. |
| DR-24 | Section 4 must be cited as binding next to ADR-018 and ADR-019 | Minor | Open, carried. Plan tasks reference recheck section 4 by number, so a Developer reading the two ADRs alone does not see only the v0.3 wording. |
| DR-25 | Five first-pass rows stay Open in the accepted ADR files | Minor | Open, carried. ADR-018 DR-10, DR-11, DR-12 and ADR-019 DR-19, DR-20 are answered in recheck section 9. The ADR files are not edited, so the rows show Open there. The owner's acceptance records their closure in a History entry. ADR-018 DR-11 (malformed percent escapes) is a Question the owner's earlier "known gap" decision answers. |
| DR-26 | Recheck header and section 10 evidence lines are out of date | Minor | Open, carried. They say no gate or state check ran. The product session has since run gate Architect (PASS) and `state check` (OK). The plan stage or the Architect annotates this when the file is next touched. |
| DR-27 | `_index.md` last "Considered" row states "no ADR-020" as settled | Minor | Open, carried. Reword to "proposed, pending owner acceptance" and update once the owner answers DR-22. `_index.md` is not changed in this pass. |
| DR-28 | Plan stage must handle `plan.md` Approved at v0.3 and workflow-plan RV-10, RV-12 | Question | Open, carried. Owner or orchestrator names who sets `plan.md` to `In Review` (or superseded) and when. Until then the Developer gate can pass on a plan with no sort tasks. |

## R4. What the plan stage must handle

| ID | Item | Severity | Comment |
|---|---|---|---|
| — | Plan input: DR-21 types | Major | The plan has an interface task before the Tester's test task. It fixes the sort field and direction types (name, package, who converts text to the type) and the service method signature. The isolated-store recipe in recheck 4.4 goes in the same task. |
| — | Plan input: DR-28, `plan.md` stale | Question | `plan.md` is `Approved` at v0.3 and has no sort tasks. It is set to `In Review` (or superseded) before or as the plan stage starts. The Developer gate described in `_index.md` checks only ADR acceptance and `plan.md` Approved, so a stale plan can pass it. |
| — | Plan input: workflow-plan RV-10 | Minor | Baseline gate claim. The plan's first build task records the baseline commit and report names, and the plan does not claim the gate enforces the baseline unless the orchestrator confirms it. |
| — | Plan input: workflow-plan RV-11 | Minor | Requirements missing from slices. The recheck's slice proposal (S-1 to S-5) is input only. The plan settles whether the reader's first cut sits in S-1 or S-2 is split. |
| — | Plan input: workflow-plan RV-12 | Question | Same hazard as DR-28 (stale `plan.md`). Handled by one action, recorded once. |
| — | Plan input: DR-24, DR-25 | Minor | Tasks cite recheck section 4 by number. Renumbering at merge (ADR-018-Q-2) also covers `_index.md` text and the ADR drivers that stop at FR-18. |

These are plan inputs, not new review rows. Their severity repeats the row they come from.

## R5. Counts and verdict

Counts of open rows from the redo (DR-21 to DR-28), all carried to plan:

| ID | Item | Severity | Comment |
|---|---|---|---|
| — | Open Blocker | Blocker | 0 |
| — | Open Major | Major | 1 (DR-21) |
| — | Open Question | Question | 3 (DR-22, DR-23, DR-28) |
| — | Open Minor | Minor | 4 (DR-24, DR-25, DR-26, DR-27) |

First-pass rows (ADR-018 DR-10 to DR-12, ADR-019 DR-19, DR-20: 4 Minor and 1 Question) are answered in recheck section 9 and remain Open in the accepted ADR files by design. They are not in the counts above. The owner closes them with the acceptance entry (DR-25).

Verdict: ADR-018 and ADR-019 stand under spec v2.2 and are ready for the owner to accept the recheck outcome. No Blocker is open. The one Major (DR-21) does not change a decision. It is a plan input and must be done before the Tester's task, so carrying it to plan is consistent with the severity. The three Questions need the owner's answers at the gate: DR-22 (rule or ADR-020), DR-23 (accept the service-level proof for AC-37), DR-28 (who sets `plan.md` back to `In Review`, and when). If the owner answers "ADR-020" to DR-22 or rejects DR-23, the stage returns to the Architect or the BA and this verdict changes.

Recorded owner decision (in the chat brief, not a sign-off): carry all rows to plan, no architect fix now. Acceptance and approval are not recorded here. The owner records them at the gate.
