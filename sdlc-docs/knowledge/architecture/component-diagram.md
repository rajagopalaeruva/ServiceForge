<!-- discovery: discovery-003 -->
# Component diagram

As built at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Components and edges are **Inferred** from imports and calls; each node and edge carries a fact id. No code was run.

## System level
```mermaid
flowchart LR
  Browser["Browser page, origin :4200 [F-0239]"]
  Vite["Vite dev server, port 4200 [F-0239]"]
  FE["React app: App, components, hooks, services [F-0242][F-0258]"]
  BE["Spring Boot 4 backend, port 8080 [F-0009][F-0018]"]
  Store["MockDataStore, in memory [F-0024][F-0235]"]
  E2E["Playwright e2e, backend on 18080 [F-0273]"]
  Vite -->|"serves, F-0263"| Browser
  Browser -->|"runs, F-0242"| FE
  FE -->|"HTTP JSON to apiBaseUrl, F-0246 F-0264"| BE
  BE -->|"reads and writes, F-0085"| Store
  E2E -->|"starts jar, F-0273"| BE
  E2E -->|"starts npm run dev, F-0273"| Vite
```
| Element | Fact |
|---|---|
| Browser, Vite dev server | [F-0239][F-0263] |
| React app | [F-0242][F-0258] |
| Backend and store | [F-0009][F-0018][F-0024][F-0235] |
| FE to BE edge (cross-origin, no proxy) | [F-0246][F-0264] |
| e2e edges | [F-0273] |

## Frontend components
```mermaid
flowchart TD
  App["App [F-0243]"]
  TC["TechnicianCalendar [F-0258]"]
  RF["ReserveForm [F-0305]"]
  SB["SlaBadge [F-0256]"]
  SV["StockView [F-0254]"]
  HC["useTechnicianCalendar [F-0253]"]
  HS["useStock [F-0254]"]
  JB["lib/jobs [F-0257]"]
  TS["technicianService [F-0250]"]
  PS["partsService [F-0251]"]
  HT["services/http request [F-0247]"]
  CF["config apiBaseUrl [F-0246]"]
  App -->|F-0243| TC
  App -->|F-0243| SV
  TC -->|F-0258| HC
  TC -->|F-0258| RF
  TC -->|F-0258| SB
  SV -->|F-0258| HS
  HC -->|F-0258| JB
  HC -->|F-0258| TS
  HC -->|F-0258| PS
  HS -->|F-0258| PS
  TS -->|F-0258| HT
  PS -->|F-0258| HT
  HT -->|F-0258| CF
```
`ReserveForm` is listed as a file in the components folder [F-0305] and used by `TechnicianCalendar` [F-0258]; its content was not read [F-0258].

## Backend components
```mermaid
flowchart TD
  APP["ServiceForgeApplication, CORS bean [F-0016][F-0017]"]
  CLK["ClockConfig, Clock bean [F-0286]"]
  TCtl["TechnicianController [F-0316][F-0280]"]
  JCtl["JobController [F-0279]"]
  SCtl["JobStatusController [F-0312]"]
  PCtl["PartsController [F-0054][F-0053]"]
  EH["ApiExceptionHandler [F-0029]"]
  TAS["TechnicianAvailabilityService [F-0319]"]
  PRS["PartsReservationService [F-0313][F-0027]"]
  MAP["SlaJobMapper [F-0284]"]
  CALC["SlaCalculator, model [F-0282][F-0283]"]
  DS["MockDataStore [F-0024]"]
  TCtl -->|F-0046| TAS
  JCtl -->|F-0046| TAS
  PCtl -->|F-0047| PRS
  SCtl -->|F-0312| PRS
  TCtl -->|F-0285| MAP
  JCtl -->|F-0285| MAP
  SCtl -->|F-0312| MAP
  MAP -->|F-0284| CALC
  TAS -->|F-0319| CALC
  CLK -->|F-0328| CALC
  TAS -->|F-0046| DS
  PRS -->|F-0047| DS
  TAS -.->|"Clock, F-0321"| CLK
  PRS -.->|"Clock, F-0321"| CLK
  MAP -.->|"Clock, F-0321"| CLK
  EH -.->|"maps exceptions, F-0029"| TCtl
```
The dotted edge from `ApiExceptionHandler` means it is a controller advice that applies to every controller [F-0029]. The Clock edges are constructor injection of the one bean [F-0321][F-0306]. Passive types: ten model types [F-0287], six dto types [F-0211], three exception types [F-0108].
