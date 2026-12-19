<!-- discovery: discovery-004 -->
# Deployment
Commit read: e38fa3757a51ace0d4140bd1720fafbbd1ad818c. Facts are cited as [F-nnnn].
## What exists
The repository has no deployment definition: no CI pipeline, Dockerfile, compose file, Maven wrapper or `.nvmrc` [F-0134]. How the application is packaged, deployed or released is Unknown [F-0043][F-0165]. The only documented way to run it is on a developer's machine, with two processes: the backend on port 8080 (`mvn spring-boot:run`) and the Vite dev server on port 4200 (`npm run dev`) [F-0233][F-0296].
## What can be derived
| Item | Finding | Source |
|---|---|---|
| Backend artifact | A Spring Boot application with a Maven plugin for it. `mvn package` is expected to give an executable jar `serviceforge-backend-0.1.0`; no packaging command is documented and none was run. The e2e config runs that jar. | [F-0236][F-0241][F-0324] |
| Frontend artifact | `vite build` (after `tsc --noEmit`) builds static files; the output folder is not stated in the repository (`project.yaml` excludes `frontend/dist`), and how the files would be served is Unknown. | [F-0259][F-0325][F-0165] |
| Backend configuration | `application.properties` sets only the application name, port 8080 and an unused CORS property. | [F-0018][F-0019][F-0044] |
| Frontend configuration | The API address comes from `VITE_API_BASE_URL` or defaults to `http://localhost:8080/api`; there is no per-environment file, so the address has to be set when the build runs. | [F-0246][F-0263] |
| CORS | The backend allows only `http://localhost:4200`, in code. | [F-0017] |
| State | All data is in the memory of one backend process, seeded at startup, lost on restart and not shared between instances. | [F-0024][F-0121][F-0125] |
## Consequences for a deployment
- The pair works by default only with both parts on one machine, because the default API address and the allowed browser origin are both localhost [F-0262]. Deploying elsewhere needs the frontend address set at build time and a code change for the backend origin, which is written in code while the CORS property in `application.properties` is unused [F-0311][F-0017][F-0044].
- Only one backend instance gives consistent data, and the lock in `PartsReservationService` guards threads in one process only [F-0125].
- Every endpoint is open to any caller that can reach the port; there is no authentication [F-0283].
- There is no database to back up or migrate [F-0234][F-0090].
## Monitoring and recovery
Unknown [F-0129]. The backend has no logging configuration file: its only `.xml` file is `pom.xml` [F-0007][F-0090]. Logging calls inside classes were not searched. No file read shows monitoring, health checks, backup or recovery. Nothing is written here beyond that.
## Unknown
- Hosting, environments, per-environment configuration and release process [F-0165].
- Tool versions for building [F-0304].
- Runtime behaviour under load [F-0128].
