<!-- discovery: discovery-002 -->
# Technology stack

Commit `79d4ec08c53aad517333c698db7573699118e639`.

## Backend
| Item | Value | Fact |
|---|---|---|
| Build tool | Maven, `backend/pom.xml` | [F-0009] |
| Language level | Java 17 | [F-0009] |
| Framework | Spring Boot, parent `spring-boot-starter-parent` 3.2.5 | [F-0009] |
| Dependencies | `spring-boot-starter-web`, `spring-boot-starter-validation`, and `spring-boot-starter-test` (test scope) | [F-0009] |
| Persistence | None. Data is held in memory by `MockDataStore` and resets on restart | [F-0024] [F-0028] |
| Port | 8080 | [F-0018] |
| Entry point | `ServiceForgeApplication` (`@SpringBootApplication`) | [F-0016] |
| CORS | `/api/**` allows origin `http://localhost:4200` and GET, POST, PUT, DELETE, OPTIONS; the origin is written in code | [F-0017] |
| Config property | `serviceforge.cors.allowed-origin` is defined in `application.properties` but no main Java file reads it; test files were not searched | [F-0019] [F-0044] |

## Frontend
| Item | Value | Fact |
|---|---|---|
| Package | `serviceforge-frontend`, scripts `start` (`ng serve`) and `build` (`ng build`), no test script | [F-0010] [F-0037] |
| Framework | Angular `^17.3.0`; `package.json` declares 11 runtime and 4 dev dependencies | [F-0010] |
| Other libraries | rxjs ~7.8.0, zone.js ~0.14.4, TypeScript ~5.4.2 | [F-0037] |
| Bootstrapping | NgModule style: `bootstrapModule(AppModule)` | [F-0030] |
| Modules used | `BrowserModule`, `HttpClientModule`, `FormsModule` | [F-0031] |
| Routing | `@angular/router` is declared, but `AppModule` does not import a router module and `app.component.html` has no `router-outlet`; other files were not searched | [F-0032] |
| Builder | `@angular-devkit/build-angular:browser`, output `dist/serviceforge-frontend`, default configuration `development` | [F-0036] |
| API base URL | `http://localhost:8080/api` in `environment.ts` (the only environment file) | [F-0033] |
| Node.js version | Unknown: no `engines` field in `package.json`; hidden files not visible in the listing | [F-0045] |

## Testing
* Backend: 25 test files in `controller`, `service`, `model` and `dto` packages [F-0007] [F-0207]. The test starter is the only declared test dependency [F-0009].
* Frontend: 0 test files [F-0008].

## Deployment and CI
Unknown [F-0043].
