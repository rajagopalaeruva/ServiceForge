# BUG-005 — CORS configuration omits PATCH, so a browser cannot call PATCH /api/jobs/{jobId}/status

| Field | Value |
|---|---|
| **Status** | Deferred (side state; owner decision 2026-12-14, see section 10). Nothing is fixed now |
| **Type** | Change request (reclassified from "Defect (latent)" by the owner on 2026-12-14, see section 10). The omission was a recorded, deliberate deferral (ADR-017 D-3/DR-7; Feature 3 spec G-3) |
| **Severity / reason** | S3 Minor, latent. No frontend code calls the endpoint (F-0214), so nothing visible fails today. It becomes S2 for the first frontend feature that calls the PATCH, because that call would fail in the browser with no workaround except a proxy |
| **Priority / reason** | P3. Must be fixed before the frontend feature that completes or cancels a job (Feature 3 spec D-3). Nothing depends on it before then |
| **Affected feature** | [Feature 3](../feature-003/spec.md) (the PATCH endpoint) and the CORS configuration from Feature 1 |
| **Violated requirement** | None as a numbered requirement. Nearest rule: [ADR-017](../../../knowledge/architecture/decisions/ADR-017-validate-the-status-body-by-hand-before-the-service.md) Consequences, follow-up D-3 ("the later frontend feature must add `PATCH` to the CORS configuration deliberately"). Feature 3 spec G-3 puts the frontend out of scope |
| **Reported by / date** | Rajagopal Aeruva (owner), 2026-12-14, routed from discovery finding F-0216. Record written by the bug agent on the owner's instruction |
| **Found in** | Commit `79d4ec08c53aad517333c698db7573699118e639`, branch `demo/discovery-rescan`. `backend/` and `frontend/` have no uncommitted changes (`git status --short backend frontend` printed nothing) |
| **Implementation approval** | Not approved for implementation. The owner chose option B (defer into the frontend feature); no fix is authorised now |
| **Related records** | Discovery: F-0216, F-0214, F-0217, review item RV-6 (`discovery-002/reviews/architecture-runtime.md`, not edited). [BUG-004](../bug-004/bug.md) (same endpoint, unrelated defect). ADR-017 DR-7 (the design review that first noted this) |

## 1. Summary

The backend CORS mapping for `/api/**` lists GET, POST, PUT, DELETE and OPTIONS but not PATCH. `PATCH /api/jobs/{jobId}/status` exists. A browser page served from `http://localhost:4200` that calls it would be blocked by the browser's CORS check. No page calls it today.

## 2. Expected and actual behaviour

- **Expected:** every method that an `/api/**` endpoint serves is allowed for the one permitted origin, so the Angular app can call it once a screen exists. No numbered requirement says this. The purpose is stated in `application.properties` line 4 ("CORS for the local Angular dev server") and ADR-017 follow-up D-3.
- **Actual:** `ServiceForgeApplication.addCorsMappings` allows `"GET", "POST", "PUT", "DELETE", "OPTIONS"` only.
- **Classification note (intake):** Feature 3 was approved with "no frontend change" (G-3), and the design review recorded the omission as a follow-up for the frontend feature (ADR-017 D-3, DR-7 Closed). So the omission was known and accepted when Feature 3 was built. It is a defect only in the sense that the shipped API cannot be used from the shipped frontend origin. If the owner reads the ADR follow-up as the governing decision, this record is better closed as `Deferred` and the fix done inside the frontend feature. No guessing: the owner decides (section 8).

## 3. Reproduction and evidence

Reproduction by reading code only. No server was started, no command was run against the application, and port 8080 was not used. Nothing to clean up.

| # | Label | Evidence | Result |
|---|---|---|---|
| E-1 | Inspected | `backend/src/main/java/com/serviceforge/ServiceForgeApplication.java` lines 19 to 24: `registry.addMapping("/api/**").allowedOrigins("http://localhost:4200").allowedMethods("GET", "POST", "PUT", "DELETE", "OPTIONS");` | PATCH is not in the list |
| E-2 | Inspected | `backend/src/main/java/com/serviceforge/controller/JobStatusController.java` line 28: `@PatchMapping("/api/jobs/{jobId}/status")` | The endpoint is under `/api/**`, so the mapping in E-1 applies to it |
| E-3 | Inspected | Search of `backend/` (`*.java`, `*.properties`, `*.yml`) for `CrossOrigin`, `allowedMethods`, `cors`, `PatchMapping` | The only CORS configuration is E-1. No `@CrossOrigin`, no `CorsConfiguration` bean, no filter, no second mapping that could allow PATCH. `serviceforge.cors.allowed-origin` in `application.properties` is not read by this class |
| E-4 | Inspected | Frontend search recorded as F-0214 and F-0217 (not re-run here) | No frontend source calls the PATCH endpoint |

**Not reproduced.** What the browser actually receives is not observed. Expected outcome, from knowledge of Spring MVC and not verified here: a preflight `OPTIONS` with `Origin: http://localhost:4200` and `Access-Control-Request-Method: PATCH` is rejected (HTTP 403, no `Access-Control-Allow-Methods` containing PATCH), and the browser then does not send the PATCH. Any PATCH with a JSON body from the browser needs a preflight, because PATCH is not a CORS-safelisted method.

## 4. Root cause analysis

- **Symptom:** a browser at the Angular origin could not complete `PATCH /api/jobs/{jobId}/status`. Not visible today.
- **Why chain:**
  1. Why would the call fail? The browser's preflight is refused because PATCH is not an allowed method for the origin.
  2. Why is PATCH not allowed? `ServiceForgeApplication.addCorsMappings` hard-codes the method list without PATCH.
  3. Why is PATCH missing from the list? The list was written for Feature 1 (GET, POST) and Feature 2 and has no PATCH because no endpoint used PATCH then.
  4. Why was it not updated when Feature 3 added `@PatchMapping`? Feature 3 declared CORS "Not changed" (`feature-003/decisions.md` line 19) and the frontend out of scope (G-3). The follow-up was written in ADR-017 but has no owner or check that fails when the frontend feature starts.
  5. Why does nothing catch it? No automated test exercises CORS for any method (see section 6).
- **Root cause:** the CORS method list in `ServiceForgeApplication.addCorsMappings` is a hand-maintained constant that is not tied to the controller mappings, and the one follow-up that would update it is a prose note.
- **Confidence:** Likely (inspection only; the browser outcome is Unknown until a preflight is executed).

## 5. Impact and sweep

- **Blast radius:** one endpoint, `PATCH /api/jobs/{jobId}/status`, and only for browser callers from `http://localhost:4200`. Non-browser callers (curl, tests, the dispatcher MCP server under `tools/`) are not subject to CORS. Dependent work: the future frontend feature for complete and cancel actions (Feature 3 spec D-3), and Feature 2 AC-18 (non-`SCHEDULED` half), which stays unwalked in the UI.
- **Similar-defect sweep:** searched `backend/` for other HTTP methods mapped (`@PatchMapping`, `@PutMapping`, `@DeleteMapping`) against the CORS list. `PatchMapping` appears once in application code (`JobStatusController`) and once in a test probe (`Adr017JacksonPremiseTest` line 51, not an application endpoint). No other mapped method is missing from the list. PUT and DELETE are allowed in the list; this record does not check whether any endpoint uses them.
- **Data impact:** none. State is in-memory and no request is sent when the preflight is refused.
- **Security / safety impact:** none identified from the omission. The effect of adding PATCH is to allow a state-changing method from `http://localhost:4200`. The API has no authentication (Feature 3 D-2), so the browser check is the only origin barrier for browser callers. Keep the origin list and method list narrow (ADR-017 cites security baseline rule 6).

## 6. Escape analysis

- **Phase introduced:** Code (Feature 3), when a PATCH endpoint was added without revisiting the Feature 1 CORS list. Design noted it (ADR-017 DR-7), so it was not an unknown.
- **Phase detected:** Design review (DR-7), then again in discovery-002 (F-0216, RV-6).
- **Why it escaped:** it was deliberately deferred to a later frontend feature, with the follow-up held only as prose in an ADR. No test covers CORS: the Feature 3 tests drive the controller over HTTP without checking cross-origin headers, and a standalone MockMvc setup does not load `addCorsMappings` anyway.

## 7. Findings

| F-n | Statement | Evidence | Confidence | Severity |
|---|---|---|---|---|
| F-1 | PATCH is missing from the CORS allowed methods for `/api/**` | E-1, E-2, E-3 | Likely | S3 latent |
| F-2 | The omission was a known, recorded follow-up (ADR-017 D-3 and DR-7; Feature 3 G-3) | ADR-017 lines 63 and 133, spec G-3 | Confirmed (document read) | Context, not a defect |
| F-3 | No test covers CORS preflight for any method | Search of `backend/src/test` for `Cors` and `Origin` found nothing | Likely | S3 (test gap) |
| F-4 | Adjacent: `serviceforge.cors.allowed-origin` in `application.properties` is not read; the origin is hard-coded in `ServiceForgeApplication`. Already known as F-0019 and F-0044 | E-3 | Likely | S4. Not folded into this record. Log separately if the owner wants it |

## 8. Fix options and recommendation

| Option | Description | Risk | Effort | Compatibility | Rollback | Does not fix |
|---|---|---|---|---|---|---|
| A. Add PATCH now | Add `"PATCH"` to the `allowedMethods` list in `ServiceForgeApplication.addCorsMappings`. Add a CORS preflight test (below) | Low. Allows one more method from one origin. No other behaviour changes | S | None. Existing GET, POST, PUT, DELETE, OPTIONS unchanged | Revert the one-word change and the test | The hard-coded origin (F-4); the lack of a mechanism that ties CORS to controller mappings |
| B. Defer to the frontend feature (matches ADR-017 D-3) | Set status `Deferred`. The frontend feature for complete and cancel includes option A as a listed task | None now. Risk that the follow-up is missed when the frontend feature is planned | S (record only) | None | Not applicable | The omission stays until then |
| C. Accept, do nothing | Close as `Rejected` or `Deferred` with no linked task | Follow-up depends on someone remembering ADR-017 | None | None | Not applicable | Everything |

**Recommendation: A.** It is the smallest change that removes the root cause, takes one word plus one test, and has no consumer to disturb. Option B is also sound and is what ADR-017 says. Choose B if the owner wants the change kept inside the frontend feature, and in that case the frontend plan must name this record. Not recommended: C.

**In scope (A):** add PATCH to the method list; one CORS preflight test.
**Out of scope:** moving the origin to the `serviceforge.cors.allowed-origin` property (F-4); adding origins or `allowCredentials`; authentication (Feature 3 D-2); any frontend change; releasing parts on cancel (D-1).

**Boundary semantics (for the Tester):**
- Preflight `OPTIONS /api/jobs/1/status` with `Origin: http://localhost:4200` and `Access-Control-Request-Method: PATCH`: after the fix, HTTP 200 and `Access-Control-Allow-Origin: http://localhost:4200`, and `Access-Control-Allow-Methods` includes PATCH. Before the fix, expected 403 (Spring's rejection of a disallowed preflight); the Tester confirms the actual pre-fix status.
- The same preflight with `Origin: http://evil.example` stays rejected (403), before and after.
- The same preflight with `Access-Control-Request-Method: TRACE` (or any method not in the list) stays rejected.
- Preflights for GET, POST, PUT and DELETE keep their current result.
- The PATCH handler's own responses (200, 400, 404, 409 per Feature 3) are unchanged.
- Test setup note: the test must load the application's CORS configuration (for example `@SpringBootTest` with `@AutoConfigureMockMvc`), not a standalone MockMvc. No real server, and never port 8080.

## 9. Acceptance criteria

- **AC-1** Preflight for PATCH from `http://localhost:4200` on `/api/jobs/1/status` is accepted and the allow-methods header includes PATCH.
- **AC-2** Preflight for PATCH from any other origin is rejected.
- **AC-3** Preflight for a method not in the list (for example TRACE) from `http://localhost:4200` is rejected.
- **AC-4** Preflights for GET, POST, PUT and DELETE behave as before.
- **AC-5** All existing backend tests still pass, including the Feature 3 status tests.

## 10. Owner decision

- **Date and decider:** 2026-12-14, Rajagopal Aeruva. Recorded by the assistant (bug agent) on the owner's instruction.
- **Type:** Change request, not a defect. Sections 1 to 9 keep the original defect-style analysis for the record; the "Type" and "Status" fields above supersede the earlier classification.
- **Chosen option:** B, defer the fix into the frontend feature that first calls `PATCH /api/jobs/{jobId}/status` (ADR-017 D-3/DR-7; Feature 3 spec G-3). The recommendation in section 8 (option A) was not taken.
- **What lands with that feature:** adding `"PATCH"` to `ServiceForgeApplication.addCorsMappings` and the CORS preflight test described in section 8 (boundary semantics) and section 9 (AC-1 to AC-5). The frontend feature's spec and plan must name BUG-005 so the follow-up is not missed (the risk noted for option B).
- **Approval state:** not approved for implementation. Nothing is fixed now. Status is not Approved, Implemented or Verified. No application code or test was changed.
- **Open:** the frontend feature does not exist yet. When it is specified, the BA should carry this change into its requirements; the status stays `Deferred` until then.

## 14. Status history

| Date | From | To | By | Reason |
|---|---|---|---|---|
| 2026-12-14 | (none) | New | Bug agent | Owner (Rajagopal Aeruva) approved routing F-0216 to the bug route. Routing approval only, not approval to implement |
| 2026-12-14 | New | Fix Proposed | Bug agent | Triaged and analysed by inspection. Not executed, so not marked Reproduced. Options A to C proposed; owner decision needed |
| 2026-12-14 | Fix Proposed | Deferred | Bug agent, on owner decision (Rajagopal Aeruva, recorded by the assistant on the owner's instruction) | Owner reclassified the record as a Change request and chose option B: defer the CORS PATCH change and its preflight test into the frontend feature that first calls PATCH /api/jobs/{jobId}/status (ADR-017 D-3/DR-7, Feature 3 spec G-3). Not approved for implementation; nothing fixed now |
