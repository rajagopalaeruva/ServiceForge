# Bug analysis reference tables

## Severity and priority are different

**Severity** = impact if it happens. **Priority** = how soon to fix. Record both, with a one-line reason each.

| Severity | Meaning in this repo |
|---|---|
| S1 Critical | Data corrupted or wrong result silently accepted that breaks a core invariant; no workaround |
| S2 Major | Core requirement violated; workaround exists, or the wrong result is visible |
| S3 Minor | Non-core behaviour wrong, error shape or message wrong, cosmetic with function intact |
| S4 Trivial | Wording, formatting, code-comment issues |

| Priority | Meaning |
|---|---|
| P1 | Fix before any dependent feature is built or released |
| P2 | Fix in the current milestone |
| P3 | Schedule when convenient |
| P4 | Backlog; may be deferred |

## Status model

`New → Triaged → Reproduced → Analysed → Fix Proposed → Approved → Regression Reproduced → Implemented → Verified → Closed`

Side states, each with a mandatory reason: `Routed to BA`, `Cannot Reproduce`, `Duplicate`, `Rejected`, `Deferred`, `Reopened`. Add a dated row to the record's status history on every change (who, when, why). `Verified → Reopened` if the defect recurs.

## Metrics to record on close

Time from report to triage; reproducible (Y/N); phase introduced vs detected; number of reopens; regression tests added; whether a rule or decision was added.

## Worked example (shape only; see `pipeline/bugs/bug-003-validation-error-contract.md` for a real record)

Evidence labelled by how it was obtained:

```
| E-1 | Executed | `POST /api/jobs` with `{"customerName": ""}` on port 8089 | Expected 400 + `ApiError.message`; actual 400 with Spring default body (no `message`) |
| E-2 | Inspected | `JobController.create` has no `@ExceptionHandler` | Likely cause: no central handler |
```

Symptom vs cause:

```
Symptom: a blank customer name returns Spring's default error body.
Cause (Confirmed by E-1, E-2): no handler maps MethodArgumentNotValidException to ApiError.
Violated: FR-n / rule api-error-contract.md. Phase introduced: Code. Detected: Test. Escaped because: no test for the error body.
```

Two fix options, each with risk, effort (S/M/L), rollback and what it does not fix; recommend the smallest that removes the root cause.
