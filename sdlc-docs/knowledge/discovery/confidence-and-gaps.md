<!-- discovery: discovery-001 -->
# Confidence and gaps

Workflow discovery-001, validation stage. Ledger: `sdlc-docs/knowledge/discovery/facts.jsonl` at ledger commit 1925446 (product code identical to 08c07df). Verdicts: `verdicts/discovery-001-1.jsonl` to `-4.jsonl`. Counts are taken from those files after step 2 (restatement). The `discovery status` output given to the maker was from before step 2; the differences are explained under each table.

## Counts by effective status

| Effective status | Count | Notes |
|---|---|---|
| Human Approved | 0 | No entry in `approvals.jsonl` yet |
| Validated | 173 | `validated` verdict in batches 1 to 4 (170) and batch 5 (3 restated facts F-0203 to F-0205) |
| Discovered | 0 | Every Discovered fact has a verdict |
| Inferred | 4 | The 4 unverifiable facts (F-0160, F-0180, F-0181, F-0182) |
| Unknown | 18 | Listed below |
| Superseded | 4 | F-0120 (by F-0130, earlier stage), F-0098 (by F-0203), F-0156 (by F-0204), F-0176 (by F-0205) |
| **Total** | **199** | 196 before step 2, plus 3 new facts |

Before step 2 the status output showed Inferred 7 and Superseded 1. The three contradicted facts were counted as Inferred then. They are now superseded, and the three new facts replace them in the Inferred count.

## Counts by confidence

| Confidence | All 199 facts | 195 live facts (superseded excluded) |
|---|---|---|
| high | 116 | 116 |
| medium | 61 | 57 |
| low | 22 (18 Unknown, 4 others) | 22 |

The four superseded facts were all medium. The validated facts are 116 high, 51 medium and 3 low (F-0158, F-0166, F-0186).

## Unknown facts and what would close them

| Fact | What is unknown | Evidence that would close it |
|---|---|---|
| [F-0042] | Owner of each backend package and frontend component | A CODEOWNERS file or an owner list from the project owner |
| [F-0043] | Packaging, deployment and CI | A read of the whole repository for pipeline or deployment files, or a statement from the owner that none exist ([F-0134] covers the main file types) |
| [F-0045] | Node.js version the frontend needs | An `engines` field or `.nvmrc` added by the owner, or the Node version used for the validation run |
| [F-0101] | How a job moves from SCHEDULED to COMPLETED or CANCELLED | A spec or owner statement; a search of all code, tests included, for `setStatus` callers |
| [F-0102] | Response bodies for 405, 415, unknown route and an unmapped `IllegalArgumentException` | A live check on a free port (never 8080) or a test that pins the body; reading the five unread test files |
| [F-0128] | Behaviour under load and concurrent bookings | A load or concurrency run against a started backend, with results recorded |
| [F-0129] | Logging, monitoring and health checks | A search of the main code for logger use; a statement on external monitoring |
| [F-0143] | Number of backend test cases and their outcomes in the validation run | A test run without `-q`, or the Surefire reports kept from that run |
| [F-0159] | Test coverage as a figure | A coverage run (a coverage tool is a new dependency and needs a recorded decision) |
| [F-0164] | Maven, JDK, Node and npm versions needed and used | `mvn -v`, `java -version`, `node -v` and `npm -v` recorded with the validation run |
| [F-0165] | Any environment beyond a developer machine | Owner statement on hosting, environments and release process |
| [F-0168] | Secrets or personal details elsewhere in the repository or its history | A secret scan over the working tree and history, with its scope recorded |
| [F-0172] | Whether the feature specs say who may call the data-changing endpoints | A read of the specs under `sdlc-docs/state/workflows/` (outside the discovery roots) |
| [F-0178] | Known vulnerabilities in declared or transitive dependencies | A dependency scan of both builds, with the report kept |
| [F-0183] | Exact installed frontend versions and backend transitive versions | A read of `frontend/package-lock.json` and a Maven dependency tree |
| [F-0197] | TODO or FIXME markers | A text search of all source and test files |
| [F-0198] | Deprecated API use | A compile with deprecation warnings shown, and the frontend build output in full |
| [F-0201] | Whether the pre-push hook is enabled, what the push check scans and what it found | A read of the hook and scanner, and a recorded run of `pipeline.py push` |

## Contradicted facts and their replacements

| Old fact | What was wrong (validator) | Replacement | State of the replacement |
|---|---|---|---|
| [F-0098] | Said the store enforces no relation. `MockDataStore.applyReservation` does reject an unknown part id | [F-0203]: the store enforces part existence only; it does not check technician ids (`save` is a bare `jobs.add`) or job ids (`computeIfAbsent`) | Validated (batch 5), medium |
| [F-0156] | Said all eight test files read fit three levels. `Adr005JacksonPremiseTest` is a `@JsonTest` slice test | [F-0204]: seven of eight fit three levels, the eighth is a fourth kind; most were read only in part (first 50 to 70 lines); five unread files are not placed | Validated (batch 5), medium |
| [F-0176] | Counted 12 frontend `.ts` files; there are 11 ([F-0008]) | [F-0205]: the 11 files hold no `bypassSecurityTrust`, `eval`, `document.write`, `innerHTML` or direct DOM write; no spec files | Validated (batch 5), medium |

The documents that cited the old facts now cite the replacements: `architecture/data-flow.md`, `architecture/database-inventory.md`, `security/security-baseline.md`, `testing/test-strategy.md`.

## Unverifiable facts

These stay in the ledger with an `unverifiable` verdict and are not restated.

| Fact | Claim (short) | Why the validator could not check it | Evidence that would close it |
|---|---|---|---|
| [F-0160] | `mvn package` is expected to give an executable jar `serviceforge-backend-0.1.0` | Depends on the Spring Boot parent POM, outside the repository; no packaging command was run | Run `mvn package` in `backend/` and list the jar produced |
| [F-0180] | Spring Boot 3.2 line is likely past open-source support | General knowledge, not in the repository | The Spring Boot support page, checked by a person |
| [F-0181] | Angular 17 is likely past long-term support | General knowledge, not in the repository | The Angular support page, checked by a person |
| [F-0182] | Java 17 is long-term support; remaining support depends on the vendor | General knowledge, and the repository names no JDK vendor | The JDK vendor in use and that vendor's support page |

## Low-confidence facts (other than Unknown)

| Fact | Claim (short) | Verdict |
|---|---|---|
| [F-0158] | The NFR-3 timing test could fail on a slow machine | validated |
| [F-0166] | Topics of the five unread test files, from their names only | validated |
| [F-0182] | Java 17 support depends on the vendor | unverifiable; not validated |
| [F-0186] | `@angular/animations` appears unused | validated |

## Reviewer items still open

From the five reviews in `sdlc-docs/state/workflows/discovery-001/reviews/`. Every Round 1 item was resolved in Round 2 in all five reviews. The items below were first raised in Round 2 and no later line in the review resolves them. All are Minor.

| Review | Item | One line |
|---|---|---|
| repository-discovery | RV-12 | [F-0048] is Discovered but also carries an open question; a separate Unknown fact for "planned or not" was asked for |
| repository-discovery | RV-13 | The [F-0045] note says the listing shows no dotfiles; the reviewer saw `.angular`, and the Angular Node-range sentence is uncited outside knowledge |
| repository-discovery | RV-14 | Five facts carried future timestamps. The code-analysis review, Round 2, item RV-4, records them as corrected to 05:02Z; the repository-discovery review itself has no later line |
| repository-discovery | RV-15 | `technology-stack.md` gives "11 runtime and 4 dev dependencies" but cites [F-0010], which says only "15 dependencies" |
| code-analysis | RV-7 | `api-inventory.md` says the second commit "only added `sdlc-docs` files", which the diff run (limited to the product roots) does not show |
| code-analysis | RV-8 | [F-0114] claims no filter or interceptor anywhere, but `derived_from` lists only the controller package fact |
| code-analysis | RV-9 | `module-inventory.md` and `design-patterns.md` say services import DTOs; only `PartsReservationService` does |
| code-analysis | RV-10 | `api-inventory.md` reserve errors, item 1, omits the 400 for a non-numeric `jobId` |
| build-test-deploy | RV-12 | `build-instructions.md` Node row says "no `.nvmrc`" without citing [F-0134] |
| build-test-deploy | RV-13 | [F-0156] did not state the reading depth of the eight files. [F-0204] now states it; the review has not re-checked this |
| debt-risk | RV-10 | `improvement-backlog.md` intro mentions "high" labels, but no item is high |
| debt-risk | RV-11 | [F-0202] says the `pipeline/` paths "are therefore dead"; `debt-inventory.md` says "probably", and the evidence is a working-tree listing |

The architecture-runtime review has no open item.

Triage (2026-12-10, after baseline 1): all 12 items are accepted as they are for baseline 1. None changes a fact status or a conclusion that the baseline relies on. They are corrected at the next `scan --refresh` and re-review (baseline 2). Two of them need only a reviewer re-check, not a content change: repository-discovery RV-14 and build-test-deploy RV-13.

## Needs a person at baseline-approval

Architecture and business-flow assumptions that the code cannot settle:

1. **README areas not built.** The README lists work orders, a customer portal, SLA tracking and mobile dispatch [F-0011]; no code addresses them [F-0048]. Are they planned, out of scope, or elsewhere?
2. **Job status changes.** No code moves a job out of SCHEDULED [F-0101], and no code releases a reservation [F-0193]. Is that intended for now, and how should status change?
3. **Access control of the data-changing endpoints.** `POST /api/jobs` and `POST /api/jobs/{jobId}/reservations` are open to any caller that reaches the port [F-0114][F-0171]. Whether the specs state who may call them is Unknown [F-0172]. The project security baseline is a draft not yet adopted [F-0167].
4. **Unguarded Feature 1 state.** Booking checks then saves with no lock [F-0189]; the rule's example is Feature 2, so this may be an accepted exception [F-0067].
5. **Single process, one machine.** All state is process-local [F-0125], and the API address and CORS origin are fixed to localhost [F-0127]. Confirm this is the intended deployment shape.
6. **Error-style split and component logic.** Feature 1 maps errors in controllers while Feature 2 uses the shared handler, which the rule allows for now [F-0062][F-0063]; `canReserve` sits in a component [F-0083]. Confirm both are accepted.
7. **Ownership.** No owners are recorded [F-0042].

Support-status facts that only a person can check against vendor pages:

8. Spring Boot 3.2 support status [F-0180].
9. Angular 17 support status [F-0181].
10. Java 17 support for the JDK vendor in use [F-0182].
