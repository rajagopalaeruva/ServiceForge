# Feature 005 — Workflow plan (work order list with filters, sorting and paging)

Stage: workflow-planning, owner: architect-agent, checker: reviewer-agent (plan mode). Human approval: yes.
Source: `spec.md` v2.2 (Approved), `planning/stories.md` (US-1 to US-6, revised for v2.2), `ai-sdlc/workflows/feature.yaml` v0.4.0, `state.json` (rework cycle 1 of 2 for requirements). Branch: `demo/wo-list-filter`.
Status: In Review (redo after spec change v0.3 to v2.2). Not approved. Approval is recorded by the orchestrator only after the owner says so.

## 1. Summary

One new read-only endpoint, `GET /api/jobs`, with `status`, `technicianId`, `sortBy`, `sortDir`, `page` and `size` and a paged response (`items`, `page`, `size`, `totalItems`, `totalPages`). The old route `GET /api/technicians/{id}/jobs` and all its consumers stay unchanged. No frontend screen. Backend only, in-memory data, no new dependency (NFR-2).

Size, from spec v2.2: 29 FR (FR-1 to FR-15 and FR-17 to FR-30; FR-16 withdrawn), 37 Must AC, 36 EC, NFR-1, 2, 4, 5 (NFR-3 withdrawn), 6 stories, 11 consumer items.

Size and risk: a small to medium code change (new controller, new service, new paged type, strict parameter reader, a six-field comparator with null-last in both directions). Verification is heavy: 37 AC, 36 EC, a no-regression rule over 11 consumer items, and two ACs (AC-34, AC-37) that run on an isolated data set below the HTTP layer.

## 2. Stage selection

| Stage | Run? | Depth | Owner (maker / checker) | Human gate | Reason |
|---|---|---|---|---|---|
| requirements | Done | n/a | ba-agent / reviewer-agent | Approved v2.2 (state.json: Rajagopal Aeruva, 2026-12-12T08:51:28Z; spec section 12 sign-off row) | Spec v2.2 Approved. Rework cycle 1 of 2. |
| user-stories | Done (EXECUTE) | n/a | ba-agent / reviewer-agent | none | New user-facing API, several personas. `planning/stories.md` redone for v2.2 (US-6 added). Its review rows RV-1, RV-5 to RV-9 are answered in section 11; the reviewer closes them. |
| workflow-planning | In progress (redo) | Standard | architect-agent / reviewer-agent | Yes | This file. |
| adr | EXECUTE, as a recheck | Standard | architect-agent / reviewer-agent | none (gate: `gate --role Architect`) | ADR-018 and ADR-019 are accepted and are not edited (section 5). The stage writes a recheck file (like `design/adr-recheck.md`) that tests the new sort and size rules against them. A superseding ADR is written only if the recheck finds a contradiction. |
| design-review | EXECUTE | Standard | reviewer-agent (design mode) | Yes | Mandatory after `adr`. The owner accepts the recheck outcome (and any superseding ADR). |
| plan | EXECUTE | Standard, one unit | architect-agent / reviewer-agent | Yes | Always runs. `plan.md` from the v0.3 cycle is revised for v2.2 and goes back to In Review. Includes the baseline task and consumer-diff check (AC-12, AC-19). Not read in this stage. |
| build | EXECUTE | Standard | developer-agent / reviewer-agent | none (gate: `gate --role Developer`) | Backend code only. |
| test | EXECUTE | Comprehensive | tester-agent | Yes | 37 AC, 36 EC, regression run, frontend build. Tests are written by the tester, not the developer. |
| review | EXECUTE | Standard | code-review-agent | Yes | OWASP input handling, NFR-2 diff check, and the R-7 check (no null-field `Job` outside the isolated data set, section 8 WR-11). |
| commit | EXECUTE | Minimal | developer-agent | Yes | Only when the owner asks. Files staged by name. |
| push-review | EXECUTE | Minimal | git-push-review-agent | none | Follows commit. |
| pull-request | EXECUTE | Minimal | developer-agent | Yes | Follows push-review. |
| Solution Design (conditional guide) | EXECUTE | Standard | | | Decides `adr` depth. Standard, not Skip: the sort and null rules extend accepted ADRs and need a recorded recheck. |
| Technical Design (conditional guide) | EXECUTE | Standard, one unit | | | Decides `plan` depth. |
| Deployment, Maintenance | Not applicable | | | | Not stages of the feature workflow. |

No stage of the feature workflow is skipped. The conditional `user-stories` stage was executed.

Owners, checkers and human gates match `ai-sdlc/workflows/feature.yaml` (approval true for requirements, workflow-planning, design-review, plan, test, review, commit, pull-request).

## 3. Unit of work

Owner answer to WQ-2: one unit. The unit name is the one in `state.json`, `wo-list-filter` (the earlier name `U-1` is dropped).

| Unit | Scope | Requirements |
|---|---|---|
| `wo-list-filter` | `GET /api/jobs`: parameter reading and validation, filters, sort, paging, paged response, 400/404 via the central handler; the non-regression evidence for the old route and consumers. | FR-1 to FR-15, FR-17 to FR-30, NFR-1, NFR-2, NFR-4, NFR-5; AC-1 to AC-37 |

Inside the unit, work is sequenced in slices. A slice is a build and test order, not a separate unit. The `plan` stage turns each slice into tasks.

| Slice | Content | Stories | Depends on |
|---|---|---|---|
| S-0 | Baseline: record the baseline commit and run the full backend suite (section 7). Runs before any code change. Owner: developer-agent (the tester writes tests only). | US-5 | none |
| S-1 | Premise check for the new controller (AC-18: context starts, GET, POST, PATCH each answer), then `JobListController`, `JobListService`, `JobPage`: endpoint, envelope, default `id` order, filters (null-safe, FR-30), paging, 404 | US-1, US-2, US-3 | S-0, rechecked ADRs |
| S-2 | Strict parameter reader extended with `sortBy` and `sortDir`: repeats, padding, empty, case, FR-11 order, no clamping of `size`, unknown parameters ignored | US-4 (input part) | S-1 |
| S-3 | Sort: six fields, `sortDir`, `sortDir` without `sortBy`, tie-break by `id` ascending, null last in both directions, filter then sort then page | US-6 | S-1, S-2 |
| S-4 | Null-field tests on an isolated data set (AC-34, AC-37), never on the shared store | US-6, US-2, US-4 | S-3 |
| S-5 | Non-regression evidence: full-suite rerun against the baseline, consumer diff, `npm run build`, per-technician route unchanged after sorted requests (AC-36) | US-5 | S-1 to S-4 |

Dependencies between the stories (feeds stories.md RV-5, RV-6): US-1 first; US-3 and US-2 build on US-1; US-6 needs US-1 and US-3 (sort before paging) and the US-4 input rules for `sortBy` and `sortDir`; US-4 is accepted last because it spans every parameter; US-5 is a constraint checked at S-0 and S-5.

## 4. Flow

```mermaid
flowchart TD
    REQ["requirements: done, v2.2"] --> US["user-stories: done, redone"]
    US --> WP["workflow-planning: this plan"]
    WP -->|human approves| ADR["adr: recheck of ADR-018 and ADR-019"]
    ADR --> DR["design-review: owner accepts recheck"]
    DR --> PL["plan: revise plan.md, baseline task"]
    PL -->|human approves| BLD["build: wo-list-filter, slices S-0 to S-3"]
    BLD --> TST["test: AC, EC, S-4, S-5, npm run build"]
    TST -->|human approves| REV["review: code review"]
    REV -->|human approves| CMT["commit: only on request"]
    CMT --> PR["push-review"]
    PR --> PRQ["pull-request"]
```

The diagram was checked by reading only (no renderer was run).

## 5. Planned approach

ADR-018 and ADR-019 are `accepted` and are not edited. They were written against spec v0.3. The `adr` stage writes a recheck file (for example `design/adr-recheck.md`, following the earlier recheck file) that takes each new rule and says one of: covered by the ADR as written, an extension inside the ADR's chosen option, or a contradiction that needs a superseding ADR for the owner to accept.

Owner decisions that the recheck starts from (all recorded in the spec or the owner's instruction):

- ADR numbers stay 018 and 019 on this branch and are renumbered at merge.
- ADR-019 uses the new `JobListController`. `JobController` and `BookingOverlapRegressionTest` are untouched.
- G-6 (unguarded job list) exposure is accepted. DR-11 stays a known gap (its text is in the design review of ADR-018 and ADR-019 and is not restated or re-opened here).
- `sortBy` values: `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status`. `sortDir`: `asc` or `desc`, default `asc`. `sortDir` without `sortBy` sorts by `id`.
- `customerName` compares case-sensitively. `status` compares in enum order. Null values come last in both directions. Ties break by `id` ascending in both directions.
- Unknown query parameters are ignored. `size` above 100 is 400, no clamping.
- A job with a null `status` or `technicianId` never matches that filter and never causes a 500.
- Null-last and null-filter behaviour is tested on an isolated data set, not on the shared store.

Rules the recheck must test against the accepted ADRs (the Architect decides which are real decisions; none is settled here):

1. ADR-018 reads four parameters in the FR-11 order. v2.2 adds `sortBy` and `sortDir` after `size`, each with a repeat check and a value check. Likely an extension of ADR-018's chosen option.
2. ADR-019 says the service "sorts by id" and that a later `sort` parameter changes the sort step only. v2.2 needs a six-field comparator with null-last in both directions and an `id` tie-break. Likely an extension. Note for the recheck: ADR-019 drops null list elements from the copy (a race artefact). That is a different thing from a job with a null field (FR-28, FR-30). The recheck says so in one line.
3. The hazard that a reversed comparator would also flip null placement and the tie-break. A decision point only if the ADR text leaves it open.
4. Test level for AC-34 and AC-37 (spec RV-43, section 6): which class is called on the isolated data set, where its technician comes from, and what the observable outcome is. The recheck names the seam without changing `Job` or `MockDataStore` and without a lock change. Whether a separate `MockDataStore` instance can carry null-field jobs is to be confirmed from the source by the Architect, not assumed here.
5. Likely no ADR needed, per the earlier index entries: where `GET` lives next to `POST` (ADR-019 P1 and AC-18), the paged response type and the `long` slice arithmetic, the FR-11 order. They are recorded in the index as considered, and the recheck repeats only what changed.

Only additive changes are allowed in `TechnicianController`, `TechnicianAvailabilityService` and `MockDataStore` (FR-15, items 1 and 2). No edit to any file in consumer items 3 to 11. The migration-safety check does not apply: `Job` is unchanged (DEP-1) and `JobPage` is a response object, not stored (also stated in ADR-019).

## 6. Test and verification approach

- Baseline first (A-6): see section 7 for what runs when and who runs it.
- Feature tests: one or more tests per AC-n and EC-n, written by the tester-agent as new files, not by editing existing tests. They create jobs through the store (A-2) and assert relative to their own jobs (A-1).
- AC-34 and AC-37 run on an isolated data set, below the HTTP layer, and no job with a null field is ever put into the shared store or context (A-11, R-7). The ADR recheck fixes the level (point 4 above).
- Spec RV-45: for AC-36 the tester creates data so that a technician (1 or 2) holds at least 2 jobs whose `customerName` and `startTime` order is the reverse of the `id` order, and records copies (not live views) before the sorted requests. AC-15 compares against a copy as well.
- Regression: rerun the full suite after the build, compare with the baseline, keep both reports (AC-12, M-2).
- Consumer diff: `git diff` against the baseline commit shows no change to consumer items 3 to 11 (AC-19). Items 1 and 2 additive only.
- Frontend: `npm run build` in `frontend/` exits 0 (AC-19). No frontend unit-test command is named.
- NFR-4: one timed request recorded as evidence, non-gating.
- Traceability: `pipeline.py traceability --feature 5` after tests. Expected mapping notes, from spec RV-47: FR-22 is verified by AC-27 and by the tie rule inside AC-24 and AC-25; FR-28 is verified by AC-34 only (AC-24 and AC-25 leave null jobs out). If the tool flags a gap there, the cause is the spec's Verifies cells, not missing tests. Do not edit the spec to silence it.

## 7. Run rules (A-3, A-6)

- Backend runs use `mvn` with `-Dserver.port=0` and the full Spring context. Port 8080 is never used.
- `Feature2RestartHttpTest` stays excluded from every run for the whole feature (owner answer to WQ-3). Report it as not run, never as passed. It is a known gap (spec R-3).
- No `mvn clean` while a dev server may be running (working agreement). Commands run in order: compile, then test, as separate steps. PowerShell chains with `;`.
- Baseline (spec A-6 wins, RV-6): the baseline commit is the git HEAD at build start. The baseline run is the first task of the build, executed by the developer-agent before any code change, and the commit and report are named in `plan.md`. The plan stage schedules it before the build tasks and the build gate will not pass without it. Commits made between the baseline and the first code change (for example documentation) must not touch `backend/` or `frontend/`, so the AC-19 diff stays valid.
- Assumption A-1 (no other writer on the shared store, no parallel suite run) applies to AC-2, AC-24, AC-25, AC-27, AC-35 and AC-36, not only AC-2 (spec RV-46). A flaky run of any of them is traced to A-1 first.

## 8. Risks

| ID | Risk | Impact | Mitigation in this plan |
|---|---|---|---|
| WR-1 | Existing tests pin the list shapes: `Feature3HttpSupport.listing()` and the Feature 3 and Feature 2 HTTP tests read the per-technician route as a bare array. | A shape or order change breaks them. | FR-13 and FR-15 forbid changes. Baseline before build, rerun after, consumer diff (AC-12, AC-19, AC-16, AC-17, AC-36). Any red test that was green in the baseline blocks the stage. No assertion is edited to make it pass. |
| WR-2 | `Feature2RestartHttpTest` is excluded, so a break in it goes unseen (spec R-3). | Undetected regression. | Owner accepted: excluded for the whole feature, listed as a known gap in test evidence and review. |
| WR-3 | Running on the wrong port or killing the owner's server. | Disturbs the owner's session. | Always `-Dserver.port=0`. Never 8080. No `mvn clean` with a dev server running. |
| WR-4 | Hidden consumers that neither grep pattern found (spec R-1). | Surprise break. | Whole-suite run and frontend build cover them. |
| WR-5 | Same-path mapping clash with POST and the PATCH base path (spec R-2). | Wrong routing, 405, or "Ambiguous mapping" at startup. | AC-18 premise check is the first task of S-1, before other work depends on the new controller. Fallback is a superseding ADR (ADR-019 P2). |
| WR-6 | Spring's default parameter binding may accept input the spec rejects (`+1`, repeated values, spaces). This is an assumption and was not tested in this stage. | AC-20 to AC-22, AC-29, AC-30 fail, or a local 400 mapping creeps in. | Moot if ADR-018 holds: it reads raw text and validates by hand, and 400 stays in the central handler (DEP-2, NFR-1). The recheck confirms the reader extends to `sortBy` and `sortDir`. |
| WR-7 | Test runtime store holds more than 100 jobs and other tests add jobs. | AC-2, AC-6, AC-24 to AC-27, AC-35 flake. | Tests walk all pages, assert relative to their own jobs, read totals from the store (A-1). No parallel runs. |
| WR-8 | Baseline commit not recorded. | AC-12 and AC-19 cannot be checked. | First task of build; the gate does not pass without it (section 7). |
| WR-9 | Overflow in `page` times `size` near the 32-bit limit. | Wrong empty or wrong error response. | EC-19 and AC-21 tests. ADR-019 already fixes the `long` arithmetic. |
| WR-10 | No access control exposes customer names (spec R-5, A-5) and the unguarded list read (G-6). | Data readable by any caller; a rare 500 under a racing booking. | Both accepted by the owner. Closes with an authentication feature or a G-6 fix. DR-11 stays a known gap. |
| WR-11 | A null-field `Job` leaks into the shared store or context (spec R-7). The store has no remove method. | AC-16, AC-18, AC-36 and the Feature 2 and 3 tests fail depending on run order. | Isolated data set for AC-34 and AC-37. Detection (spec RV-48, assigned here): the review stage checks the test diff and confirms that no test builds a `Job` with a null argument outside the isolated data set. AC-12 is not a detector. |
| WR-12 | A reversed comparator flips null placement and the `id` tie-break when `sortDir=desc`. | AC-25, AC-27, AC-34 fail. | Tested by name in AC-25, AC-27 and AC-34. The recheck notes it for the Developer. |
| WR-13 | AC-34 and AC-37 are worded as requests but run below the HTTP layer (spec RV-43). FR-28 and FR-30 are then not checked through `GET /api/jobs` itself. | A tester may read the AC as an HTTP test, or the gap goes unnoticed. | Recheck fixes the level (section 5, point 4). The owner is asked to accept the gap or change the spec wording (section 11, OQ-1). |

## 9. Human gates

| Gate | Where | Who |
|---|---|---|
| Approve this workflow plan | End of workflow-planning | Owner (Rajagopal Aeruva) |
| Accept the ADR recheck (and any superseding ADR) | design-review | Owner |
| Approve work plan | plan | Owner |
| Approve test result | test | Owner |
| Approve code review result | review | Owner |
| Approve commit | commit | Owner, only when asked to commit |
| Approve pull request text | pull-request | Owner |

Agents never set `Approved`, `accepted`, `Verified` or `Done`. Owner approval given in chat is recorded with the date and the owner's name, noted as recorded by the assistant on the owner's instruction.

## 10. State to record (orchestrator)

`state.json` already holds `depth: standard` and one unit `wo-list-filter` (set before this plan was approved; this maker did not write `state.json` and did not run `set-plan`). It holds no per-stage depth, so the depths in section 2 live in this plan only: Standard for workflow-planning, adr, design-review, plan, build and review; Comprehensive for test; Minimal for commit, push-review and pull-request. No stage is skipped. The orchestrator confirms that this split is acceptable (OQ-3); a rerun of `set-plan` is needed only if the owner changes the unit or depth.

## 11. Open questions and answered items

Answered by the owner with the proposed defaults (recorded by the assistant on the owner's instruction):

| ID | Question | Answer |
|---|---|---|
| WQ-1 | Depth Comprehensive for `test` and Standard for the others? | Yes |
| WQ-2 | Single unit, or split validation from paging? | One unit |
| WQ-3 | `Feature2RestartHttpTest`: run separately or stay excluded? | Stay excluded for the whole feature, known gap |

Open for the owner:

| ID | Question | Options and effect | Proposed default |
|---|---|---|---|
| OQ-1 | AC-34 and AC-37 wording (spec RV-43, Major): they say "requested" and "page walk with size 100 or larger" but run below HTTP. Fix the wording in the spec, or let the ADR recheck and the plan fix the test level and accept that FR-28 and FR-30 are not checked through `GET /api/jobs`? | (a) BA revises the spec to v2.3: clear AC, one more approval, a rework cycle (cycle 2 of 2 is the last). (b) Plan and recheck state the level; the spec stays v2.2 and the AC wording is read as in section 5 point 4. Faster, but the AC text and the test differ. | (b), with the gap accepted by the owner in writing at the plan gate |
| OQ-2 | Spec RV-44 (FR-30 says "200" but an unknown technician gives 404) and RV-47 (Verifies cells): leave as is and read FR-30 as "for an otherwise valid request"? | Leave: no spec cycle, the plan uses that reading. Fix: part of v2.3 together with OQ-1. | Leave |
| OQ-3 | State holds only `depth: standard`. Is it acceptable that per-stage depths live in this plan only? | Yes: no state change. No: orchestrator decides how to record them. | Yes |
| OQ-4 | Stories: spec section 5 (FR table) and section 11 (matrix) differ on a few story links (stories.md RV-9). stories.md now applies one rule: section 11 places every item, and an FR is also listed under any extra story that section 5 gives it. Accept? | Accept: no change. Or section 5 for FR links and AC-6 under US-3 as well. | Accept |
| OQ-5 | US-4 is one story with 12 FRs and 26 ECs (stories.md RV-5). Splitting changes the spec story list (spec section 4), so it is not done here. Keep one story and use slices S-2 and S-5 for sequencing? | Keep: no spec change. Split: spec change under change control. | Keep |
| OQ-6 | Spec RV-49: BA to confirm that FR-12 equals the approved v0.3 text (commit named in the change log). Does not block the plan. | Confirm later, or accept as is. | Confirm at the next spec revision |
| OQ-7 | `audit.md` should record the `personas.md` deviation (stories.md RV-1). Orchestrator action. | Record, or create `personas.md`. | Record |

## 12. Review

### Carried-in review rows

Earlier rows RV-1 to RV-9 (workflow-plan, v0.3 cycle) are kept with the maker's answer. The reviewer closes them.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Section 10 vs state; unit name | Question | `set-plan` done while In Review; state unit id `wo-list-filter` vs `U-1`; per-stage depths. | reviewer-agent (plan) | Unit name is now `wo-list-filter` everywhere. Section 10 says the state holds `depth: standard` and one unit, per-stage depths live in section 2, and set-plan is not re-run unless the owner changes them. Orchestrator to confirm (OQ-3). | Resolved |
| RV-2 | Approval date for `requirements` | Question | Date copied from the spec; change log had none. | reviewer-agent (plan) | The row now cites `state.json` (approved by Rajagopal Aeruva at 2026-12-12T08:51:28Z) and the spec section 12 row for v2.2. No date is invented. | Resolved |
| RV-3 | `user-stories` "Done" with open review rows | Minor | Stories rows open; `personas.md` deviation. | reviewer-agent (plan) | Section 2 says the stage is done in state with its review rows answered in this plan and closed by the reviewer. The `personas.md` deviation goes to `audit.md` (OQ-7). | Resolved |
| RV-4 | Section 5 points 4 and 5 | Minor | Not real option choices. | reviewer-agent (plan) | Both are now in point 5 as likely no ADR needed; the index already records them as considered. | Resolved |
| RV-5 | Spring conversion claim and WR-6 | Minor | Stated as fact without a source. | reviewer-agent (plan) | WR-6 now says it is an assumption, not tested here, and is moot if ADR-018 (raw text, hand validation) holds. | Resolved |
| RV-6 | Baseline order, who runs it | Minor | A-6 vs section 3 vs WR-8. | reviewer-agent (plan) | Section 7: A-6 wins (HEAD at build start); developer-agent runs the baseline as the first build task; documentation commits in between must not touch `backend/` or `frontend/`. | Resolved |
| RV-7 | WR-2 vs WQ-3 | Minor | Two defaults for the same item. | reviewer-agent (plan) | Single answer from the owner: stays excluded for the whole feature (WQ-3). WR-2 matches. | Resolved |
| RV-8 | WQ-1 to WQ-3 unanswered | Question | Owner decisions needed. | reviewer-agent (plan) | Answered with the defaults (section 11). | Resolved |
| RV-9 | Migration-safety for `JobPage` | Minor | Not stated. | reviewer-agent (plan) | Section 5 states it does not apply. | Resolved |

### Carried from the user-stories review (stories.md)

| ID | Where handled in this plan |
|---|---|
| RV-1 (personas) | OQ-7 |
| RV-5 (US-4 too large, depends on US-1, US-3, US-6) | Section 3 dependency line and slices S-2, S-5; split decision OQ-5 |
| RV-6 (story order) | Section 3 dependency line |
| RV-7 (NFR-2 and NFR-4 have no AC) | Section 6: NFR-2 by code review of the diff, NFR-4 by one timed request, non-gating |
| RV-8 (EC placement) | Placement follows spec section 11, listed in stories.md |
| RV-9 (which section governs) | OQ-4 |
| Earlier note: FR-1, FR-2, NFR-4 story-link mismatch | In the stories.md mismatch table. FR-2 now agrees in spec v2.2. |

### Carried from the spec review (spec RV-43 to RV-49)

| Spec row | Severity | Carried to | What the plan or ADR stage does |
|---|---|---|---|
| RV-43 | Major | adr recheck, plan, OQ-1 | Fix the test level and seam for AC-34 and AC-37; state that FR-28 and FR-30 are not proved through `GET /api/jobs`; owner accepts or asks for a spec change. |
| RV-44 | Minor | plan, OQ-2 | Read FR-30 as an otherwise valid request; AC-37 uses an existing technician. |
| RV-45 | Minor | plan (tester task) | Data for AC-36 as in section 6; copies not live views in AC-15 and AC-36. |
| RV-46 | Minor | plan, section 7 | A-1 applies to AC-2, AC-24, AC-25, AC-27, AC-35, AC-36. |
| RV-47 | Minor | test (traceability), OQ-2 | Mapping note in section 6. |
| RV-48 | Minor | review stage, WR-11 | Review checks the test diff for null-field `Job` outside the isolated data set. |
| RV-49 | Question | OQ-6 | BA to confirm FR-12 against v0.3. |

### Review table for this version

Checked by the maker against `spec.md` v2.2 (sections 2, 3, 4, 5, 6, 10, 11, 12, 13), `planning/stories.md`, `state.json`, `ai-sdlc/workflows/feature.yaml` v0.4.0, the ADR index, ADR-019 (first 80 lines), and `ai-sdlc/stages/planning/workflow-planning.md`. Counts (29 FR, 37 AC, 36 EC) were taken from the spec. Not checked: `plan.md` (v0.3 cycle), ADR-018 in full, ADR-019 after line 80, the source code, the Mermaid diagram (read only), `aisdlc.py state check`, `pipeline.py plan`, and whether `design/adr-recheck.md` exists as a file.

Reviewer note (plan mode, redo after spec v2.2): checked against `spec.md` v2.2 (sections 1 to 13, including review rows 43 to 49 and the sign-off table), `planning/stories.md` (every story's FR, AC and EC list recomputed from the spec section 11 matrix: US-1 to US-6 agree), `state.json`, `ai-sdlc/workflows/feature.yaml` v0.4.0 (stage owners, checkers, approvals and gates agree with section 2), `ai-sdlc/stages/planning/workflow-planning.md`, the ADR index (ADR-018, ADR-019 one-line decisions and the Developer gate paragraph), and the head of `plan.md`. Counts 29 FR, 37 AC, 36 EC, 11 consumer items agree with the spec. Lint, state check and the Architect gate were run by the product session and are not repeated (not checked by the reviewer). Not checked: ADR-018 and ADR-019 full text, source code, `pipeline.py plan`, the rendered diagram.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-10 | Section 7 baseline rule, WR-8, S-0 | Major | Section 7 and WR-8 say the build gate "will not pass without" the baseline. The only Developer gate the ADR index describes checks that ADR-018 and ADR-019 are `accepted` and `plan.md` is `Approved`; nothing in the plan shows it also checks a recorded baseline. The mitigation for WR-8 (AC-12, AC-19 cannot be checked) therefore rests on an unverified claim. Also A-6 says the baseline commit is named in the plan, but the HEAD at build start does not exist when the plan stage runs. Resolve: state who writes the commit and report names into `plan.md` and when (the S-0 task, before the first code change), give S-0 a done check that shows it, and drop or confirm the gate claim. | reviewer-agent (plan) | | Open |
| RV-11 | Section 3 slices S-0 to S-5 vs stories US-4 and OQ-5 | Major | Several Must requirements sit in no slice. S-1 lists endpoint, filters, paging and 404 but no input validation. S-2 says the reader is "extended" with `sortBy` and `sortDir`, yet no slice builds the base reader for `status`, `technicianId`, `page`, `size` (FR-9, FR-17, FR-18, AC-11, AC-20 to AC-22). The FR-11 error order across all parameters (AC-14, AC-32), FR-12 (AC-15) and NFR-5 (AC-23) are also not placed. stories.md US-4 and OQ-5 say US-4 is built in "slices S-2 and S-5", with input rules in one and "order, 404 and read-only" (FR-10, FR-11, FR-12, FR-30) in the other, but S-5 is the non-regression slice. The stories.md answer to its row 5 is therefore not met by section 3. The `plan` stage derives tasks from these slices, so an unplaced requirement is a missing task. Resolve: map every FR and AC of the unit to a slice (or add a slice for the base reader and error order) and correct the OQ-5 text. | reviewer-agent (plan) | | Open |
| RV-12 | Section 2 `plan` row ("Not read in this stage"), `plan.md` header | Major | `plan.md` still reads Status `Approved`, version 0.3, pinned to spec v0.3, and no longer matches spec v2.2. The ADR index says the Developer may start Feature 5 when ADR-018 and ADR-019 are `accepted` and `plan.md` is `Approved`, so the Developer gate can pass on a plan that has no tasks for sort, FR-25 to FR-30 or AC-24 to AC-37. The workflow plan only says the file "goes back to In Review" at the `plan` stage. Resolve: name who sets the stale plan to In Review (or superseded) and when, ahead of the `plan` stage, and confirm the Developer gate result for Feature 5 once it does. | reviewer-agent (plan) | | Open |
| RV-13 | Section 2 `adr` and `design-review` rows, section 5 | Question | `feature.yaml` declares the `adr` output as kind `adr` and the `design-review` output as review rows "in adr". Section 5 plans no new or `proposed` ADR, only a recheck file, and design mode reviews `proposed` ADRs. Which artefact satisfies the `adr` output, and where do design-review rows go if no ADR is proposed (the recheck file, or a note in the ADR index "no ADR needed" route)? The design-review gate would otherwise have nothing to review. Orchestrator or Architect to state the route and confirm the state check accepts it. | reviewer-agent (plan) | | Open |
| RV-14 | Section 11 OQ-1, OQ-2, OQ-4 to OQ-6, spec section 12 sign-off | Question | The spec sign-off row reads "Approved v2.2 (option 2 ...); RV-43..49 carried to the plan", but the workflow plan never says what option 2 was. If the owner's choice already covered the carried spec rows, OQ-1, OQ-2 and OQ-6 are answered and should be recorded as answered with the owner's name and date. If not, the plan asks the owner again for a decision the spec approval seems to have taken. State which. Also OQ-1 default (b) means the Tester works from AC-34 and AC-37 text that the plan reads differently; the owner should accept that knowingly at this gate, not at the later `plan` gate. | reviewer-agent (plan) | | Open |
| RV-15 | Section 11 OQ-6, spec row 49 | Question | OQ-6 defers the check that FR-12 equals the approved v0.3 text to "the next spec revision". The spec is Approved at v2.2, rework cycle 2 of 2 is the last, and no revision is scheduled, so a Must requirement can stay unconfirmed indefinitely. Ask the BA to confirm against the named commit now (a read-only comparison), or let the owner accept the gap with a reason recorded at this gate. | reviewer-agent (plan) | | Open |
| RV-16 | Section 11 WQ-1 to WQ-3 | Minor | The answers say "recorded by the assistant on the owner's instruction" but carry no name and no date, which the working agreement requires. Add "Rajagopal Aeruva" and the date (the same wording as the spec sign-off rows). | reviewer-agent (plan) | | Open |
| RV-17 | Section 6 (tests written by the tester), section 5 point 4 | Minor | AC-34 and AC-37 run below the HTTP layer, so a test needs the class and method of the service or an isolated store. The plan says the tester writes tests and the maker does not see the implementation, but gives no way to write those two tests without reading it. State that the recheck names the seam as a contract (class, call, observable outcome) that the Tester can use without reading the code, or record the exception. | reviewer-agent (plan) | | Open |
| RV-18 | Section 3 dependency line, stories.md US-4 and US-6 "Depends on" | Minor | stories.md has US-4 depending on US-6 (sort rules) and US-6 depending on US-4 (input rules for `sortBy` and `sortDir`), a cycle. Section 3 breaks it by build order (S-2 input rules before S-3 sort, US-4 accepted last) but does not say so. Add one sentence naming the order that breaks the cycle. | reviewer-agent (plan) | | Open |
| RV-19 | Section 4 diagram | Minor | The footnote says the diagram was checked by reading only. The guide (step 5) asks for validation per `ai-sdlc/stages/common/content-validation.md`. Record which validation was done, or have the orchestrator run it. | reviewer-agent (plan) | | Open |
| RV-20 | Section 6 traceability note | Minor | The note says a traceability gap, if flagged, is "the spec's Verifies cells" and the spec is not edited, but names no route if `traceability --strict` blocks the test stage (for example `--waive` with a reason, decided by whom). Name the route so the test gate is not stuck on a known cause. | reviewer-agent (plan) | | Open |
| RV-21 | Section 12 carried rows (workflow-plan RV-1 to RV-9, stories RV-1 to RV-9, spec RV-43 to RV-49) | Minor | Confirmation of the carried items. Workflow-plan RV-1, RV-2, RV-4, RV-5, RV-7, RV-8, RV-9 and stories RV-2, RV-3, RV-4, RV-6, RV-7, RV-8: the stated resolutions hold against the text and the spec. Workflow-plan RV-3 and stories RV-1 are routed (OQ-7 for the orchestrator) and not yet done. Workflow-plan RV-6 is not fully met (see the baseline row above). Stories RV-5 is not met by the slices (see the slice row above). Stories RV-9 stays open until the owner answers OQ-4. Spec RV-43 to RV-49 are each routed (OQ-1, OQ-2, section 6, section 7, WR-11, OQ-6); two of them depend on the rows about the sign-off and OQ-6 above. The maker set most of these rows to Resolved before this review; the status column should show the reviewer's confirmation only after the rows above are answered. Owner decisions WQ-1 to WQ-3 are recorded (see the minor row on name and date); OQ-1 to OQ-7 are open with defaults. | reviewer-agent (plan) | | Open |
