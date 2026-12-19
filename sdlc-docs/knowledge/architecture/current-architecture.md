<!-- discovery: discovery-004 -->
# Current architecture
System as built at commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c (refresh on branch `final/discovery-004`; the previous pass described 79d4ec08, when the frontend was another framework and no SLA feature existed). Facts are cited as `[F-nnnn]`. Statements marked **Inferred** come from reading several places, not from one file; no code was run.
## Purpose and scope
ServiceForge is a Field Service Management boilerplate [F-0011]. The code covers technicians, jobs (booking with a priority, closing a job as completed or cancelled, and a derived SLA state per job) and parts reservation; work orders, customer portal and mobile dispatch are not in the discovery roots [F-0273].
## Shape
A two-process system, **Inferred** [F-0296]:
* React single-page app served by the Vite dev server on port 4200 (`npm run dev` fixes the port); one page, two screens, no router [F-0243][F-0244][F-0247][F-0257][F-0233]. It calls the backend directly and cross-origin: no dev-server proxy is configured [F-0261].
* One Spring Boot 4.0.10 / Java 21 backend on port 8080 [F-0009][F-0018].
* No database. All state sits in `MockDataStore` in memory and is rebuilt at start [F-0024][F-0234][F-0121].
* A separate `e2e/` Playwright package starts both processes for its own runs (backend on 18080, frontend on 4200) [F-0238][F-0239].
See [component-diagram.md](component-diagram.md), [service-dependencies.md](service-dependencies.md), [data-flow.md](data-flow.md) and [integration-map.md](integration-map.md).
## Backend layers (Inferred)
controller, then service, then data store, with model, dto and exception types shared [F-0085][F-0109][F-0297]. Package contents are in [module-inventory.md](module-inventory.md): five controller classes [F-0212], three services [F-0281], one store [F-0105], ten model types [F-0282], six dto types [F-0211], three exception types [F-0108]. API details are in [api-inventory.md](api-inventory.md).
SLA state is not stored: `SlaJobMapper` derives it each time a job is returned, with `SlaCalculator` (pure rules) and one injected `Clock` [F-0286][F-0284][F-0285][F-0287].
## Frontend structure
`App` hosts `TechnicianCalendar` and `StockView`. Components render; state and actions are in hooks; hooks call two service modules over one `request()` helper [F-0272][F-0271][F-0250]. After a reservation the stock view reloads through a counter in `App` [F-0244].
## Main flows (Inferred)
Startup [F-0121], booking [F-0293], reservation [F-0309], job status change [F-0321], reads [F-0294] and errors [F-0310][F-0132] are in [data-flow.md](data-flow.md). The status change has no frontend caller [F-0253].
## Cross-cutting behaviour
| Topic | As built | Facts |
|---|---|---|
| Error mapping | `ApiExceptionHandler` for Feature 2, Feature 3 (`JobStatusController` catches nothing itself) and validation; `JobController` maps some errors locally. Handlers do not cover 405, 415, unknown routes | [F-0029][F-0058][F-0063][F-0059][F-0288] |
| Concurrency | Stock, reservations and the job status change run under one `ReentrantLock`; booking has none; the job view is built without a lock | [F-0027][F-0289][F-0066][F-0067][F-0286] |
| Validation | Jakarta bean validation on request DTOs; strict integer parsing on reservation quantity; `priority` and `status` checked by hand | [F-0074][F-0075][F-0316][F-0288] |
| Time | One `Clock` bean (server local time) feeds booking, status change and the SLA state | [F-0287] |
| Security | No authentication or authorization; CORS limits browsers to `http://localhost:4200` | [F-0283][F-0017] |
| Configuration | Port and name in `application.properties`; the CORS property is unused and its comment names the old frontend framework; the CORS method list in code omits PATCH; the frontend API address comes from `VITE_API_BASE_URL` or a default | [F-0018][F-0044][F-0299][F-0216][F-0246] |
| State | Process-local; not shared between instances | [F-0125] |
## Deviations from stated rules (Inferred)
Error-style split [F-0063], an `exception` package missing from the stack-conventions list [F-0068], and unguarded Feature 1 state [F-0067]. Each may be an accepted exception; a human should confirm. The earlier deviation "business logic in a component" no longer applies: the logic sits in a hook and `lib/jobs.ts` [F-0271].
## Assumptions a human should check (all Inferred)
1. The README endpoint list and "nothing about the next feature" are out of date [F-0015].
2. The pair works by default only on one machine: the API address defaults to localhost:8080 and the CORS origin is fixed in code [F-0262].
3. No outbound calls, queues, schedulers or file I/O were found in the backend main code [F-0123][F-0124][F-0327]. The only non-HTTP entry point is `seed()` [F-0215].
4. The features are coupled through the shared store in the backend: reservation and the status change read `Job` objects that booking created [F-0295][F-0289]. In the frontend `App` relays the refresh from the calendar to the stock view [F-0244].
5. Package direction has no cycle; no tool was run [F-0109].
## Unknown
* Load, latency and concurrent-booking behaviour [F-0128].
* Logging, monitoring and health checks [F-0129].
* Packaging, deployment and CI [F-0043].
* Whether a browser at `http://localhost:4200` can make the PATCH call: the CORS method list omits PATCH [F-0216][F-0229]; nothing was run, and no frontend code calls it [F-0253].
* Response bodies for unhandled errors [F-0302].
* Required Node.js version [F-0301].
* Ownership of components [F-0042].
* Whether the backend tests and frontend build pass at this commit [F-0300].
