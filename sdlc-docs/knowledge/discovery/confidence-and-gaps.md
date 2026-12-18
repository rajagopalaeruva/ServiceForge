<!-- discovery: discovery-003 -->
# Confidence and gaps

Workflow discovery-003 (refresh of baseline v2), code at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894 on branch final/discovery-003. Counts come from `discovery status` and the ledger after the validation stage. Written by the product session at the orchestrator's step 3.

## Counts by effective status
| Effective status | Facts |
|---|---:|
| Human Approved | 1 (F-0203) |
| Validated | 205 |
| Discovered, Inferred (no verdict) | 0 |
| Unknown | 19 |
| Superseded | 112 |
| Total in the ledger | 337 |

Live facts that are not Unknown: 206 (confidence high 143, medium 61, low 2). Low confidence: [F-0158], [F-0166]. Verdicts written in this workflow: 110 (109 validated, 1 contradicted) in `verdicts/discovery-003-1.jsonl`.

## Contradicted
- F-0334: said the four commands ran at commit f584974; commands.json records the code commit 1434933 (f584974 is only where the results file was committed). Restated as [F-0343] (validated); F-0334 is superseded.

## Unverifiable
None.

## Unknown facts (no verdict possible) and what would close them
| Fact | Gap | Evidence that closes it |
|---|---|---|
| F-0042 | who owns each package and component | CODEOWNERS or a named maintainer |
| F-0043, F-0165 | packaging, deployment, CI, hosting | a Dockerfile, pipeline definition or deployment document |
| F-0102, F-0229 | response bodies for unhandled errors; CORS preflight of PATCH | a run that sends those requests, or tests that pin them |
| F-0128 | behaviour under load and lock contention | a load test or benchmark |
| F-0129 | logging, monitoring, health checks | actuator or logging configuration, or a monitor definition |
| F-0168, F-0201 | secrets in the repository and history; whether the pre-push check is enabled | a strict `pipeline.py push` scan and the hook setting on each clone |
| F-0172 | who may call the data-changing endpoints per the specs | an owner statement or a spec section |
| F-0178, F-0183 | known CVEs; installed versions (lockfiles unread) | a dependency scan and the lockfiles |
| F-0197, F-0198 | TODO/FIXME markers and deprecated API use (not covered for e2e) | a full source search and compiler warnings |
| F-0270 | coverage figure | a coverage tool and its report |
| F-0271, F-0272 | tool versions used; support and end-of-life dates | versions recorded in run results; vendor support pages |
| F-0290 | what 27 of 35 backend test files assert | reading those files |
| F-0324 | JSON text of the date-time fields | a captured response or a serialisation test |

## Needs a person (listed for baseline-approval)
- [F-0266] (replaces the Human Approved F-0205 about no unsafe rendering; medium confidence, validated by text search) and [F-0315] (replaces Human Approved F-0204, test file count 35). Their predecessors' approvals stay in `approvals.jsonl`.
- [F-0203] is the only fact still Human Approved.
- Architecture and business-flow assumptions: the Inferred facts about dependencies and flows (see `facts.jsonl`, status Inferred, now with a validated verdict).
