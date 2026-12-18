<!-- discovery: discovery-003 -->
# Test strategy

Repository ServiceForge, branch final/discovery-003, commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Facts are cited as [F-nnnn]. This document describes what the repository contains and does not judge test quality. It replaces the earlier version, which said the frontend had no tests.

## Summary

| Area | Test files | Runner | Run result at this commit |
|---|---|---|---|
| Backend | 35 [F-0007] | JUnit 5 through spring-boot-starter-test and spring-boot-starter-webmvc-test, run by Maven [F-0009] | `mvn -B test`: 352 tests, 0 failures [F-0330] |
| Frontend | 7 [F-0299] | Vitest with Testing Library and jsdom [F-0240], [F-0241] | `npx vitest run`: 46 tests passed [F-0332] |
| End-to-end | 5 spec files [F-0231], [F-0276] | Playwright (`@playwright/test` ^1.66.0) [F-0275] | `npx playwright test`: 14 passed [F-0333] |

The scan fact that counts 0 frontend test files [F-0008] is superseded by the file listing in [F-0299].

## Backend

Of the 35 test files, 32 have names ending in `Test.java` and are picked up by the default Surefire pattern; the other three are shared helpers (Feature3HttpSupport, Feature4HttpSupport, Feature4Clock). The pom configures no Surefire plugin [F-0310]. Eight of the 35 were read in content, mostly in part. Seven of those fit three levels: plain unit tests with no Spring context, controller tests with standalone MockMvc, and full-context tests [F-0315]. The other 27 were not read, so what they assert is not described here [F-0315].

## Frontend

The seven test files are App.test.tsx, components/SlaBadge.test.tsx, components/TechnicianCalendar.test.tsx, components/TechnicianCalendar.sla.test.tsx, components/StockView.test.tsx, services/services.test.ts and lib/jobs.test.ts [F-0299]. `npm test` runs `vitest run` [F-0239]. The Vitest block sits in `vite.config.ts` with environment jsdom, `globals` false and the setup file `src/setupTests.ts` [F-0240]. Test content was read only for SlaBadge.test.tsx and TechnicianCalendar.sla.test.tsx [F-0299]. The project rules name Vitest with Testing Library and `npm run build` as the frontend checks [F-0300].

## End-to-end

The five spec files are booking.spec.ts, control.spec.ts, load.spec.ts, reserve.spec.ts and stock.spec.ts [F-0276]. Their content was not read by discovery; the run result shows 14 tests passing, and the recorded tail names tests from load, reserve and stock [F-0333]. The config uses one worker with no retries, starts a backend jar on port 18080 and the frontend dev server, and the backend restarts between spec files [F-0273], [F-0274], [F-0333]. The project rules require e2e runs against a backend on a port other than 8080 [F-0300].

## Coverage

Unknown [F-0270]. No coverage tool is configured for the backend or the frontend [F-0269], and no coverage report was seen. `testing/test-coverage.md` is therefore not written.

## Not covered or Unknown

- What 27 of the 35 backend test files assert [F-0315].
- What the e2e specs assert beyond the test names in the recorded tail [F-0333].
- Whether any test covers a CORS preflight of PATCH /api/jobs/{jobId}/status [F-0229].
- Whether tests run in CI: no CI definition was found [F-0336].
