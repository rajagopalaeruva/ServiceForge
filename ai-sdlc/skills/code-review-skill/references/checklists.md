# Code review checklists A–C

## Checklist A: security (industry standard)

Based on OWASP Top 10 and ASVS.

- Access control: endpoints that change or expose data state who may call them. No client-trusted roles or IDs.
- Injection: no string-built queries, commands or paths from input.
- Input validation: bodies, path variables and query parameters are validated and bounded (size, range, format).
- Error handling: no stack traces, class names or internals in responses or logs.
- Secrets and config: no API key, token, password, private key or connection string in the diff, in code, config, `.env`, test fixtures, docs or `tools/`. Nothing sensitive in logs, no debug flags on.
- CORS and headers: origins listed, no `*` with credentials.
- Deserialization and mass assignment: request DTOs expose only intended fields.
- Frontend: no `innerHTML`, `bypassSecurityTrust*`, `eval`, or tokens in local storage without a recorded reason.
- Dependencies: new or changed dependencies are named, current and maintained.
- Resource abuse: unbounded lists, loops or payloads on public endpoints.

## Checklist B: quality (industry standard)

- Correctness: edge cases, null handling, off-by-one, date and time zone handling, concurrency on shared in-memory state.
- Java/Spring: constructor injection, no field injection, thin controllers, no business logic in controllers, immutability where practical, resources closed.
- Angular: components render and delegate, subscriptions cleaned up (async pipe or takeUntil), typed models, no `any` without reason.
- Tests: new behavior has tests that assert the status and body for each outcome, including rejections.
- Maintainability: small functions, clear names, no dead code, no commented-out blocks, no duplicated logic.
- Consistency: names, DTO shapes, endpoint paths, error messages and component structure read like the existing project code. Compare with a neighbouring class or component, not with general taste.

## Checklist C: team-specific

Read these files and check the diff against them:

- `AGENTS.md`, "Coding conventions": package-by-layer (`model`, `data`, `service`, `controller`, `dto`); `ResponseEntity<T>` returns; 400 with `ApiError` for validation; 404 with `ApiError` for not-found; Angular HTTP calls only in `services/`; no database or external service without a decision in `sdlc-docs/state/workflows/`.
- `sdlc-docs/knowledge/development/api-error-contract.md`: shared `ApiExceptionHandler`, no controller-local copies of 400 mapping, new 404 and 409 use their own exception types, messages free of internals.
- The domain rules in `sdlc-docs/knowledge/development/` (one file per rule): any change to the area a rule covers.
- `ai-sdlc/config/security-baseline.md`: the team security invariants.
- Any other file in `sdlc-docs/knowledge/development/`: list the folder each time and read the ones the diff touches. Check each rule against how the code is actually written, not against its intent or the commit message.
- `sdlc-docs/knowledge/architecture/decisions/_index.md`: open the ADRs that touch the changed area and check the change does not contradict an accepted one.

## Example findings

```
| 1 | Blocker | src/.../ReservationController.java:42 | Hard-coded token "sk-l****" in a request header constant. | Remove it, read from config, and rotate the token. |
| 2 | Major | src/.../ReservationController.java:57 | Catches IllegalStateException and returns 400 with its message, which can carry internals; violates api-error-contract.md. | Throw a dedicated 409 exception mapped in ApiExceptionHandler. |
| 3 | Minor | web/src/app/stock/stock.component.ts:31 | Subscription not cleaned up. | Use the async pipe or takeUntil. |
```

Example AC row (Checklist D) that is a fake pass:

```
| AC-20 (UI shows the error message) | stock.component.ts:88 | Partial | Message is only console.error'd; no element renders it. |
```
