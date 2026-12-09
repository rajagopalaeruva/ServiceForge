# Stack conventions — ServiceForge
Project rules read by the framework's `build-code-skill` and `test-verification-skill` before building or testing. Moved from `build-code-skill` and `test-verification-skill` in stage S3b (ADR-012); the text is unchanged except where noted.

## Backend (Java 17 + Spring Boot 3)
**Package layout — package by layer, not by feature:**
```
com.serviceforge.model        - plain data classes (Technician, Job, JobStatus, ...)
com.serviceforge.data         - in-memory mock data stores
com.serviceforge.service      - business logic
com.serviceforge.controller   - REST endpoints
com.serviceforge.dto          - request/response shapes that aren't raw models
```
**Dependency injection:** constructor injection only. No `@Autowired` on fields.
**REST conventions:**
- Every endpoint returns `ResponseEntity<T>`.
- Not-found → `404` with an `ApiError` body (`{ "message": "..." }`).
- Bad input → `400` with an `ApiError` body.
- Successful creation → `201` with the created resource.
**Error handling:** 400 for bean-validation failures, unreadable or malformed bodies and wrong-typed path values is produced centrally by `ApiExceptionHandler` (`controller` package, from BUG-003). Do not add per-controller copies and never return Spring's default error body. For new 404 and 409 outcomes, use their own exception types mapped centrally, not `IllegalArgumentException` or `IllegalStateException` ([ADR-004](../architecture/decisions/ADR-004-map-errors-to-apierror-in-one-place.md), rule [`api-error-contract.md`](api-error-contract.md)). Messages never contain class names, stack traces or rejected values.
**Mock data, not a database:** there is no JDBC/JPA dependency in this repo, and none should be added without a recorded decision in `sdlc-docs/state/workflows/`. All state lives in `MockDataStore`, seeded at startup, in-memory only (state resets on restart — this is expected and fine for this repo's purpose). Its collections are not thread-safe: state that concurrent requests change must be reached only through one component that guards it (see ADR-001 for Feature 2).

## Frontend (Angular)
**Structure:** one component per screen area under `src/app/`; a `services/` folder for anything that talks to the backend; a `models/` folder for TypeScript interfaces mirroring the backend DTOs.
**Rule:** components render and delegate. No `HttpClient` calls inside a component — always go through a service.
**HTTP base URL:** read from `environment.apiBaseUrl`, never hardcoded in a component or service body.

## Build and test commands
| Task | Command (from `backend/`) |
|---|---|
| Run all backend tests | `mvn -B test` |
| Run one test class | `mvn -B test "-Dtest=ClassName"` |
| Start the backend | `mvn -q spring-boot:run` (port 8080) |
| Start on another port | `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=8089"` |
Backend tests live under `backend/src/test/java/com/serviceforge/<layer>/`. Do not run `mvn clean` while a dev server is running from `backend/target/classes`; use plain `mvn -B test` unless a clean build is needed, and say so when you do. Feature 1 tests must stay unchanged and passing.

## Testing the frontend
There is currently no test runner or spec file in `frontend/` (`package.json` has only `start` and `build`). Adding one is a new dependency and needs a recorded decision first. Until then, UI criteria cannot be automated: report them as **not verified, with the reason**, list them in the report, and do not invent a pass.

## Live checks against the running application
1. Never use port 8080: it may be someone's own server. Pick a free port and start with `mvn -q spring-boot:run "-Dspring-boot.run.arguments=--server.port=<port>"` from `backend/`.
2. Wait until `GET /api/technicians` answers, send the requests, then stop the process you started. Confirm the port is closed.

## Domain rules
Domain invariants are in the other files of this folder: `booking-conflicts.md` (any change to scheduling or booking) and `api-error-contract.md` (error bodies and status codes).
