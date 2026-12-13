# Migration record: migration-003 (Angular 17 to React 19)

Stage: cutover. Owner: orchestrator-agent. Written by the assistant. Not a sign-off; the human approves the stage.

## Source and target
- Source: Angular 17 frontend (folder `frontend/` at tag `migration-003-base`).
- Target: React 19.3.1, Vite 8.4.2, TypeScript 7.0.2, Vitest 5.1.2. The app is in `frontend/`; the npm package name is `serviceforge-frontend-react`.

## Branch and commits
- Branch: `demo/migration-react`. Base branch of the pull request: `demo/migration-boot4`.
- Base tag (local): `migration-003-base` = `1f6c48805f7b55fd13f18d30541539e5c4451c4e` (checked with `git rev-parse`).
- `origin/demo/migration-react` = HEAD = `42567e06812998ec8a7806e488aab4b8e144a848` (checked with `git rev-parse`; `git ls-remote` hung three times, known friction).

| Commit | Hash | Content |
|---|---|---|
| config | 314792d | `project.yaml`, `.gitignore` |
| tester rules | 1f6c488 | tester-agent rules; this is the base tag |
| C | f03a895 | migration content commit, 87 files; this is `delivery.commit` in `state.json` (full hash f03a895dc114132c235fbefac66d90ea9e223ebc) |
| R1 | e4b4e5e | delivery state |
| R2 | 42567e0 | pull-request record |

C and R1 were recreated once before the first push (earlier 6d424f1 and a4aaaa1, never pushed) to remove a local user path found by push-review (first 6 WARN, then BLOCK 0 WARN 0).

Pull request: https://github.com/rajagopalaeruva/ServiceForge/pull/7 (base `demo/migration-boot4`, head `demo/migration-react`), opened by the owner, not merged. `state.json` `delivery.pr.status` = opened.

## Parity verdict (regression-evidence.md): parity shown with differences
- Backend: 289 tests, 0 failures, 0 errors, 0 skipped. `backend/` is identical to the tag (diff 0 lines).
- React unit tests: 31 passed (5 files).
- Playwright on Angular at the tag: 14/14 passed, with 1 expected failure (F1 em dash, `test.fail()`).
- Playwright on React: 14/14 passed, F1 em dash passes plain. After the one-word spec default fix, the run with no variables: 14 passed.
- Builds: Angular at the tag exit 0; React `tsc --noEmit && vite build` exit 0.

## Known differences and risks
1. F1 subtitle dash: Angular shows mojibake, React shows the real em dash (owner decision RV-4 A).
2. `PartsService.getJobReservations` (`GET /jobs/{id}/reservations`) is not ported; no component calls it.
3. Stale-answer guard: React ignores a jobs answer for a technician no longer selected; Angular has none. Not visible in any flow.
4. Default API base is `http://localhost:8080/api` in both (RV-1 A). The Angular e2e run used a worktree with a one-line `environment.ts` edit (18080), so it was not the byte-identical tag source.
5. React adds wrapper `div`s (`.technician-calendar`, `.stock-view`) in place of Angular host elements. Not checked in a browser.
6. Static text check: 20 visible strings found in React. Attributes, aria-labels, roles, legend text and element order were not compared one by one.
7. Duration and size numbers differ between runs (backend tests 62.7 s vs 47.1 s baseline; Angular build 10.3 s vs 5.3 s). No functional meaning shown.

Not checked:
- Visual layout, colours, spacing, fonts (no screenshots or visual diff).
- Other browsers (only the Playwright default, Chromium), other OS, narrow viewports.
- REST contract: not compared request by request between the two frontends. The backend source is unchanged and the flows exercise it from both frontends.
- Production build served statically; the real default API base on 8080 end to end; date handling across midnight and time zones.

Other risks:
- The e2e suite is Windows and PowerShell only.
- The old e2e backend jar had unknown provenance (F5-20); both final e2e runs used a rebuilt jar.

## Open findings for the framework (ai-sdlc-kit handoff FINDINGS-5)
- F5-18 (P3): the run plan has no .gitignore step for e2e/ and frontend-react/.
- F5-19 (P2): the config edit makes init --check fail; the run plan does not cover regenerating the tester rules (resolved for this run by the owner, commit 1f6c488).
- F5-20 (P3): the e2e backend jar has unknown provenance.
- F5-21 (P3): four empty stray spec files in the repo root.
- F5-22 (P3): the gate card does not read the transformation review.
- F5-23 (P3): project.yaml validation_commands go stale when the migration removes the old frontend (`frontend-build`, `e2e-playwright` without variables).

## Rollback
See `rollback.md` in this folder. The restore point is the local tag `migration-003-base` (1f6c488). The tag is local only; it is not pushed.

## Merge status
Nothing was merged into the base branch. Pull request 7 is open; the owner merges it.

## Human step after approval
After the human approves the stage and R3 is committed and pushed, the human runs `git tag migration-003-done <R3 hash>`.
