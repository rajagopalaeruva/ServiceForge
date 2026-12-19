<!-- discovery: discovery-004 -->
# Security baseline (as found)
Commit read: e38fa3757a51ace0d4140bd1720fafbbd1ad818c. Facts are cited as [F-nnnn]. This document compares the code with the project's own baseline, `ai-sdlc/config/security-baseline.md`. That baseline is a draft that the owner has not adopted [F-0167]; its invariant 8 is worded for the earlier frontend framework, so it is read here as "output is encoded". Nothing was run, and no scanner was used.
## Security-relevant settings
| Setting | Value | Fact |
|---|---|---|
| Port | 8080 | [F-0018] |
| CORS | `/api/**`, one origin `http://localhost:4200`, no wildcard, no credentials flag | [F-0169][F-0017] |
| CORS methods | GET, POST, PUT, DELETE, OPTIONS (no PUT or DELETE endpoint exists; PATCH is used by one endpoint and is not listed) | [F-0308][F-0216] |
| Authentication, authorization | none found on any of the eight endpoints | [F-0283][F-0228] |
| TLS | none configured; the default frontend API address is `http://` | [F-0177][F-0246] |
| Datasource, persistence | none | [F-0090][F-0234] |
| Secrets in the working tree | none found by a text search; git history not searched | [F-0328][F-0168] |
| Logging, actuator | no logging call in the main code or the frontend source outside tests, no logging setting, no actuator dependency | [F-0331][F-0129][F-0234] |
## Baseline invariants against the code
| # | Invariant (short) | Status | Finding | Facts |
|---|---|---|---|---|
| 1 | No secrets in the repo | Met in the working tree; Unknown for history | No credential found in the roots. History and the rest of the repository: no secret scan was run. The framework's push check is outside the product code; whether it is enabled or what it found is Unknown. | [F-0328][F-0168][F-0200][F-0201] |
| 2 | No personal or local details | Met in the roots; Unknown elsewhere | No machine path or e-mail address found in the roots. Code comments cite `pipeline/` paths, which are not personal. | [F-0329][F-0292][F-0168] |
| 3 | Validate input at the boundary | Partly met | Both POST bodies are `@Valid` with bean validation; `quantity` is read strictly; `priority` and `status` are checked by hand against fixed texts; a non-numeric path id gives 400. No upper bound on `customerName` length or on the number of reservation lines, and the body for 405 and 415 is Unknown. | [F-0074][F-0075][F-0276][F-0288][F-0029][F-0173] |
| 4 | Errors leak no internals | Met for the messages read; Unknown for unhandled failures | Javadoc says exception messages name ids or rules only [F-0077]. The booking-path messages name ids, fields and a technician name, and hold no class, path or stack text [F-0199]. The priority and status messages name the field and do not echo the value [F-0276][F-0288]. `JobController` passes the message of any `IllegalArgumentException` to the client [F-0191]. The body for unhandled failures (405, 415, unknown route, two unmapped exceptions) is Unknown. | [F-0077][F-0199][F-0276][F-0288][F-0191][F-0302][F-0132] |
| 5 | Access control is explicit | Not met in the code; accepted in the Feature 2 and 3 specs | No authentication or authorization stands in front of the three data-changing endpoints (`POST /api/jobs`, `POST /api/jobs/{jobId}/reservations`, `PATCH /api/jobs/{jobId}/status`). The baseline accepts this until a spec says so; the Feature 2 and Feature 3 specs say there is no login or access control, accepted for the training build. Whether any spec states it for `POST /api/jobs` is Unknown. | [F-0228][F-0283][F-0332][F-0333] |
| 6 | CORS is narrow | Met, with a wider method list than the API uses | One explicit origin, no wildcard, no credentials. The method list includes PUT and DELETE, which no endpoint uses, and omits PATCH. The origin is fixed in code. | [F-0169][F-0308][F-0311] |
| 7 | No injection paths | Met as far as read | The backend main code has eight REST endpoints in four controllers and one other entry point, the startup seed [F-0215]. A text search found no file I/O, HTTP client, scheduler or messaging listener [F-0327][F-0124]. No query, shell command or file path built from input was seen [F-0124]. The PATCH endpoint accepts only the text COMPLETED or CANCELLED [F-0288]. | [F-0124][F-0215][F-0327][F-0288] |
| 8 | Frontend output is encoded | Met as far as read | No React source uses `dangerouslySetInnerHTML`, `innerHTML`, `eval` or `document.write`; values are shown as JSX text. | [F-0264] |
| 9 | Logs hold no sensitive data | Met trivially | The main code contains no logging call, so it logs nothing itself; framework logging was not examined. | [F-0331][F-0129] |
| 10 | Dependencies are deliberate | Unknown | Four backend dependencies and 2 runtime and 10 dev frontend dependencies are declared. Whether each was named with a reason in a change summary is not visible in the repository, no scanning is configured, and whether any is unmaintained is Unknown. | [F-0009][F-0010][F-0265] |
| 11 | No database or external service | Met | No datasource or external call found. | [F-0234][F-0123][F-0327] |
## What the data exposes
Job records hold a free-text `customerName` [F-0074]. It is stored in memory, returned unfiltered by the jobs endpoints [F-0274], and travels over plain HTTP by default [F-0177]. All data resets on restart [F-0024].
## Unknowns
- Secrets and personal details across the git history [F-0168]. The framework's push check is context only [F-0200][F-0201].
- Whether any spec states who may call `POST /api/jobs` [F-0333].
- Framework log content and the response body for unhandled failures [F-0129][F-0302].
- Dependency vulnerabilities, see [dependency-risks.md](dependency-risks.md) [F-0178].
