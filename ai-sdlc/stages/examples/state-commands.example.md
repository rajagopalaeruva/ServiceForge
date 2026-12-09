# State commands: example run (illustrative)

A new feature, from creation to the end of workflow planning. The ids, slugs and names are examples.

```
python ai-sdlc/scripts/aisdlc.py state init feature 3 --slug example-feature --title "Example feature" --root .
python ai-sdlc/scripts/aisdlc.py state set-plan feature-003 --project-type brownfield --root .
python ai-sdlc/scripts/aisdlc.py state stage-start feature-003 --root .          # requirements
python ai-sdlc/scripts/aisdlc.py state stage-done feature-003 --root .           # awaiting the human's approval
python ai-sdlc/scripts/aisdlc.py state approve feature-003 --by "<name>" --root .
python ai-sdlc/scripts/aisdlc.py state skip feature-003 --note "Single actor, no user-facing flows" --root .   # user-stories
python ai-sdlc/scripts/aisdlc.py state stage-start feature-003 --root .          # workflow-planning
python ai-sdlc/scripts/aisdlc.py state set-plan feature-003 --depth standard --units "reservation-api,reservation-ui" --root .
python ai-sdlc/scripts/aisdlc.py state check feature-003 --root .
python ai-sdlc/scripts/aisdlc.py state audit feature-003 --stage workflow-planning --user-input-file - --response "Workflow plan presented" --root . < reply.txt
```

Skipping a stage that is not conditional also needs `--by <the human who decided>`. `--units` replaces the whole unit list; a listed unit without `:status` keeps its old status.

After these commands `state.md` shows `user-stories` as `skipped` with the note, `workflow-planning` as `in_progress`, and the planning fields in a line under the table.
