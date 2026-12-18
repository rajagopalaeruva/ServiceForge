<!-- discovery: discovery-003 -->
# Security baseline (as found)

Refresh of baseline v2 for workflow discovery-003, branch final/discovery-003. Code was read at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894; the validation commands ran at f584974dbd5f85eb0350369f5aecba803e41c682 [F-0343]. Facts are cited as [F-nnnn]. The document compares the code with the project's own baseline, `ai-sdlc/config/security-baseline.md`, whose header still says it is a draft that the owner has not adopted [F-0167]. Nothing was run for security purposes and no scanner was used. The earlier version described Angular, Java 17 and Spring Boot 3.2.5; none of that applies now [F-0237], [F-0241].

## Security-relevant settings

| Setting | Value | Fact |
|---|---|---|
| Stack | Java 21, Spring Boot 4.0.10; React 19 with Vite | [F-0009], [F-0237], [F-0241] |
| Port | 8080 | [F-0018] |
| CORS | `/api/**`, one origin `http://localhost:4200`, no wildcard, no credentials flag | [F-0017] |
| CORS methods | GET, POST, PUT, DELETE, OPTIONS. No PUT or DELETE endpoint exists; the one PATCH endpoint is not in the list | [F-0017], [F-0215], [F-0216] |
| CORS property | `serviceforge.cors.allowed-origin` is defined and not read; its comment still says "Angular dev server" | [F-0044], [F-0337] |
| Authentication, authorization | none found on any of the eight endpoints | [F-0292], [F-0215] |
| TLS | none configured; the frontend default API address and the e2e override are `http://` | [F-0267] |
| Datasource, persistence | none | [F-0235], [F-0024] |
| Secrets in `application.properties` | none; three settings (name, port, CORS origin) | [F-0018], [F-0019] |
| Logging | no logging statement in backend main code; no logging property; framework defaults not shown | [F-0340] |
| Dependency scanning | none configured | [F-0268] |

## Baseline invariants against the code

| # | Invariant (short) | Status | Finding | Facts |
|---|---|---|---|---|
| 1 | No secrets in the repo | Unknown | None in `application.properties`. No repository-wide or history scan was run for this stage. The repository has `.githooks/pre-push`, which belongs to the framework; whether it is enabled or what it found is Unknown | [F-0018], [F-0168], [F-0200], [F-0201], [F-0336] |
| 2 | No personal or local details | Unknown | Not checked repository-wide. The main Javadoc cites `pipeline/` paths, which are dead references, not personal paths | [F-0168], [F-0311] |
| 3 | Validate input at the boundary | Partly met | Both POST bodies use `@Valid` and bean validation; quantity is read strictly; the status text is checked by hand. No upper bound on `customerName` length or on the number of reservation lines (no `@Size` in backend main code). The PATCH body is `@RequestBody` without `@Valid` and is checked in `parseTarget` | [F-0074], [F-0075], [F-0173], [F-0312], [F-0322] |
| 4 | Errors leak no internals | Met for the messages read; Unknown for unhandled failures | The handler messages are fixed texts or name a field or id. `ApiExceptionHandler` still has six handlers; 405, 415, unknown routes and two unmapped exceptions have no handler, and their response body is Unknown. `JobController` passes the message of any `IllegalArgumentException` to the client as a 404 | [F-0058], [F-0059], [F-0132], [F-0102], [F-0191], [F-0199] |
| 5 | Access control is explicit | Not met as far as the code shows | Three data-changing endpoints (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`) can be called by any client that reaches the port. The CORS mapping limits browsers only. Whether the specs state who may call them is Unknown | [F-0293], [F-0292], [F-0172] |
| 6 | CORS is narrow | Met, with a method list that does not match the API | One explicit origin, no wildcard, no credentials. PUT and DELETE are allowed and unused; PATCH is used and not allowed. The origin is fixed in code. No backend test or e2e file mentions CORS | [F-0017], [F-0216], [F-0265], [F-0227] |
| 7 | No injection paths | Met as far as read; not exhaustively searched | No query, shell command or file path built from input was seen. No file API, scheduler or external client was found by text search. The status endpoint accepts only the text COMPLETED or CANCELLED | [F-0294], [F-0295], [F-0312] |
| 8 | Frontend output is encoded | Met as far as read | A text search of `frontend/src` finds no `dangerouslySetInnerHTML`, `innerHTML`, `eval(`, `document.write` or `outerHTML` | [F-0266] |
| 9 | Logs hold no sensitive data | No logging seen in backend main code; frontend and framework default logging Unknown | Backend main code has no logging statement of its own. What Spring Boot logs by default is not shown by the repository | [F-0340] |
| 10 | Dependencies are deliberate | Partly met | Four backend dependencies and two frontend runtime packages, ten frontend dev packages, one e2e dev package, all declared with ranges or managed by the parent. No scanning is configured and no vulnerability scan was run | [F-0235], [F-0241], [F-0275], [F-0268], [F-0178] |
| 11 | No database or external service | Met | No datasource, persistence dependency or external client found | [F-0235], [F-0295] |

## What the data exposes

Job records hold a free-text `customerName` [F-0074]. It is stored in memory, returned unfiltered by the jobs endpoints [F-0309], and travels over plain HTTP [F-0267]. All data resets on restart [F-0024].

## Unknowns

- Secrets and personal details across the repository and history [F-0168]. Whether the push check is enabled, and what it covers and found [F-0200], [F-0201].
- Who may call the data-changing endpoints, per the specs [F-0172].
- What a browser receives for a CORS preflight of the PATCH endpoint [F-0229].
- The response body for 405, 415, unknown routes and unmapped exceptions [F-0102]; what `WrongContentTypeIsKnownGapTest` and 26 other test files assert [F-0290].
- Logging content at run time, and the JSON text of date-time fields [F-0324].
- Dependency vulnerabilities and installed versions [F-0178], [F-0183]; see [dependency-risks.md](dependency-risks.md).
