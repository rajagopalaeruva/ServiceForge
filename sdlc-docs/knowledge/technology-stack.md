<!-- discovery: discovery-004 -->
# Technology stack

Commit `e38fa3757a51ace0d4140bd1720fafbbd1ad818c`.

## Backend
| Item | Value | Fact |
|---|---|---|
| Build tool | Maven, `backend/pom.xml` | [F-0009] |
| Language level | Java 21 | [F-0009] |
| Framework | Spring Boot, parent `spring-boot-starter-parent` 4.0.10 | [F-0009] |
| Dependencies | `spring-boot-starter-webmvc`, `spring-boot-starter-validation`, and `spring-boot-starter-test` and `spring-boot-starter-webmvc-test` (test scope); no version is set on any of them | [F-0009] [F-0234] [F-0235] [F-0237] |
| Build plugin | `spring-boot-maven-plugin`, no version of its own; no coverage plugin | [F-0236] [F-0145] |
| JSON | Jackson 3 package names (`tools.jackson`); `StrictIntegerDeserializer` extends `ValueDeserializer` | [F-0242] |
| Persistence | None. Data is held in memory by `MockDataStore` and resets on restart | [F-0024] [F-0234] |
| Port | 8080 | [F-0018] |
| Entry point | `ServiceForgeApplication` (`@SpringBootApplication`) | [F-0016] |
| CORS | `/api/**` allows origin `http://localhost:4200` and GET, POST, PUT, DELETE, OPTIONS (no PATCH); the origin is written in code | [F-0017] [F-0216] |
| Config property | `serviceforge.cors.allowed-origin` is defined in `application.properties` but no main Java file reads it; its comment still names another frontend framework's dev server | [F-0019] [F-0044] [F-0299] |
| Clock | One `Clock` bean (`ClockConfig`) on server local time, used for SLA times | [F-0287] |
| Packaging | `mvn package` is expected to give `serviceforge-backend-0.1.0.jar`; not documented, not run | [F-0241] |

## Frontend
| Item | Value | Fact |
|---|---|---|
| Package | `serviceforge-frontend`; scripts `dev` (`vite --port 4200 --strictPort`), `build` (`tsc --noEmit && vite build`), `test` (`vitest run`) | [F-0257] |
| Framework | React ^19.3.1 with react-dom; the only two runtime dependencies | [F-0257] [F-0010] |
| Dev dependencies | Testing Library (dom, react, user-event), @types/react, @types/react-dom, @vitejs/plugin-react, jsdom, typescript, vite, vitest | [F-0258] |
| Bundler and test runner | Vite with the React plugin; vitest with jsdom and `src/setupTests.ts`; no server, proxy or build option | [F-0260] |
| Bootstrapping | `createRoot(...)` renders `App` inside `StrictMode` from `src/main.tsx` | [F-0243] |
| Routing | None. One page with two screens | [F-0247] [F-0244] |
| Components | `TechnicianCalendar`, `ReserveForm`, `StockView`, `SlaBadge`; state in the hooks `useTechnicianCalendar` and `useStock` | [F-0267] [F-0268] [F-0269] [F-0270] [F-0272] |
| HTTP | `fetch` in `services/http.ts` only; GET and POST only; errors as `ApiRequestError` | [F-0248] [F-0250] |
| API base URL | `import.meta.env.VITE_API_BASE_URL`, default `http://localhost:8080/api` in `src/config.ts`; no `.env` file is tracked | [F-0246] |
| Dev-server proxy | None | [F-0261] |
| Unsafe HTML | None used | [F-0264] |
| Node.js version | Unknown: no `engines` field, no `.nvmrc` | [F-0301] [F-0134] |

## End-to-end tests
* `e2e/` is a Playwright package with five specs; it starts the backend jar on 18080 and the frontend on 4200 with the API address set to 18080, one worker [F-0238] [F-0239] [F-0231] [F-0232].
* The config can start a different frontend when `FRONTEND` and `ANGULAR_DIR` are set; the default is React [F-0240].

## Testing
* Backend: 35 test files in the root, `controller`, `dto`, `model`, `service` and `testsupport` packages; 32 end in `Test` and are picked up by the default Surefire pattern [F-0007] [F-0290] [F-0291].
* Frontend: 7 test files run by vitest [F-0008] [F-0266].
* The project rules file and the frontend agree on the test setup: Vitest with Testing Library, and Playwright in `e2e/` [F-0314] [F-0315].
* Coverage and results: Unknown [F-0303] [F-0300].

## Deployment and CI
Unknown [F-0043]. No CI definition, Dockerfile, compose file, Maven wrapper or `.nvmrc` [F-0134].

## Versions and support
Support status and known vulnerabilities of the current versions are Unknown [F-0306].
