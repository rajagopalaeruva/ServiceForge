# Data model conventions — ServiceForge
Project rules read by the framework's `migration-safety-skill`. Moved from that skill in stage S3b (ADR-012); the text is unchanged except where noted.

## There is no database
ServiceForge has no database — `MockDataStore` holds everything in memory. That doesn't make model changes free: the frontend, the seed data, and any other service reading a model all assume its current shape. A silent field rename or removal breaks all of them at once, just as a bad database migration would.

## Models
`Technician`, `Job`, `JobStatus`, and any model added later.

## Seed data
`MockDataStore.seed()` populates every model at startup. A new field must be populated there for every existing seeded record.

## Consumers
The consumer search roots are listed in `consumer-roots.txt` in this folder (`backend/` and `frontend/src/app/`). The TypeScript models are under `frontend/src/app/models/`.

## Example: adding a field the additive way
Add `priority` to `Job`:
```
Step 1 (this change): add `private String priority;` to Job, seed "NORMAL" for every job in MockDataStore.seed(),
                      add the matching field to the TypeScript model under frontend/src/app/models/, update every consumer the script listed.
Step 2 (separate, later): remove or rename anything it replaces, once nothing reads the old field.
```

## When a database becomes necessary
If a change would require an actual database (to support real persistence, concurrent writes, or querying at a scale in-memory data can't handle), it is not a migration-safety question anymore. It is a bigger decision, and it must be recorded explicitly under `sdlc-docs/state/workflows/` before any code changes, not discovered after the fact.
