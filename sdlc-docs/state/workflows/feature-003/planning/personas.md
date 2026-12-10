# Personas — Feature 3, Job status change

Source: `sdlc-docs/state/workflows/feature-003/spec.md` (0.2), sections 1, 2 (A-3), 4 and the limits G-1 to G-4. This file adds no requirement and keeps only what the spec states.

## Dispatcher (primary)

| Aspect | Description |
|---|---|
| Role | Primary persona. Changes the job status and reads the error (spec section 1). Users are internal dispatchers with no login (A-3). |
| Relation to the feature | Calls `PATCH /api/jobs/{jobId}/status`, reads the response and any error. |
| Goal | One controlled way to close a job as completed or cancelled (spec section 1, Goal). |
| Needs (as stated in US-3 and US-5) | A clear, specific error when the job, the status value or the job's current state does not allow the change. Nothing changes when a change is refused. Job times, technician, other jobs and parts stock stay untouched by a change. |
| Stories | US-1, US-2, US-3, US-4, US-5 |
| Limits in this build | No access control (G-2). No frontend action (G-3). A cancelled job keeps its reservations (G-1) and keeps blocking its calendar slot (G-4). |

## Technician (secondary)

| Aspect | Description |
|---|---|
| Role | Secondary persona. The person whose job is closed (spec section 1). |
| Relation to the feature | Does not call the API (spec section 1). |
| Goal and needs | The spec states none. |
| Stories | None. No story in spec section 4 has the technician as its persona. Whether one is wanted is an open question for the human (stories.md, RV-5). |
