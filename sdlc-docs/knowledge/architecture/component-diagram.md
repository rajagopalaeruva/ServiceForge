<!-- discovery: discovery-004 -->
# Component diagram
Commit e38fa3757a51ace0d4140bd1720fafbbd1ad818c (refresh; the previous pass was at 79d4ec08). Each node and edge is followed by a citation comment. All edges are Inferred unless the cited fact says Discovered; see [current-architecture.md](current-architecture.md).
## Runtime (two processes)
```mermaid
flowchart LR
  Browser["Browser running the React app (Vite dev server, port 4200)"]
  %% [F-0296][F-0233][F-0257]
  Backend["Spring Boot backend (port 8080)"]
  %% [F-0296][F-0018]
  Browser -->|"HTTP JSON, /api/**"| Backend
  %% [F-0296][F-0246][F-0017]
```
## Backend components
```mermaid
flowchart TB
  TC["TechnicianController"]
  %% [F-0212][F-0021]
  JC["JobController"]
  %% [F-0212][F-0275]
  PC["PartsController"]
  %% [F-0212][F-0023]
  JSC["JobStatusController (PATCH /api/jobs/{jobId}/status)"]
  %% [F-0212][F-0288]
  AEH["ApiExceptionHandler"]
  %% [F-0029][F-0212]
  TAS["TechnicianAvailabilityService"]
  %% [F-0281][F-0064]
  PRS["PartsReservationService (ReentrantLock)"]
  %% [F-0281][F-0027]
  MAP["SlaJobMapper"]
  %% [F-0286]
  CAL["SlaCalculator (pure rules)"]
  %% [F-0284][F-0285]
  CLK["Clock bean (ClockConfig)"]
  %% [F-0287]
  MDS["MockDataStore (in-memory)"]
  %% [F-0105][F-0092]
  TC --> TAS
  %% [F-0046]
  JC --> TAS
  %% [F-0046]
  PC --> PRS
  %% [F-0047]
  JSC --> PRS
  %% [F-0213][F-0288]
  TC --> MAP
  %% [F-0274][F-0286]
  JC --> MAP
  %% [F-0275][F-0286]
  JSC --> MAP
  %% [F-0288][F-0286]
  MAP --> CAL
  %% [F-0286]
  MAP --> CLK
  %% [F-0286][F-0287]
  TAS --> CLK
  %% [F-0287]
  PRS --> CLK
  %% [F-0289][F-0287]
  PRS --> CAL
  %% [F-0289][F-0284]
  TAS --> CAL
  %% [F-0293][F-0284]
  TAS --> MDS
  %% [F-0046]
  PRS --> MDS
  %% [F-0047]
  PRS -. "reads jobs via findJob; changeJobStatus writes closedAt and status on the job it found, under the lock" .-> MDS
  %% [F-0295][F-0289]
  AEH -. "maps NotFound, Conflict, InvalidRequest, validation errors (all controllers)" .-> PC
  %% [F-0310][F-0058][F-0029]
  AEH -.-> JSC
  %% [F-0288][F-0029]
  AEH -.-> JC
  %% [F-0029][F-0275]
  AEH -.-> TC
  %% [F-0029]
  APPCLS["ServiceForgeApplication (entry point, CORS config for /api/**)"]
  %% [F-0016][F-0017][F-0297]
  APPCLS -. "CORS policy" .-> TC
  %% [F-0017]
  APPCLS -. "CORS policy" .-> JC
  %% [F-0017]
  APPCLS -. "CORS policy" .-> PC
  %% [F-0017]
  APPCLS -. "CORS policy (method list omits PATCH)" .-> JSC
  %% [F-0017][F-0216]
```
Notes: `model` (ten types [F-0282]), `dto` (six types [F-0211]) and `exception` types are used by the layers above and have no component of their own [F-0109]. `JobStatusController` catches no exception itself; its 400, 404 and 409 come from `ApiExceptionHandler` [F-0288]. No frontend component calls it [F-0253]. ApiExceptionHandler is a global `@RestControllerAdvice`: it also produces the 400 for POST /api/jobs (bean validation, unreadable body, a bad priority and an end time not after the start, both as InvalidRequestException) and the type-mismatch 400 on `/api/technicians/{id}` [F-0029][F-0275]. JobController builds its own 404 and 409 responses, so ApiExceptionHandler is not the only error path [F-0063].
## Frontend components
```mermaid
flowchart TB
  APP["App"]
  %% [F-0244]
  CALC["TechnicianCalendar"]
  %% [F-0267]
  HK["useTechnicianCalendar (hook)"]
  %% [F-0268]
  RF["ReserveForm"]
  %% [F-0267]
  SB["SlaBadge"]
  %% [F-0270]
  STK["StockView"]
  %% [F-0269]
  US["useStock (hook)"]
  %% [F-0269]
  TS["technicianService"]
  %% [F-0251]
  PS["partsService"]
  %% [F-0252]
  HT["http.ts request()"]
  %% [F-0248]
  APP --> CALC
  %% [F-0244]
  APP --> STK
  %% [F-0244]
  CALC --> HK
  %% [F-0267][F-0268]
  CALC --> RF
  %% [F-0267]
  CALC --> SB
  %% [F-0267][F-0270]
  CALC -- "onReserved, counter in App" --> APP
  %% [F-0244][F-0309]
  STK --> US
  %% [F-0269]
  HK --> TS
  %% [F-0272]
  HK --> PS
  %% [F-0272]
  US --> PS
  %% [F-0272]
  TS --> HT
  %% [F-0251][F-0248]
  PS --> HT
  %% [F-0252][F-0248]
  HT -->|"fetch"| BE["Backend /api"]
  %% [F-0248][F-0296]
```
