# Feature 6 personas (planning)

Source: `spec.md` v0.9 (business context, section 1; US-1 to US-6). Status: Draft for review. No approval is recorded here.

| ID | Persona | Who they are | What they need from Feature 6 | Spec basis |
|---|---|---|---|---|
| P-1 | Dispatcher | A person who opens the Angular calendar, picks a technician and reads that technician's jobs. | Every job of the technician still appears, in the same positions as before, even when the technician has more than one page of jobs. A clear failed-load message when jobs cannot be loaded. | US-4, FR-21, FR-22, FR-25 |
| P-2 | API consumer | Any client of `GET /api/technicians/{id}/jobs`, including the Angular calendar's service code. | A bounded, paged response with totals; predictable, stable ordering; clear `ApiError` 400 and 404 responses that name the offending parameter. | US-1, US-2, US-3, US-6 |
| P-3 | Dispatcher MCP client operator (known affected consumer) | Whoever runs `tools/mcp-server` (`client.py` `technician_jobs`, `all_jobs`) against the backend. | Nothing in this feature. The client reads the bare list and will break after this feature ships (R-5, A-18). The owner put it out of scope. The follow-up is D-5. | DEP-6, R-5, D-5 |
| P-4 | Tester (with the Developer as the one who sets up tests) | The person who writes and runs the tests for this feature. | Seed data that spans 3 pages, existing tests updated only as FR-24 and FR-26 allow, and a working frontend unit-test setup for the calendar specs. | US-5, FR-20, FR-24 to FR-30 |

Notes
- P-3 has no story. A story for it would add a requirement the owner excluded. It is listed so the break stays visible.
- The Developer is not a separate persona. Developer duties appear only under P-4 where the spec assigns the work (FR-24, FR-26, FR-27 to FR-30).
