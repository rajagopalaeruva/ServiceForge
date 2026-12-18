<!-- discovery: discovery-001 -->
# Security baseline (as found)

Commit read: 9d20279710f09c16a78b1683868b22a0dee4685f (product code identical to 08c07df). Facts are cited as [F-nnnn]. This document compares the code with the project's own baseline, `ai-sdlc/config/security-baseline.md`. That baseline is a draft that the owner has not adopted [F-0167]. Nothing was run, and no scanner was used.

## Security-relevant settings

| Setting | Value | Fact |
|---|---|---|
| Port | 8080 | [F-0018] |
| CORS | `/api/**`, one origin `http://localhost:4200`, no wildcard, no credentials flag | [F-0169], [F-0017] |
| CORS methods | GET, POST, PUT, DELETE, OPTIONS (no PUT or DELETE endpoint exists) | [F-0170] |
| Authentication, authorization | none found | [F-0114], [F-0171] |
| TLS | none configured; frontend API address is `http://` | [F-0177] |
| Datasource, persistence | none | [F-0090], [F-0028] |
| Secrets in the files read | none in `application.properties` (three property lines) | [F-0090], [F-0168] |
| Logging, actuator | no setting, no actuator; logging in code not searched | [F-0129] |

## Baseline invariants against the code

| # | Invariant (short) | Status | Finding | Facts |
|---|---|---|---|---|
| 1 | No secrets in the repo | Unknown | None in the files read. Rest of the repository and history: no secret scan was run for this stage. Context: the framework has a push check that the baseline names; whether it is enabled or what it found is Unknown, and it is outside the product code. | [F-0168], [F-0200], [F-0201] |
| 2 | No personal or local details | Unknown | Not checked repo-wide. Javadoc cites `pipeline/` paths, which are not personal. Same push-check context as row 1. | [F-0071], [F-0168], [F-0200], [F-0201] |
| 3 | Validate input at the boundary | Partly met | Both POST bodies are `@Valid` with bean validation; `quantity` is read strictly. No upper bound on `customerName` length or the number of reservation lines. Path variables were not checked for this row. | [F-0074], [F-0075], [F-0173] |
| 4 | Errors leak no internals | Met for the messages read; Unknown for unhandled failures | Javadoc says exception messages name ids or rules only [F-0077]. The booking-path messages read name ids, fields and a technician name, and hold no class, path or stack text [F-0199]. `JobController` passes the message of any `IllegalArgumentException` to the client [F-0191]. The body for unhandled failures (405, 415, unknown route, two unmapped exceptions) is Unknown. | [F-0077], [F-0199], [F-0191], [F-0102], [F-0132] |
| 5 | Access control is explicit | Not met as far as the code shows | No authentication or authorization stands in front of the two data-changing endpoints. The baseline accepts this until a spec says so; whether the specs say so is Unknown. | [F-0171], [F-0172] |
| 6 | CORS is narrow | Met, with a wider method list than the API uses | One explicit origin, no wildcard, no credentials. The method list includes PUT and DELETE, which no endpoint uses. The origin is fixed in code. | [F-0169], [F-0170], [F-0195] |
| 7 | No injection paths | Met as far as read; not searched | The backend main code has eight REST endpoints in four controllers and one other entry point, the startup seed [F-0215]. No query, shell command or file path built from input was seen in the code read [F-0124]; the PATCH endpoint accepts only the text COMPLETED or CANCELLED [F-0206]. File I/O calls were not searched. | [F-0124], [F-0215], [F-0206] |
| 8 | Frontend output is encoded | Met as far as read | The four HTML files use interpolation and bindings only, and none of the 11 frontend `.ts` files uses `bypassSecurityTrust`, `eval`, `document.write` or `innerHTML`. | [F-0175], [F-0205] |
| 9 | Logs hold no sensitive data | Unknown | Logging in code was not searched. | [F-0129] |
| 10 | Dependencies are deliberate | Partly met | Three backend and 15 frontend dependencies [F-0009], [F-0010]. Two Angular packages appear unused. No scanning is configured. | [F-0185], [F-0186], [F-0179] |
| 11 | No database or external service | Met | No datasource or external call found. | [F-0028], [F-0123] |

## What the data exposes

Job records hold a free-text `customerName` [F-0074]. It is stored in memory, returned unfiltered by the jobs endpoints [F-0051], and travels over plain HTTP [F-0177]. All data resets on restart [F-0024].

## Unknowns

- Secrets and personal details across the repository and history [F-0168]. The framework's push check is context only: whether it is enabled, and what it covers and found, is Unknown [F-0200], [F-0201].
- Who may call the data-changing endpoints, per the specs [F-0172].
- Logging content [F-0129] and the response body for unhandled failures [F-0102].
- Dependency vulnerabilities, see [dependency-risks.md](dependency-risks.md) [F-0178].
