<!-- discovery: discovery-002 -->
# Confidence and gaps

Workflow discovery-002 (rescan), debt-risk stage. Ledger: `sdlc-docs/knowledge/discovery/facts.jsonl`, read at branch tip 619b818b36e992330c45e68be908884b89bed5ae. Facts of the rescan cite commit 79d4ec08c53aad517333c698db7573699118e639 or 619b818; the validation run was at 60f38fe [F-0220]. The maker has no shell and did not run `discovery status`. The counts below are therefore made by hand for the new facts only. Validation of the rescan facts has not run, so none of them has a verdict.

## Counts

| Group | Count | Notes |
|---|---|---|
| Facts added by the rescan, F-0206 to F-0230 | 25 | 19 Discovered, 3 Inferred, 3 Unknown |
| of which confidence high | 11 | F-0206 to F-0212, F-0216, F-0218, F-0219, F-0220 |
| of which confidence medium | 11 | F-0213, F-0214, F-0215, F-0217, F-0222, F-0223 to F-0228 |
| of which confidence low | 3 | the three Unknown facts F-0221, F-0229, F-0230 |
| Effective status (Validated, Human Approved, Superseded) of the whole ledger | not computed here | `discovery status` computes it from the verdict and approval files |

The debt-risk stage added F-0223 to F-0230 (eight facts: four text searches F-0223 to F-0226, the CORS test search F-0227, the three-endpoint access fact F-0228 and the Unknowns F-0229 and F-0230).

For comparison only, baseline 1 ended with 199 facts, of which 173 were validated, 4 unverifiable, 18 Unknown and 4 superseded, and no human approval was recorded. Some of those facts have since been restated or superseded, so those figures no longer describe the ledger.

## Facts replaced since baseline 1

The documents cite the replacing fact. A superseded fact is not cited for a current claim.

| Replacing fact | What it now states |
|---|---|
| [F-0130] | Read flows, including the two callers of `GET /api/parts` |
| [F-0203] | The store enforces part existence only; relations are otherwise by id and checked in services |
| [F-0204] | Test layout of eight earlier test files and their reading depth. It still counts the earlier 13 files; read it together with F-0207 |
| [F-0205] | The 11 frontend `.ts` files hold no unsafe output API |
| [F-0207] | Backend test files: 25 in four packages (controller 18, service 5, model 1, dto 1), one a shared helper |
| [F-0211] | The dto package holds six types |
| [F-0212] | The controller package holds five classes |
| [F-0213] | A job leaves SCHEDULED only through the PATCH endpoint (medium; seeded statuses not re-read) |
| [F-0215] | Eight REST endpoints in four controllers, one startup seed, no filter, interceptor, scheduler or listener found |

## Live facts whose wording is partly out of date

These facts are not superseded, so the documents may still cite them for the part that holds. Each is listed with the newer fact to read beside it. Restating them is a decision for the owner at the next ledger step.

| Fact | What is out of date | Newer fact |
|---|---|---|
| [F-0099] | Says no code edits jobs other than `bookJob` adding one; `changeJobStatus` now edits `Job.status`. The statements on stock and on releasing reservations still hold | [F-0210] |
| [F-0114] | Says seven endpoints in three controllers; the no-authentication conclusion is not superseded | [F-0215], [F-0228] |
| [F-0170] | Says the seven endpoints are GET and POST only; there are eight, including one PATCH | [F-0215] |
| [F-0171] | Names two data-changing endpoints; there are three | [F-0228] |
| [F-0193] | Says no cancelled job can exist today; the PATCH endpoint can cancel a job | [F-0213], [F-0210] |
| [F-0057] | Says two endpoints have no frontend caller; there are three | [F-0217] |
| [F-0157], [F-0102] | Count 13 test files | [F-0207] |
| [F-0143] | Test count unknown for the earlier run | [F-0221] for the latest run |

## Unknown facts and what would close them

| Fact | What is unknown | Evidence that would close it |
|---|---|---|
| [F-0042] | Owner of each backend package and frontend component | A CODEOWNERS file or an owner list from the project owner |
| [F-0043] | Packaging, deployment and CI | A read of the whole repository for pipeline or deployment files, or a statement from the owner that none exist ([F-0134] covers the main file types at the earlier commit) |
| [F-0045] | Node.js version the frontend needs | An `engines` field or `.nvmrc` added by the owner, or the Node version used for the validation run |
| [F-0102] | Response bodies for 405, 415, unknown route and an unmapped `IllegalArgumentException` | A live check on a free port (never 8080), or a read of `WrongContentTypeIsKnownGapTest` and the other unread test files |
| [F-0128] | Behaviour under load and concurrent bookings | A load or concurrency run against a started backend, with results recorded |
| [F-0129] | Logging, monitoring and health checks | A search of the main code for logger use; a statement on external monitoring |
| [F-0143], [F-0221] | Number of backend test cases and their outcomes in the validation runs | A test run without `-q`, or the Surefire reports kept from that run |
| [F-0159] | Test coverage as a figure | A coverage run (a coverage tool is a new dependency and needs a recorded decision) |
| [F-0164] | Maven, JDK, Node and npm versions needed and used | `mvn -v`, `java -version`, `node -v` and `npm -v` recorded with the validation run |
| [F-0165] | Any environment beyond a developer machine | Owner statement on hosting, environments and release process |
| [F-0168] | Secrets or personal details elsewhere in the repository or its history | A secret scan over the working tree and history, with its scope recorded |
| [F-0172] | Whether the feature specs say who may call the data-changing endpoints | A read of the specs under `sdlc-docs/state/workflows/` (outside the discovery roots) |
| [F-0178] | Known vulnerabilities in declared or transitive dependencies | A dependency scan of both builds, with the report kept |
| [F-0183] | Exact installed frontend versions and backend transitive versions, and whether the frontend lock file changed since baseline 1 | A read of `frontend/package-lock.json` and a Maven dependency tree |
| [F-0197] | TODO or FIXME markers: searched in `backend/src` and `frontend/src` with no match [F-0223], [F-0224]; the Unknown stays for files outside those folders and for other spellings | A wider text search, if the owner wants it |
| [F-0198] | Deprecated API use: no `Deprecated` or `SuppressWarnings` text [F-0225], [F-0226]; calls into deprecated framework APIs are not shown | A compile with deprecation warnings shown, and the frontend build output in full |
| [F-0201] | Whether the pre-push hook is enabled, what the push check scans and what it found | A read of the hook and scanner, and a recorded run of `pipeline.py push` |
| [F-0229] | What a browser receives for a PATCH preflight | A preflight request against a backend on a free port (never 8080) |
| [F-0230] | What 17 of the 25 backend test files assert | A read of those files |

The baseline 1 Unknown about how a job changes status is answered by [F-0213] and is no longer listed.

## Unverifiable facts

These stay in the ledger with an `unverifiable` verdict from baseline 1 and are not restated.

| Fact | Claim (short) | Why the validator could not check it | Evidence that would close it |
|---|---|---|---|
| [F-0160] | `mvn package` is expected to give an executable jar `serviceforge-backend-0.1.0` | Depends on the Spring Boot parent POM, outside the repository; no packaging command was run | Run `mvn package` in `backend/` and list the jar produced |
| [F-0180] | Spring Boot 3.2 line is likely past open-source support | General knowledge, not in the repository | The Spring Boot support page, checked by a person |
| [F-0181] | Angular 17 is likely past long-term support | General knowledge, not in the repository | The Angular support page, checked by a person |
| [F-0182] | Java 17 is long-term support; remaining support depends on the vendor | General knowledge, and the repository names no JDK vendor | The JDK vendor in use and that vendor's support page |

## Low-confidence facts (other than Unknown)

| Fact | Claim (short) | Verdict at baseline 1 |
|---|---|---|
| [F-0158] | The NFR-3 timing test could fail on a slow machine | validated |
| [F-0166] | Topics of five earlier test files, from their names only | validated |
| [F-0182] | Java 17 support depends on the vendor | unverifiable; not validated |
| [F-0186] | `@angular/animations` appears unused | validated |

## Reviewer items still open

Baseline 1 (`sdlc-docs/state/workflows/discovery-001/reviews/`). The 12 Minor items below were accepted as they were at baseline 1 and were not re-checked by the rescan, except where noted.

| Review | Item | One line | State after the rescan |
|---|---|---|---|
| repository-discovery | RV-12 | [F-0048] is Discovered but also carries an open question | Not re-checked |
| repository-discovery | RV-13 | The [F-0045] note says the listing shows no dotfiles; the reviewer saw `.angular` | Not re-checked |
| repository-discovery | RV-14 | Five facts carried future timestamps; the code-analysis review records them as corrected | Not re-checked |
| repository-discovery | RV-15 | `technology-stack.md` gives "11 runtime and 4 dev dependencies" but cited a fact that said only "15" | Closed for the fact: [F-0010] now states 11 dependencies and 4 devDependencies (per the repository-discovery review of the rescan) |
| code-analysis | RV-7 | `api-inventory.md` said the second commit "only added `sdlc-docs` files" | Not re-checked |
| code-analysis | RV-8 | [F-0114] claims no filter or interceptor anywhere, but `derived_from` lists only the controller package fact | Not re-checked; [F-0215] gives a text search for the same claim over the main code |
| code-analysis | RV-9 | `module-inventory.md` and `design-patterns.md` said services import DTOs; only `PartsReservationService` does | Not re-checked |
| code-analysis | RV-10 | `api-inventory.md` reserve errors omitted the 400 for a non-numeric `jobId` | Not re-checked |
| build-test-deploy | RV-12 | `build-instructions.md` Node row said "no `.nvmrc`" without citing [F-0134] | Not re-checked |
| build-test-deploy | RV-13 | The earlier test-layout fact did not state the reading depth of the eight files | Closed: [F-0204] states it |
| debt-risk | RV-10 | `improvement-backlog.md` intro mentioned "high" labels, but no item was high | Closed: the intro now says no item is high |
| debt-risk | RV-11 | [F-0202] says the `pipeline/` paths "are therefore dead"; `debt-inventory.md` says "probably", and the evidence is a working-tree listing | Open: the fact is unchanged; the document keeps "probably" |

Rescan (`sdlc-docs/state/workflows/discovery-002/reviews/`), as read in the review files for this stage. The debt-risk review of this stage does not exist yet.

| Review | Item | One line | State in the review file |
|---|---|---|---|
| architecture-runtime | RV-6 | Owner to decide whether the CORS omission of PATCH goes to the bug route | Routed: bug-005 holds it as a change request, status Deferred, option B (deferred into the frontend feature that first calls the PATCH). The record is a state file, not a ledger fact, and the review file was not edited. Nothing is fixed in this run [F-0216] |
| architecture-runtime | RV-9 | [F-0214] was edited in place, not restated | Optional Minor; owner may accept |
| code-analysis | RV-2 | Superseded marks and the live older facts | `superseded_by` is now set on five of the facts named; [F-0099] and [F-0114] stay live, see "Live facts whose wording is partly out of date" |
| build-test-deploy | RV-6 | Optional restatement of the "no CI" fact at the current commit | Optional |
| build-test-deploy | RV-12 | The empty diff between the run commit and the counted commit is prose only, with no fact | Optional Minor |
| repository-discovery | RV-5, RV-6 | Stale live facts; the 25 count includes one shared helper | RV-6 is handled in this stage's debt inventory, which notes the helper [F-0207] |

## Needs a person at baseline-approval

Architecture and business-flow assumptions that the code cannot settle:

1. **README areas not built.** The README lists work orders, a customer portal, SLA tracking and mobile dispatch [F-0011]; no code addresses them [F-0048]. Are they planned, out of scope, or elsewhere?
2. **Job status changes.** A job moves from SCHEDULED to COMPLETED or CANCELLED only through the PATCH endpoint, and there is no way back [F-0213], [F-0210]. Cancelling does not release reserved parts, and no code releases a reservation [F-0210], [F-0099]. Is that intended, and should it change?
3. **Access control of the data-changing endpoints.** `POST /api/jobs`, `POST /api/jobs/{jobId}/reservations` and `PATCH /api/jobs/{jobId}/status` are open to any caller that reaches the port [F-0228], [F-0114]. Whether the specs state who may call them is Unknown [F-0172]. The project security baseline is a draft not yet adopted [F-0167].
4. **Unguarded Feature 1 state.** Booking checks then saves with no lock [F-0189], and the status change writes `Job.status` under another lock [F-0210]; the rule's example is Feature 2, so this may be an accepted exception [F-0067].
5. **Single process, one machine.** All state is process-local [F-0125], and the API address and CORS origin are fixed to localhost [F-0127]. Confirm this is the intended deployment shape.
6. **Error-style split and component logic.** Feature 1 maps errors in controllers while Feature 2 and the PATCH endpoint use the shared handler, which the rule allows for now [F-0062], [F-0063], [F-0206]; `canReserve` sits in a component [F-0083]. Confirm both are accepted.
7. **Ownership.** No owners are recorded [F-0042].
8. **CORS and the PATCH endpoint.** The method list omits PATCH [F-0216]. The owner has deferred the change into the frontend feature (bug-005). The frontend feature's spec and plan need to name it; whether the Angular feature will exist is not known to discovery.

Support-status facts that only a person can check against vendor pages:

9. Spring Boot 3.2 support status [F-0180].
10. Angular 17 support status [F-0181].
11. Java 17 support for the JDK vendor in use [F-0182].
