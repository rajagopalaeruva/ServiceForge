# Review: repository-discovery (discovery-002, rescan)

Raised by: reviewer-agent (discovery checklist). Maker: architect-agent. Commit 79d4ec08c53aad517333c698db7573699118e639.
Read: `ai-sdlc/stages/discovery/repository-discovery.md`, `ledger-format.md`, `project-overview.md`, `technology-stack.md`, `repository-structure.md`, `facts.jsonl` (F-0006, F-0007, F-0008, F-0010, F-0040, F-0206, F-0207, and the facts the three documents cite for the changed rows), `JobStatusController.java`, the backend main and test file lists, and the discovery-001 review for format.
Supplied by the orchestrator, not re-run: `discovery check` exits 0 (DISCOVERY OK).
Scope: only the claims made stale by the 16 stale facts, the three documents, and the new facts F-0206 and F-0207.

## Findings

| ID | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| RV-1 | Minor | F-0040 (ledger), F-0207 | F-0040 states "controller (10 files), service (2 files) and dto (1 file)", total 13. F-0207 states controller 18, service 5, model 1, dto 1, total 25. The two facts about the same folder contradict each other, and F-0040 is still an unmarked `Discovered` fact. The maker left it unedited on purpose. The three documents no longer cite F-0040 (they cite F-0207), so no claim in them is wrong. The ledger format has `superseded_by` for exactly this case ("the id of the fact that restates this one"), and F-0207 restates F-0040. Other facts still derive from F-0040 (F-0204 lists it in `derived_from`), so a reader of the ledger sees a live fact with the old numbers. It is a finding for this stage as a ledger defect, not as a document defect. | Add `"superseded_by": "F-0207"` to F-0040. Do not rewrite its claim; it was true at the old commit. F-0204 is outside this stage (see RV-5). |
| RV-2 | Minor | F-0206 `source.lines` "24-41" | In `JobStatusController.java` the constructor starts at line 24, `@PatchMapping` is at line 28 and `changeStatus` at 29 to 32. `parseTarget` starts at 35 and its `throw new InvalidRequestException(...)` is at about line 43 to 44. The claim says the controller "otherwise throws InvalidRequestException" and "returns 200 with the Job", but the cited range starts in the constructor and ends at the `CANCELLED` check, before the `return` of CANCELLED and the `throw`. The range lies inside the file, so the check passes, but it does not span the throw the claim relies on. The evidence also says the body of `changeJobStatus` was not read, which is honest. | Change `lines` to `28-44` (the endpoint method through the end of `parseTarget`). |
| RV-3 | Minor | project-overview.md, "What the system does today", second bullet: "A job can be closed as COMPLETED or CANCELLED" [F-0206] | F-0206 states what the controller accepts and that it calls `PartsReservationService.changeJobStatus`. It says the body of `changeJobStatus` was not read. "Can be closed" asserts the outcome (the job changes status), which the fact does not establish. The class Javadoc says the endpoint closes a SCHEDULED job, but that precondition is not in the document either. | Reword to "a PATCH endpoint accepts COMPLETED or CANCELLED for a job and passes it to the reservation service [F-0206]", or add a fact that reads `changeJobStatus`. |
| RV-4 | Minor | repository-structure.md Backend components, `PartsReservationService` row, "under a private lock" [F-0027] [F-0206] | F-0027 lists the operations that run under the lock as `listStock`, `reserve` and `getJobReservations`. The row now says the service "reads and changes parts state through MockDataStore under a private lock" and also cites F-0206 for the `JobStatusController` use. No cited fact says `changeJobStatus` runs under the lock. The test names `ReserveReadsStatusUnderLockTest` and `StatusChangeAndReserveSerialisedTest` suggest it does, but I did not read them or the service. F-0047 likewise lists only the Feature 2 calls. | Add a fact for `changeJobStatus` (what it changes, whether under the lock), or word the row to what F-0027 and F-0047 support and say the status-change path was not read. |
| RV-5 | Question | F-0099, F-0204 and other facts outside the three documents | The documents do not cite them, so they are outside this stage. F-0099 says no code releases or cancels a reservation and that `applyReservation` is the only code that lowers stock. With a CANCELLED status change now in the code, that absence claim may be stale. F-0204 still says "13 backend test files" and derives from F-0040. The orchestrator said F-0101, F-0103, F-0107, F-0113 and F-0048 are outside this stage. | For the orchestrator: confirm F-0099 and F-0204 are on the stale list handled by another stage, or add them. |
| RV-6 | Minor | project-overview.md "Health at this commit", technology-stack.md Testing, repository-structure.md Top level: "25 test files" | F-0207's own evidence says one controller-package file, `Feature3HttpSupport`, is a shared helper that the scan also counts as a test file. The documents state "25 test files" and "25 of them tests" with no caveat. The count is what the scan reports, so the claim matches F-0007. A reader may take it as 25 files that hold tests (my read of the `@Test` imports finds none in the helper, which agrees with the evidence). | Add "(one is a shared helper) [F-0207]" in one of the documents, or accept as is. |

Counts: Blocker 0, Major 0, Minor 5, Question 1.

## Checklist results

1. **Citations.** Every changed claim cites a fact that states it, with the exceptions in RV-3 and RV-4 (the fact states less than the sentence). Changed rows: the `JobStatusController` row [F-0206], the `PartsReservationService` row, the test line [F-0207], the overview bullets and the architecture paragraph [F-0206]. All present and traceable.
2. **Counts against the listing.**
   * Backend main Java files: 24 (`ServiceForgeApplication`; controller 5 with `JobStatusController`; service 2; data 1; exception 3; dto 7; model 6). Backend test Java files: 25 (controller 18, service 5, model 1, dto 1), counted by `package` line. 24 + 25 = 49 Java files. Plus `pom.xml` and `application.properties` = 51. Confirmed against F-0007 and the backend row.
   * The four package counts in F-0207 (18, 5, 1, 1) and in the Backend layout line match my count exactly.
   * Frontend 24 (F-0008, unchanged) + 51 + `README.md` = 76. Confirmed against F-0006.
   * The documents say "11 runtime and 4 dev dependencies". F-0010 now states "11 dependencies and 4 devDependencies", so the discovery-001 item about the missing split (RV-15) is closed by the rescan.
3. **Stale numbers or the old commit.** I read all three documents in full. They contain no 13, 37, 62, 10/2/1 split, "three packages" or `08c07dfce2` reference. Both document headers and the overview give commit `79d4ec08c5` or the full hash, which matches F-0006. A pattern search of the documents for these values returned nothing, but it used a multi-file glob that may not have matched, so the full read is the evidence.
4. **F-0040 against F-0207.** The contradiction is real and is the finding RV-1. It does not make any document sentence wrong.
5. **Status and confidence.** F-0206 and F-0207 are `Discovered` with confidence high, with source, commit and timestamps. F-0206 has a `symbol` (`changeStatus`) that occurs in the file. Neither needs `derived_from`.
6. **Framework leakage.** None. The documents describe only `backend`, `frontend` and `README.md`. ADR numbers appear in no new sentence.

## Facts spot-checked

| Fact | Source checked | Result |
|---|---|---|
| F-0006, F-0007 | Main and test file lists | Confirmed (76, 51, 49, 25). |
| F-0010 | Counts in the claim against the documents | Documents agree. `package.json` itself not re-read in this round. |
| F-0206 | `JobStatusController.java` read in full | Claim confirmed: PATCH `/api/jobs/{jobId}/status`, accepts only the text COMPLETED or CANCELLED, throws `InvalidRequestException` with the quoted message, returns 200 with the `Job`, catches nothing. Line range: RV-2. |
| F-0207 | Package declarations of 25 test files | Confirmed (18, 5, 1, 1). Helper note confirmed (`Feature3HttpSupport` has no `@Test`). |
| F-0040 | Same listing | Contradicted by the current tree (RV-1). |

## Limits of this check

* No shell. `discovery check` and git were not run; I relied on the orchestrator's exit 0. Files were read from the working tree, not from commit 79d4ec08c5.
* I counted test and main files by their `package` lines from a text search, not a directory listing. The count of 18 controller test files was done by hand from the match list.
* I did not read `PartsReservationService`, `ApiExceptionHandler`, `MockDataStore` or the six model classes in this round, so RV-4 is based on the cited facts only. The unchanged rows of the three documents were not re-verified against source; they were checked only for stale numbers and the old commit.
* Facts F-0099, F-0101, F-0103, F-0107, F-0113, F-0048 and F-0204 were not reviewed (outside this stage); see RV-5.
* The line numbers in RV-2 come from search output and my own count; the throw is at line 43 or 44.

Verdict: APPROVED. No Blocker or Major. The five Minor items and the Question are for the maker and the orchestrator; RV-1 is the one I would fix before the ledger is approved.
