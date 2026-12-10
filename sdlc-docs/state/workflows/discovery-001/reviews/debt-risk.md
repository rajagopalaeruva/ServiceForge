# Review: debt-risk (discovery-001)

Reviewer: reviewer-agent (discovery checklist from the orchestrator brief; no discovery mode exists). Maker: architect-agent.
Nothing was edited except this file. No command was run: `discovery check` exit 0 and "no dependency scan was run" are taken from the brief. The reviewer has no shell, so the working tree was read, not the commit `9d20279`.

## Read

`ai-sdlc/stages/discovery/debt-risk.md`, `ledger-format.md`, `ai-sdlc/config/security-baseline.md`; the four documents under review; facts F-0006 to F-0198 in `facts.jsonl`; code: `ServiceForgeApplication`, `application.properties`, `pom.xml`, `package.json`, `angular.json`, the three controllers, `ApiExceptionHandler`, `MockDataStore`, both services, the three request DTOs, `Job`, `InvalidRequestException`, `NotFoundException`, `app.module.ts`, `app.component.*`, the calendar and stock-view components and templates, both frontend services, `environment.ts`, `index.html`; rules `stack-conventions.md`, `booking-conflicts.md`, `api-error-contract.md`; repo root, `.github/`, `.gitignore`, `.mcp.json`, `.pushscan-allow`.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | security-baseline.md, table "Baseline invariants against the code", rows 3, 4, 5, 6, 7, 8, 10 | Check 4 asks for met, not met or Unknown on every baseline item. Only row 11 says "Met", and rows 1, 2 and 9 say Unknown. The other seven rows describe the code but give no status. Row 5 says "No access control" and then "Unknown" in the same cell. The reader has to infer the verdict. | Add a status word to each row (for example row 3 "Partly met: bodies validated, no size bounds"; row 5 "Not met as far as the code shows; spec statement Unknown"; row 6 "Met, with a wider method list"). Keep the fact ids already cited. |
| RV-2 | Minor | security-baseline.md row 4 [F-0077] | "Project exception messages are written to name ids or rules only" is the Javadoc's intent (F-0077), stated as a fact about the messages. In code, the 409 text in `TechnicianAvailabilityService.bookJob` includes the technician's name, and `JobController` returns `e.getMessage()` of any `IllegalArgumentException` (F-0191). No internals leak in the messages read, but the row rests on a comment. | Reword to "Javadoc says ...; the messages read name ids, fields and a technician name, and contain no class, path or stack text"; link F-0191 to this row. |
| RV-3 | Minor | security-baseline.md rows 1 and 2 [F-0168]; improvement-backlog.md B-05 | The repo has a push scanner: `.githooks/pre-push`, `.pushscan-allow` and `pipeline.py push`, which the baseline's own section "Before any git push" names. The documents do not mention it, so that section is unaddressed and B-05 proposes a scan without saying one exists. | Add a fact on the scanner (existence, whether the hook is enabled: Unknown), cite it in rows 1 and 2, and reword B-05 to run or extend it. |
| RV-4 | Minor | debt-inventory.md "Job status never changes after creation" [F-0101]; "Reserved stock can never be released" [F-0193] | F-0101 is an Unknown fact ("how a job moves from SCHEDULED ... is Unknown"), but the row states a definite. I confirmed that no main code calls `setStatus`. F-0193 builds on a cancelled job that no code can produce. Both are missing capability, not defects. | Reword the first row to "No main code changes job status; how it should change is Unknown". Mark the second as a gap in a feature that does not exist yet. |
| RV-5 | Minor | debt-inventory.md, rows classed as debt that are not | "README lists work orders, a portal, SLA tracking and dispatch that the code does not have" [F-0048]: the README says features are built one after another, and F-0048 says planned or not is Unknown. "Owners unknown" [F-0042] and "Five of 13 test files not read" [F-0166, F-0143] are gaps in discovery. "`JobController` maps every `IllegalArgumentException` to 404" [F-0191] sits under "Differences between rules and code", but `api-error-contract.md` leaves local 404 and 409 mappings unchanged. | Move these rows to an Unknowns section, or add the qualifier. Move F-0191 to a code-quality table. |
| RV-6 | Minor | debt-inventory.md first row, "its logic is checked by hand only" [F-0187] | No fact shows that anyone checks the frontend by hand. F-0148 says UI criteria are "reported as not verified". The fact claim and the row overstate. | Restate F-0187 and the row as "has no automated test; UI criteria are reported as not verified under the project rules". |
| RV-7 | Minor | improvement-backlog.md B-01 and B-02 "high" | The backing facts are medium confidence or Unknown, no vulnerability is shown, data is mock, and baseline invariant 5 accepts open endpoints until a spec says so. "High" has no stated reason. B-01 is a cheap decision, B-02 a cheap command. | Give a one-line reason for each priority, or lower both to medium. |
| RV-8 | Minor | F-0176 (Unknown), F-0071, security-baseline.md row 8 | F-0176 can be closed cheaply. In this review `technician-calendar.component.ts`, `stock-view.component.ts`, `technician.service.ts`, `parts.service.ts` and `app.component.ts` contain no `bypassSecurityTrust`, `eval`, `document.write` or `innerHTML`. `main.ts` and the models were not opened. F-0071 ("whether those paths exist was not checked"): the working tree has `pipeline/` with only `memory` and `validation`, and it is git-ignored, so the cited `pipeline/bugs` and similar paths are probably dead. | Restate F-0176 after a search of all `.ts` files. Restate F-0071 once checked at the commit. |
| RV-9 | Minor | security-baseline.md settings table, "Secrets in the files read" [F-0090] | F-0090 says there is no persistence property. The claim "no secrets" is true (three property lines, checked), but the cited fact does not say it. | Cite F-0168, whose note says it, or add a fact. |

Counts: Blocker 0, Major 1, Minor 8.

## Checks

1. Citations and links: every claim row cites a fact on the same topic, except as noted in RV-4, RV-6 and RV-9. All 21 backlog items (B-01 to B-21) cite debt or risk facts that match their proposal. Debt rows with no backlog item (time zone [F-0100], duplicated checks [F-0192]) are not an error.
2. Reality and size: all risks and debt rows were confirmed in the code (see the spot-check list). No row shows a vulnerability or an inflated confidence. Severity is not given in the inventory. Priority is the open point (RV-7).
3. Vulnerabilities and support status: none claimed. CVE status is Unknown [F-0178]. Spring Boot, Angular and Java support statements (F-0180 to F-0182) are Inferred, medium or low, and labelled as general knowledge. Versions the repository does not show are Unknown [F-0183].
4. Baseline coverage: all 11 invariants have a row with at least one fact. Status labels are missing (RV-1). The "Before any git push" section is not addressed (RV-3).
5. Backlog: no dates, owners or schedules. B-03 "after B-02" is an ordering of dependencies, not a schedule. Items needing a decision (B-09) say so.

## Facts spot-checked

Result "confirmed" means the claim matches the code or file read in this review.

| Fact | Status | Result |
|---|---|---|
| F-0169 CORS one origin, no credentials | Discovered | confirmed |
| F-0170 CORS allows PUT and DELETE, no such endpoint | Inferred | confirmed (7 endpoints, GET and POST only) |
| F-0171 data-changing endpoints open | Inferred | confirmed; medium is right |
| F-0173 no size bounds on `customerName` or `lines` | Inferred | confirmed |
| F-0174 jobs list grows, nothing removes | Inferred | confirmed |
| F-0175 templates use interpolation only | Discovered | confirmed (4 HTML files) |
| F-0177 no TLS, `http://` API address | Inferred | confirmed |
| F-0179 no scanning configured | Inferred | confirmed for the pom and `package.json`; the CI absence rests on F-0134 (no workflow files under `.github/`) |
| F-0180, F-0181, F-0182 support status | Inferred | labelled general knowledge, medium or low, not shown in the repo; acceptable |
| F-0184 no versions in pom dependencies | Discovered | confirmed |
| F-0185 `@angular/router` unused | Inferred | confirmed in the files read |
| F-0186 `@angular/animations` unused | Inferred | confirmed in the files read; low is right |
| F-0187 frontend has no automated test | Inferred | confirmed, wording in RV-6 |
| F-0188 coverage not measured | Inferred | confirmed |
| F-0189 booking check then save, no lock | Inferred | confirmed |
| F-0190 plain `ArrayList` shared by threads | Inferred | confirmed |
| F-0191 catch-all `IllegalArgumentException` to 404 | Inferred | confirmed; `InvalidRequestException` extends `RuntimeException`, so no wrong mapping today |
| F-0192 checks repeated in DTO, service, store | Inferred | confirmed |
| F-0193 reservations never released | Inferred | confirmed as built; scenario in RV-4 |
| F-0194 garbled dash in `app.component.html` | Discovered | confirmed (the pom's dash reads correctly with the same tool, so the fault is in the file) |
| F-0195 address and origin fixed in code | Inferred | confirmed |
| F-0196 `npm run build` uses development config | Inferred | confirmed in `angular.json` |
| F-0101 job status never set | Unknown | no `setStatus` call in the main code read |
| F-0132 two unmapped exceptions | Inferred | confirmed (`reserve` throws `IllegalArgumentException`, `applyReservation` throws `IllegalStateException`, no handler) |
| F-0067, F-0068, F-0070 rule versus code | Inferred, Inferred, Discovered | confirmed |

Unknown facts F-0168, F-0172, F-0176, F-0178, F-0183, F-0197 and F-0198 are shaped correctly: low confidence, no source, a note saying what is missing.

Verdict: NEEDS_CHANGES


## Round 2

Reviewer: reviewer-agent (re-review). Nothing was edited except this file. No command was run; `discovery check` exit 0 is taken from the brief. I read the four documents and facts F-0168 to F-0202 in `facts.jsonl`. For changed or new facts I opened: `JobController`, `TechnicianAvailabilityService` (messages, Javadoc `pipeline/` paths), `.gitignore`, the `pipeline/` folder listing, `.githooks/pre-push`, `frontend/package.json`, `main.ts`, the three model files, both component `.ts` files, and the frontend `src` listing. Earlier in round 1 I read the services, `app.module.ts`, `environment.ts` and the templates.

| ID | Status | Why |
|---|---|---|
| RV-1 | Resolved | The baseline table has a Status column and every one of the 11 rows has a status. Row 5 reads "Not met as far as the code shows", row 6 "Met, with a wider method list", row 3 "Partly met". Fact ids are kept. |
| RV-2 | Resolved | Row 4 now says the Javadoc states the intent [F-0077] and that the messages read name ids, fields and a technician name with no class, path or stack text [F-0199]. F-0199 matches the code: the three messages are in `bookJob`, and `JobController` returns `e.getMessage()` for both `IllegalArgumentException` and `IllegalStateException`. F-0191 is linked to the row. |
| RV-3 | Resolved | The push check appears only as context. F-0200 cites the baseline's "Before any git push" section and says the scanner files are outside the discovery roots. F-0201 is Unknown with a note. Rows 1 and 2, the Unknowns list and B-05 use them. The documents do not claim the hook is enabled or describe the scanner's internals. `.githooks/pre-push` agrees with F-0200 (runs `pipeline.py push`, needs `core.hooksPath`), though the fact does not rely on it. |
| RV-4 | Resolved | The job status row reads "No code changes a job's status; how it should change is Unknown" and sits under "Capabilities not built yet (gaps, not defects)". The reservation row says no cancelled job can exist today. F-0193 is reworded the same way. |
| RV-5 | Resolved | The README, owners and unread-test-file rows are now under "Unknowns and gaps in discovery (not debt)". F-0191 moved to a "Code quality" table with the note that `api-error-contract.md` leaves local 404 and 409 mappings unchanged and that no wrong mapping exists today. |
| RV-6 | Resolved | F-0187 and the row now say "no automated test; UI criteria are reported as not verified under the project rules" and "no fact shows whether anyone checks the frontend by hand". |
| RV-7 | Resolved | B-01 and B-02 are medium, with a stated reason for each below the table. No item is high. |
| RV-8 | Resolved | F-0176 is restated as Inferred, medium: 12 `.ts` files named. The `src` listing has exactly 12 `.ts` files (main, app.module, app.component, calendar and stock-view components, two services, three models, environment). I read all of them and found no `bypassSecurityTrust`, `eval`, `document.write` or `innerHTML`. F-0202 restates F-0071. The `pipeline/` folder holds only `memory` and `validation`, `.gitignore` lists `/pipeline/`, and the Javadoc cites `pipeline/features/` and `pipeline/decisions/`. The fact states it did not list the commit. |
| RV-9 | Resolved | The secrets row cites F-0168 as well as F-0090. |

New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-10 | Minor | improvement-backlog.md intro | The intro refers to "the high, medium and low labels", but no item is now high. | Say "medium and low", or leave as is if a human may raise one. |
| RV-11 | Minor | debt-inventory.md last row of "Differences between rules and code"; F-0202 | The row says the cited paths are "probably dead". F-0202's claim says they "are therefore dead references". The fact is the stronger of the two, and its evidence is a working-tree listing, not the commit. | Soften F-0202's claim to "probably", or note in the evidence that `/pipeline/` is ignored, so the cited files cannot be in the commit unless they were tracked before the ignore line was added. |

Counts: RV-1 to RV-9 resolved 9, open 0. New: Blocker 0, Major 0, Minor 2.

Checks on the re-read: all 11 invariants have a status and a fact; the push-check section is addressed as context only; no row claims a vulnerability; Unknown facts (F-0168, F-0172, F-0178, F-0183, F-0197, F-0198, F-0201) are low confidence with notes; frontend dependency counts match `package.json` (11 runtime, 4 dev, 15 total); the backlog has no dates or owners.

Verdict: APPROVED
