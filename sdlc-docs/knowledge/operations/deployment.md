<!-- discovery: discovery-003 -->
# Deployment

Repository ServiceForge, branch final/discovery-003, commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Facts are cited as [F-nnnn]. This replaces the earlier version, which described the Angular dev server.

## What exists

No container, pipeline or infrastructure definition was found: no Dockerfile, compose file, `.tf` file or `.github/workflows` folder [F-0336]. The only automation file seen is `.githooks/pre-push`, which belongs to the AI SDLC framework [F-0336]. Kubernetes, Helm and Jenkinsfile names were not searched [F-0336]. How the application is packaged, hosted or released is Unknown [F-0043], [F-0165]. The only documented way to run it is on a developer's machine, as two processes: the backend on port 8080 (`mvn spring-boot:run`) and the Vite dev server on port 4200 (`npm run dev`) [F-0233], [F-0263].

## What can be derived

| Item | Finding | Source |
|---|---|---|
| Backend artifact | `mvn package` is expected to give an executable jar `serviceforge-backend-0.1.0.jar`; no packaging command is documented. The e2e config launches that path with `java -jar` | [F-0278], [F-0273] |
| Frontend artifact | `npm run build` ran (exit 0) and wrote static files; how they would be served is Unknown | [F-0331], [F-0165] |
| Frontend configuration | The API address is `http://localhost:8080/api` unless `VITE_API_BASE_URL` is set | [F-0246] |
| CORS | The backend allows only the origin `http://localhost:4200`, written in code; serving the frontend from another origin needs a Java edit | [F-0265] |
| State | The backend has no database; its data is in memory in `MockDataStore` | [F-0235] |
| Transport | No TLS is configured | [F-0267] |

## Unknown

- Hosting, environments, per-environment configuration and release process [F-0165].
- CI: no definition found [F-0336]; whether one exists outside the repository is Unknown [F-0043].
- Monitoring, health checks, backup and recovery: no file read shows them, so nothing is written about them.
- JDK, Maven and Node versions a deployment would need [F-0271].
