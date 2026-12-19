<!-- discovery: discovery-004 -->
# Integration map
Commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c (refresh; the previous pass was at 79d4ec08).
```mermaid
flowchart LR
  FE["React frontend"] -->|"HTTP JSON, 5 of 8 endpoints"| BE["Spring Boot backend"]
  %% [F-0254][F-0296][F-0251][F-0252][F-0253][F-0215]
  BE -.->|"CORS allows http://localhost:4200 only"| FE
  %% [F-0017][F-0044]
  E2E["Playwright e2e (ports 18080 and 4200)"] -->|"drives the browser"| FE
  %% [F-0238][F-0239]
  E2E -->|"starts the backend jar on 18080"| BE
  %% [F-0238][F-0324]
```
## Integrations found
| Integration | Direction | Detail | Facts |
|---|---|---|---|
| Frontend to backend REST | browser to backend | The services call five of the eight endpoints; GET /api/technicians/{id}, GET /api/jobs/{jobId}/reservations and PATCH /api/jobs/{jobId}/status are not called [F-0253][F-0254]. The two service modules expose five functions [F-0251][F-0252]. GET /api/parts is called from two places, the stock hook and the reserve form [F-0294]. The base URL is `VITE_API_BASE_URL` or `http://localhost:8080/api` [F-0246]. No dev-server proxy is configured, so the browser calls the backend directly and cross-origin from `http://localhost:4200`, which the CORS mapping allows [F-0261]. | [F-0246][F-0251][F-0252][F-0253][F-0254][F-0261][F-0294] |
| CORS | backend policy | `/api/**`, origin `http://localhost:4200`, methods GET, POST, PUT, DELETE, OPTIONS, written in code. PATCH is not in the list, although the backend has a PATCH endpoint [F-0216][F-0308]; what a browser would receive was not run and is Unknown [F-0229]. The property `serviceforge.cors.allowed-origin` is not read, and its comment still names the old frontend framework [F-0017][F-0019][F-0044][F-0299]. | [F-0017][F-0019][F-0044][F-0216][F-0299][F-0308] |
| e2e to both processes | test harness | `e2e/playwright.config.ts` starts the backend jar on 18080 and the frontend on 4200 with the API address set to 18080, one worker, no reuse of a running server; the support code (restart helper and global teardown) works only on Windows [F-0238][F-0239][F-0320]. The config can start another frontend when `FRONTEND` and `ANGULAR_DIR` are set [F-0240]. | [F-0238][F-0239][F-0240][F-0320] |
## Not found (Inferred, medium confidence)
| Item | Result | Facts |
|---|---|---|
| Database or persistence | none | [F-0234][F-0090][F-0091] |
| Other external systems and outbound HTTP calls | none seen; a text search of the backend main code for HTTP client classes, schedulers, messaging listeners and file I/O found none | [F-0123][F-0124][F-0327] |
| Queues, brokers, caches, schedulers, other files | none; the only non-HTTP entry point is `seed()` | [F-0215][F-0124][F-0234] |
| Authentication or authorization | none on the eight endpoints; no security annotation, filter or interceptor, and no security dependency in the pom | [F-0283] |
## Consequence
The default API address and the fixed CORS origin tie the two parts to one machine as built, unless `VITE_API_BASE_URL` is set and the CORS origin code is edited [F-0262][F-0311].
## Unknown
* Packaging, deployment and CI [F-0043].
* Logging, monitoring and health checks [F-0129].
* Behaviour under load and concurrent bookings [F-0128].
* The README lists work orders, customer portal and mobile dispatch (also integration targets); no code for them is in the discovery roots [F-0011][F-0273].
