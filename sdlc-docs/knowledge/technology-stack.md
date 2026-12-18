<!-- discovery: discovery-003 -->
# Technology stack

Commit `1434933c2f331fafdbbf54d05ca6c1669e0e2894`.

## Backend
| Item | Value | Fact |
|---|---|---|
| Build tool | Maven, `backend/pom.xml` | [F-0009] |
| Language level | Java 21 | [F-0009] |
| Framework | Spring Boot, parent `spring-boot-starter-parent` 4.0.10 | [F-0009] [F-0237] |
| Dependencies | `spring-boot-starter-webmvc`, `spring-boot-starter-validation`; test scope: `spring-boot-starter-test`, `spring-boot-starter-webmvc-test`. No version element on any of them | [F-0009] [F-0237] [F-0238] |
| Build plugin | `spring-boot-maven-plugin` only, no version or configuration of its own | [F-0236] |
| Persistence | None. Data is held in memory by `MockDataStore` and resets on restart | [F-0024] [F-0235] |
| Port | 8080 | [F-0018] |
| Entry point | `ServiceForgeApplication` (`@SpringBootApplication`) | [F-0016] |
| Clock | `ClockConfig` provides one `Clock` bean, `Clock.systemDefaultZone()` (server local time), used by the SLA mapper | [F-0286] [F-0284] |
| CORS | `/api/**` allows origin `http://localhost:4200` and GET, POST, PUT, DELETE, OPTIONS; the origin is written in code; PATCH is not in the list | [F-0017] [F-0216] |
| Config property | `serviceforge.cors.allowed-origin` is defined in `application.properties` but not read by main Java code; the comment above it still says "Angular dev server" | [F-0019] [F-0044] |
| JSON library | Tests import `tools.jackson.databind.JsonNode` (the Jackson 3 package name, which Spring Boot 4 uses; recalled, not shown in the repository) | [F-0291] |
| Authentication | None found on any of the eight endpoints | [F-0292] |
| Packaging | `mvn package` is expected to give `target/serviceforge-backend-0.1.0.jar`; no packaging command is documented | [F-0278] |

## Frontend
| Item | Value | Fact |
|---|---|---|
| Package | `serviceforge-frontend`, ES module; scripts `dev` (`vite --port 4200 --strictPort`), `build` (`tsc --noEmit && vite build`), `test` (`vitest run`); no `start` script | [F-0010] [F-0239] [F-0241] |
| Framework | React `^19.3.1` with `react-dom` `^19.3.1`, the only two runtime dependencies | [F-0010] [F-0241] |
| Tooling | TypeScript `^7.0.2`, Vite `^8.4.2`, `@vitejs/plugin-react` `^6.3.1` | [F-0241] |
| Test tooling | Vitest `^5.1.2`, jsdom `^31.3.0`, Testing Library (`dom`, `react`, `user-event`); `vite.config.ts` sets the jsdom environment and `./src/setupTests.ts` | [F-0240] [F-0241] |
| Bootstrapping | `main.tsx` mounts `App` with `createRoot` inside `StrictMode` | [F-0242] |
| Routing | None: no router package, and `App` renders its two components directly | [F-0245] |
| HTTP | `fetch`, called only in `services/http.ts`; errors become `ApiRequestError` and the hooks show the `ApiError` message or a fallback | [F-0247] [F-0248] [F-0249] |
| API base URL | `VITE_API_BASE_URL`, default `http://localhost:8080/api` (`src/config.ts`) | [F-0246] |
| Dev-server proxy | None; the browser calls the backend directly across origins | [F-0264] |
| Node.js version | Unknown: no `engines` field in `package.json`, no `.nvmrc` found | [F-0271] |

## End-to-end tests
| Item | Value | Fact |
|---|---|---|
| Tool | `@playwright/test` `^1.66.0`, the only devDependency of `e2e/package.json`; its `test` script is the npm placeholder | [F-0275] |
| Specs | `booking`, `control`, `load`, `reserve`, `stock` (`.spec.ts`) | [F-0276] |
| Servers | Backend jar on port 18080 (`java -jar`), frontend `npm run dev` with `VITE_API_BASE_URL=http://localhost:18080/api`; neither reuses a running server | [F-0273] |
| Limits | Windows/PowerShell only; one worker, no retries; an option `FRONTEND=angular` exists for a base-tag worktree and needs `ANGULAR_DIR` | [F-0274] |
| How it is run | Unknown | [F-0277] |

## Testing
* Backend: 35 test files (24 controller, 6 service, 2 model, 1 dto, 1 root, 1 testsupport) [F-0289]; JUnit 5 as read in the earlier-read files [F-0079], with `spring-boot-starter-test` and `spring-boot-starter-webmvc-test` declared [F-0238].
* Frontend: seven test files run by Vitest [F-0299] [F-0239].
* No coverage tool is configured in the pom or `package.json`; the coverage figure is Unknown [F-0269] [F-0270].
* The project rules name Vitest with Testing Library and Playwright for the frontend [F-0300].

## Deployment and CI
Unknown [F-0043].

## Versions not stated
* Maven, JDK vendor and exact version, Node.js and npm versions: Unknown [F-0271].
* Support status and end-of-life dates of Spring Boot 4.0.10, Java 21, React 19, Vite 8 and TypeScript 7: Unknown [F-0272].
