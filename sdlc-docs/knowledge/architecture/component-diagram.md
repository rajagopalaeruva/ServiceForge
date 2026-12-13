<!-- discovery: discovery-002 -->
# Component diagram

Commit 79d4ec08c53aad517333c698db7573699118e639 (rescan; the first pass was at 3bf67833, and the frontend parts below are unchanged since). Each node and edge is followed by a citation comment. All edges are Inferred unless the cited fact says Discovered; see [current-architecture.md](current-architecture.md).

## Runtime (two processes)
```mermaid
flowchart LR
  Browser["Browser running the Angular app (port 4200)"]
  %% [F-0115][F-0013]
  Backend["Spring Boot backend (port 8080)"]
  %% [F-0115][F-0018]
  Browser -->|"HTTP JSON, /api/**"| Backend
  %% [F-0115][F-0033][F-0017]
```

## Backend components
```mermaid
flowchart TB
  TC["TechnicianController"]
  %% [F-0212][F-0021]
  JC["JobController"]
  %% [F-0212][F-0022]
  PC["PartsController"]
  %% [F-0212][F-0023]
  JSC["JobStatusController (PATCH /api/jobs/{jobId}/status)"]
  %% [F-0212][F-0206]
  AEH["ApiExceptionHandler"]
  %% [F-0029][F-0212]
  TAS["TechnicianAvailabilityService"]
  %% [F-0104][F-0064]
  PRS["PartsReservationService (ReentrantLock)"]
  %% [F-0104][F-0027]
  MDS["MockDataStore (in-memory)"]
  %% [F-0105][F-0092]
  TC --> TAS
  %% [F-0046]
  JC --> TAS
  %% [F-0046]
  PC --> PRS
  %% [F-0047]
  JSC --> PRS
  %% [F-0213][F-0206]
  TAS --> MDS
  %% [F-0046]
  PRS --> MDS
  %% [F-0047]
  PRS -. "reads jobs via findJob; changeJobStatus sets Job.status under the lock" .-> MDS
  %% [F-0126][F-0210]
  AEH -. "maps NotFound, Conflict, InvalidRequest, validation errors (all controllers)" .-> PC
  %% [F-0122][F-0058][F-0029]
  AEH -.-> JSC
  %% [F-0206][F-0029]
  AEH -.-> JC
  %% [F-0029][F-0052]
  AEH -.-> TC
  %% [F-0029]
  APPCLS["ServiceForgeApplication (entry point, CORS config for /api/**)"]
  %% [F-0016][F-0017][F-0116]
  APPCLS -. "CORS policy" .-> TC
  %% [F-0017]
  APPCLS -. "CORS policy" .-> JC
  %% [F-0017]
  APPCLS -. "CORS policy" .-> PC
  %% [F-0017]
  APPCLS -. "CORS policy (method list omits PATCH)" .-> JSC
  %% [F-0017][F-0216]
```
Notes: `model`, `dto` (six types [F-0211]) and `exception` types are used by the layers above and have no component of their own [F-0109]. `JobStatusController` catches no exception itself; its 400, 404 and 409 come from `ApiExceptionHandler` [F-0206]. No frontend component calls it [F-0214]. ApiExceptionHandler is a global `@RestControllerAdvice`: it also produces the 400 for POST /api/jobs (bean validation, unreadable body, and InvalidRequestException from `bookJob`) and the type-mismatch 400 on `/api/technicians/{id}` [F-0029][F-0052]. JobController and TechnicianController build some 404 and 409 responses themselves, so ApiExceptionHandler is not the only error path [F-0063].

## Frontend components
```mermaid
flowchart TB
  APP["AppComponent"]
  %% [F-0031][F-0039]
  CAL["TechnicianCalendarComponent"]
  %% [F-0110]
  STK["StockViewComponent"]
  %% [F-0111]
  TS["TechnicianService"]
  %% [F-0080][F-0034]
  PS["PartsService"]
  %% [F-0080][F-0035]
  APP --> CAL
  %% [F-0031]
  APP --> STK
  %% [F-0031]
  CAL -- "reserved event" --> APP
  %% [F-0039]
  APP -- "stockView.loadParts()" --> STK
  %% [F-0039]
  CAL --> TS
  %% [F-0082][F-0117]
  CAL --> PS
  %% [F-0082][F-0117]
  STK --> PS
  %% [F-0082][F-0117]
  TS -->|"HttpClient"| BE["Backend /api"]
  %% [F-0034][F-0115]
  PS -->|"HttpClient"| BE
  %% [F-0035][F-0115]
```
