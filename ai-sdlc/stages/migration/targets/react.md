# Target guide: Angular 17 to React (migration-003)
> Used by the stages of `migration/*.md` when the run plan names this migration. This is a rewrite of the frontend, not an upgrade, so parity is shown by behaviour: the same user flows run against both apps.
## Facts to read from the repository (cite `file:line`)
- `frontend/package.json`: Angular and TypeScript versions, scripts, test setup.
- `frontend/src`: every component, template, service and route (the source files are few; list all of them in the assessment).
- The REST calls each screen makes (the services under `frontend/src/app/services`) with method, path and the response fields used.
## Assessment additions
1. **Screen inventory:** one row per screen: route, what it shows, which service calls it uses, which inputs and states it has (empty, loading, error).
2. **Flows:** the user flows to keep (for example the availability calendar: open it, change the date range, read the slots), each as numbered steps with the expected visible result. The flows are recorded as Playwright tests against the Angular app first and must pass there.
3. **Choices to record:** the React version, the build tool, the test tools (suggested: React 19, Vite, TypeScript, Vitest with Testing Library, Playwright), and the folder plan (suggested: the React app in `frontend-react/` while both exist, moved to `frontend/` after the Angular app is removed).
4. **Product configuration edits the run plan lists:** `validation_commands` entries for the React tests and the Playwright run (`npm`, `npx` are allowed executables); `discovery_exclude` for the new build folders; `tester_write_paths` for the folder that holds the end-to-end tests.
## Ports and processes
The backend runs on port 18080 for end-to-end runs (`--server.port=18080`), never 8080. Long processes (backend, dev server) start detached with output to a file and are stopped after the run.
## Steps (transformation)
1. Create the React app next to the Angular app. Build screens in the order of the inventory, each with its Testing Library tests.
2. Keep the API client behaviour identical: same paths, same error handling, same date and time handling.
3. When all flows pass on React, remove the Angular app in one step, move the folder if the plan says so, and update the files that name the frontend (`README.md`, `AGENTS.md`, `project.yaml` values). The Angular app is still needed for the parity run in `validation`: it runs from the worktree of the tag `<workflow-id>-base` (see `migration/validation.md`), not from the working tree.
## Parity checks (validation)
- The Playwright flows recorded in the assessment pass on the Angular app (at the base tag) and on the React app, with the counts in `regression-evidence.md`.
- The backend tests are unchanged and pass.
- The React build and unit tests pass; the number of tests is stated.
- Differences in layout or text are listed even when the flows pass.