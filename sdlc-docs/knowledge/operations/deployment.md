<!-- discovery: discovery-001 -->
# Deployment

Commit read: b640c4983bc7a080f54db18f1e83fb267d0aa1a6. Facts are cited as [F-nnnn].

## What exists

The repository has no deployment definition: no CI pipeline, Dockerfile or compose file [F-0134]. No search for other infrastructure files is recorded, so their absence is not claimed. How the application is packaged, deployed or released is Unknown [F-0043], [F-0165]. The only documented way to run it is on a developer's machine, with two processes: the backend on port 8080 (`mvn spring-boot:run`) and the Angular dev server on port 4200 (`npm start`) [F-0013], [F-0115].

## What can be derived

| Item | Finding | Source |
|---|---|---|
| Backend artifact | A Spring Boot application with a Maven plugin for it. `mvn package` is expected to give an executable jar `serviceforge-backend-0.1.0`; no packaging command is documented and none was run. | [F-0133], [F-0160] |
| Frontend artifact | `ng build` writes static files to `dist/serviceforge-frontend`. How they would be served is Unknown. | [F-0036], [F-0165] |
| Backend configuration | `application.properties` sets only the application name, port 8080 and an unused CORS property. | [F-0018], [F-0019], [F-0044] |
| Frontend configuration | One environment file with the API address `http://localhost:8080/api`; the production build configuration does not replace it. | [F-0033], [F-0161], [F-0162] |
| CORS | The backend allows only `http://localhost:4200`, in code. | [F-0017] |
| State | All data is in the memory of one backend process, seeded at startup, lost on restart and not shared between instances. | [F-0024], [F-0121], [F-0125] |

## Consequences for a deployment

- The pair works only with both parts on one machine, because the API address and the allowed browser origin are both fixed to localhost [F-0127]. Deploying elsewhere needs a code change on both sides: the frontend address [F-0162] and the backend origin, which is written in code while the CORS property in `application.properties` is unused [F-0017], [F-0044].
- Only one backend instance gives consistent data, and the lock in `PartsReservationService` guards threads in one process only [F-0125].
- Every endpoint is open to any caller that can reach the port; there is no authentication [F-0114].
- There is no database to back up or migrate [F-0028], [F-0090].

## Monitoring and recovery

Unknown [F-0129]. The backend has no logging configuration file: its only `.xml` file is `pom.xml` [F-0007], [F-0090]. Logging calls inside classes were not searched. No file read shows monitoring, health checks, backup or recovery. Nothing is written here beyond that.

## Unknown

- Hosting, environments, per-environment configuration and release process [F-0165].
- Tool versions for building [F-0164].
- Runtime behaviour under load [F-0128].
