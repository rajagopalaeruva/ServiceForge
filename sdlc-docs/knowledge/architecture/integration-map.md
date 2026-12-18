<!-- discovery: discovery-002 -->
# Integration map

Commit 79d4ec08c53aad517333c698db7573699118e639 (rescan; first pass at 3bf67833).

```mermaid
flowchart LR
  FE["Angular frontend"] -->|"HTTP JSON, 5 of 8 endpoints"| BE["Spring Boot backend"]
  %% [F-0217][F-0115][F-0034][F-0035][F-0057][F-0214][F-0215]
  BE -.->|"CORS allows http://localhost:4200 only"| FE
  %% [F-0017][F-0044]
```

## Integrations found
| Integration | Direction | Detail | Facts |
|---|---|---|---|
| Frontend to backend REST | browser to backend | Components call five of the eight endpoints; GET /api/technicians/{id} and GET /api/jobs/{jobId}/reservations are not called [F-0057], and neither is PATCH /api/jobs/{jobId}/status [F-0214] (the eight is from [F-0215]; the five is stated in [F-0217], derived from these facts). The services expose six methods, because `PartsService.getJobReservations` exists but no component uses it (api-inventory.md's "six" counts service methods, this table counts endpoints called). GET /api/parts is called from two components [F-0130]. Base URL `http://localhost:8080/api` is fixed in the only environment file. No dev-server proxy is configured, so the browser calls the backend directly and cross-origin from `http://localhost:4200`, which the CORS mapping allows [F-0131]. | [F-0033][F-0034][F-0035][F-0057][F-0130][F-0131][F-0217] |
| CORS | backend policy | `/api/**`, origin `http://localhost:4200`, methods GET, POST, PUT, DELETE, OPTIONS, written in code. PATCH is not in the list, although the backend has a PATCH endpoint [F-0216]; what a browser would receive was not run and is Unknown. The property `serviceforge.cors.allowed-origin` is not read. | [F-0017][F-0019][F-0044][F-0216] |

## Not found (Inferred, medium confidence)
| Item | Result | Facts |
|---|---|---|
| Database or persistence | none | [F-0028][F-0090][F-0091] |
| Other external systems and outbound HTTP calls | none seen; outbound client classes were not searched for by name | [F-0123] |
| Queues, brokers, caches, schedulers, other files | none; the only non-HTTP entry point is `seed()`. [F-0215] did not repeat the messaging-dependency check (`pom.xml` not re-read); that part rests on the dependency list in [F-0009] | [F-0215][F-0124][F-0009] |
| Authentication or authorization | none on the first seven endpoints [F-0114]; `JobStatusController` carries no security annotation [F-0206], and the dependency and filter checks of F-0114 were not repeated for it, so the claim for all eight is Inferred | [F-0114][F-0206] |

## Consequence
The fixed API address and the fixed CORS origin tie the two parts to one machine as built [F-0127].

## Unknown
* Packaging, deployment and CI [F-0043].
* Logging, monitoring and health checks [F-0129].
* Behaviour under load and concurrent bookings [F-0128].
* Whether the README lists the PATCH endpoint is unchecked for this rescan [F-0015].
* The README lists work orders, customer portal, SLA tracking and mobile dispatch (also integration targets); no code for them is in the discovery roots [F-0011][F-0048].
