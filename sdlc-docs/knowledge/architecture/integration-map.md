<!-- discovery: discovery-001 -->
# Integration map

Commit 3bf67833920f2ee4e84bfb3364ef7b932590b89c.

```mermaid
flowchart LR
  FE["Angular frontend"] -->|"HTTP JSON, 5 of 7 endpoints"| BE["Spring Boot backend"]
  %% [F-0115][F-0034][F-0035]
  BE -.->|"CORS allows http://localhost:4200 only"| FE
  %% [F-0017][F-0044]
```

## Integrations found
| Integration | Direction | Detail | Facts |
|---|---|---|---|
| Frontend to backend REST | browser to backend | Components call five of the seven endpoints; GET /api/technicians/{id} and GET /api/jobs/{jobId}/reservations are not called [F-0057]. The services expose six methods, because `PartsService.getJobReservations` exists but no component uses it (so api-inventory.md's "six" counts service methods, this table counts component calls). GET /api/parts is called from two components [F-0130]. Base URL `http://localhost:8080/api` is fixed in the only environment file. No dev-server proxy is configured, so the browser calls the backend directly and cross-origin from `http://localhost:4200`, which the CORS mapping allows [F-0131]. | [F-0033][F-0034][F-0035][F-0057][F-0130][F-0131] |
| CORS | backend policy | `/api/**`, origin `http://localhost:4200`, methods GET, POST, PUT, DELETE, OPTIONS, written in code. The property `serviceforge.cors.allowed-origin` is not read. | [F-0017][F-0019][F-0044] |

## Not found (Inferred, medium confidence)
| Item | Result | Facts |
|---|---|---|
| Database or persistence | none | [F-0028][F-0090][F-0091] |
| Other external systems and outbound HTTP calls | none seen; outbound client classes were not searched for by name | [F-0123] |
| Queues, brokers, caches, schedulers, other files | none | [F-0113][F-0124] |
| Authentication or authorization | none; every endpoint is open to any caller that reaches the port | [F-0114] |

## Consequence
The fixed API address and the fixed CORS origin tie the two parts to one machine as built [F-0127].

## Unknown
* Packaging, deployment and CI [F-0043].
* Logging, monitoring and health checks [F-0129].
* Behaviour under load and concurrent bookings [F-0128].
* The README lists work orders, customer portal, SLA tracking and mobile dispatch (also integration targets); no code for them is in the discovery roots [F-0011][F-0048].
