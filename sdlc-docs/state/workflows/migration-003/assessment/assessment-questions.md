# Assessment questions (migration-003, react)

Answer by writing the letter after each `[Answer]:` tag. Choose X to describe something else. Say when done.

## Question 1
The end-to-end runs must use backend port 18080, never 8080. Two separate facts: the backend allows CORS only for the page origin `http://localhost:4200` (`ServiceForgeApplication.java:19-26`), so the backend port does not matter for CORS and both apps are served on 4200, one at a time; and the Angular app has the URL `http://localhost:8080/api` hardcoded (`frontend/src/environments/environment.ts:3`), which is the only thing that stops it from reaching 18080. How should the Angular app (at the base tag) reach port 18080?

A) Playwright rewrites requests from `http://localhost:8080/api/**` to `http://localhost:18080/api/**`. No file changes. Risk: the two JSON `POST` calls send a CORS preflight `OPTIONS`; whether the rewrite also covers the preflight is not verified, and if it goes to 8080 it could reach the owner's dev server. The poc would have to prove that no request reaches 8080.
B) In the temporary worktree of the base tag only, edit `environment.ts` to port 18080 before building (not committed, the worktree is deleted afterwards). The React app reads `VITE_API_BASE_URL`. No change in the working tree, no request rewriting and no preflight question. Recommended.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 2
Which React version?

A) React 19 with Vite and TypeScript, the guide's suggestion. Recommended.
B) React 18 with Vite and TypeScript. Longer in the field; fewer new APIs. Not needed by any current code.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 3
Folder plan for the React app.

A) `frontend-react/` while both apps exist, then moved to `frontend/` after the Angular app is removed. Recommended; it is the default in the target guide.
B) `frontend-react/` and it stays there; `frontend/` is deleted and not reused. Fewer file moves, but the name stays.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 4
The run plan allows one commit before the `commit` stage: your "block 3 config commit" of `project.yaml`. The new `validation_commands` entries (React unit tests, React build, `npx playwright test` in `e2e`) fail while `frontend-react/` and `e2e/` do not exist. What goes into that one commit?

A) All entries (tester paths, roots, excludes and the three new commands) in the one commit. Until the poc creates the folders, `run-commands` for those three entries fails, so the tester runs only `backend-tests` and `frontend-build` by name. No later `project.yaml` edit before the `commit` stage. Recommended.
B) Only the path lists (tester paths, roots, excludes) in the one commit. The new commands are run by name by the tester outside `project.yaml` and added to it in the `commit` stage. No failing entry in between, but `project.yaml` is edited again later.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 5
When the technician list or a technician's job list fails to load, the Angular app shows nothing (no error handler in `technician-calendar.component.ts`). How should the React app behave?

A) Keep it as listed behaviour: show nothing, same as Angular, and note it in the validation differences list. Recommended; a migration should not change behaviour.
B) Fix it as a listed difference: show an error message in a `role=alert` region. Better for users, but React then differs from Angular and needs its own test and wording.
X) Other (please describe after [Answer]: tag below)

[Answer]:
