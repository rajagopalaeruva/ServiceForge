<!-- discovery: discovery-003 -->
# Improvement backlog (proposals)

Refresh of baseline v2 for workflow discovery-003. Items were checked against the code at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894 and the validation run at f584974dbd5f85eb0350369f5aecba803e41c682 [F-0343]. These are proposals only. They have no dates and no owners, and the medium and low labels are the maker's suggestion for a human to change; no item is labelled high. Each item names the debt or risk facts it addresses, cited as [F-nnnn]. Items that add a dependency, a database or a reversal of a project rule need their own recorded decision first (`AGENTS.md`). The human-written rules in `sdlc-docs/knowledge/development/` are not changed by anything here. Item ids B-nn keep the baseline numbering; dropped ids are listed at the end.

| ID | Proposal | Addresses | Priority |
|---|---|---|---|
| B-01 | Decide how the three data-changing endpoints (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`) are protected, or state in the spec that they are open for now | [F-0293], [F-0292], [F-0172] | medium |
| B-02 | Run a dependency scan for the backend, frontend and e2e packages and keep the report; include a read of the lock files | [F-0178], [F-0183], [F-0268] | medium |
| B-04 | Review the draft security baseline and adopt or amend it; its text still names Angular guidance | [F-0167] | medium |
| B-05 | Run the framework's push check (or another secret scan) over the repository and history, and record what it covers and finds; whether it is enabled is Unknown | [F-0168], [F-0200], [F-0201], [F-0336] | medium |
| B-06 | Guard Feature 1 booking so check and save are one step, as ADR-001 did for Feature 2; consider the interaction with `changeJobStatus`, which writes `Job.status` under the Feature 2 lock | [F-0189], [F-0190], [F-0313], [F-0067] | medium |
| B-07 | Return an `ApiError` for 405, 415, unknown routes and the two unmapped exceptions, and confirm no internal text leaks; read `WrongContentTypeIsKnownGapTest` first to see what it already asserts | [F-0059], [F-0132], [F-0102], [F-0290] | medium |
| B-08 | Add upper bounds on `customerName` length and reservation line count, and consider a cap on stored jobs | [F-0173], [F-0174] | medium |
| B-10 | Record compiler deprecation output for the backend and the frontend build output, to close the deprecated-API unknown | [F-0198], [F-0303], [F-0304] | low |
| B-11 | Add coverage measurement for backend, frontend and e2e, by recorded decision where it adds a tool | [F-0269], [F-0270] | low |
| B-12 | Make the NFR-3 timing test less sensitive to machine speed, or move it to a separate run, after reading its current form | [F-0158] | low |
| B-13 | Make the CORS origin configurable, and use or remove the unused property `serviceforge.cors.allowed-origin` | [F-0265], [F-0044], [F-0337] | low |
| B-14 | Review the CORS method list against the eight endpoints: PUT and DELETE are allowed and unused, PATCH is used and not allowed. Add PATCH with a preflight test that loads the application's CORS configuration; this was held as bug-005 in the earlier baseline and that record was not re-read, so this item adds no work to it | [F-0017], [F-0216], [F-0229], [F-0227] | low |
| B-15 | Document a backend packaging command and the way the e2e jar is built; the README documents only the dev commands | [F-0278], [F-0273], [F-0233], [F-0165] | low |
| B-17 | Decide whether Feature 1 errors move to `ApiExceptionHandler`, and narrow the `IllegalArgumentException` catch meanwhile | [F-0063], [F-0062], [F-0191] | low |
| B-18 | Decide whether cancelling a job should release its reserved parts; today it does not, and no code releases a reservation | [F-0313], [F-0327] | medium |
| B-19 | Decide whether `canReserve` in `frontend/src/lib/jobs.ts` stays as a copy of the backend rule | [F-0257], [F-0313] | low |
| B-20 | Update the README for the current endpoints and features; it lists three of the eight endpoints | [F-0014], [F-0015], [F-0215] | low |
| B-22 | Correct or remove the "paged job list" comment in `TechnicianController`, or decide whether the endpoint should page | [F-0208], [F-0209] | low |
| B-23 | Confirm whether the three endpoints without a frontend caller are meant for later features or for other clients | [F-0252] | low |
| B-24 | Update the stale comments: the "Angular dev server" comment in `application.properties` and the "Spring Boot 3.2" Javadoc in `Adr005JacksonPremiseTest`; decide whether the Angular parity comments in the frontend stay | [F-0337], [F-0338], [F-0342] | low |
| B-25 | Change the declared return type of `JobStatusController.changeStatus` to match what it returns, or document why it stays `ResponseEntity<Job>` | [F-0339], [F-0307] | low |
| B-26 | Replace the placeholder `test` script in `e2e/package.json` with the real command, and decide whether the Windows-only e2e restart needs a second platform | [F-0275], [F-0335], [F-0274] | low |
| B-27 | Add a CI definition and a container or deployment description, by recorded decision; none exists | [F-0336], [F-0268], [F-0165] | low |
| B-28 | State the Node, JDK and Maven versions the build needs (for example an `engines` field), since the declared frontend tool versions do not say | [F-0271], [F-0241] | low |
| B-29 | Fix the dead `pipeline/` paths in Javadoc, and propose the same to the owner for the rule documents | [F-0311] | low |

Reasons for the highest priorities. B-01 is medium because the data is mock, no vulnerability is shown, and baseline invariant 5 accepts open endpoints until a spec says otherwise; it is a cheap decision to make early, and the PATCH endpoint is the third open data-changing endpoint [F-0293]. B-02 is medium because no vulnerability is known (no scan was run) and the command is cheap. B-18 is medium because the CANCELLED path exists and leaves stock held [F-0313]; the effect is on mock data only.

## Dropped since baseline v2

| ID | Reason |
|---|---|
| B-03 (move Spring Boot and Angular to supported lines) | The stack is now Spring Boot 4.0.10 and React; support status is Unknown, not shown [F-0272] |
| B-09 (add a frontend test runner) | Vitest is in place: 7 files, 46 tests pass [F-0299], [F-0332] |
| B-16 (unused Angular packages) | Angular is no longer a dependency [F-0241] |
| B-21 (rule-document links and the `exception` package in the package list) | Not re-checked in this run; the Javadoc part continues as B-29 [F-0311] |
