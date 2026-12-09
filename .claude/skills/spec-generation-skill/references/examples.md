# Worked examples (illustrative; row shapes follow `sdlc-docs/state/workflows/feature-002/spec.md`, AC-5 is quoted from it)

Row formats the lint script (`scripts/lint_spec.py`) expects: the first cell is the ID, and an AC row names the FRs it verifies.

## FR and AC

Bad (vague, two obligations, no AC):

```
| FR-9 | The system shall quickly handle reservations and support stock alerts. | US-2 | Must | Confirmed |
```

Good (one obligation, verifiable):

```
| FR-7 | The system shall reject a reservation whose aggregated quantity for any part exceeds that part's available quantity, with HTTP 409 and an `ApiError`, leaving all stock unchanged. | US-2 | Must | Confirmed |
| AC-5 | **Given** part 4 with 3 available, **when** a request has two lines for part 4 with quantities 2 and 2 (aggregate 4), **then** it is rejected with HTTP 409 and `ApiError`, and part 4 still shows 3. | FR-6, FR-7, FR-11 | Must |
```

## Edge case with fixed error precedence

```
| EC-9 | Unknown job and invalid quantity in one request | HTTP 400 (validation precedes lookup) | AC-14 |
```

## Open question with a default (never guess silently)

```
| Q-2 | Should a reservation be releasable? | No; out of scope (D-1) | Human | Open |
```

## Dependency row

```
| DEP-1 | `sdlc-docs/state/workflows/feature-001/decisions.md`, *buffered interval detection* | A booked job occupies `[start, end + 45 min)` | Must not change the 45-minute buffer |
```

## Check before handing over

```
python .claude/skills/spec-generation-skill/scripts/lint_spec.py sdlc-docs/state/workflows/feature-NNN/spec.md
```

Exit 1 means an error (duplicate ID, FR with no AC, AC naming no or an unknown FR). Warnings are banned wording; fix or quantify them.
