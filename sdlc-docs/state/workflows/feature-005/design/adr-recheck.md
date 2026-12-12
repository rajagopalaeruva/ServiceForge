# Feature 005: ADR recheck for spec v2.2

Stage: adr (redo after spec change, rework cycle 1 of 2). Owner: architect-agent. Checker: reviewer-agent (design mode). Human gate: none at this stage; the owner accepts the outcome at design-review.
Status: proposed (a recheck, not an ADR). Nothing here sets `accepted` or `Approved`.
Inputs: `spec.md` v2.2, ADR-018 (read in full), ADR-019 (read in full), `_index.md`, `planning/workflow-plan.md`, `planning/stories.md`, `ai-sdlc/workflows/feature.yaml`, `ai-sdlc/stages/design/solution-design.md`, `MockDataStore.java`, `Job.java`.
Not done: no search tool was available (no grep), so counts and "no other hit" claims are not re-run; where this file repeats an earlier search it says so. No command was run (no shell): `pipeline.py gate --role Architect`, `state check` and the tests were not run. No earlier recheck file was found at `design/adr-recheck.md`, so the layout here is my own.

## 1. Verdict

ADR-018 and ADR-019 still hold under spec v2.2. Neither is contradicted. No new ADR is written, so there is no ADR-020.

Reasons in one line each:
* ADR-018 chose "raw text map, one strict reader, FR-11 order, 400 through the shared handler". `sortBy` and `sortDir` are two more parameters of the same kind (repeat, padding, empty, case, closed value set). Its own Consequences name "a later `sort` parameter adds a checked parameter and a new FR-11 position" as a follow-up.
* ADR-019 chose "new `JobListService`, one unlocked copy, filter and sort and slice the copy, new `JobListController`". Its Consequences name "a later `sort` parameter changes the sort step on the copy only". Nothing in the six-field comparator, null-last, `size`>100 or the isolated data set needs a lock, a store edit, an edit to `JobController` or an edit to an existing test.
* The comparator, null placement and sort-key reading are real design points but they fail the significance test (section 5): one obvious answer under FR-22, FR-27 and FR-28, local to one class, easy to change. They are recorded as binding rules in section 4, not as an ADR.

One finding needs the owner's eye (section 6, OQ-A): a status sort reads a mutable field. The rule in 4.3 handles it without an ADR.

## 2. ADR-018 against spec v2.2

| ADR-018 text | What v2.2 needs | Result |
|---|---|---|
| Option A: raw `MultiValueMap`, one strict reader, FR-11 order | FR-11 appends `sortBy`, `sortDir` after `size` | Holds. Extension inside Option A. |
| "Four parameters", "holder of the four validated values", "looks up only the four names" | Six names: `status`, `technicianId`, `page`, `size`, `sortBy`, `sortDir` | Wording is v0.3. Read "four" as "the parameters FR-11 lists". The rule behind it (look up only the defined names, ignore the rest) is unchanged. The ADR's own Consequences anticipated this. Not a contradiction. |
| Per parameter: repeated gives 400; present and not accepted gives 400; empty is present | FR-23 (empty, padded, wrong case, not in set), FR-24 (repeated) | Same mechanism. `sortBy` must equal one of six names exactly; `sortDir` must equal `asc` or `desc` exactly. A bare `sortBy` or `sortDir` counts as present and empty (400), as ADR-018 already rules for bare `status`. |
| `size` range-checked 1 to 100, message names `size` | FR-25, AC-31: 101 and 1000 give 400, no clamping | Already ADR-018's behaviour. No change. |
| Ignore every other name, case-sensitive; test `unknownQueryParametersAreIgnored` | FR-29 makes it a requirement: `sort`, `sortby`, `order`, `foo` ignored; AC-33 | Holds. The v0.3 "spec gap" is closed by FR-29. `sort=id` stays ignored because the name is `sortBy`. The named test now has AC-33 beside it. |
| 400 via `InvalidRequestException`, message names the parameter, value not echoed | NFR-1, AC-29, AC-30, AC-32 | Holds. |
| Unknown technician after all parameter checks | FR-11: 404 after `sortDir` | Holds. The reader runs all six checks before the service looks up the technician (AC-32 cases with `technicianId=999`). |
| Premise tests (raw map keeps empty and repeated values; percent-decoding) | `sortBy=%20id`, `sortDir=%20asc` (AC-29) | No new premise. Same raw-map behaviour. The two A-premises already cover it. |
| Revisit when: "`sort` is added (D-1)" | Trigger fired | Checked, not reopened: no Spring or Boot upgrade, no second list endpoint, premises unchanged. |

Traceability gap (not a contradiction): ADR-018 `drivers` stops at FR-18 and has no FR-19 to FR-25, FR-29. The ADR is immutable. The link for the new IDs is section 7 of this file, until the ADRs are renumbered at merge.

## 3. ADR-019 against spec v2.2

| ADR-019 text | What v2.2 needs | Result |
|---|---|---|
| Option A: new `JobListService`, copy once, drop null elements, filter, sort, slice, no lock | Six-field sort, direction, null-last, tie-break, filters before sort before paging (FR-26) | Holds. The sort step grows. The read strategy is unchanged. |
| "Order is an explicit sort by `id` ascending on the copy" | `id` ascending is now the default (FR-2) and the tie-break (FR-22) | Holds as the default case of the same comparator. |
| "Drops null elements from the copy" | FR-28, FR-30: a job whose field is null | Different things. The ADR drops a null list element (a race artefact). v2.2 concerns a `Job` object with a null field. The first is removed before the filter and sort, so the comparator never sees a null `Job`. The second is handled in the comparator and the filter (4.2, 4.3). |
| Rule: filter and slice on the copy, `long` slice arithmetic | `page=2147483647` (AC-21) | Unchanged. |
| Controller placement P1 (`JobListController`), `JobController` and `BookingOverlapRegressionTest` unedited | Owner decision repeated | Holds. Sort adds no constructor change anywhere. |
| G-6 accepted (ADR-019-Q-1) | Owner: G-6 exposure accepted | Holds. Sorting does not make the copy step racier. The status sort-key point is 4.3. |
| Consequences: "every request copies the whole list" | Sort adds n log n on the copy | No measurement, none claimed (NFR-4 stays a non-gating timed request). |
| Revisit when "`sort` and search are added (D-1)" | Trigger fired for sort | Checked, not reopened: the reasons for A over B to F do not depend on sort. |
| `JobPage` type, `long` arithmetic: "rules, not decided options" | Unchanged | Holds. |

`drivers` omits FR-19 to FR-30 and AC-24 to AC-37; same traceability note as above.

## 4. Binding rules for the plan and the Developer

These rules extend ADR-018 and ADR-019. They do not change a decision. If the Developer finds that one cannot be followed, the Developer stops and returns to the Architect.

### 4.1 Parameter reader (ADR-018 extended)

1. `JobListParameters` reads six names, in this order: `status`, `technicianId`, `page`, `size`, `sortBy`, `sortDir`. For each: repeated gives 400 naming it, then a bad value gives 400 naming it. It stays one class in `controller`. The plan sizes the larger class and its test class.
2. `sortBy` is accepted only if it equals `id`, `technicianId`, `customerName`, `startTime`, `endTime` or `status` exactly (A-8). `sortDir` only `asc` or `desc`. The reader turns the text into a closed type (an enum or equivalent) so the service gets a typed value and cannot see free text.
3. Absent `sortBy` and absent `sortDir` reach the service as "absent". The service resolves them: `sortBy` absent means `id` (FR-2, FR-21); `sortDir` absent means `asc` (FR-20).
4. Names other than the six are never looked up (FR-29).

### 4.2 Sort (ADR-019 extended)

1. The sort lives in `JobListService`, on the private copy, after the filter and before the slice (FR-26). One comparator code path serves every case, including the default (`id` ascending) and `sortDir` without `sortBy` (FR-21). Where the comparator is declared inside the service (private method, nested class) is the Developer's choice.
2. The comparator is built in this shape: value comparison for the chosen field, then the direction applied to that value comparison only, then null handling outside the direction, then `id` ascending as the last key. The direction must never be applied to the whole chain. Reason (the hazard in workflow-plan WR-12): reversing a chain that has "nulls last" puts nulls first and flips the `id` tie-break. A reviewer checks this by reading and AC-25, AC-27 and AC-34 check it by result.
3. Value comparison per field (FR-27): `id` and `technicianId` as numbers (`Long` natural order); `startTime`, `endTime` chronologically (`LocalDateTime` natural order); `customerName` with `String` natural order (case-sensitive: not `compareToIgnoreCase`, not a `Collator`); `status` by `JobStatus` declaration order (enum natural order), never by name.
4. Null (FR-28): a null sort value comes after every non-null value in both directions. Jobs with a null value order among themselves by `id` ascending in both directions.
5. `id` is never null in a store job (A-11). Ids are unique (sequence), so the order is total and a stable `List.sort` on the copy is enough (FR-22).
6. The service does no range check on `size`. The reader owns 1 to 100 (ADR-018). The service takes validated values only.

### 4.3 Filters and the status sort key (ADR-019 extended)

1. The filter compares null-safely. A job with a null `status` never matches a `status` filter. A job with a null `technicianId` never matches a `technicianId` filter. With no filter, such a job is kept and counted (FR-5, FR-30). Neither case can throw.
2. The service must not call `MockDataStore.getJobsForTechnician` (it dereferences `getTechnicianId()` and would throw on a null `technicianId`) and must not call `findJob`. It reads jobs only through `getAllJobs()` (ADR-019) and the technician only through `findTechnician(Long)`, which reads `getId()` of technicians only. Read from the source, nothing run.
3. Status is the only field of `Job` that changes after construction (`volatile`, set by the status change; all other fields are `final`). A comparator that reads `job.getStatus()` on every comparison can see two values for one job during one sort, and an inconsistent order can make `List.sort` throw "Comparison method violates its general contract" (JDK behaviour from knowledge, not tested; it needs a concurrent status change during the sort). Rule: after the copy and the null-element drop, read each job's `status` once, keep the pair (job, status) privately, and filter and sort on that value. The items returned are the `Job` objects, so a later serialisation can show a newer status. That is within EC-12 and the accepted G-6 exposure. This costs one small private holder in the service.

### 4.4 Seam for AC-34 and AC-37 (answers spec RV-43 and the workflow-plan section 5 point 4)

The tests run on an isolated data set that no other test and no request to the shared application can reach, with no job carrying a null field in the shared store or context (A-11, R-7).

* How: the test builds its own store with `new MockDataStore()`. The class has no explicit constructor, so it has a public no-arg one (read from the source). It is not the Spring bean. Calling `seed()` (public) on it adds technicians 1 to 3 and three non-null jobs, so "an existing technician" for AC-37 and "jobs with non-null values" for AC-34 come from the seed. `save(Job)` adds any `Job` without validation, and the `Job` constructor accepts null for every argument (read from `Job.java`), so the test adds jobs with null `technicianId`, `customerName`, `startTime`, `endTime` or `status`. Ids come from `nextJobId()`. `Job` and `MockDataStore` are not changed. No mock or spy is needed.
* Which class: `JobListService` constructed over that store (ADR-019: its only dependency is `MockDataStore`). The test calls the service's one list method with already-validated values: optional `status`, optional `technicianId`, optional `sortBy`, optional `sortDir`, `page`, `size`.
* Observable outcome: the returned `JobPage` (`items` in order, `totalItems`, `totalPages`) and no exception. For AC-34: for each of the five sortable nullable fields and each direction, both null-valued jobs come after every non-null one and in `id` ascending order between them. For AC-37: each of the three status values, and `technicianId` of an existing technician, gives a page that holds no null-field job for that filter and throws nothing; with no filter `totalItems` counts both null-field jobs.
* `size`: the isolated set is small, so one page with `size` 100 holds it. The service is called with 100, which the reader would also accept.
* Contract for the Tester (answers workflow-plan RV-17): the Tester does not read the implementation. The plan names the service's method signature and the isolated-store recipe above in an interface task that runs before the test task. The exact method name is not fixed here (the class names in ADR-019 are working names).
* Honest level: AC-34 and AC-37 say "requested", but they run below the HTTP layer. So FR-28 and FR-30 are proved on the service, not through `GET /api/jobs`. The reader, controller and JSON are not in that path. Non-null ordering is proved through HTTP by AC-24, AC-25, AC-27 and AC-35. The null-field case through HTTP is not tested, because that would need a null-field job in the shared store, which R-7 forbids. This is the gap the owner is asked to accept (OQ-B).

## 5. Decision points considered and not written as ADRs

| Point | Options | Why no ADR |
|---|---|---|
| Comparator shape and null-last in both directions (FR-22, FR-27, FR-28) | (a) direction on the value comparison, nulls last outside it, `id` last. (b) `nullsLast(...).reversed()` for `desc`. | (b) fails FR-28 and FR-22 for `desc`, so there is one valid answer. Local to one class, trivial to change. Recorded as rule 4.2. |
| Where the sort lives | (a) in `JobListService` on the copy. (b) in `MockDataStore`. (c) in the controller. | ADR-019 already chose (a) over the store for the filter and order (its Option E) and says sort changes that step only. Not new. |
| Reading the status sort key once | (a) snapshot per request. (b) read the live field in the comparator. (c) lock. | (c) is ruled out by ADR-019 (Option C). (a) is cheap, local and reversible. Recorded as rule 4.3. If the owner wants this promoted to an ADR, say so (OQ-A). |
| Typed sort field in the reader | enum vs raw text in the service | Naming and layering inside ADR-018's reader. |
| Test level for AC-34, AC-37 | service on a separate store vs a spy on the shared store vs HTTP | A test-design choice inside the owner's decision ("isolated data set, not the shared store"). Recorded as 4.4. |
| Where `GET` lives next to `POST`, `JobPage`, `long` arithmetic, FR-11 order | | Already in `_index.md` as considered (Feature 5). Unchanged. |

## 6. Questions for the owner

| ID | Question | Options and effect | Proposed default |
|---|---|---|---|
| OQ-A | Rule 4.3 (3) reads the status of each job once before sorting. Keep it as a binding rule in this recheck, or write it as ADR-020 (proposed) so it gets its own design review? | Rule: no new ADR, no extra review step. ADR-020: another review and accept cycle, a record that survives renumbering. | Rule |
| OQ-B | Accept in writing that AC-34 and AC-37 are proved on the service and not through `GET /api/jobs` (4.4), and that the spec text ("requested") stays as is? | Accept: no spec cycle. Reject: BA revises the spec (v2.3, rework cycle 2 of 2, the last). | Accept (this matches your decision that null-last is tested on an isolated data set and that no internal class is named in the spec) |

## 7. Traceability for the new requirements

| New ID | Where it is decided or checked |
|---|---|
| FR-19, FR-20, FR-23, FR-24, FR-29 | ADR-018 (reader), 4.1; AC-29, AC-30, AC-32, AC-33 |
| FR-21, FR-22, FR-26, FR-27 | ADR-019 (sort step), 4.2; AC-24, AC-25, AC-27, AC-28, AC-35 |
| FR-25 | ADR-018 (size range, no clamping); AC-31 |
| FR-28 | 4.2 (4), 4.4; AC-34 |
| FR-30 | 4.3 (1), (2), 4.4; AC-37 |
| FR-12 | ADR-019 (no state change, no lock); AC-15, AC-36 |

## 8. RV-13 (workflow-plan): which artefact satisfies `adr` and `design-review`

* `adr` output (kind `adr` in `feature.yaml`): the product ADR files for feature 5, which are ADR-018 and ADR-019 (accepted, `feature: 5` in their front matter, and rows in `_index.md`). This recheck is the stage's supporting document (the stage guide `design/solution-design.md` names a file under `design/`). It is not an ADR and has no ADR status. Whether `pipeline.py gate --role Architect` passes was not run here: the orchestrator runs it.
* `design-review` output (kind `section` in `adr`): the reviewer's rows for this stage go in the "Design review" table at the end of this file. ADR-018 and ADR-019 are accepted and are not edited, so no rows are added to them. The reviewer reviews this recheck, and the owner accepts the outcome by an entry in this file's History. Whether the state check accepts a review section outside an ADR file is unverified: the orchestrator confirms, or records the route in `audit.md`.
* If the reviewer or the owner finds a contradiction in section 2 or 3, the next step is ADR-020 (proposed, superseding the relevant part), numbered by the orchestrator through `next_id.py adr`.

## 9. Carried items

### ADR design-review rows left open (answered here; ADR text is not edited)

| Row | Answer |
|---|---|
| ADR-018 DR-10 (premise test harness) | Not an ADR change. The plan's premise task `percentEncodedPaddingArrivesDecoded` runs against a real HTTP request on the random port (A-3), not MockMvc `.param(...)`, and names the harness in the test description. The `%20id` and `%20asc` cases of AC-29 are checked the same way. |
| ADR-018 DR-11 (container-level bad escapes, invalid UTF-8) | Known gap, as the owner decided. The Tester records the observed behaviour once as evidence. No requirement, no AC. |
| ADR-018 DR-12 (NFR-2 in the body but not in `drivers`) | Traceability slip only, no decision depends on it. Left as is; fixed when the ADRs are renumbered at merge. |
| ADR-019 DR-19 (405 and frontend search results only in the DR-16 row) | The DR-16 row is the record: no backend test asserts 405, and no frontend file mentions `api/jobs` (orchestrator search, not re-run here). The Developer repeats the search before the build, as ADR-019 already requires. |
| ADR-019 DR-20 (fallback P2 must cover ADR-018's first rule) | Confirmed and now binding: if the same-path premise fails, the superseding ADR covers both ADR-019's controller placement and ADR-018's first rule (the raw-map method moves to `JobController` too). The Developer's "stop and return" covers both. |

### From the user-stories review

| Row | Answer or route |
|---|---|
| RV-1 (personas) | Orchestrator records the deviation in `audit.md` (workflow-plan OQ-7). Not a design matter. |
| RV-5 (US-4 too large) | Design view: the reader (4.1) carries the input rules and the service plus controller carry order, 404 and read-only. Both sit in one unit. The split of stories stays with the owner (OQ-5). |
| RV-6, RV-7, RV-8 | Nothing for design. NFR-2 is checked by code review of the diff (no new dependency; no file edited in `MockDataStore` or `TechnicianAvailabilityService`). |
| RV-9 (which spec section governs links) | Owner question (workflow-plan OQ-4). No design impact. |

### From the spec review (RV-43 to RV-49)

| Row | Answer or route |
|---|---|
| RV-43 (Major, AC-34 and AC-37 wording) | Seam and level fixed in 4.4. Residual wording gap goes to the owner as OQ-B. The spec is not edited. |
| RV-44 (FR-30 says 200, unknown technician gives 404) | AC-37 uses an existing technician, so 404 does not arise. FR-30 is read as "for an otherwise valid request". The FR-11 order is unchanged. |
| RV-45 (AC-36 data, copies not live views) | Tester task in the plan: at least 2 jobs for technician 1 or 2 whose `customerName` and `startTime` order is the reverse of `id` order, and recorded copies. No design impact. |
| RV-46 (A-1 applies to more ACs) | Plan section 7 already says so. The sorted ACs (AC-24, AC-25, AC-27, AC-35, AC-36) read the shared store, so no parallel runs. |
| RV-47 (Verifies cells and traceability) | Plan and test stage. No design impact. |
| RV-48 (null-field job outside the isolated set) | Review stage item: the test diff is checked for a `Job` built with a null argument outside the isolated set. 4.4 gives the isolated recipe, so the reviewer can tell it apart. |
| RV-49 (FR-12 against v0.3) | The owner decided that FR-12 is reverted to the v0.3 wording. I could not compare against the v0.3 commit (no git tool here). ADR-019 reads FR-12 as "no state change on any request", which both wordings allow. Nothing to do in design. |

### From the workflow plan (old RV-1 to RV-9 and new RV-10 to RV-21)

| Row | Answer or route |
|---|---|
| Old RV-1 to RV-9 | Plan-level, answered in the plan's section 12. Relevant here: RV-5 and WR-6 (Spring conversion is an assumption) stay moot because ADR-018 reads raw text; RV-9 (migration safety for `JobPage`) is unchanged, since `Job` is unchanged. |
| RV-10 (baseline gate claim) | Not decided here. I did not read `pipeline.py`. The ADR index paragraph describes the Developer gate as "ADR-018 and ADR-019 accepted and `plan.md` Approved". Proposed: the plan's first build task S-0 records the baseline commit and the report names in `plan.md`, and its done check shows them; drop the claim that the gate enforces the baseline unless the orchestrator confirms it. Plan stage. |
| RV-11 (requirements missing from slices) | Design view for the plan stage: S-1 builds the controller, service, `JobPage`, filters, paging, 404 and read-only; S-2 builds the reader for all six parameters (FR-9, FR-11, FR-17, FR-18, FR-23, FR-24, FR-25, FR-29, NFR-1); S-3 the sort; S-4 the isolated tests; S-5 regression evidence plus AC-23 (NFR-5) and AC-15 and AC-36. S-1 then needs the reader's base for the filters, so the reader's first cut (four names) goes into S-1 or S-2 becomes S-1b; the plan stage settles it. Plan stage. |
| RV-12 (`plan.md` is stale and `Approved`) | A real hazard: the Developer gate described in `_index.md` checks that `plan.md` is `Approved`, so it can pass on a v0.3 plan with no sort tasks. Proposed: the plan stage's first action sets `plan.md` to `In Review` (or marks it superseded), done by the plan's maker or the orchestrator with `state` commands. I did not touch `plan.md`, as this stage does not read it. |
| RV-13 | Section 8. |
| RV-14 (what was "option 2" at spec sign-off; OQ-1, OQ-2, OQ-6) | Owner and orchestrator. I did not read the sign-off row. From this task's brief, the owner has since decided: isolated data set (OQ-1 direction), FR-12 at v0.3 wording (OQ-6). OQ-B above records the one part still open. |
| RV-15 (OQ-6, FR-12) | Covered by the owner decision on FR-12. |
| RV-16 (name and date on WQ answers) | Orchestrator edit in the plan. |
| RV-17 | Section 4.4 (contract for the Tester). |
| RV-18 (US-4, US-6 dependency cycle) | Design view: the reader (input rules) is built before the sort. Order S-2 then S-3, US-4 accepted last. Plan stage adds the sentence. |
| RV-19 (diagram validation) | Orchestrator. No diagram is made in this stage. |
| RV-20 (traceability gap route) | Proposed: if `traceability --strict` blocks, the owner decides a `--waive` list with the reason written in the test evidence. Test stage. |
| RV-21 | Reviewer's confirmation. Nothing for design. |

## 10. Checks run and not run

Read: the files listed at the top. Not run: any command, any test, any search, `gate`, `state check`. Claims about Spring, the JDK sort and the container are from knowledge, not tested; the status-sort rule in 4.3 (3) is the only one that rests on JDK behaviour, and it is a cheap precaution whether or not the behaviour is real.

## Design review

Filled in by the Reviewer agent (design mode). The Architect writes each Resolution.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-21 | 4.1 (2) and 4.4 (Which class, Contract for the Tester) | Major | The service takes `sortBy` and `sortDir` as "a closed type (an enum or equivalent)" but the type, its name and its package are not fixed. 4.4 also expects the Tester to call the service with those typed values without reading the code, so the contract cannot be used yet. Layering: `JobListParameters` is in `controller`; if the enum lives there, `JobListService` (in `service`) imports from `controller`, against package-by-layer in `AGENTS.md`. Resolve: say which package holds the sort field and direction types (for example `model` or `dto`), or that the service takes validated strings and resolves them itself, and name the types in 4.4 so the interface task has something to fix. | reviewer-agent (design) | | Open |
| DR-22 | 4.3 (3), section 5 (reading `status` once), OQ-A | Question | Needs an owner answer: keep the one-time `status` read as a binding rule in this file, or write it as ADR-020. Reviewer view: it is a concurrency rule about the same unlocked read that ADR-019 compared in options B, C and D and whose exposure the owner accepted (ADR-019-Q-1), so the owner should choose knowingly. The facts check out against source (`Job.status` is `volatile`, every other field is `final`). The `List.sort` contract-violation claim is JDK behaviour, marked as knowledge and not tested. Proposed default in the file: rule. No objection to the default. | reviewer-agent (design) | | Open |
| DR-23 | 4.4 (Honest level), OQ-B | Question | Needs an owner answer: accept in writing that FR-28 and FR-30 are proved on the service and not through `GET /api/jobs`. Two points for the owner. (a) AC-34 itself allows it ("a separate store instance, or a unit-level test of the ordering"), so for AC-34 the spec text and the seam agree. (b) AC-37 says "requested as a filter", so only AC-37 differs from the seam; the gap is narrower than 4.4 states. The recheck should say which AC the gap applies to. | reviewer-agent (design) | | Open |
| DR-24 | Sections 2 and 3 ("four"), `_index.md` Developer gate paragraph | Minor | ADR-018 says "holder of the four validated values" and "looks up only the four names". ADR-019 says the service "sorts by id". Both are accepted and cannot be edited, and the recheck reads them with section 4. The Developer gate paragraph in `_index.md` names only the two ADRs and the plan, so a Developer reading the ADRs alone sees the old wording. State in section 4 (or the owner's acceptance entry) that the Developer and the plan cite section 4 as binding, and that the work plan tasks reference it. Not a contradiction: the rule behind each sentence is unchanged. | reviewer-agent (design) | | Open |
| DR-25 | Section 9 (ADR-018 DR-10, DR-11, DR-12; ADR-019 DR-19, DR-20) | Minor | The answers are given here, but the five rows stay `Open` with an empty Resolution in the accepted ADRs, which are correctly unedited. A reader of an ADR sees open rows. Add one sentence: the rows stay Open in the ADR files by design, and the owner's acceptance of this file records their closure (name the route, for example a History entry here). DR-11 is a Question for the owner; the answer relies on the owner's earlier decision (workflow-plan section 5 says it stays a known gap), which is acceptable. | reviewer-agent (design) | | Open |
| DR-26 | Header ("Not done"), section 10 | Minor | Both say no gate, `state check` or test was run. The product session has since run `gate --role Architect` (PASS) and `state check` (OK), and `plan` coverage fails for FR-19 to FR-30 (expected, the plan is redone). Update or annotate so the evidence line matches what was run. The earlier "no other hit" search claims are still not re-run. | reviewer-agent (design) | | Open |
| DR-27 | `_index.md`, "Considered but not written as ADRs (Feature 5)", last row | Minor | The row says both ADRs "still hold, no contradiction, so no ADR-020" as settled, and also "awaiting design review". The same row lists the one-time `status` read as a binding rule, which DR-22 leaves to the owner (it could become ADR-020). Reword to "proposed: ... pending owner acceptance" and update on acceptance. The row is the only change to `_index.md`: the ADR-018 and ADR-019 rows, drivers and Developer gate text are unchanged. | reviewer-agent (design) | | Open |
| DR-28 | Section 9 (workflow-plan RV-10, RV-12) | Question | The answers are proposals ("Proposed:"), not decisions. RV-12 is a live hazard: with ADR-018 and ADR-019 accepted and `plan.md` still `Approved` at v0.3, the Developer gate for Feature 5 can pass with no sort tasks. Orchestrator or owner to say who sets `plan.md` to `In Review` (or superseded) and when, before the `plan` stage. The reviewer did not run the Developer gate. | reviewer-agent (design) | | Open |
| — | Check: comparator and null-last (4.2, FR-22, FR-27, FR-28) | n/a | No finding. Direction applies to the value comparison only, then nulls last, then `id` ascending, in both directions. Value orders match the source: `Job` field types (`Long`, `String`, `LocalDateTime`, `JobStatus`) and `JobStatus` declaration order `SCHEDULED`, `COMPLETED`, `CANCELLED`. `String` natural order gives `Zed` before `adam` as FR-27 needs. The null list element versus null field distinction is stated (section 3). | reviewer-agent (design) | n/a | n/a |
| — | Check: parameters (4.1, FR-11, FR-19 to FR-25, FR-29) | n/a | No finding. `sortDir` default `asc`, `sortDir` without `sortBy` sorts by `id` (FR-21), `size` above 100 gives 400 with no clamping in the reader and no range check in the service, repeat check then value check per parameter, and the 400 before 404 order for the AC-32 cases. Unknown names are ignored, consistent with ADR-018's accepted rule. | reviewer-agent (design) | n/a | n/a |
| — | Check: null filter fields (4.3 (1), (2), FR-30) | n/a | No finding. Read against `MockDataStore`: `getJobsForTechnician` calls `getTechnicianId().equals(...)` and would throw on a null `technicianId`; `findTechnician` reads technician ids only. A null-safe filter inside the service and no call to `getJobsForTechnician` is the right rule. | reviewer-agent (design) | n/a | n/a |
| — | Check: AC-34 and AC-37 seam (4.4) | n/a | No finding on the facts, apart from DR-21 and DR-23. `MockDataStore` has no explicit constructor, `seed()` and `save(Job)` and `nextJobId()` are public, `save` does not validate, and the `Job` constructor accepts null for every argument, so a separate instance carries null-field jobs and never reaches the shared bean or context (R-7). Seed gives technicians 1 to 3 and three non-null jobs. | reviewer-agent (design) | n/a | n/a |
| — | Check: RV-13 answer (section 8) | n/a | No finding. The route is stated: ADR-018 and ADR-019 are the `adr` output, this file is the supporting document and the review table sits here. The reported Architect gate PASS and `state check` OK agree with it. Not verified by the reviewer: that the state check accepts a review table outside an ADR file (taken from the product session's report). | reviewer-agent (design) | n/a | n/a |
| — | Check: ADR-018 and ADR-019 unedited, `_index.md` row | n/a | No finding from content. Both files show `status: accepted`, the owner's acceptance entry as the last History row, the v0.3 spec reference, no mention of FR-19 to FR-30, and DR-10 to DR-12 and DR-19 to DR-20 still Open with empty Resolutions. git status and diff were not run (no shell). `_index.md`: one row added to the Feature 5 considered table; ADR rows and gate text unchanged. See DR-27 for the wording. | reviewer-agent (design) | n/a | n/a |
| — | Check: carried items (section 9) | n/a | No finding beyond DR-25 and DR-28. The answers for ADR-018 DR-10 to DR-12, ADR-019 DR-19 and DR-20, spec RV-43 to RV-49, and workflow-plan RV-13, RV-17 to RV-21 are consistent with the spec, the ADRs and the source files I read. | reviewer-agent (design) | n/a | n/a |

## History

| Date | Change | By |
|---|---|---|
| 2026-12-12 | Written (redo for spec v2.2). Date is the latest date in the repo records; no clock was available. Outcome: ADR-018 and ADR-019 hold, no ADR-020. | Architect agent |
