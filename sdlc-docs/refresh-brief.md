# Refresh brief

Range 67395df..HEAD. Changed files in scope: 105. Stale facts: 125 of 195 cited (ratio 0.641, threshold 0.3). Advice: full rediscovery.
Facts written after the range started and not touched since are not counted stale (skipped: 5). Commit not found here: 0.

Rules for the maker: carry a fact only if it is in the carry list below (no changed file under its path). Never carry by id range. Every stale fact is re-read at the current commit, then confirmed (new source commit), restated, or superseded. Look at the added files with no fact, and at the full triggers, before you decide what to rescan.

## Full triggers (build or dependency files changed)
- backend/pom.xml
- e2e/package.json
- frontend/package.json

## Changed files in scope (105)
- M README.md
- M backend/pom.xml
- A backend/src/main/java/com/serviceforge/ClockConfig.java
- M backend/src/main/java/com/serviceforge/controller/JobController.java
- M backend/src/main/java/com/serviceforge/controller/JobStatusController.java
- M backend/src/main/java/com/serviceforge/controller/TechnicianController.java
- M backend/src/main/java/com/serviceforge/dto/BookJobRequest.java
- M backend/src/main/java/com/serviceforge/dto/ReservationLineRequest.java
- M backend/src/main/java/com/serviceforge/dto/StrictIntegerDeserializer.java
- M backend/src/main/java/com/serviceforge/model/Job.java
- A backend/src/main/java/com/serviceforge/model/JobView.java
- A backend/src/main/java/com/serviceforge/model/Priority.java
- A backend/src/main/java/com/serviceforge/model/SlaCalculator.java
- A backend/src/main/java/com/serviceforge/model/SlaState.java
- M backend/src/main/java/com/serviceforge/service/PartsReservationService.java
- A backend/src/main/java/com/serviceforge/service/SlaJobMapper.java
- M backend/src/main/java/com/serviceforge/service/TechnicianAvailabilityService.java
- A backend/src/test/java/com/serviceforge/ClockOverrideContextTest.java
- M backend/src/test/java/com/serviceforge/controller/Adr005JacksonPremiseTest.java
- M backend/src/test/java/com/serviceforge/controller/Adr017JacksonPremiseTest.java
- A backend/src/test/java/com/serviceforge/controller/Adr027JacksonPremiseTest.java
- A backend/src/test/java/com/serviceforge/controller/Boot4TrailingContentBehaviourTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature2NonFunctionalHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature2PartsHttpPart1Test.java
- M backend/src/test/java/com/serviceforge/controller/Feature2RegressionHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature2RestartHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature3CompatibilityHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature3HttpSupport.java
- M backend/src/test/java/com/serviceforge/controller/Feature3StatusChangeStateHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/Feature3StatusChangeValidationHttpTest.java
- A backend/src/test/java/com/serviceforge/controller/Feature4BookingHttpTest.java
- A backend/src/test/java/com/serviceforge/controller/Feature4HttpSupport.java
- A backend/src/test/java/com/serviceforge/controller/Feature4PriorityOrderHttpTest.java
- A backend/src/test/java/com/serviceforge/controller/Feature4SlaStateHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/JobTimeRangeRegressionTest.java
- M backend/src/test/java/com/serviceforge/controller/PartsReservationAtomicityHttpTest.java
- M backend/src/test/java/com/serviceforge/controller/PatchStatusErrorOrderTest.java
- M backend/src/test/java/com/serviceforge/controller/ValidationErrorContractRegressionTest.java
- M backend/src/test/java/com/serviceforge/controller/WrongContentTypeIsKnownGapTest.java
- M backend/src/test/java/com/serviceforge/dto/ReserveRequestTest.java
- A backend/src/test/java/com/serviceforge/model/SlaCalculatorTest.java
- A backend/src/test/java/com/serviceforge/service/Feature4ClosedAtServiceTest.java
- A backend/src/test/java/com/serviceforge/testsupport/Feature4Clock.java
- A e2e/booking.spec.ts
- A e2e/control.spec.ts
- A e2e/load.spec.ts
- A e2e/package-lock.json
- A e2e/package.json
- A e2e/playwright.config.ts
- A e2e/reserve.spec.ts
- A e2e/stock.spec.ts
- A e2e/support/backend.ts
- A e2e/support/fixtures.ts
- A e2e/support/global-teardown.ts
- D frontend/angular.json
- A frontend/index.html
- M frontend/package-lock.json
- M frontend/package.json
- A frontend/src/App.test.tsx
- A frontend/src/App.tsx
- D frontend/src/app/app.component.css
- D frontend/src/app/app.component.html
- D frontend/src/app/app.component.ts
- D frontend/src/app/app.module.ts
- D frontend/src/app/models/job.model.ts
- D frontend/src/app/models/part.model.ts
- D frontend/src/app/models/technician.model.ts
- D frontend/src/app/services/parts.service.ts
- D frontend/src/app/services/technician.service.ts
- D frontend/src/app/stock-view/stock-view.component.css
- D frontend/src/app/stock-view/stock-view.component.html
- D frontend/src/app/stock-view/stock-view.component.ts
- D frontend/src/app/technician-calendar/technician-calendar.component.css
- D frontend/src/app/technician-calendar/technician-calendar.component.html
- D frontend/src/app/technician-calendar/technician-calendar.component.ts
- A frontend/src/components/ReserveForm.tsx
- A frontend/src/components/SlaBadge.test.tsx
- A frontend/src/components/SlaBadge.tsx
- A frontend/src/components/StockView.css
- A frontend/src/components/StockView.test.tsx
- A frontend/src/components/StockView.tsx
- A frontend/src/components/TechnicianCalendar.css
- A frontend/src/components/TechnicianCalendar.sla.test.tsx
- A frontend/src/components/TechnicianCalendar.test.tsx
- A frontend/src/components/TechnicianCalendar.tsx
- A frontend/src/config.ts
- D frontend/src/environments/environment.ts
- A frontend/src/hooks/useStock.ts
- A frontend/src/hooks/useTechnicianCalendar.ts
- D frontend/src/index.html
- A frontend/src/lib/jobs.test.ts
- A frontend/src/lib/jobs.ts
- D frontend/src/main.ts
- A frontend/src/main.tsx
- A frontend/src/services/http.ts
- A frontend/src/services/partsService.ts
- A frontend/src/services/services.test.ts
- A frontend/src/services/technicianService.ts
- A frontend/src/setupTests.ts
- M frontend/src/styles.css
- A frontend/src/types.ts
- A frontend/src/vite-env.d.ts
- D frontend/tsconfig.app.json
- M frontend/tsconfig.json
- A frontend/vite.config.ts

## Stale facts, by the file they cite (125)
### README.md (changed: M README.md)
- F-0011 (Discovered) The README describes ServiceForge as a Field Service Management platform boilerplate covering work orders, tec
- F-0012 (Discovered) The README states the boilerplate ships with Feature 1, the Technician Availability Calendar, already built.
- F-0013 (Discovered) The README gives the run commands: backend `mvn spring-boot:run` from backend/ on http://localhost:8080, front
- F-0014 (Discovered) The README lists three key endpoints: GET /api/technicians, GET /api/technicians/{id}/jobs and POST /api/jobs.
- F-0015 (Inferred) The README is out of date: it says nothing about the next feature exists yet and lists only the Feature 1 endp
### backend/pom.xml (changed: M backend/pom.xml)
- F-0028 (Inferred) The backend has no database or persistence dependency: its pom declares only web, validation and test starters
- F-0123 (Inferred) No external system integration was found: the backend has no database, no outbound HTTP client usage seen in t
- F-0124 (Inferred) No queue, message broker, cache, scheduled job or file the application reads or writes at run time was found; 
- F-0133 (Discovered) The backend pom declares one build plugin, spring-boot-maven-plugin, with no version or configuration of its o
- F-0144 (Discovered) The backend pom declares spring-boot-starter-test with scope test, and it is the only test dependency.
- F-0145 (Discovered) The backend pom has no coverage plugin or dependency (no JaCoCo or similar); its only plugin is spring-boot-ma
- F-0160 (Inferred) Running `mvn package` in backend/ is expected to produce an executable Spring Boot jar named after artifactId 
- F-0180 (Inferred) From general knowledge as of the maker's training data, not from the repository: the Spring Boot 3.2 line, of 
- F-0182 (Inferred) From general knowledge as of the maker's training data, not from the repository: Java 17, set as java.version 
- F-0184 (Discovered) The pom gives no version for any of its three dependencies; their versions come from the parent spring-boot-st
- F-0188 (Inferred) Test coverage is not measured anywhere: neither build file configures a coverage tool, so the share of backend
### backend/src (changed: A backend/src/main/java/com/serviceforge/ClockConfig.java; M backend/src/main/java/com/serviceforge/controller/JobController.java; M backend/src/main/java/com/serviceforge/controller/JobStatusController.java)
- F-0223 (Discovered) A text search of every file under backend/src for the markers TODO, FIXME, XXX and HACK finds no match.
- F-0225 (Discovered) A text search of every file under backend/src for Deprecated, deprecat and SuppressWarnings finds no match, so
### backend/src/main/java/com/serviceforge (changed: A backend/src/main/java/com/serviceforge/ClockConfig.java; M backend/src/main/java/com/serviceforge/controller/JobController.java; M backend/src/main/java/com/serviceforge/controller/JobStatusController.java)
- F-0020 (Discovered) Backend production code under com.serviceforge is split by layer into the packages controller, data, dto, exce
- F-0044 (Discovered) No main Java file reads the property serviceforge.cors.allowed-origin: the CORS origin is written in code (F-0
- F-0048 (Discovered) Within the discovery roots, no backend class and no frontend component addresses work orders, a customer porta
- F-0072 (Discovered) The three controllers, two services and MockDataStore-using classes take their dependencies through constructo
- F-0109 (Inferred) Package dependencies point one way: controller uses service, dto, model and exception; service uses data, dto,
- F-0116 (Inferred) The backend is one deployable Spring Boot unit with four layers: controllers (REST and shared error mapping), 
- F-0215 (Discovered) The backend main code has eight REST endpoints in four controllers and one other entry point, the @PostConstru
### backend/src/main/java/com/serviceforge/controller (changed: M backend/src/main/java/com/serviceforge/controller/JobController.java; M backend/src/main/java/com/serviceforge/controller/JobStatusController.java; M backend/src/main/java/com/serviceforge/controller/TechnicianController.java)
- F-0073 (Discovered) All seven endpoint methods return ResponseEntity; PartsController and getAllTechnicians use a typed ResponseEn
- F-0085 (Inferred) Both features follow the flow controller, then service, then MockDataStore: TechnicianController and JobContro
- F-0114 (Inferred) No authentication or authorization was found on any of the seven endpoints: none of the three controllers carr
- F-0212 (Discovered) The controller package holds five classes: TechnicianController, JobController, PartsController, JobStatusCont
### backend/src/main/java/com/serviceforge/controller/JobController.java (changed: M backend/src/main/java/com/serviceforge/controller/JobController.java)
- F-0022 (Discovered) JobController serves POST /api/jobs: it returns 201 with the job, 404 with an ApiError when the service throws
- F-0052 (Discovered) POST /api/jobs is served by JobController.bookJob. The body is a @Valid BookJobRequest (technicianId, customer
- F-0063 (Inferred) Two error-signalling styles coexist: Feature 1 code signals 404 and 409 with Optional checks in the controller
- F-0118 (Inferred) Booking flow: TechnicianCalendarComponent.bookJob, then TechnicianService POST /api/jobs, then JobController.b
- F-0171 (Inferred) The two endpoints that change data, POST /api/jobs and POST /api/jobs/{jobId}/reservations, can be called by a
- F-0191 (Inferred) JobController.bookJob maps every IllegalArgumentException from the service to 404, not only the unknown-techni
### backend/src/main/java/com/serviceforge/controller/JobStatusController.java (changed: M backend/src/main/java/com/serviceforge/controller/JobStatusController.java)
- F-0206 (Discovered) JobStatusController serves PATCH /api/jobs/{jobId}/status (Feature 3): it accepts a JobStatusRequest and only 
- F-0228 (Inferred) Three endpoints change data and each can be called by any client that reaches the port: POST /api/jobs, POST /
### backend/src/main/java/com/serviceforge/controller/TechnicianController.java (changed: M backend/src/main/java/com/serviceforge/controller/TechnicianController.java)
- F-0021 (Discovered) TechnicianController serves GET /api/technicians, GET /api/technicians/{id} and GET /api/technicians/{id}/jobs
- F-0049 (Discovered) GET /api/technicians is served by TechnicianController.getAllTechnicians, which returns 200 with a List<Techni
- F-0050 (Discovered) GET /api/technicians/{id} is served by TechnicianController.getTechnician (return type ResponseEntity<?>): 200
- F-0051 (Discovered) GET /api/technicians/{id}/jobs is served by TechnicianController.getJobsForTechnician (return type ResponseEnt
- F-0208 (Discovered) A comment above @RequestMapping in TechnicianController describes the class as 'Technician endpoints: availabi
- F-0209 (Discovered) GET /api/technicians/{id}/jobs (TechnicianController.getJobsForTechnician) takes only the path id and returns 
### backend/src/main/java/com/serviceforge/dto (changed: M backend/src/main/java/com/serviceforge/dto/BookJobRequest.java; M backend/src/main/java/com/serviceforge/dto/ReservationLineRequest.java; M backend/src/main/java/com/serviceforge/dto/StrictIntegerDeserializer.java)
- F-0211 (Discovered) The dto package holds six types: ApiError, BookJobRequest, JobStatusRequest, ReserveRequest, ReservationLineRe
### backend/src/main/java/com/serviceforge/dto/BookJobRequest.java (changed: M backend/src/main/java/com/serviceforge/dto/BookJobRequest.java)
- F-0074 (Discovered) Request DTOs use Jakarta bean validation: BookJobRequest has @NotNull on technicianId, startTime and endTime a
- F-0173 (Inferred) Request validation sets no upper bound on input size: BookJobRequest.customerName has @NotBlank and no @Size, 
### backend/src/main/java/com/serviceforge/dto/StrictIntegerDeserializer.java (changed: M backend/src/main/java/com/serviceforge/dto/StrictIntegerDeserializer.java)
- F-0075 (Discovered) The quantity field of ReservationLineRequest is read with StrictIntegerDeserializer, which accepts only a JSON
### backend/src/main/java/com/serviceforge/model (changed: M backend/src/main/java/com/serviceforge/model/Job.java; A backend/src/main/java/com/serviceforge/model/JobView.java; A backend/src/main/java/com/serviceforge/model/Priority.java)
- F-0076 (Discovered) Part, Reservation and ReservationResult are final classes with final fields and no setters (ReservationResult 
- F-0091 (Discovered) No backend main class carries a persistence annotation (@Entity, @Table, @Id) or implements a repository inter
- F-0106 (Discovered) The model package holds six types: Technician, Job, JobStatus, Part, Reservation and ReservationResult.
### backend/src/main/java/com/serviceforge/model/Job.java (changed: M backend/src/main/java/com/serviceforge/model/Job.java)
- F-0095 (Discovered) The Job model has the fields id, technicianId, customerName, startTime, endTime and status; status is the JobS
- F-0100 (Discovered) Job start and end times are LocalDateTime values with no time zone; the seeded jobs use LocalDateTime.now() wi
### backend/src/main/java/com/serviceforge/service (changed: M backend/src/main/java/com/serviceforge/service/PartsReservationService.java; A backend/src/main/java/com/serviceforge/service/SlaJobMapper.java; M backend/src/main/java/com/serviceforge/service/TechnicianAvailabilityService.java)
- F-0104 (Discovered) The service package holds two classes: TechnicianAvailabilityService (Feature 1, booking with the 45-minute tr
### backend/src/main/java/com/serviceforge/service/PartsReservationService.java (changed: M backend/src/main/java/com/serviceforge/service/PartsReservationService.java)
- F-0047 (Discovered) PartsController delegates to PartsReservationService, which takes MockDataStore by constructor and reads and c
- F-0055 (Discovered) POST /api/jobs/{jobId}/reservations fails with: 400 (validation, unreadable body, non-numeric jobId) from ApiE
- F-0060 (Discovered) PartsReservationService.reserve throws IllegalArgumentException for an empty or null lines list, a null partId
- F-0061 (Inferred) The defensive IllegalArgumentException in PartsReservationService.reserve would not become a 400 ApiError: Par
- F-0078 (Discovered) Feature 2 backend comments cite requirement, assumption and decision IDs (FR-n, NFR-n, A-n, ADR-n) next to the
- F-0086 (Discovered) PartsReservationService.reserve validates before it changes anything, in a fixed order: invalid request, unkno
- F-0126 (Inferred) The two features meet only in MockDataStore: PartsReservationService reads jobs through MockDataStore.findJob,
- F-0132 (Inferred) Two failures on the reservation path have no handler: PartsReservationService.reserve throws IllegalArgumentEx
- F-0192 (Inferred) The same request checks are made in three places: bean validation on the DTOs, a defensive check at the start 
- F-0210 (Discovered) PartsReservationService.changeJobStatus(jobId, target) runs under the same ReentrantLock as reserve. It throws
- F-0213 (Discovered) In backend main code the only caller of Job.setStatus is PartsReservationService.changeJobStatus, which is rea
### backend/src/main/java/com/serviceforge/service/TechnicianAvailabilityService.java (changed: M backend/src/main/java/com/serviceforge/service/TechnicianAvailabilityService.java)
- F-0046 (Discovered) TechnicianController and JobController delegate to TechnicianAvailabilityService, which takes MockDataStore by
- F-0064 (Discovered) Rule and code agree on booking conflicts: bookJob reserves [start, end + 45 minutes) per job (TRAVEL_BUFFER_MI
- F-0065 (Discovered) TechnicianAvailabilityService.bookJob checks that the technician exists before it checks the time range, so an
- F-0066 (Inferred) TechnicianAvailabilityService.bookJob and MockDataStore.save use no lock or other synchronisation, and the job
- F-0189 (Inferred) Feature 1 booking checks for a conflict and then saves as two separate steps with no lock, so two concurrent P
- F-0199 (Discovered) The messages on the booking path name ids, fields or a technician's name and contain no class, package, path o
- F-0202 (Inferred) The pipeline/ paths that Javadoc cites do not exist in the working tree: the pipeline/ folder holds only memor
### backend/src/test (changed: A backend/src/test/java/com/serviceforge/ClockOverrideContextTest.java; M backend/src/test/java/com/serviceforge/controller/Adr005JacksonPremiseTest.java; M backend/src/test/java/com/serviceforge/controller/Adr017JacksonPremiseTest.java)
- F-0227 (Inferred) No file under backend/src/test contains the text Cors, CORS, Origin or Access-Control, so no backend test is e
### backend/src/test/java/com/serviceforge (changed: A backend/src/test/java/com/serviceforge/ClockOverrideContextTest.java; M backend/src/test/java/com/serviceforge/controller/Adr005JacksonPremiseTest.java; M backend/src/test/java/com/serviceforge/controller/Adr017JacksonPremiseTest.java)
- F-0157 (Inferred) All 13 backend test files have class names ending in Test, so the default Maven Surefire naming pattern used b
- F-0166 (Inferred) The names of the five backend test files that were not read suggest their topics: JobTimeRangeRegressionTest (
- F-0207 (Discovered) Backend test files sit under src/test/java/com/serviceforge in four packages: controller (18 files), service (
### backend/src/test/java/com/serviceforge/controller/Adr005JacksonPremiseTest.java (changed: M backend/src/test/java/com/serviceforge/controller/Adr005JacksonPremiseTest.java)
- F-0153 (Discovered) Adr005JacksonPremiseTest uses @JsonTest to record that Spring Boot's default ObjectMapper accepts 2.0 and "2" 
- F-0204 (Inferred) Eight of the 13 backend test files were read, most of them only in part (the first 50 to 70 lines). Seven fit 
### backend/src/test/java/com/serviceforge/controller/Feature2NonFunctionalHttpTest.java (changed: M backend/src/test/java/com/serviceforge/controller/Feature2NonFunctionalHttpTest.java)
- F-0151 (Discovered) Feature2NonFunctionalHttpTest starts a real embedded server on a random port (never 8080) with a fresh context
- F-0158 (Inferred) The NFR-3 test asserts a wall-clock 95th percentile under 500 ms, so it depends on machine speed and load; the
### backend/src/test/java/com/serviceforge/controller/Feature2RestartHttpTest.java (changed: M backend/src/test/java/com/serviceforge/controller/Feature2RestartHttpTest.java)
- F-0152 (Discovered) Feature2RestartHttpTest starts two separate application contexts in turn with SpringApplicationBuilder on a ra
- F-0155 (Discovered) Test method names carry requirement or decision IDs, for example F2_AC_22_freshContextAfterReservationsShowsSe
### backend/src/test/java/com/serviceforge/controller/PartsReservationAtomicityHttpTest.java (changed: M backend/src/test/java/com/serviceforge/controller/PartsReservationAtomicityHttpTest.java)
- F-0150 (Discovered) PartsReservationAtomicityHttpTest uses @SpringBootTest with @AutoConfigureMockMvc and @DirtiesContext(AFTER_EA
### frontend/angular.json (changed: D frontend/angular.json)
- F-0036 (Discovered) angular.json defines one project, serviceforge-frontend, built with the @angular-devkit/build-angular:browser 
- F-0131 (Inferred) No dev-server proxy is configured: angular.json serve options set no proxyConfig or port, and the frontend roo
- F-0142 (Inferred) The validated frontend build used the development configuration: the build script is plain `ng build` and angu
- F-0147 (Discovered) angular.json defines only two architect targets for the project, build and serve; it has no test or lint targe
- F-0161 (Discovered) The production build configuration in angular.json sets only outputHashing to all; it has no fileReplacements,
- F-0196 (Inferred) `npm run build` runs plain `ng build`, which uses the development configuration, so the build the repository c
### frontend/package-lock.json (changed: M frontend/package-lock.json)
- F-0163 (Discovered) frontend/package-lock.json is committed, so `npm ci` has a lockfile to install from; the README and rules name
### frontend/package.json (changed: M frontend/package.json)
- F-0037 (Discovered) frontend/package.json maps start to `ng serve` and build to `ng build`, uses rxjs ~7.8.0, zone.js ~0.14.4 and 
- F-0146 (Discovered) The frontend devDependencies are @angular-devkit/build-angular, @angular/cli, @angular/compiler-cli and typesc
- F-0179 (Inferred) No dependency vulnerability scanning is configured: the pom has no plugin besides spring-boot-maven-plugin, pa
- F-0181 (Inferred) From general knowledge as of the maker's training data, not from the repository: Angular 17, declared as ^17.3
- F-0185 (Inferred) @angular/router is declared in package.json but appears unused: AppModule does not import a router module and 
- F-0186 (Inferred) @angular/animations is declared in package.json but appears unused: AppModule imports BrowserModule, HttpClien
- F-0187 (Inferred) The frontend has no automated test of any kind, so the reservation form logic, the canReserve rule, the error 
### frontend/src (changed: A frontend/src/App.test.tsx; A frontend/src/App.tsx; D frontend/src/app/app.component.css)
- F-0205 (Inferred) None of the 11 frontend .ts files (main.ts, environments/environment.ts, app.module.ts, app.component.ts, tech
- F-0214 (Discovered) No frontend source calls PATCH /api/jobs/{jobId}/status: a text search of frontend/src for '/status', 'changeJ
- F-0224 (Discovered) A text search of every file under frontend/src for the markers TODO, FIXME, XXX and HACK finds no match.
- F-0226 (Discovered) A text search of every file under frontend/src for Deprecated, deprecat and SuppressWarnings finds no match. T
### frontend/src/app (changed: D frontend/src/app/app.component.css; D frontend/src/app/app.component.html; D frontend/src/app/app.component.ts)
- F-0038 (Discovered) Frontend source under src/app has two screen components, technician-calendar and stock-view, plus services/ an
### frontend/src/app/app.component.html (changed: D frontend/src/app/app.component.html)
- F-0194 (Discovered) The root page heading reads 'Feature 1 - Technician Availability Calendar' although the page also hosts the Fe
### frontend/src/app/app.component.ts (changed: D frontend/src/app/app.component.ts)
- F-0039 (Discovered) AppComponent holds a ViewChild reference to StockViewComponent and its onReserved method calls stockView.loadP
### frontend/src/app/app.module.ts (changed: D frontend/src/app/app.module.ts)
- F-0031 (Discovered) AppModule declares AppComponent, TechnicianCalendarComponent and StockViewComponent, imports BrowserModule, Ht
- F-0032 (Inferred) The frontend shows no routing: @angular/router is declared in package.json, but AppModule does not import a ro
- F-0117 (Inferred) Frontend components depend as follows: AppComponent hosts TechnicianCalendarComponent and StockViewComponent; 
### frontend/src/app/models (changed: D frontend/src/app/models/job.model.ts; D frontend/src/app/models/part.model.ts; D frontend/src/app/models/technician.model.ts)
- F-0112 (Discovered) The frontend models folder holds three files: technician.model.ts (Technician), job.model.ts (JobStatus, Job, 
### frontend/src/app/models/part.model.ts (changed: D frontend/src/app/models/part.model.ts)
- F-0084 (Inferred) The frontend model interfaces use the same field names as the backend's JSON shapes: Technician (id, name, reg
### frontend/src/app/services (changed: D frontend/src/app/services/parts.service.ts; D frontend/src/app/services/technician.service.ts)
- F-0217 (Inferred) The frontend calls five of the eight backend endpoints: GET /api/technicians, GET /api/technicians/{id}/jobs, 
### frontend/src/app/services/parts.service.ts (changed: D frontend/src/app/services/parts.service.ts)
- F-0035 (Discovered) PartsService calls GET {apiBaseUrl}/parts, POST {apiBaseUrl}/jobs/{jobId}/reservations and GET {apiBaseUrl}/jo
- F-0057 (Discovered) No frontend code calls GET /api/technicians/{id}: TechnicianService has no method for it. PartsService.getJobR
### frontend/src/app/services/technician.service.ts (changed: D frontend/src/app/services/technician.service.ts)
- F-0034 (Discovered) TechnicianService calls GET {apiBaseUrl}/technicians, GET {apiBaseUrl}/technicians/{id}/jobs and POST {apiBase
- F-0080 (Discovered) Frontend services are @Injectable({ providedIn: 'root' }) classes that receive HttpClient by constructor injec
### frontend/src/app/stock-view/stock-view.component.ts (changed: D frontend/src/app/stock-view/stock-view.component.ts)
- F-0111 (Discovered) StockViewComponent (selector app-stock-view) loads the parts list through PartsService on init and on demand t
### frontend/src/app/technician-calendar/technician-calendar.component.html (changed: D frontend/src/app/technician-calendar/technician-calendar.component.html)
- F-0175 (Discovered) The three component templates (app, technician-calendar, stock-view) and index.html show data only through tex
### frontend/src/app/technician-calendar/technician-calendar.component.ts (changed: D frontend/src/app/technician-calendar/technician-calendar.component.ts)
- F-0081 (Discovered) Frontend components show a server error by reading err?.error?.message and falling back to a fixed text when i
- F-0082 (Discovered) No frontend component uses HttpClient directly; TechnicianCalendarComponent and StockViewComponent call Techni
- F-0083 (Inferred) Rule versus code: AGENTS.md says Angular components hold no business logic, but TechnicianCalendarComponent ho
- F-0110 (Discovered) TechnicianCalendarComponent (selector app-technician-calendar) lists technicians, shows the selected technicia
- F-0130 (Inferred) Read flows (replaces F-0120): the technician list and a technician's jobs go from TechnicianCalendarComponent 
### frontend/src/environments/environment.ts (changed: D frontend/src/environments/environment.ts)
- F-0033 (Discovered) frontend/src/environments/environment.ts sets production to false and apiBaseUrl to http://localhost:8080/api;
- F-0115 (Inferred) At run time the system is two processes: an Angular app served by the dev server on port 4200 and loaded in a 
- F-0127 (Inferred) As built, the pair only works with both parts on one machine: the frontend writes the API address http://local
- F-0162 (Inferred) A production build of the frontend would still call http://localhost:8080/api, because the only environment fi
### frontend/src/main.ts (changed: D frontend/src/main.ts)
- F-0030 (Discovered) The Angular app starts in main.ts by calling platformBrowserDynamic().bootstrapModule(AppModule), which is the

## Carry list (70): no changed file under the cited path
- F-0007  backend
- F-0008  frontend
- F-0009  backend/pom.xml
- F-0010  frontend/package.json
- F-0016  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0017  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0018  backend/src/main/resources/application.properties
- F-0019  backend/src/main/resources/application.properties
- F-0023  backend/src/main/java/com/serviceforge/controller/PartsController.java
- F-0024  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0025  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0026  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0027  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0029  backend/src/main/java/com/serviceforge/controller/ApiExceptionHandler.java
- F-0053  backend/src/main/java/com/serviceforge/controller/PartsController.java
- F-0054  backend/src/main/java/com/serviceforge/controller/PartsController.java
- F-0056  backend/src/main/java/com/serviceforge/controller/PartsController.java
- F-0058  backend/src/main/java/com/serviceforge/controller/ApiExceptionHandler.java
- F-0059  backend/src/main/java/com/serviceforge/controller/ApiExceptionHandler.java
- F-0062  sdlc-docs/knowledge/development/api-error-contract.md
- F-0067  sdlc-docs/knowledge/development/stack-conventions.md
- F-0068  sdlc-docs/knowledge/development/stack-conventions.md
- F-0069  sdlc-docs/knowledge/development/data-model-conventions.md
- F-0070  sdlc-docs/knowledge/development/api-error-contract.md
- F-0071  backend/src/main/java/com/serviceforge/controller/ApiExceptionHandler.java
- F-0077  backend/src/main/java/com/serviceforge/exception
- F-0079  backend/src/test/java/com/serviceforge/controller/ApiExceptionHandlerNotFoundConflictTest.java
- F-0087  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0088  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0089  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0090  backend/src/main/resources/application.properties
- F-0092  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0093  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0094  backend/src/main/java/com/serviceforge/model/Technician.java
- F-0096  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0097  backend/src/main/java/com/serviceforge/model/ReservationResult.java
- F-0099  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0105  backend/src/main/java/com/serviceforge/data
- F-0108  backend/src/main/java/com/serviceforge/exception
- F-0119  backend/src/main/java/com/serviceforge/controller/PartsController.java
- F-0121  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0122  backend/src/main/java/com/serviceforge/controller/ApiExceptionHandler.java
- F-0125  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0135  sdlc-docs/knowledge/development/stack-conventions.md
- F-0136  sdlc-docs/knowledge/development/stack-conventions.md
- F-0137  sdlc-docs/knowledge/development/stack-conventions.md
- F-0138  sdlc-docs/knowledge/development/stack-conventions.md
- F-0139  sdlc-docs/knowledge/development/stack-conventions.md
- F-0140  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0141  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0148  sdlc-docs/knowledge/development/stack-conventions.md
- F-0149  backend/src/test/java/com/serviceforge/controller/BookingOverlapRegressionTest.java
- F-0154  backend/src/test/java/com/serviceforge/service/PartsReservationServiceTest.java
- F-0167  ai-sdlc/config/security-baseline.md
- F-0169  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0170  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0174  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0177  backend/src/main/resources/application.properties
- F-0190  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0193  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0195  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0200  ai-sdlc/config/security-baseline.md
- F-0203  backend/src/main/java/com/serviceforge/data/MockDataStore.java
- F-0216  backend/src/main/java/com/serviceforge/ServiceForgeApplication.java
- F-0218  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0219  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0220  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0222  sdlc-docs/knowledge/discovery/validation-commands.json
- F-0231  e2e
- F-0232  e2e/package.json

## Facts about the whole repository (2), review if the architecture or build changed
F-0006, F-0134

## Added files with no fact (0)
