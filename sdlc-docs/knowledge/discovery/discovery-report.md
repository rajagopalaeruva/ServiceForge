<!-- discovery: discovery-001 -->
# Discovery report

Workflow discovery-001 on repository ServiceForge, branch `discovery/serviceforge-baseline`. Counts and gaps are in [confidence-and-gaps.md](confidence-and-gaps.md).

## Scope

Discovery roots: `backend`, `frontend` and `README.md`, 62 tracked files [F-0006]. Backend 37 files, 13 of them tests [F-0007]. Frontend 24 files, no tests [F-0008]. To compare code with rules, a few files outside the roots were also read: the project rules under `sdlc-docs/knowledge/development/` (for example [F-0062], [F-0135]), the draft security baseline `ai-sdlc/config/security-baseline.md` [F-0167][F-0200], and the `pipeline/` listing and `.gitignore` [F-0202]. Nothing else outside the roots was read.

## Commits

| Commit | Role |
|---|---|
| 08c07dfce2f64e023c1b1a4ee497620b360074f9 | Product code. The scan facts [F-0006] to [F-0010] and the validation commands [F-0140][F-0141] are at this commit |
| 1925446 | Ledger commit for this stage. The orchestrator states its product code (`backend`, `frontend`, `README.md`) is identical to 08c07df. The restated facts [F-0203] to [F-0205] cite it |

Facts from the stages in between cite the commits 526aa8d, 3bf6783, b640c49 and 9d20279, at which the orchestrator also stated the product code was unchanged. `api-inventory.md` records the empty diff for 526aa8d. Neither the maker nor the validator ran git to confirm this.

## Commands run and results

The orchestrator ran these commands at 08c07df, recorded at 2026-12-10T04:53:31Z in `validation-commands.json`:

| Name | Command | Directory | Exit code | Time | Result |
|---|---|---|---|---|---|
| backend-tests | `mvn -q -B test` | `backend/` | 0 | 45.0 s | The output tail has Spring test-context log lines and no summary, so the number of tests and their outcomes are Unknown [F-0140][F-0143] |
| frontend-build | `npm run build` | `frontend/` | 0 | 5.5 s | Development build, initial total 2.48 MB, no warning or error lines in the tail [F-0141][F-0142] |

The scan facts F-0006 to F-0010 come from `discovery scan` at 2026-12-10T04:52:39Z (origin `scan`) [F-0006]. The orchestrator also ran `discovery status` and `discovery check` between stages. The maker and the validator ran no command: they had read and write tools only.

## What was validated

The validator-agent checked all 177 live non-Unknown facts in four batches:

| Batch | File | Facts | validated | contradicted | unverifiable |
|---|---|---|---|---|---|
| 1 | `verdicts/discovery-001-1.jsonl` | 50 | 50 | 0 | 0 |
| 2 | `verdicts/discovery-001-2.jsonl` | 50 | 49 | 1 ([F-0098]) | 0 |
| 3 | `verdicts/discovery-001-3.jsonl` | 50 | 48 | 1 ([F-0156]) | 1 ([F-0160]) |
| 4 | `verdicts/discovery-001-4.jsonl` | 27 | 23 | 1 ([F-0176]) | 3 ([F-0180], [F-0181], [F-0182]) |
| **Total, batches 1 to 4** | | **177** | **170** | **3** | **4** |
| 5 (restated facts) | `verdicts/discovery-001-5.jsonl` | 3 | 3 | 0 | 0 |

Method: `cross-check` against the source files, except [F-0140] and [F-0141], which were checked by `command` against `validation-commands.json`. The 170 counts are from before restatement.

The three contradicted facts were restated in step 2 as [F-0203], [F-0204] and [F-0205]. Each old fact now carries `superseded_by`. The documents that cited them were updated. The validator-agent checked the three new facts in batch 5 (`verdicts/discovery-001-5.jsonl`): 3 validated, 0 contradicted, 0 unverifiable. `discovery check --strict` exits 0.

## What was not validated

- **18 Unknown facts.** They have no source and are not checked by design. Each is listed in [confidence-and-gaps.md](confidence-and-gaps.md) with the evidence that would close it (for example [F-0043], [F-0101], [F-0168], [F-0178]).
- **4 unverifiable facts.** [F-0160] needs a packaging run. [F-0180], [F-0181] and [F-0182] are support-status statements from general knowledge and need a person to check the vendor pages.
- Nothing else: the three restated facts [F-0203] to [F-0205] were validated in batch 5.
- **Files outside the roots**, apart from the rule and baseline files named under Scope. This includes the feature specs [F-0172], the push-check scanner [F-0201] and any deployment material [F-0043].
- **Parts of the roots not read**: five of the 13 backend test files, and most of the other eight beyond their first 50 to 70 lines [F-0204] [F-0166]. Also the content of `frontend/package-lock.json` [F-0183].
- **Nothing searched by tool.** Absence claims (for example [F-0113], [F-0124], [F-0205]) come from reading files, not from a text search. TODO markers and deprecated APIs were not searched at all [F-0197][F-0198].

## Limits

- The validator had no shell. It read the working tree, not the commit, and could not check the commit or the branch recorded in each fact's source (verdict on [F-0006]).
- The maker had no shell either. The commit equivalence across the cited commits rests on the orchestrator's statement.
- [F-0010] is validated, but its wording "15 dependencies" is 11 `dependencies` plus 4 `devDependencies` in `package.json`. This is known framework bug 7, and the fact was left unchanged. `technology-stack.md` gives the split.
- Twelve Minor reviewer items remain open; see [confidence-and-gaps.md](confidence-and-gaps.md).
