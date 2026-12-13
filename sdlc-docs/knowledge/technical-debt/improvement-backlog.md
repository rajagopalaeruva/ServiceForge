<!-- discovery: discovery-002 -->
# Improvement backlog (proposals)

Items carried over from baseline 1 were read at commit 9d20279710f09c16a78b1683868b22a0dee4685f. Items changed by the rescan (discovery-002) cite facts at 79d4ec08c53aad517333c698db7573699118e639 or 619b818b36e992330c45e68be908884b89bed5ae. These are proposals only. They have no dates and no owners, and the medium and low labels are the maker's suggestion for a human to change; no item is labelled high. Each item names the debt or risk facts it addresses, cited as [F-nnnn]. Items that add a dependency, a database or a reversal of a project rule need their own recorded decision first (`AGENTS.md`). The human-written rules in `sdlc-docs/knowledge/development/` are not changed by anything here.

| ID | Proposal | Addresses | Priority |
|---|---|---|---|
| B-01 | Decide how the three data-changing endpoints (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`) are protected, or state in the spec that they are open for now | [F-0228], [F-0171], [F-0114], [F-0172] | medium |
| B-02 | Run a dependency scan for the backend and frontend and keep the report; include a read of the frontend lock file | [F-0178], [F-0179], [F-0183] | medium |
| B-03 | Review moving Spring Boot and Angular to supported lines, after B-02 shows what is affected | [F-0180], [F-0181], [F-0182] | medium |
| B-04 | Review the draft security baseline and adopt or amend it | [F-0167] | medium |
| B-05 | Run the framework's push check [F-0200] (or another secret scan) over the repository and history, and record what it covers and finds; whether it is enabled is Unknown | [F-0168], [F-0200], [F-0201] | medium |
| B-06 | Guard Feature 1 booking so check and save are one step, as ADR-001 did for Feature 2; consider the interaction with `changeJobStatus`, which writes `Job.status` under the Feature 2 lock | [F-0189], [F-0190], [F-0066], [F-0067], [F-0210] | medium |
| B-07 | Return an `ApiError` for 405, 415, unknown routes and the two unmapped exceptions, and confirm no internal text leaks; read `WrongContentTypeIsKnownGapTest` first to see what it already asserts | [F-0059], [F-0132], [F-0102], [F-0221] | medium |
| B-08 | Add upper bounds on `customerName` length and reservation line count, and consider a cap on stored jobs | [F-0173], [F-0174] | medium |
| B-09 | Add a frontend test runner, by recorded decision | [F-0187], [F-0148], [F-0008] | medium |
| B-10 | Record the compiler's deprecation warnings and the full output of both builds (a run without `-q`), and keep the Surefire report, to close the deprecated-API and test-count unknowns. TODO and FIXME markers and `@Deprecated` text were searched and found nothing [F-0223], [F-0224], [F-0225], [F-0226] | [F-0198], [F-0221], [F-0222] | low |
| B-11 | Measure test coverage for the backend | [F-0188], [F-0159] | low |
| B-12 | Make the NFR-3 timing test less sensitive to machine speed, or move it to a separate run | [F-0158] | low |
| B-13 | Make the API address and CORS origin configurable, and use or remove the unused property | [F-0195], [F-0044], [F-0162] | low |
| B-14 | Review the CORS method list against the eight endpoints: PUT and DELETE are allowed and unused, PATCH is used and not allowed. Adding PATCH, with a CORS preflight test that loads the application's CORS configuration, is already held as bug-005 (change request, status Deferred, option B: deferred into the frontend feature that first calls the PATCH). This item adds no work to bug-005 | [F-0170], [F-0215], [F-0216], [F-0227] | low |
| B-15 | Document a production frontend build and a backend packaging command | [F-0196], [F-0160], [F-0134], [F-0165] | low |
| B-16 | Confirm whether `@angular/router` and `@angular/animations` are needed, and remove them if not | [F-0185], [F-0186] | low |
| B-17 | Decide whether Feature 1 errors move to `ApiExceptionHandler`, and narrow the `IllegalArgumentException` catch meanwhile | [F-0063], [F-0062], [F-0191] | low |
| B-18 | Decide whether cancelling a job should release its reserved parts; today it does not, and no code releases a reservation | [F-0210], [F-0099], [F-0213] | medium |
| B-19 | Decide whether `canReserve` stays in the component | [F-0083] | low |
| B-20 | Update the README and the page heading for the current features; the README lists three of the eight endpoints | [F-0015], [F-0014], [F-0215], [F-0194] | low |
| B-21 | Propose to the owner fixes for the rule-document links and the dead `pipeline/` paths in Javadoc, and the `exception` package in the package list | [F-0070], [F-0071], [F-0202], [F-0068] | low |
| B-22 | Correct or remove the "paged job list" comment in `TechnicianController`, or decide whether the endpoint should page | [F-0208], [F-0209] | low |
| B-23 | Confirm whether the three endpoints without a frontend caller (`GET /api/technicians/{id}`, `GET /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`) are meant for later features or for other clients | [F-0217], [F-0057], [F-0214] | low |

Reasons for the highest priorities. B-01 is medium because the data is mock, no vulnerability is shown, and baseline invariant 5 accepts open endpoints until a spec says otherwise; it is a cheap decision to make early, and the PATCH endpoint adds a third open data-changing endpoint [F-0228]. B-02 is medium because no vulnerability is known (the scan has not been run) and the command is cheap, which makes it a good first step before B-03. B-18 is medium because the CANCELLED path now exists and leaves stock held [F-0210]; the effect is on mock data only.
