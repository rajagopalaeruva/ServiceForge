---
name: migration-safety-skill
description: Use whenever a change would alter the shape of the in-memory mock data model (adding/removing/renaming a field on Technician, Job, or any future model, or adding a new model entirely). Ensures existing consumers of that data aren't silently broken.
---

# Migration Safety Skill

## Why this exists even without a real database

ServiceForge has no database — `MockDataStore` holds everything in memory. That doesn't make model changes free: the frontend, the seed data, and any other service reading a model all assume its current shape. A silent field rename or removal breaks all of them at once, just as a bad database migration would.

## Example: adding a field the additive way

Add `priority` to `Job`:

```
Step 1 (this change): add `private String priority;` to Job, seed "NORMAL" for every job in MockDataStore.seed(),
                      add the matching field to the TypeScript model under frontend/src/app/models/, update every consumer the script listed.
Step 2 (separate, later): remove or rename anything it replaces, once nothing reads the old field.
```

## When NOT to use this, and on failure

- Do not use it for changes that leave model shape alone (logic-only, UI-only, tests-only, docs-only).
- If a consumer found by the grep cannot be updated in the same change, stop and report it; the change is not done.
- If the grep finds no consumer, state that explicitly in the change summary rather than skipping the check.
- If the change needs a rename or removal, split it: ship the additive step first and raise the removal as a separate, later change.

## The rule

Any change to the shape of an existing model (`Technician`, `Job`, `JobStatus`, or any model added later) must be:

1. **Additive first.** Add the new field/type alongside the old one; don't rename or remove in the same change.
2. **Backward compatible in the seed data.** Update `MockDataStore`'s seed data to populate the new field for every existing seeded record — don't leave it null/undefined for old records if new code assumes it's always present.
3. **Checked against every consumer.** Run the script and work through every file it lists; do not rely on memory:

   ```
   python .claude/skills/migration-safety-skill/scripts/find_consumers.py Technician Job [--json]
   ```

   It searches `backend/` and `frontend/src/app/` for each model name (whole word, case-sensitive). It is a starting list, not proof: also grep by hand for lowercase or derived names (`jobs`, `technicianId`) and endpoint paths. If a consumer isn't updated in the same change, the change isn't done. If it lists none, say so in the change summary.
4. **Reversible.** If the change turns out wrong, removing it should not require also fixing something else that started depending on it in the meantime.

## When this is NOT enough

If a change would require an actual database (to support real persistence, concurrent writes, or querying at a scale in-memory data can't handle), that's not a migration-safety question anymore — it's a bigger decision, and it must be recorded explicitly under `sdlc-docs/state/workflows/` before any code changes, not discovered after the fact.
