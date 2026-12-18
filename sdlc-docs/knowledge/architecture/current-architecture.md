<!-- discovery: discovery-002 -->
# Current architecture

System as built at commit 79d4ec08c53aad517333c698db7573699118e639 (rescan, branch `demo/discovery-rescan`). The first pass described 3bf67833; the sections below are carried over where the rescan found nothing changed, and updated where Feature 3 (job status change) changed them. Facts are cited as `[F-nnnn]`. Statements marked **Inferred** come from reading several places, not from one file; no code was run.

## Purpose and scope
ServiceForge is a Field Service Management boilerplate [F-0011]. The code covers technicians, jobs (booking and closing a job as completed or cancelled) and parts reservation only; work orders, customer portal, SLA tracking and mobile dispatch are not in the discovery roots [F-0048][F-0206].

## Shape
A two-process system, **Inferred** [F-0115]:
* Angular 17 single-page app (NgModule, no routing, two screen components) on port 4200 (README run command and `ng serve` default; `angular.json` sets no port) [F-0030][F-0031][F-0032][F-0038][F-0013][F-0115]. It calls the backend directly and cross-origin: no dev-server proxy is configured [F-0131].
* One Spring Boot 3.2 / Java 17 backend on port 8080 [F-0009][F-0018].
* No database. All state sits in `MockDataStore` in memory and is rebuilt at start [F-0024][F-0028][F-0121].

See [component-diagram.md](component-diagram.md), [service-dependencies.md](service-dependencies.md), [data-flow.md](data-flow.md) and [integration-map.md](integration-map.md).

## Backend layers (Inferred)
controller, then service, then data store, with model, dto and exception types shared [F-0085][F-0109][F-0116]. Package contents are in [module-inventory.md](module-inventory.md): five controller classes [F-0212], two services [F-0104], one store [F-0105], six model types [F-0106], six dto types [F-0211], three exception types [F-0108]. API details are in [api-inventory.md](api-inventory.md).

## Frontend structure
AppComponent hosts TechnicianCalendarComponent and StockViewComponent. Components call services; services call the backend with HttpClient [F-0082][F-0117]. After a reservation the stock view reloads [F-0039].

## Main flows (Inferred)
Startup [F-0121], booking [F-0118], reservation [F-0119], job status change [F-0206][F-0210], reads [F-0130] and errors [F-0122][F-0132] are in [data-flow.md](data-flow.md). The status change has no frontend caller [F-0214].

## Cross-cutting behaviour
| Topic | As built | Facts |
|---|---|---|
| Error mapping | `ApiExceptionHandler` for Feature 2, Feature 3 (`JobStatusController` catches nothing itself) and validation; Feature 1 controllers map some errors locally. Handlers do not cover 405, 415, unknown routes | [F-0029][F-0058][F-0063][F-0059][F-0206] |
| Concurrency | Stock, reservations and the job status change run under one `ReentrantLock`; booking has none | [F-0027][F-0210][F-0066][F-0067] |
| Validation | Jakarta bean validation on request DTOs; strict integer parsing on reservation quantity only | [F-0074][F-0075] |
| Security | No authentication or authorization; CORS limits browsers to `http://localhost:4200` | [F-0114][F-0017] |
| Configuration | Port and name in `application.properties`; the CORS property is unused; the CORS method list in code omits PATCH; API URL fixed in one environment file | [F-0018][F-0044][F-0216][F-0033] |
| State | Process-local; not shared between instances | [F-0125] |

## Deviations from stated rules (Inferred)
Error-style split [F-0063], an `exception` package missing from the stack-conventions list [F-0068], business logic in a component [F-0083], and unguarded Feature 1 state [F-0067]. Each may be an accepted exception; a human should confirm.

## Assumptions a human should check (all Inferred)
1. The README endpoint list and "nothing about the next feature" are out of date [F-0015].
2. The pair works only on one machine as built [F-0127].
3. No outbound calls, queues or file I/O were found; the search was by reading and by annotation, not by class name, and file I/O calls were not searched for [F-0123][F-0124]. The only non-HTTP entry point is `seed()` [F-0215].
4. The features are coupled through the shared store in the backend: reservation and the status change read `Job` objects that booking created [F-0126][F-0210]. In the frontend the calendar component runs the reservation workflow and AppComponent relays the refresh [F-0039].
5. Package direction has no cycle; no tool was run [F-0109].

## Unknown
* Load, latency and concurrent-booking behaviour [F-0128].
* Logging, monitoring and health checks [F-0129].
* Packaging, deployment and CI [F-0043].
* Whether a browser at `http://localhost:4200` can make the PATCH call: the CORS method list omits PATCH [F-0216]; nothing was run, and no frontend code calls it [F-0214].
* Whether seeding in `MockDataStore` sets any status other than `SCHEDULED` (F-0213 has medium confidence for this reason; the earlier unknown F-0101 is answered by F-0213 for the main code).
* Response bodies for unhandled errors [F-0102].
* Required Node.js version [F-0045].
* Ownership of components [F-0042].
