<!-- discovery: discovery-001 -->
# Improvement backlog (proposals)

Commit read: 9d20279710f09c16a78b1683868b22a0dee4685f. These are proposals only. They have no dates and no owners, and the high, medium and low labels are the maker's suggestion for a human to change. Each item names the debt or risk facts it addresses, cited as [F-nnnn]. Items that add a dependency, a database or a reversal of a project rule need their own recorded decision first (`AGENTS.md`). The human-written rules in `sdlc-docs/knowledge/development/` are not changed by anything here.

| ID | Proposal | Addresses | Priority |
|---|---|---|---|
| B-01 | Decide how the data-changing endpoints are protected, or state in the spec that they are open for now | [F-0171], [F-0114], [F-0172] | medium |
| B-02 | Run a dependency scan for the backend and frontend and keep the report | [F-0178], [F-0179] | medium |
| B-03 | Review moving Spring Boot and Angular to supported lines, after B-02 shows what is affected | [F-0180], [F-0181], [F-0182] | medium |
| B-04 | Review the draft security baseline and adopt or amend it | [F-0167] | medium |
| B-05 | Run the framework's push check [F-0200] (or another secret scan) over the repository and history, and record what it covers and finds; whether it is enabled is Unknown | [F-0168], [F-0200], [F-0201] | medium |
| B-06 | Guard Feature 1 booking so check and save are one step, as ADR-001 did for Feature 2 | [F-0189], [F-0190], [F-0066], [F-0067] | medium |
| B-07 | Return an `ApiError` for 405, 415, unknown routes and the two unmapped exceptions, and confirm no internal text leaks | [F-0059], [F-0132], [F-0102] | medium |
| B-08 | Add upper bounds on `customerName` length and reservation line count, and consider a cap on stored jobs | [F-0173], [F-0174] | medium |
| B-09 | Add a frontend test runner, by recorded decision | [F-0187], [F-0148] | medium |
| B-10 | Search for TODO, FIXME and deprecated API use | [F-0197], [F-0198] | low |
| B-11 | Measure test coverage for the backend | [F-0188], [F-0159] | low |
| B-12 | Make the NFR-3 timing test less sensitive to machine speed, or move it to a separate run | [F-0158] | low |
| B-13 | Make the API address and CORS origin configurable, and use or remove the unused property | [F-0195], [F-0044], [F-0162] | low |
| B-14 | Narrow the CORS method list to the methods the API uses | [F-0170] | low |
| B-15 | Document a production frontend build and a backend packaging command | [F-0196], [F-0160], [F-0134], [F-0165] | low |
| B-16 | Confirm whether `@angular/router` and `@angular/animations` are needed, and remove them if not | [F-0185], [F-0186] | low |
| B-17 | Decide whether Feature 1 errors move to `ApiExceptionHandler`, and narrow the `IllegalArgumentException` catch meanwhile | [F-0063], [F-0062], [F-0191] | low |
| B-18 | Decide whether reservations need a release path and whether job status can change; both matter only if job cancellation is added | [F-0193], [F-0101] | low |
| B-19 | Decide whether `canReserve` stays in the component | [F-0083] | low |
| B-20 | Update the README and the page heading for the current features | [F-0015], [F-0194] | low |
| B-21 | Propose to the owner fixes for the rule-document links and the dead `pipeline/` paths in Javadoc, and the `exception` package in the package list | [F-0070], [F-0071], [F-0202], [F-0068] | low |

Reasons for the two highest priorities. B-01 is medium because the data is mock, no vulnerability is shown, and baseline invariant 5 accepts open endpoints until a spec says otherwise; it is a cheap decision to make early. B-02 is medium because no vulnerability is known (the scan has not been run) and the command is cheap, which makes it a good first step before B-03.
