<!-- discovery: discovery-003 -->
# Integration map

As built at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. The only integration found is the browser-to-backend HTTP API, plus the e2e harness that starts both parts. Absence claims come from text searches of main code and are **Inferred** with medium confidence [F-0294][F-0295].

```mermaid
flowchart LR
  FE["React app in browser [F-0242]"] -->|"HTTP JSON, 5 of 8 endpoints, F-0252"| API["Backend /api, port 8080 [F-0018]"]
  API --- CFG["application.properties [F-0018]"]
  FE --- ENV["VITE_API_BASE_URL, config.ts [F-0246]"]
  PW["Playwright e2e [F-0273]"] -->|"java -jar, port 18080, F-0273"| API
  PW -->|"npm run dev, F-0273"| FE
```

## Inbound: HTTP API (8 endpoints, 4 controllers)
| Endpoint | Caller in this repo | Facts |
|---|---|---|
| GET /api/technicians | `useTechnicianCalendar` | [F-0316][F-0250] |
| GET /api/technicians/{id} | none | [F-0317][F-0252] |
| GET /api/technicians/{id}/jobs | `useTechnicianCalendar` | [F-0280][F-0250] |
| POST /api/jobs | `useTechnicianCalendar` | [F-0279][F-0250] |
| GET /api/parts | `useStock`, `useTechnicianCalendar.startReserve` | [F-0053][F-0261] |
| POST /api/jobs/{jobId}/reservations | `useTechnicianCalendar.confirmReservation` | [F-0054][F-0251] |
| GET /api/jobs/{jobId}/reservations | none | [F-0056][F-0252] |
| PATCH /api/jobs/{jobId}/status | none | [F-0312][F-0252] |

The count of eight endpoints is [F-0215][F-0307]. The e2e specs may call more of them; their content was not read [F-0329].

## Cross-origin policy
`/api/**` allows origin `http://localhost:4200` and methods GET, POST, PUT, DELETE, OPTIONS, set in code [F-0017][F-0216]. The property `serviceforge.cors.allowed-origin` exists, is commented as for the Angular dev server, and no main Java file reads it [F-0019][F-0044]. The e2e frontend runs against the backend on 18080 and keeps page origin 4200 [F-0265]. No backend test mentions CORS [F-0227].

## Configuration read at run time
* Backend: `application.properties` with application name, port 8080 and the unused CORS property [F-0018][F-0019][F-0090].
* Frontend: `VITE_API_BASE_URL` at build or dev time, default `http://localhost:8080/api` [F-0246][F-0234].
* e2e: `BACKEND_JAR` (default `../backend/target/serviceforge-backend-0.1.0.jar`), `FRONTEND` (default react; `angular` needs `ANGULAR_DIR`) [F-0273][F-0274].

## Outbound and other systems
* Database: none [F-0235][F-0090].
* Queue, broker, cache, scheduled job, file read or write by the app: none found; other I/O APIs were not searched [F-0294].
* Outbound HTTP client (`RestClient`, `RestTemplate`, `WebClient`, `HttpClient`): none found in main code [F-0295].
* Authentication, TLS: none configured [F-0292][F-0267].
* Logging, monitoring, health check: Unknown [F-0129].

## Test harness
Playwright config starts the backend jar and the React dev server and reuses neither running server; one worker, no retries, global teardown; the comment says Windows/PowerShell only [F-0273][F-0274]. The jar name follows from the pom [F-0278]. The command that runs the suite is Unknown [F-0277]; what the five specs assert is Unknown [F-0329].
