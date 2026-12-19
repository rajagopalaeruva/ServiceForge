# Discovery ledger format (KADR-002)
> Framework mapping: shared by every stage of `workflows/discovery.yaml`. Checked by `python ai-sdlc/scripts/aisdlc.py discovery check`.
Everything discovery learns is a **fact** in `sdlc-docs/knowledge/discovery/facts.jsonl`, one JSON object per line. Knowledge documents cite facts as `[F-0012]`. Three files hold the state of a fact; three different writers keep them apart.
| File | Written by | Holds |
|---|---|---|
| `facts.jsonl` | maker agents and `discovery scan` | the claim, its source, status `Discovered`, `Inferred` or `Unknown`, confidence |
| `verdicts/<run>.jsonl` | validator-agent | `validated`, `contradicted` or `unverifiable`, with method and evidence |
| `approvals.jsonl` | `discovery approve --by <person>` | a person accepted the fact |
## Fact
```json
{"id": "F-0007", "claim": "ReservationService rejects a quantity of zero.", "status": "Discovered", "confidence": "high",
 "source": {"repo": "app", "branch": "main", "commit": "3fe2b5e0a1", "path": "server/src/main/Foo.java", "symbol": "rejectZero", "lines": "40-52", "timestamp": "2026-12-09T10:00:00Z"},
 "evidence": "the method throws on quantity < 1"}
```
* Required: `id` (`F-` and at least four digits, never reused), `claim`, `status`, `confidence` (`high`, `medium`, `low`).
* `source` is required unless the status is `Unknown`. Its keys `repo`, `branch`, `commit`, `path`, `timestamp` are required; `symbol` and `lines` (`12` or `12-30`) are optional. `path` is relative to the repository root, or `.` for the whole repository; a folder is allowed but then there is no `symbol` or `lines`. The path must exist at that commit, the symbol must occur in the file, and the lines must lie inside it.
* `Inferred` needs `derived_from`, a list of other fact ids. Other statuses must not have it.
* `Unknown` has confidence `low` and a `note` saying what is missing. It needs no source.
* Optional: `origin` (`scan` for the mechanical facts), `evidence`, `note`, `superseded_by` (the id of the fact that restates this one after a contradiction).
* Optional: `depends_on`, a non-empty list of project-relative paths (files or folders, not `.`) that the claim counts or describes besides `source.path`, for example a claim that counts test files or says "no endpoint uses PUT". `discovery impact` treats a change under any of them like a change under `source.path`. Only a fact with a `source` may have it.
## Statuses
| Status | Meaning | Who sets it |
|---|---|---|
| Discovered | Extracted from available artifacts | maker, `scan` |
| Inferred | Derived from code relationships or indirect evidence | maker |
| Validated | Cross-checked against implementation or executable evidence | computed from a `validated` verdict |
| Human Approved | Reviewed and accepted by a responsible person | computed from `approvals.jsonl` |
| Unknown | Insufficient evidence | maker |
The effective status is computed by `discovery status`: the latest verdict wins; a `contradicted` verdict withdraws a Human Approved status until the fact is restated and checked again.
## Verdict
`{"fact": "F-0007", "verdict": "validated", "method": "cross-check", "evidence": "Foo.java:44 throws; FooTest.java:20 asserts it", "by": "validator-agent", "at": "2026-12-09"}`. Methods: `cross-check`, `command`, `test`.
## Documents
A knowledge document written by discovery starts with `<!-- discovery: <workflow id> -->` and cites at least one fact. A file without that header belongs to a person; discovery never overwrites it.