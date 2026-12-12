# Feature 005 — Workflow plan (work order list with filters and paging)

Stage: workflow-planning, owner: architect-agent, checker: reviewer-agent (plan mode). Human approval: yes.
Source: `spec.md` v0.3 (Approved), `planning/stories.md`, `ai-sdlc/workflows/feature.yaml` v0.4.0. Branch: `demo/wo-list-filter`.
Status: In Review. Not approved. Approval is recorded by the orchestrator only after the owner says so.

## 1. Summary

One new read-only endpoint, `GET /api/jobs`, with `status`, `technicianId`, `page` and `size` and a paged response. The old route `GET /api/technicians/{id}/jobs` and all its consumers stay unchanged. No frontend screen. Backend only, in-memory data, no new dependency.

Size and risk: small code change (one controller method, one service method, one paged DTO, parameter parsing). Verification is heavy: 23 Must AC, 23 EC, and a no-regression rule over 11 consumer items. Spec NFR-2 and AGENTS.md rule out a database or new dependency.

## 2. Stage selection

| Stage | Run? | Depth | Owner (maker / checker) | Human gate | Reason |
|---|---|---|---|---|---|
| requirements | Done | n/a | ba-agent / reviewer-agent | Approved 2026-12-12 | Spec v0.3 Approved. |
| user-stories | Done (EXECUTE) | n/a | ba-agent / reviewer-agent | none | New user-facing API, several personas. `planning/stories.md` exists. |
| workflow-planning | In progress | Standard | architect-agent / reviewer-agent | Yes | This file. |
| adr | EXECUTE | Standard | architect-agent / reviewer-agent | none (gate: `gate --role Architect`) | Real design choices exist (section 5). Not a "no ADR needed" case. |
| design-review | EXECUTE | Standard | reviewer-agent (design mode) | Yes | Mandatory after `adr`; human accepts ADRs here. |
| plan | EXECUTE | Standard, one unit | architect-agent / reviewer-agent | Yes | Always runs. Includes baseline-run task and consumer-diff check (AC-12, AC-19). |
| build | EXECUTE | Standard | developer-agent / reviewer-agent | none (gate: `gate --role Developer`) | Backend code only. |
| test | EXECUTE | Comprehensive | tester-agent | Yes | 23 AC, 23 EC, regression run, frontend build. Tests written by the tester, not the developer. |
| review | EXECUTE | Standard | code-review-agent | Yes | OWASP input handling, NFR-2 diff check. |
| commit | EXECUTE | Minimal | developer-agent | Yes | Only when the owner asks. Files staged by name. |
| push-review | EXECUTE | Minimal | git-push-review-agent | none | Follows commit. |
| pull-request | EXECUTE | Minimal | developer-agent | Yes | Follows push-review. |
| Solution Design (conditional guide) | EXECUTE | Standard | | | Decides `adr` depth. Standard, not Skip: see section 5. |
| Technical Design (conditional guide) | EXECUTE | Standard, 1 unit | | | Decides `plan` depth. |
| Deployment, Maintenance | Not applicable | | | | Not stages of the feature workflow. |

No stage of the feature workflow is skipped. Only the conditional `user-stories` was decided earlier (executed).

## 3. Units of work

Single unit. The change is one endpoint with one shared parsing and paging path. Splitting would separate validation from the controller that uses it.

| Unit | Scope | Requirements |
|---|---|---|
| U-1 | `GET /api/jobs`: parameter parsing and validation, filtering, ordering, paging, paged response, 400/404 via the central handler. Plus the non-regression evidence for the old route and consumers. | FR-1 to FR-15, FR-17, FR-18, NFR-1, NFR-2, NFR-4, NFR-5; AC-1 to AC-23 |

Order inside U-1 (detail goes in `plan.md`): record baseline run and baseline commit, then ADR decisions, then build, then tests, then regression run and frontend build.

## 4. Flow

```mermaid
flowchart TD
    REQ[requirements: done] --> US[user-stories: done]
    US --> WP[workflow-planning: this plan]
    WP -->|human approves| ADR[adr: proposed ADRs]
    ADR --> DR[design-review: human accepts ADRs]
    DR --> PL[plan: baseline run, tasks]
    PL -->|human approves| BLD[build: U-1]
    BLD --> TST[test: AC and EC, full suite, npm run build]
    TST -->|human approves| REV[review: code review]
    REV -->|human approves| CMT[commit: only on request]
    CMT --> PR[push-review]
    PR --> PRQ[pull-request]
```

## 5. Planned approach

Decision points the Architect will test for ADR significance in the `adr` stage (each needs two real options; none is settled in advance here):

1. How `GET /api/jobs` coexists with `POST /api/jobs` and the PATCH path (R-2, AC-18).
2. How parameters are read so that repeated values, empty values and strict number text (FR-17, FR-18, `-0`, `007`, range limits) are all detected and still reach the central 400 mapping with no local `ApiError` (DEP-2, NFR-1). Spring's default type conversion accepts `+1`, spaces and repeated values in ways the spec forbids, so a default binding is unlikely to be enough.
3. Where filtering and paging live (service versus store) and how the store read is kept side-effect free (FR-12, AC-15, DEP-4: `MockDataStore.getAllJobs()` behaviour unchanged).
4. Paged response type and the arithmetic for `page` times `size` near the 32-bit limit (EC-19).
5. Check order: `status`, `technicianId`, `page`, `size`, then 404 (FR-11).

Only additive changes are allowed in `TechnicianController`, `TechnicianAvailabilityService` and `MockDataStore` (FR-15, items 1 and 2). No edit to any file in consumer items 3 to 11. If the Architect finds an ADR is not significant, it uses the "no ADR needed" route for that point.

## 6. Test and verification approach

- Baseline first (A-6): before any code change, run the full backend suite as in A-3 and record the report and the baseline commit (git HEAD at build start, named in `plan.md`). This is a plan task scheduled before build.
- Feature tests: one or more tests per AC-n and EC-n, written by the tester-agent as new files, not by editing existing tests. They create jobs through the store (A-2) and assert relative to their own jobs (A-1).
- Regression: rerun the full suite as in A-3 after the build, compare with the baseline, keep both reports (AC-12, M-2).
- Consumer diff: `git diff` against the baseline commit shows no change to consumer items 3 to 11 (AC-19). Items 1 and 2 additive only.
- Frontend: `npm run build` in `frontend/` exits 0 (AC-19). No frontend unit-test command is named.
- NFR-4: one timed request recorded as evidence, non-gating.
- Traceability: `pipeline.py traceability --feature 5` after tests.

## 7. Run rules (A-3)

- Backend runs use `mvn` with `-Dserver.port=0` and the full Spring context.
- `Feature2RestartHttpTest` is excluded from every run (owner accepted, R-3). Report it as not run, never as passed.
- Port 8080 is never used and no `mvn clean` while a dev server may be running (working agreement).
- Commands run in order: compile, then test, as separate steps. PowerShell chains with `;`.
- AC-2 depends on no other writer to the shared store (A-1): suite runs are not parallel against it. A flaky AC-2 is traced to A-1 first.

## 8. Risks

| ID | Risk | Impact | Mitigation in this plan |
|---|---|---|---|
| WR-1 | Existing tests pin the list shapes: `Feature3HttpSupport.listing()` and the Feature 3 and Feature 2 HTTP tests read the per-technician route as a bare array. | A shape change or a changed order breaks them. | FR-13 and FR-15 forbid changes. Baseline run before build, full-suite rerun after, consumer diff (AC-12, AC-19, AC-16, AC-17). Any red test that was green in baseline blocks the stage. No assertion is edited to make it pass. |
| WR-2 | `Feature2RestartHttpTest` is excluded, so a break in it goes unseen (spec R-3). | Undetected regression. | Owner accepted. Name the exclusion in test evidence and the review. Run it separately when the environment allows. |
| WR-3 | Running on the wrong port or killing the owner's server. | Disturbs the owner's session. | Always `-Dserver.port=0`. Never 8080. No `mvn clean` with a dev server running. |
| WR-4 | Hidden consumers that neither grep pattern found (spec R-1). | Surprise break. | Whole-suite run and frontend build cover them. |
| WR-5 | Same-path mapping clash with POST and the PATCH base path (spec R-2). | Wrong routing or 405. | AC-18 test. |
| WR-6 | Default Spring parameter binding accepts input the spec rejects (`+1`, repeated values, spaces). | Spec ACs AC-20 to AC-22 fail, or a local 400 mapping creeps in. | ADR decision point 2. Keep 400 in the central handler (DEP-2). |
| WR-7 | Test runtime store holds more than 100 jobs and other tests add jobs. | AC-2 and AC-6 flake. | Tests assert relative to their own jobs and read totals from the store (A-1). No parallel runs. |
| WR-8 | A-6 baseline commit not recorded. | AC-12 and AC-19 cannot be checked. | `plan.md` has a first task that records baseline commit and report. Build is blocked until done. |
| WR-9 | Overflow in `page` times `size` near 32-bit limit. | Wrong empty or wrong error response. | EC-19 and AC-21 tests; ADR decision point 4. |
| WR-10 | No access control exposes customer names (spec R-5, A-5). | Data readable by any caller. | Stated and accepted. Closes with an authentication feature. |

## 9. Human gates

| Gate | Where | Who |
|---|---|---|
| Approve this workflow plan | End of workflow-planning | Owner (Rajagopal Aeruva) |
| Accept ADRs | design-review | Owner |
| Approve work plan | plan | Owner |
| Approve test result | test | Owner |
| Approve code review result | review | Owner |
| Approve commit | commit | Owner, only when asked to commit |
| Approve pull request text | pull-request | Owner |

Agents never set `Approved`, `accepted`, `Verified` or `Done`. Owner approval given in chat is recorded with the date and the owner's name, noted as recorded by the assistant on the owner's instruction.

## 10. State to record (orchestrator, after approval)

For `aisdlc.py state set-plan`: depths as in section 2 (Standard for workflow-planning, adr, design-review, plan, build, review; Comprehensive for test; Minimal for commit, push-review, pull-request), one unit U-1, no skipped stage. This maker does not write `state.json`.

## 11. Open questions

| ID | Question | Proposed default | Owner |
|---|---|---|---|
| WQ-1 | Accept depth Comprehensive for `test` and Standard for the others? | Yes | Owner |
| WQ-2 | Single unit U-1, or split validation from paging? | Single unit | Owner |
| WQ-3 | Does the owner want the `Feature2RestartHttpTest` run separately before the pull request, or stay excluded for the whole feature? | Stay excluded, listed as a known gap | Owner |

## 12. Review

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
Checked against: `spec.md` v0.3 (sections 2, 3, 5 to 8, 10, 11, 12), `planning/stories.md`, `ai-sdlc/workflows/feature.yaml` v0.4.0 (owners, checkers, `approval` flags, gates, conditional stages), `ai-sdlc/stages/planning/workflow-planning.md` and `ai-sdlc/stages/common/depth-levels.md`. Result: stage table, owners, checkers and human gates match the YAML; unit U-1 covers FR-1 to FR-15, FR-17, FR-18, NFR-1, 2, 4, 5 and AC-1 to AC-23 (FR-16 and NFR-3 are withdrawn in the spec); counts in section 1 (23 AC, 23 EC, 11 consumer items) match the spec; run rules match spec A-3 and A-6. Not checked (no shell): `aisdlc.py state check` and `set-plan` (reported OK by the orchestrator, not seen by me), `pipeline.py plan`, Mermaid validation per `content-validation.md`, branch name.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Section 10 vs state; section 3 unit name | Question | Section 10 says the orchestrator records the plan "after approval", but `set-plan` is already done while this plan is In Review and unapproved. The state unit id is `wo-list-filter`; this plan names the unit `U-1`. The state shows depth `standard` only, while section 2 and section 10 give `test` as Comprehensive and the delivery stages as Minimal. Orchestrator to confirm which unit name is canonical and whether the state can hold per-stage depths. If not, say in section 10 how the mixed depths are kept. Align the unit name or add the state id to section 3. | reviewer-agent (plan) | | Open |
| RV-2 | Section 2, row `requirements` ("Approved 2026-12-12"); spec section 12 | Question | The date is copied from the spec approval row. The spec change log says "Date left blank: no date source" for all versions, yet the approval row carries 2026-12-12. Confirm the date with the owner or drop it from this plan and cite "Approved v0.3". | reviewer-agent (plan) | | Open |
| RV-3 | Section 2, row `user-stories` ("Done") | Minor | `planning/stories.md` still has four Open review items (RV-1 Question about skipping `personas.md`, RV-2 to RV-4 Minor). The plan calls the stage Done without noting them. Say "Done, review items open" or wait for the maker's resolutions, and carry the `personas.md` deviation into `audit.md` as RV-1 of the stories asks. | reviewer-agent (plan) | | Open |
| RV-4 | Section 5, points 4 and 5 ("each needs two real options; none is settled in advance") | Minor | Point 5 (check order) is fixed by FR-11, and the overflow arithmetic in point 4 is an implementation detail fixed by EC-19, AC-21 and FR-18. Neither has an obvious second option. Mark them as "likely no ADR needed" or fold them into points 2 and 3, so the ADR stage is not sized for five decisions when two or three are real. The Architect still decides significance. | reviewer-agent (plan) | | Open |
| RV-5 | Section 5, point 2 ("Spring's default type conversion accepts `+1`, spaces and repeated values") and WR-6 | Minor | Stated as fact with no source. Mark it as an assumption for the Architect to confirm in the ADR, or cite where it was checked. The risk row WR-6 depends on it. | reviewer-agent (plan) | | Open |
| RV-6 | Section 3 order line, WR-8 and spec A-6 / AC-19 | Minor | Spec A-6 defines the baseline commit as "the git HEAD at build start". Section 3 records baseline run and commit before the ADR decisions, and WR-8 puts it as the first task in `plan.md`. Say which point wins, and that any commit made between (for example of docs) must not touch `backend/` or `frontend/`, so the AC-19 diff stays valid. Also name who runs the baseline (the developer-agent is the likely owner; the tester-agent writes tests only). | reviewer-agent (plan) | | Open |
| RV-7 | WR-2 and WQ-3 vs spec R-3 | Minor | WR-2 mitigation says "Run it separately when the environment allows". WQ-3 proposes it stays excluded for the whole feature. Spec R-3 has the same wording as WR-2. Pick one default so the owner is not asked a question the plan already half answers. | reviewer-agent (plan) | | Open |
| RV-8 | Section 11, WQ-1 to WQ-3 | Question | Owner decisions needed before approval: WQ-1 (depth Comprehensive for `test`, Standard elsewhere), WQ-2 (single unit U-1), WQ-3 (`Feature2RestartHttpTest` stays excluded or runs separately before the pull request). Defaults are proposed; none is answered. | reviewer-agent (plan) | | Open |
| RV-9 | Sections 1 and 5 (new paged DTO), `migration-safety-skill` | Minor | The plan adds a new response type but does not say whether the migration-safety check applies. It likely does not (no stored model changes, `Job` unchanged per DEP-1), but a one-line statement in section 5 closes the question for the Architect. | reviewer-agent (plan) | | Open |
