<!-- discovery: discovery-001 -->
# Component diagram

Commit 3bf67833920f2ee4e84bfb3364ef7b932590b89c. Each node and edge is followed by a citation comment. All edges are Inferred unless the cited fact says Discovered; see [current-architecture.md](current-architecture.md).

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
  %% [F-0103][F-0021]
  JC["JobController"]
  %% [F-0103][F-0022]
  PC["PartsController"]
  %% [F-0103][F-0023]
  AEH["ApiExceptionHandler"]
  %% [F-0029][F-0103]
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
  TAS --> MDS
  %% [F-0046]
  PRS --> MDS
  %% [F-0047]
  PRS -. "reads jobs via findJob" .-> MDS
  %% [F-0126]
  AEH -. "maps NotFound, Conflict, InvalidRequest, validation errors (all controllers)" .-> PC
  %% [F-0122][F-0058][F-0029]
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
```
Notes: `model`, `dto` and `exception` types are used by the layers above and have no component of their own [F-0109]. ApiExceptionHandler is a global `@RestControllerAdvice`: it also produces the 400 for POST /api/jobs (bean validation, unreadable body, and InvalidRequestException from `bookJob`) and the type-mismatch 400 on `/api/technicians/{id}` [F-0029][F-0052]. JobController and TechnicianController build some 404 and 409 responses themselves, so ApiExceptionHandler is not the only error path [F-0063].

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
