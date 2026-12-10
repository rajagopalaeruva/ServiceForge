# Review: repository-discovery (discovery-001)

Raised by: reviewer-agent (discovery checklist). Maker: architect-agent. Commit 08c07dfce2f64e023c1b1a4ee497620b360074f9.
Read: `ai-sdlc/stages/discovery/repository-discovery.md`, `ledger-format.md`, the three documents, `facts.jsonl`, and the source files listed below. `discovery check` was run by the orchestrator (exit 0); not re-run here (no shell).
Limits: I could not run git, so file content was read from the working tree, not from the commit. Counts were checked against the working-tree listing.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Major | F-0029; repository-structure.md, Backend components row `ApiExceptionHandler` | The claim "maps errors for the parts endpoints" is wrong. `ApiExceptionHandler.java` is a global `@RestControllerAdvice`. It maps bean-validation failures, unreadable bodies and parameter type mismatches to 400, and `NotFoundException` and `ConflictException` to 404 and 409. It applies to every controller, including `POST /api/jobs` validation. The fact's own evidence says the mappings were not read. | Read the class, restate F-0029 from its code (supersede with a new fact), and fix the table row. |
| RV-2 | Major | repository-structure.md, Data flow: "Controllers answer from the in-memory store [F-0024]" | F-0024 only says `MockDataStore` holds the data. The controllers call the services, and no fact says the services use the store (F-0027 says `PartsReservationService` was not read). The sentence adds a claim that the cited fact does not make. | Add an Inferred or Discovered fact for controller to service to store, citing `TechnicianAvailabilityService` and `PartsReservationService`, or reword to what F-0024 supports. |
| RV-3 | Minor | F-0039; repository-structure.md last frontend bullet | The claim "the stock view refreshes after a reservation" depends on `technician-calendar` emitting `reserved`. `app.component.html` binds `(reserved)="onReserved()"` on `app-technician-calendar`, but the emitter was not read. The evidence also says the template was not read, which is now stale. | Read the calendar component and update the evidence, or lower confidence to medium. |
| RV-4 | Minor | F-0032 | The claim "The frontend has no routing" is stated flatly, but the evidence says other files were not searched. The document wording is correctly narrow. `app.component.html` has no `router-outlet`, which supports the claim. | Restate F-0032 to the narrow form the documents use, or add the template check to the evidence. |
| RV-5 | Minor | project-overview.md, Purpose, third bullet | "The README does not say which of the listed areas are built" is uncited, and it sits next to F-0012, where the README says Feature 1 is built. "Whether the other listed areas exist is Unknown" has no Unknown fact. | Reword to "The README names only Feature 1 as built [F-0012]" and add an Unknown fact for the other areas (work orders, customer portal, SLA, mobile dispatch). |
| RV-6 | Minor | project-overview.md, Purpose and What the system does today | Two wording errors. "The controllers read cover" is garbled. "says nothing about the next feature exists" drops the word "yet" and so misreports the README. | Fix both sentences. |
| RV-7 | Minor | project-overview.md, Architecture paragraph | "Spring Boot REST backend" cites F-0018, which states only the app name and port. "Single-page frontend" has no supporting fact. | Cite F-0009 and F-0016 for Spring Boot, F-0021 to F-0023 for REST, and F-0030 or F-0031 for the single-page app, or drop "single-page". |
| RV-8 | Minor | technology-stack.md, Frontend Framework row; F-0010 | "15 declared dependencies" is 11 `dependencies` plus 4 `devDependencies` in `package.json`. The text does not say so. | Write "11 runtime and 4 dev dependencies". |
| RV-9 | Minor | technology-stack.md Backend Dependencies row | `spring-boot-starter-test` has `<scope>test</scope>` in `pom.xml`. The row lists it without scope. | Mark it as test scope. |
| RV-10 | Minor | F-0044, F-0045 | Both Unknowns could be settled by reading more files: a search of the Java files for the property, and a check of the frontend root for `.nvmrc` or an `engines` field (the listing shows no `.nvmrc`). Unknown is honest as written but weak. | Do the search and restate, or keep Unknown and say the search was not done. |
| RV-11 | Minor | repository-structure.md intro | "Generated output (`backend/target`, ...) is excluded" is uncited. | Cite the discovery settings or the scan fact. |

Counts: Blocker 0, Major 2, Minor 9.

## Checklist results

1. Citations: every claim has a citation, except the lines in RV-2, RV-5 and RV-11. Extra prose beyond the fact: RV-1, RV-2, RV-7.
2. Spot-checks: see the table below.
3. Status and confidence: no Discovered fact is really an inference, apart from the stale evidence in RV-3. The Inferred facts (F-0015, F-0028, F-0032) have `derived_from`. Unknown is used for owners, deployment, Node version and the property use. RV-5 asks for one more Unknown.
4. Framework leakage: none. The documents describe only `backend`, `frontend` and `README.md`. The ADR numbers in F-0027 and F-0029 are quoted from code comments and are not claims about `sdlc-docs/`.
5. Guide content: all three documents have the discovery header and cite facts. They state Unknowns, and the repository-structure.md Backend layout and Frontend layout sections are present. The commands and tests the scan should cover (inventory, build files, dependencies, test counts) are in the documents.

## Facts spot-checked

| Fact | Source checked | Result |
|---|---|---|
| F-0006, F-0007, F-0008 | Directory listings | Confirmed. Backend: 22 main Java, 13 test Java, plus `pom.xml` and `application.properties` = 37. Frontend: .ts 11, .json 5, .css 4, .html 4 = 24. 37 + 24 + `README.md` = 62. Test split controller 10, service 2, dto 1 also confirmed (F-0040). |
| F-0009 | `backend/pom.xml` | Confirmed (Java 17, parent 3.2.5, three dependencies; test starter is test-scoped, see RV-9). |
| F-0010, F-0037 | `frontend/package.json` | Confirmed. The 15 is a total (RV-8). |
| F-0015 | README against `PartsController` | Confirmed as an inference (medium is right). |
| F-0017 | `ServiceForgeApplication.java` | Confirmed. |
| F-0018, F-0019 | `application.properties` | Confirmed. |
| F-0021 | `TechnicianController.java` | Confirmed (three GET routes, 404 with `ApiError`). |
| F-0022 | `JobController.java` | Confirmed (201, 404 on `IllegalArgumentException`, 409 on `IllegalStateException`). |
| F-0023 | `PartsController.java` | Confirmed. |
| F-0024, F-0025, F-0026 | `MockDataStore.java` | Confirmed (class comment, three technicians, three jobs from `LocalDateTime.now()`, five parts with the stated stock). |
| F-0027 | `MockDataStore.java` comment | Confirmed as a statement about the comment. The lock was not verified, and the fact says so. |
| F-0028 | `pom.xml` and `MockDataStore` | Confirmed. |
| F-0029 | `ApiExceptionHandler.java` | Contradicted in scope (RV-1). |
| F-0030, F-0031 | `main.ts`, `app.module.ts` | Confirmed. |
| F-0032 | `app.module.ts` | Confirmed for the narrow claim (RV-4). |
| F-0033 | `environment.ts` and directory listing | Confirmed. |
| F-0034, F-0035 | Both service files | Confirmed. |
| F-0036 | `angular.json` | Confirmed. |
| F-0038 | `src/app` listing | Confirmed. |
| F-0039 | `app.component.ts`, `app.component.html` | True as far as read; evidence stale (RV-3). |
| F-0043 | Backend and frontend root listings | No Dockerfile or CI file in the roots. Confirmed. |

Verdict: NEEDS_CHANGES


## Round 2

Raised by: reviewer-agent (discovery checklist), re-review. Commit 08c07dfce2f64e023c1b1a4ee497620b360074f9.
Read: the three documents, `facts.jsonl`, and the working-tree sources for every changed or new fact: `ApiExceptionHandler.java`, `InvalidRequestException.java`, `NotFoundException.java`, `ConflictException.java`, `TechnicianAvailabilityService.java`, `PartsReservationService.java`, `PartsController.java`, `JobController.java`, `TechnicianController.java`, `MockDataStore.java`, `ServiceForgeApplication.java`, `pom.xml`, the DTO classes, `app.module.ts`, `app.component.ts`, `app.component.html`, `technician-calendar.component.ts`, `stock-view.component.ts`, `package.json`, and the backend, frontend and `src/app` listings.
Limits: no shell, so `discovery check` and git were not run, and files were read from the working tree. I did not open the six `model` classes; F-0044's "none contains @Value, @ConfigurationProperties or Environment" is confirmed for the other 16 main files and not for those six.

### Earlier items

| ID | Status | Reason |
|---|---|---|
| RV-1 | Resolved | F-0029 now matches `ApiExceptionHandler.java`: global `@RestControllerAdvice`, six handlers (validation, unreadable body, type mismatch and `InvalidRequestException` to 400; `NotFoundException` 404; `ConflictException` 409), `ApiError` body. The `PartsController` Javadoc supports "does not catch exceptions itself", and `JobController` still has its own catch blocks. The table row in repository-structure.md agrees. |
| RV-2 | Resolved | F-0046 and F-0047 match the constructors and store calls in both services and the controllers' service fields. The Data flow sentence and the two component rows cite them. |
| RV-3 | Resolved | F-0039 now holds: `(reserved)="onReserved()"` in the template, `@Output() reserved` in the calendar, and `this.reserved.emit()` in the success branch of `confirmReservation`. `onReserved` calls `stockView.loadParts`, which calls `getParts`. The evidence is no longer stale. |
| RV-4 | Resolved | F-0032 states the narrow claim (no router module in `AppModule`, no `router-outlet` in `app.component.html`; both confirmed) and its evidence lists what was not searched. |
| RV-5 | Resolved | The Purpose bullet cites F-0012 and F-0048, and the Unknown section lists the areas. See RV-12 for the status of F-0048. |
| RV-6 | Resolved | "The controllers cover ..." and "says nothing about the next feature exists yet" now read correctly against the README. |
| RV-7 | Resolved | The architecture paragraph cites F-0009, F-0016 and F-0021 to F-0023 for Spring Boot and REST. "Single-page" is gone. |
| RV-8 | Resolved | technology-stack.md says "11 runtime and 4 dev dependencies", which matches `package.json`. See RV-15 for the citation. |
| RV-9 | Resolved | The Dependencies row marks `spring-boot-starter-test` as test scope, which matches `pom.xml`. |
| RV-10 | Resolved | F-0044 now records the search of the main Java files. The sixteen files I opened contain no property read, and the Java listing shows 22 main files. F-0045 stays Unknown with a note. See RV-13 for the note's reasoning. |
| RV-11 | Resolved | The intro cites F-0006 to F-0008 and states that counts cover tracked files only. The frontend count of 24 matches the working-tree source files exactly, so no build output is included. |

### New findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-12 | Minor | F-0048; project-overview.md Unknown section | F-0048 has status Discovered, confidence medium, and also states an Unknown ("whether these areas are planned or exist elsewhere is Unknown"). The Unknown section cites it. The ledger format gives Unknown its own status (confidence low, a `note`, no source). One fact now carries both an absence finding and an open question. | Keep F-0048 as the absence finding and add a separate Unknown fact for the open question, then cite that one in the Unknown section. |
| RV-13 | Minor | F-0045 note; technology-stack.md Node.js row | The note says "the listing shows no dotfiles at all, so a hidden file could not be ruled out". The working-tree listing of `frontend/` does show a dotfolder (`.angular`), and the tracked frontend files count exactly 24 (11 `.ts`, 5 `.json`, 4 `.css`, 4 `.html`), which leaves no room for a tracked `.nvmrc`. The stated reason is not correct. The note also says Angular 17.3 requires a specific Node range, which is outside knowledge with no citation. | Restate the note: no `engines` field, and no `.nvmrc` among the tracked files (F-0008). Drop the Angular sentence or mark it as outside knowledge. Change "hidden files not visible in the listing" in the table row to match. |
| RV-14 | Minor | F-0029, F-0044, F-0046, F-0047, F-0048 `source.timestamp` | These five facts carry `2026-12-10T10:40:00Z`. The current time is 2026-12-10T05:02Z, so the timestamps are about five and a half hours in the future. They look like local time (+05:30) written with a `Z` suffix. | Correct the timestamps to the real UTC time of the edit. |
| RV-15 | Minor | technology-stack.md Frontend Framework row; F-0010 | The row gives "11 runtime and 4 dev dependencies" and cites F-0010, but F-0010 states only "15 dependencies". The split is correct against `package.json`, and no cited fact states it. | Add the split to F-0010 or to F-0037 (whose evidence names the `dependencies` and `devDependencies` blocks), or cite `package.json` in the row. |

Counts: Blocker 0, Major 0, Minor 4 new. All of RV-1 to RV-11 resolved (2 Major, 9 Minor).

Verdict: APPROVED
