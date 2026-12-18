# Review: architecture-runtime (discovery-002, rescan)

Raised by: reviewer-agent (discovery checklist). Maker: architect-agent. Commit 79d4ec08c53aad517333c698db7573699118e639 (as cited by the facts).
Read: `ai-sdlc/stages/discovery/architecture-runtime.md`, `ledger-format.md`, the review skill, `reviews/code-analysis.md` (format), `current-architecture.md`, `component-diagram.md`, `service-dependencies.md`, `data-flow.md`, `integration-map.md`, `database-inventory.md` (Changes after startup, Concurrency, Unknown), `facts.jsonl` (F-0215 and F-0216 in full; F-0213, F-0214 and the `superseded_by` rows by search; F-0017, F-0055 to F-0059, F-0066, F-0067 by search), `ServiceForgeApplication.java`, `JobStatusController.java`, `PartsReservationService.java` (`changeJobStatus`), `technician.service.ts`, `parts.service.ts`.
Not run by me (no shell): `discovery check` and `git status`. I rely on the orchestrator's report (DISCOVERY OK; only the expected documents and `facts.jsonl` changed).
Scope: the five architecture documents, the Concurrency and Changes sentences of `database-inventory.md` (RV-9 of the previous review), and fact F-0216.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | `integration-map.md`, diagram edge comment and first table row; F-0214 | The edge "5 of 8 endpoints" cites F-0214, but F-0214's claim says "the frontend calls six of the eight endpoints". The count is wrong as stated: only the PATCH call is removed by F-0214's own search, which would give seven, and the real figure is five. Code check: `TechnicianService` has three methods (`getTechnicians`, `getJobsForTechnician`, `bookJob`) and `PartsService` three (`getParts`, `reserveParts`, `getJobReservations`); no component calls `getJobReservations` (F-0057) and nothing calls `GET /api/technicians/{id}` or the PATCH. That gives five endpoints called, so "5 of 8" is correct. The document says so in a parenthesis and says the five is "derived", but no fact holds the five. A reader following the citation finds "six of eight". Six is the count of service methods, not endpoints. `api-inventory.md` repeats "six" (per the parenthesis). | Add a fact (Inferred, `derived_from` F-0034, F-0035, F-0057, F-0214, F-0215) that says five of eight endpoints are called, and cite it on the edge. Restate F-0214 and set `superseded_by`, or correct its wording. Check the "six" in `api-inventory.md`. Do not rewrite the old claim. |
| RV-2 | Minor | `data-flow.md`, PATCH sequence and the paragraph below it | Two points. (a) `S->>D: findJob, then Job.setStatus(target)` draws `setStatus` as a call to `MockDataStore`. In `PartsReservationService.changeJobStatus` line 131 it is called on the `Job` object; only `findJob` goes to the store. (b) The check order is given as "value, then job, then state". In `JobStatusController.changeStatus` the path variable and body are bound first (the class comment says a bad id is reported first), so a non-numeric `jobId` or an unreadable body gives 400 before `parseTarget` runs. The "Errors" section does not mention it for this endpoint, although `api-inventory.md` does (F-0058). The sequence otherwise matches the code: `parseTarget` evaluated before `changeJobStatus`, then lock, 404, 409. | Split the arrow into `findJob` to the store and a self-call for `setStatus`. Add "a bad `jobId` or body gives 400 first [F-0058]" to the paragraph. |
| RV-3 | Minor | `data-flow.md`, paragraph under the PATCH diagram | "A job leaves `SCHEDULED` only through this call" is stated without a hedge. F-0213 has confidence `medium` because seeding in `MockDataStore` was not re-read, and the same document's "Data at rest" says so. The two statements disagree in strength. Seeding that creates a job in another status would not "leave" `SCHEDULED`, so the claim is probably true, but the evidence for "only" is a text search of `setStatus`. | Add "in the main code by a text search of `setStatus`" or point to the hedge in "Data at rest". |
| RV-4 | Minor | `data-flow.md` (three `sequenceDiagram` blocks), `component-diagram.md` | The stage says each node or edge is followed by a fact citation. Every message in the sequence diagrams is cited, and so is every flowchart node and edge. The `participant` lines (nodes) in the three sequence diagrams are not, and in the Startup flowchart nodes A, B and C share their comment with two edges. This is a gap against the letter of step 3, not a wrong claim, since the participants appear in cited messages. | Either cite the participants, or say once in the document that participants are covered by their messages. |
| RV-5 | Minor | `integration-map.md`, "Not found" table, row "Queues, brokers, caches, schedulers, other files" | The row says "none" and cites F-0215. F-0215's evidence says the messaging library check was not repeated (`pom.xml` not re-read) and the confidence is `medium`. The table heading says Inferred, medium, which fits, but the row gives no sign of the unrepeated check; the "Authentication" row does state its limit. | Add "no messaging dependency check repeated [F-0215]" to the row, or cite F-0009 for the dependency list. |
| RV-6 | Question | `integration-map.md` CORS row; `data-flow.md`; `current-architecture.md` Unknown; F-0216 | The documents state, and the code confirms, that `addCorsMappings` allows GET, POST, PUT, DELETE, OPTIONS and omits PATCH, while `PATCH /api/jobs/{jobId}/status` exists. The documents leave the browser outcome as Unknown, which is right for a discovery that ran nothing. Who decides whether this is a defect for the bug route? Today no frontend code calls the endpoint, so nothing visible breaks. | Owner to decide whether to record it as a bug (bug agent) or leave it as a discovery note. No change to the documents is needed. |

Counts: Blocker 0, Major 1, Minor 4, Question 1.

## Checklist results

1. **PATCH sequence and check order (`data-flow.md`).** Confirmed against `JobStatusController.java` and `PartsReservationService.changeJobStatus` (lines 120 to 136): `parseTarget` accepts only the text `COMPLETED` or `CANCELLED`, otherwise `InvalidRequestException("status must be COMPLETED or CANCELLED")`, evaluated as an argument before the service call. Service: lock, unknown job gives `NotFoundException`, status not `SCHEDULED` gives `ConflictException` (also when equal to the target), `setStatus(target)`, unlock in `finally`. Parts and reservations untouched. The controller catches nothing. "Cannot return to SCHEDULED" follows from the 409. "A bad value on an unknown job gives 400" is right. Gaps: RV-2, RV-3.
2. **CORS omission of PATCH.** `ServiceForgeApplication.addCorsMappings` (lines 20 to 24): `/api/**`, origin `http://localhost:4200`, methods `GET, POST, PUT, DELETE, OPTIONS`. PATCH is absent. F-0216's path, symbol `addCorsMappings` and `lines` "19-24" fit the file (the method starts at line 20 with `@Override` at 19). The `serviceforge.cors.allowed-origin` property is not read in this class, as the documents say (F-0019, F-0044). The unknown (what a browser receives) is stated in four places. Confirmed; see RV-6.
3. **"5 of 8" callers.** Eight endpoints: F-0215 (3 GET, 1 POST, 2 GET and 1 POST, 1 PATCH). Frontend `http.*` calls found in the two services: five endpoints (GET technicians, GET technicians/{id}/jobs, POST jobs, GET parts, POST jobs/{id}/reservations). `getJobReservations` is defined and has no caller outside the service. Result 5 of 8 is correct. Defect is in the citation (RV-1).
4. **Component diagram nodes and edges.** Backend: 4 controllers, `ApiExceptionHandler`, 2 services, store and application class are all present in the code; edges match constructor use (`JobStatusController` to `PartsReservationService`; `changeJobStatus` writing `Job.status`). The extra dashed `PRS` to `MDS` edge for `findJob` and the status write is cited (F-0126, F-0210). `AEH` edges to all four controllers match F-0029 and the note that `TechnicianController` has only a type-mismatch 400. CORS edges to four controllers, with the PATCH note on `JSC`. Frontend nodes and edges are unchanged from the first pass. Every node and edge has a comment with ids; participants in sequence diagrams are the exception (RV-4).
5. **Cited fact ids exist and are not superseded.** The orchestrator's `discovery check` passed, which covers existence. I searched the six documents for F-0040, F-0101, F-0103, F-0107, F-0113, F-0098, F-0120 and F-0156. Hits: F-0101 in `current-architecture.md` (Unknown list), `data-flow.md` (Data at rest) and `database-inventory.md` (Unknown), each saying F-0213 answers it. No document cites F-0040, F-0103, F-0107 or F-0113. The ledger rows for F-0040, F-0101, F-0103, F-0107 and F-0098 carry `superseded_by` (F-0207, F-0213, F-0212, F-0211, F-0203). F-0099, still live, is cited in `database-inventory.md` with the statement that it no longer holds for the status field. F-0114 (no authentication, first seven endpoints) is cited with its limit in `integration-map.md`. Pass.
6. **Mermaid at a glance.** Seven flowchart and sequence blocks, all open and close with fences, all use `flowchart`/`sequenceDiagram`, quoted labels where text contains braces, parentheses or slashes, `%%` comments on their own lines, no semicolons in messages, no unclosed quotes. `-.->|...|`, `-. "text" .->` and `-- "text" -->` forms are valid. I did not render them.
7. **Unknowns stated.** Load, logging and monitoring, packaging and CI, response bodies for unhandled errors, README coverage of the PATCH endpoint, seeded statuses, browser outcome for PATCH, owner, Node version, frontend caller (F-0214) are all listed with a fact id. The README grep in the previous review closes the PATCH README unknown with F-0014 (not repeated here).
8. **F-0216 as a fact.** Status `Discovered`, confidence `high`, source and timestamp present, `symbol` occurs in the file, lines inside the file, no `derived_from`, and the evidence names the unrun part. Format matches `ledger-format.md`.
9. **F-0215.** Eight endpoints and one `@PostConstruct` agree with the previous review's mapping count. It is `medium` for its absence search and says so.
10. **`database-inventory.md` sentence (RV-9 of the previous review).** The Concurrency paragraph now says `changeJobStatus` writes `Job.status`, a Feature 1 entity, under the Feature 2 lock, while jobs are added without a lock, and that unsafe interleaving was not examined. Code and F-0066, F-0067, F-0210 agree. The previous RV-9 is resolved.
11. **Headers.** All five documents and `database-inventory.md` carry `<!-- discovery: discovery-002 -->`.

## Limits of this check

* No shell. `discovery check`, `git status` and `git diff` were not run; I rely on the orchestrator.
* I read source files from the working tree, not from commit 79d4ec08c5.
* Mermaid was read, not rendered.
* I did not re-read `MockDataStore`, the model classes, `api-inventory.md` (the "six" in RV-1 is taken from the parenthesis in `integration-map.md`) or the frontend components. The frontend check is a text search of the two service files for `http.*` calls; component and template files were not searched for other HTTP use, so the five-of-eight count rests on F-0214's search and F-0057 for that part.
* The ledger `superseded_by` rows were read from search output that truncated long lines. F-0113's row did not appear in the output, so I did not confirm it; no document cites it.

Verdict: no approval given. No Blocker is open. RV-1 (Major) should be resolved or consciously accepted before the human accepts the stage. A human decides the Question (RV-6).

## Re-review (cycle 1)

Raised by: reviewer-agent (discovery checklist), re-review once after rework. Read: `data-flow.md` (lines 1 to 101), `integration-map.md` (whole), `facts.jsonl` rows F-0214, F-0215, F-0216, F-0217 (read in full by line), `technician.service.ts`, `parts.service.ts`. Searched `sdlc-docs/knowledge/**` and `sdlc-docs/**` for "six of the eight", "six of eight", `F-0214` and `F-0217`; searched `frontend/src/**/*.ts` for `http.get|post|put|patch|delete`. Not run by me: `discovery check` (orchestrator reports DISCOVERY OK).

| ID | Status | Check |
|---|---|---|
| RV-1 | Partly resolved (see RV-7, RV-8) | F-0217 exists (Inferred, medium, `derived_from` F-0034, F-0035, F-0057, F-0214, F-0215) and says five of eight. The `integration-map.md` edge label ("5 of 8") and the table row cite F-0217 first. The table row also explains that "six" counts service methods. The edge and the table are now correct and traceable. Two stale "six" statements remain elsewhere (RV-7, RV-8). |
| RV-2 | Resolved | `data-flow.md` now draws `S->>D: findJob` and a separate self-call `S->>S: Job.setStatus(target) on the found Job object`, which matches `changeJobStatus` line 131. The paragraph says a non-numeric `jobId` or an unreadable body gives 400 before `parseTarget`, cites F-0058, and then gives the value, job, state order. |
| RV-3 | Resolved | The paragraph now opens "In the backend main code, by a text search of `setStatus`, ... seeding was not re-read (see Data at rest) [F-0213]". It matches F-0213's medium confidence and evidence. |
| RV-4 | Resolved | Line 6 of `data-flow.md` says the sequence-diagram participants are covered by the cited messages that name them, and each flowchart node by the comment under its edge. This is the second option I offered. |
| RV-5 | Resolved | The "Queues, brokers, caches, schedulers, other files" row now says F-0215 did not repeat the messaging-dependency check (`pom.xml` not re-read) and that part rests on the dependency list in F-0009. It cites F-0215, F-0124 and F-0009. |
| RV-6 | Open (Question for the owner) | Not reviewed further. The documents still state the PATCH omission and the Unknown browser outcome, and F-0216 is unchanged. A human decides whether it goes to the bug route. |

### Verification of F-0217

The five endpoints in F-0217 match the frontend services: `TechnicianService.getTechnicians` (GET /api/technicians), `getJobsForTechnician` (GET /api/technicians/{id}/jobs), `bookJob` (POST /api/jobs); `PartsService.getParts` (GET /api/parts), `reserveParts` (POST /api/jobs/{jobId}/reservations). `getJobReservations` (GET /api/jobs/{jobId}/reservations) is defined at `parts.service.ts` line 23 and F-0057 says no component calls it. A search of `frontend/src/**/*.ts` for `http.get|post|put|patch|delete` found only these six calls, all in the two service files, and none for GET /api/technicians/{id} or the PATCH. The three endpoints F-0217 excludes are the same three as in the code. The limit is stated in F-0217's evidence: components and templates were not searched again for other HTTP use, and my search covered `.ts` files only. F-0217 is correctly Inferred and medium.

### New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-7 | Major | `api-inventory.md` line 46 ("Callers") | The sentence still reads "The frontend calls six of the eight endpoints from its services" and cites F-0214. The count is wrong (five endpoints, F-0217), and F-0214 does not support it. The sentence also lists only two uncalled endpoints (`GET /api/technicians/{id}` and the PATCH), which leaves out `GET /api/jobs/{jobId}/reservations` as an endpoint; it appears only as a method. `integration-map.md` says api-inventory's "six" counts service methods, but the api-inventory text says "endpoints". The two documents therefore disagree, and the second contradicts its own cited fact. This file is outside this stage's five documents, so I did not review it in the first pass. | Change to "five of the eight endpoints" and cite F-0217, or say "six service methods call five endpoints". Check the rest of `api-inventory.md` for the same count. |
| RV-8 | Minor | F-0214 (`claim` and `evidence`) | The claim carries a rework note that repeats "six of the eight" in a parenthesis, and the evidence still says "the six-of-eight count assumes F-0034, F-0035 and F-0057 still hold". F-0214 is now about the PATCH only, so the evidence points to a count the fact no longer makes. A search for "six of the eight" still hits F-0214 (once in the claim, once in the evidence), which is not the "no longer says" you asked me to confirm. The fact was also edited in place and not restated with `superseded_by`, which is the route my RV-1 fix and the ledger format give for changing a claim. The result is a readable fact but not an audit trail. | Remove the "six-of-eight" wording from the claim parenthesis and from the evidence, or restate F-0214 as a new fact and set `superseded_by` on the old one. Owner may accept the in-place edit; record the reason. |

Counts after re-review: Blocker 0. Major 1 open (RV-7; RV-1 stays partly resolved until RV-7 and RV-8 close). Minor 1 open (RV-8). Question 1 open (RV-6). Resolved: RV-2, RV-3, RV-4, RV-5.

### Limits of this re-review

* No shell. `discovery check` and `git diff` were not run; I rely on the orchestrator.
* Frontend check is a text search of `.ts` files, not a read of components and templates.
* I did not re-read the code behind the data-flow sequence a second time. RV-2 and RV-3 were checked against the new text and my first-pass reading of `changeJobStatus` and `JobStatusController`.
* Mermaid was read, not rendered.
* Only the files named above were searched for "six"; the search output was capped and truncated, so a stale "six" in a file outside `sdlc-docs/knowledge/architecture/` and `facts.jsonl` was not ruled out.

Verdict (cycle 1): no approval given. No Blocker is open. The five RV items for this stage's documents are fixed (RV-2 to RV-5) or fixed in the documents but still contradicted elsewhere (RV-1). RV-7 (Major) should be fixed, or accepted with a recorded reason, before the human accepts the stage. RV-8 is optional. A human decides RV-6.

## Re-review (cycle 2)

Raised by: reviewer-agent (discovery checklist). Scope: RV-7, RV-8 and whether anything else changed. Read: `sdlc-docs/knowledge/architecture/api-inventory.md` (Callers, line 46; shared error mapping line 36), `facts.jsonl` rows F-0214, F-0215 and F-0217 (by line). Searched `sdlc-docs/knowledge/**/*.md` for "six of", "six-of", "calls six" and "six endpoints"; searched `facts.jsonl` for "six". Not run by me: `discovery check`, `git diff`, `git status` (no shell).

### Status of earlier items

| ID | Status | Check |
|---|---|---|
| RV-7 | Resolved | `api-inventory.md` line 46 now reads "The frontend calls five of the eight endpoints from its services", cites F-0217 first (then F-0034, F-0035, F-0057, F-0214), and lists the three uncalled endpoints: `GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status`. It also says `PartsService.getJobReservations` is not used by any component. This matches F-0217 and `integration-map.md`. The README sentence is unchanged. The only other "six" in the file is line 36 (six exception handlers, F-0058), which is correct. |
| RV-8 | Resolved | F-0214's claim now covers only the PATCH: no frontend source calls `PATCH /api/jobs/{jobId}/status`, with "The count of endpoints the frontend calls is in F-0217". The evidence says the absence claim is for the PATCH only and that the five-of-eight count is not made here, see F-0217. Neither field has "six" any more. The fact was edited in place, not restated with `superseded_by`, and the wording of a still-live fact no longer carries the wrong count, so I accept this as an audit-trail point only (Minor 1 below). |
| RV-1 | Resolved | The edge, the table row and `api-inventory.md` now all say five of eight and cite F-0217. No document under `sdlc-docs/knowledge/` contains "six of the eight", "six of eight", "six-of-eight", "calls six" or "six endpoints". In `facts.jsonl` the word "six" no longer occurs in F-0214; the remaining hits are unrelated (six exception handlers, six packages). The search output was capped, so the later part of the ledger was not fully listed. |
| RV-6 | Open (Question for the owner) | Carried unchanged. Owner decides whether the PATCH omission in the CORS mapping (F-0216) goes to the bug route or stays a discovery note. |
| RV-2 to RV-5 | Resolved in cycle 1 | Not re-checked. |

### New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-9 | Minor | F-0214 | The claim was changed in place. `ledger-format.md` and the route I proposed for RV-1 prefer a new fact with `superseded_by` on the old one, so the earlier "six" wording is gone from the ledger and git history is the only trace. F-0214's `timestamp` (2026-12-13T15:10:00Z) is also unchanged, so it does not show the edit. | Owner may accept the in-place edit and record the reason in the stage's decision note. No document change needed. |

Counts: Blocker 0, Major 0, Minor 1 (RV-9, optional), Question 1 (RV-6).

### Whether anything else changed

I could not diff. By reading: F-0215 is in the form I read in cycle 1 (eight endpoints, medium, absence search stated, pom.xml not re-read). F-0217 is in the form I verified in cycle 1 (Inferred, five endpoints named, three excluded). F-0216 is not edited by this pass as far as I read: the search showed the same claim as before. I did not see anything that suggests another fact row or document changed, but only `api-inventory.md` lines 36 and 46 and the F-0214, F-0215 and F-0217 rows were read this cycle. I did not re-read `data-flow.md`, `integration-map.md`, `component-diagram.md`, `current-architecture.md`, `database-inventory.md` or the rest of the ledger, so "no other change" is not confirmed by me. The orchestrator's `git diff --stat` is the check for that.

### Limits of this re-review

* No shell. `discovery check`, `git diff` and `git status` were not run.
* Search output was capped and truncated on long ledger lines, so the F-0214 text comes from a direct read of its line, and the ledger-wide "six" search is partial.
* Frontend counts were not re-checked this cycle; they rest on cycle 1.

Verdict (cycle 2): no approval given. RV-7 and RV-8 are fixed, and RV-1 is closed with them. No Blocker or Major is open. RV-9 (Minor) is optional. RV-6 stays an owner question. The claim that no other documents changed needs the orchestrator's `git diff --stat`.
