# ADR examples (illustrative; the full real examples are `sdlc-docs/knowledge/architecture/decisions/ADR-001-*.md` and `ADR-002-*.md`)

## Title

Bad (a topic): `ADR-012: Concurrency`
Good (a decision): `ADR-012: Serialise stock changes with one lock`

## Drivers

Bad: `* The solution should be scalable and robust.`
Good: `* FR-14 / AC-17: with 3 units in stock, 10 concurrent requests for 1 unit grant exactly 3 and stock never goes negative.`

## Options, each with a real disadvantage (including the chosen one)

```
* Option A: One lock around all stock reads and writes. Disadvantage: serialises unrelated parts; fine at this load, wrong for multiple instances.
* Option B: Per-part locks. Disadvantage: multi-part requests risk deadlock unless locks are ordered.
* Option C: Keep current behaviour (no locking). Disadvantage: fails AC-17.
```

## Decision outcome (one sentence)

`Chosen option: "A: one lock", because it is the only option that satisfies AC-17 without a deadlock risk.`

## Confirmation (names concrete IDs)

`AC-17 (ten concurrent requests) and NFR-4 (available + reserved equals seeded total) are tested; review item: no stock collection is exposed outside the guarding component.`

## Revisit trigger (observable)

`Reopen if the application runs as more than one instance.`

## Next ADR number

```
python .claude/skills/bug-analysis-skill/scripts/next_id.py adr [--json]
```
