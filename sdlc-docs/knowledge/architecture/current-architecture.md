<!-- discovery: discovery-003 -->
# Current architecture

System as built at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894 (branch `final/discovery-003`). This replaces the Angular 17 / Java 17 / Spring Boot 3.2 description of baseline v2: the frontend is now React, the backend runs on Java 21 and Spring Boot 4, and Features 3 (job status change) and 4 (SLA) exist. Facts are cited as `[F-nnnn]`. Statements marked **Inferred** come from reading several places; no code was run.

## Purpose and scope
ServiceForge is a Field Service Management platform boilerplate [F-0011]. The code covers technicians, jobs (booking, closing as completed or cancelled), parts reservation and SLA due time and state on jobs [F-0297][F-0312]. No code for work orders, a customer portal or mobile dispatch was found; whether they are planned or exist elsewhere is Unknown [F-0297].

## Shape
A two-process system plus a test harness, **Inferred** [F-0263]:
* A React 19 single-page app built with Vite and TypeScript [F-0241]. `main.tsx` mounts `App` [F-0242]. The dev server runs on port 4200 through the script `vite --port 4200 --strictPort`, not through `vite.config.ts` [F-0239][F-0264]. It has no routing [F-0245] and no dev-server proxy [F-0264]; the browser calls the backend directly and cross-origin [F-0264].
* One Spring Boot 4.0.10 / Java 21 backend on port 8080 [F-0009][F-0237][F-0018].
* No database. All state sits in `MockDataStore` in memory and is rebuilt at start [F-0235][F-0024][F-0121].
* An `e2e` folder with Playwright that starts its own backend jar on port 18080 and the frontend dev server against it [F-0273][F-0275].

See [component-diagram.md](component-diagram.md), [service-dependencies.md](service-dependencies.md), [data-flow.md](data-flow.md) and [integration-map.md](integration-map.md).

## Backend layers (Inferred)
controller, then service, then data store, with model, dto and exception types shared [F-0085][F-0109][F-0296]. Package contents: five controller classes (four controllers and `ApiExceptionHandler`) [F-0306], three services [F-0288], one store [F-0105], ten model types [F-0287], six dto types [F-0211], three exception types [F-0108]. Two classes sit in the root package: `ServiceForgeApplication` (entry point and CORS bean) and `ClockConfig` (the Clock bean) [F-0016][F-0017][F-0286]. API details are in [api-inventory.md](api-inventory.md).

## Frontend structure
`App` renders a heading, `TechnicianCalendar` and `StockView`, and relays a counter `stockReload` so the stock view reloads after a granted reservation [F-0243]. Screens call hooks, hooks call services, services call `request` in `services/http.ts`, which calls `fetch` [F-0258][F-0247][F-0249]. Folders under `src`: components (`TechnicianCalendar`, `ReserveForm`, `StockView`, `SlaBadge`), hooks (`useTechnicianCalendar`, `useStock`), services, and lib [F-0305]. `SlaBadge` shows priority, SLA state and due time [F-0256]. Shared UI types are in `types.ts` [F-0255]. The API address is `apiBaseUrl` in `config.ts` [F-0246].

## Main flows (Inferred)
Startup [F-0121][F-0323], booking [F-0259], reservation [F-0260], job status change [F-0312][F-0313], reads [F-0261] and errors [F-0262] are in [data-flow.md](data-flow.md). The status change has no frontend caller [F-0252].

## Cross-cutting behaviour
| Topic | As built | Facts |
|---|---|---|
| Error mapping | `ApiExceptionHandler` maps six exception types; `JobStatusController` and `PartsController` catch nothing themselves; `JobController` and `TechnicianController` still build their own 404 and 409. Handlers do not cover 405, 415 or unknown routes | [F-0029][F-0058][F-0312][F-0279][F-0317][F-0063][F-0059] |
| Concurrency | Stock, reservations and the status change run under one `ReentrantLock`; booking has none | [F-0027][F-0313][F-0066][F-0319] |
| Validation | Jakarta bean validation on request DTOs; strict integer parsing on reservation quantity (now Jackson 3 types); priority and status checked by hand in controllers | [F-0074][F-0318][F-0322][F-0279][F-0312] |
| Time | One `Clock` bean (server local time) read for `createdAt`, `closedAt` and `slaState` | [F-0286][F-0321] |
| Security | No authentication or authorization; CORS limits browsers to `http://localhost:4200` | [F-0292][F-0293][F-0017] |
| Configuration | Port and name in `application.properties`; the CORS property is unused and its comment still says Angular; CORS method list omits PATCH; frontend API address overridable with `VITE_API_BASE_URL` | [F-0018][F-0044][F-0019][F-0216][F-0246] |
| State | Process-local; not shared between instances | [F-0125] |

## Deviations from stated rules (Inferred)
Two error-signalling styles [F-0063], an `exception` package missing from the stack-conventions list [F-0068], unguarded job booking state [F-0067], and Javadoc references to a `pipeline/` folder that does not exist [F-0311]. A comment in `TechnicianController` says "paged job list" but the endpoint has no paging [F-0281]. The page text in `App.tsx` still reads "Feature 1" [F-0244]. Each may be accepted; a human should confirm.

## Assumptions a human should check (all Inferred)
1. The pair works as built only on one machine: frontend address and backend CORS origin are fixed to localhost, and serving the frontend from another origin needs a Java edit [F-0265][F-0267].
2. No outbound calls, queues, caches, scheduled jobs or file I/O were found; the search was by text search of main code, other I/O APIs were not searched [F-0294][F-0295]. The only non-HTTP entry point is `seed()` [F-0215].
3. The backend features meet only in `MockDataStore`; in the frontend `useTechnicianCalendar` joins them and `App` relays the refresh [F-0298].
4. Package direction has no cycle at the import level seen; no tool was run [F-0109][F-0328].

## Unknown
* Load, latency and concurrent-booking behaviour [F-0128].
* Logging, monitoring and health checks [F-0129].
* Packaging, deployment and CI [F-0043]; the e2e config expects a jar built by Maven [F-0278], but no deployment is described.
* What a browser at `http://localhost:4200` gets for a PATCH preflight: the CORS method list omits PATCH [F-0216][F-0229].
* Response bodies for unhandled errors [F-0102][F-0132].
* JSON text of the date-time fields [F-0324].
* What the five Playwright specs assert and whether they pass [F-0329].
* Required Node.js version and tool versions [F-0271].
* Ownership of components [F-0042].
