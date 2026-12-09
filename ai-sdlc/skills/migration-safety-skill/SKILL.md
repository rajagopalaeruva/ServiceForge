---
name: migration-safety-skill
description: Use whenever a change would alter the shape of a data model (adding, removing or renaming a field on an existing model, or adding a new model). Ensures existing consumers of that data are not silently broken. Works for real databases and for in-memory models.
---
# Migration Safety Skill
## Why this exists
A model's shape is assumed by its consumers: the UI, the seed or fixture data, and any other service reading it. A silent field rename or removal breaks all of them at once. The project's model names, seed location, consumer folders and the "no database" decision are in `sdlc-docs/knowledge/development/data-model-conventions.md`. Read it first. If it is missing, stop and ask the human for it.
## When NOT to use this, and on failure
- Do not use it for changes that leave model shape alone (logic-only, UI-only, tests-only, docs-only).
- If a consumer found by the search cannot be updated in the same change, stop and report it; the change is not done.
- If the search finds no consumer, state that explicitly in the change summary rather than skipping the check.
- If the change needs a rename or removal, split it: ship the additive step first and raise the removal as a separate, later change.
## The rule
Any change to the shape of an existing model must be:
1. **Additive first.** Add the new field or type alongside the old one; don't rename or remove in the same change.
2. **Backward compatible in the seed data.** Update the seed or fixture data to populate the new field for every existing record. Don't leave it null or undefined for old records if new code assumes it is always present.
3. **Checked against every consumer.** Run the script and work through every file it lists; do not rely on memory:
   ```
   python ai-sdlc/skills/migration-safety-skill/scripts/find_consumers.py <Model> [<Model> ...] [--json] [--root DIR ...]
   ```
   It searches the folders listed in `sdlc-docs/knowledge/development/consumer-roots.txt` (or the `--root` folders) for each model name (whole word, case-sensitive). It is a starting list, not proof: also grep by hand for lowercase or derived names and endpoint paths. If a consumer isn't updated in the same change, the change isn't done. If it lists none, say so in the change summary.
4. **Reversible.** If the change turns out wrong, removing it should not require also fixing something else that started depending on it in the meantime.
## When this is NOT enough
If the change would need a storage technology the project does not use yet (real persistence, concurrent writes, a scale the current store can't handle), it is not a migration-safety question anymore. It is a bigger decision, and it must be recorded explicitly before any code changes, not discovered after the fact.
