# User stories — Feature 3, Job status change

Source of truth: `sdlc-docs/state/workflows/feature-003/spec.md` (0.2). The stories below restate US-1 to US-5 from spec section 4 with the same IDs and wording. They add, change or contradict no requirement. The acceptance criteria are in spec section 6; this file lists them by ID only. FR links follow the Story column of spec section 5 where spec sections 5 and 11 agree. For FR-3, FR-11 and FR-13 the spec's own sections differ (see "Open point owned by the spec" below); the stories keep the broader links. Personas: `planning/personas.md`.

Open points in the spec that affect these stories (not resolved here; owned by the spec): RV-16 to RV-20 are open minor review rows on spec 0.2.

**Open point owned by the spec: FR links that differ between spec section 5 and section 11.** This file does not change the spec.

| FR | Spec section 5 (Story column) | Spec section 11 | Links in this file |
|---|---|---|---|
| FR-3 | US-5 only | US-1, US-2, US-5 | US-1, US-2, US-5 |
| FR-11 | US-5 only | US-1, US-2, US-5 | US-2, US-5 |
| FR-13 | US-5 only | lists it under US-1 as well (spec RV-19(a)) | US-5 only |

For FR-3 and FR-11 the broader links are kept because they do no harm. For FR-13 the narrower section 5 link is used. The spec owner should align sections 5 and 11.

## US-1 Mark a scheduled job as completed

As a dispatcher, I want to mark a scheduled job as completed, so that the job record shows the work is done.

| Item | Reference |
|---|---|
| Persona | Dispatcher |
| Priority | Must |
| Requirements | FR-1, FR-2, FR-3 |
| Acceptance criteria (spec section 6) | AC-1, AC-29, AC-30, and AC-15 (other jobs unchanged) |
| Edge cases | EC-10, EC-14 |
| Observable result | `PATCH /api/jobs/{jobId}/status` with `{"status": "COMPLETED"}` on a `SCHEDULED` job returns 200 with the updated job. |

## US-2 Cancel a scheduled job

As a dispatcher, I want to cancel a scheduled job, so that the job record shows the visit will not happen.

| Item | Reference |
|---|---|
| Persona | Dispatcher |
| Priority | Must |
| Requirements | FR-1, FR-2, FR-3, FR-11 |
| Acceptance criteria | AC-2, AC-11, AC-15 |
| Edge cases | EC-11 |
| Observable result | The same call with `{"status": "CANCELLED"}` returns 200 with the updated job. The job's reservations and stock are kept (G-1). |

## US-3 Get a clear error, and no change, when the request is not allowed

As a dispatcher, I want a clear, specific error when the job, the status value or the job's current state does not allow the change, and I want nothing to change when that happens, so that I can correct the request without cleaning up.

| Item | Reference |
|---|---|
| Persona | Dispatcher |
| Priority | Must |
| Requirements | FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-12 |
| Acceptance criteria | 409, job not `SCHEDULED`: AC-3, AC-4, AC-5, AC-17, AC-18. 404, unknown job: AC-6, AC-28. 400, body: AC-9. 400, `status` value: AC-7, AC-8, AC-19 to AC-24. 400, `jobId`: AC-10. Error order: AC-12, AC-25, AC-26. Concurrent requests: AC-14. |
| Edge cases | EC-1 to EC-9 |
| Non-functional | NFR-1 (every 4xx is an `ApiError` with a message that has no class name or stack trace), verified by the AC listed in spec section 8 |
| Observable result | Rejections are 400, 404 or 409 in the order jobId, body, unknown job, current status. The job stays as it was. |

## US-4 Refuse new parts reservations for a job that has left SCHEDULED

As a dispatcher, I want a job that has left `SCHEDULED` to be refused new parts reservations, so that parts are not set aside for a visit that is closed.

| Item | Reference |
|---|---|
| Persona | Dispatcher |
| Priority | Must |
| Requirements | FR-10 |
| Acceptance criteria | AC-13 (after `COMPLETED`), AC-27 (after `CANCELLED`), AC-11 (a reservation made before the change is kept), AC-16 (the existing Feature 2 rejection of a non-`SCHEDULED` job still passes) |
| Edge cases | EC-12 (simultaneous reservation and status change; not tested, known gap G-5) |
| Observable result | `POST /api/jobs/{jobId}/reservations` after the status change returned 200 gets 409 with an `ApiError`. |

## US-5 Closing a job leaves the schedule and the stock untouched

As a dispatcher, I want a status change to leave the job's times, technician, other jobs and parts stock untouched, so that closing a job never disturbs the schedule or the stock.

| Item | Reference |
|---|---|
| Persona | Dispatcher |
| Priority | Must |
| Requirements | FR-3, FR-8, FR-11, FR-13 |
| Acceptance criteria | AC-11, AC-15, AC-16, AC-31 |
| Edge cases | EC-11, EC-12, EC-13 |
| Non-functional | NFR-3 (available plus reserved equals seeded quantity), verified by AC-11 and AC-14 (AC-14 is listed under US-3), NFR-4 (Feature 1 and 2 contracts unchanged) |
| Observable result | Only the `status` of the named job changes. A closed job still blocks its calendar slot for new bookings (known gap G-4, AC-31). |

## Coverage

| Requirement | Story |
|---|---|
| FR-1, FR-2 | US-1, US-2 |
| FR-3 | US-1, US-2, US-5 |
| FR-4 to FR-7, FR-9, FR-12 | US-3 |
| FR-8 | US-3, US-5 |
| FR-10 | US-4 |
| FR-11 | US-2, US-5 |
| FR-13 | US-5 |

Every FR-1 to FR-13 appears in at least one story. Each AC-1 to AC-31 appears under at least one story, with AC-31 under US-5 and AC-12, AC-25, AC-26 under US-3.

Difference to flag: spec section 11 lists FR-13 under US-1, while spec section 5 assigns FR-13 to US-5 only. This file follows section 5 for FR-13. The mismatch is spec review row RV-19(a), open. FR-3 and FR-11 differ as well; see the table under "Open point owned by the spec" at the top.

## Review log

Mode: requirements (user-stories stage). Reviewer: reviewer-agent. Row IDs are local to this file and are not the spec's RV rows.

Checked against: `spec.md` 0.2 (sections 4, 5, 6, 7, 8, 10, 11, 12), `planning/personas.md`, and `ai-sdlc/stages/planning/user-stories.md`. Results:
- Form: US-1 to US-5 are in "As a, I want, so that" form, each with persona, priority, requirements, acceptance criteria and edge cases. Story text, IDs and priorities match spec section 4 word for word. Pass.
- References: every FR-1 to FR-13, AC-1 to AC-31 and EC-1 to EC-14 cited exists. Every FR, AC and EC appears under at least one story. Pass.
- Per-story AC, EC and NFR lists equal spec section 11, except FR-13 and AC-16 under US-1 (see RV-2).
- No requirement added, changed or contradicted. Acceptance criteria are cited by ID only and not restated in a conflicting form. Pass.
- Personas: roles, primary and secondary split, A-3, and the limits G-1 to G-4 match the spec, with the exceptions in RV-4.
- Not checked: spec lint output was not supplied, and no tool was run.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Prerequisite: spec 0.2 status | Question | The task describes spec 0.2 as approved. `spec.md` header shows Status `In Review`, the section 12 sign-off table is blank, and spec rows RV-16 to RV-20 are open. The guide requires requirements analysis to be complete. Confirm that 0.2 is approved, or record the approval in the spec, so the stories rest on an approved baseline. | reviewer-agent (requirements) | Resolution (BA): the human has stated that spec 0.2 is approved. This is the human's statement, recorded here by the BA agent. The spec's own header and sign-off table are not changed by this file; recording the approval there is for the human or the spec owner. | Closed (re-review: handled correctly. The BA recorded the human's statement as hearsay and did not edit the spec. Spec 0.2 header still shows In Review and the section 12 sign-off table is blank, so the human or spec owner must record the approval there. Stories are not approved by this review.) |
| RV-2 | Intro, US-1, US-2 Requirements, Coverage table, "Difference to flag" | Major | The intro says "FR links follow the Story column of spec section 5". They do not. Section 5 gives FR-3 to US-5 only and FR-11 to US-5 only. The stories list FR-3 under US-1, US-2 and US-5, and FR-11 under US-2 and US-5. These match spec section 11 (US-1 and US-2 rows). The closing note says the file "follows section 5" for FR-13 only. A reader cannot tell which spec section governs. Resolve by stating which section each link follows, and ask the spec owner to align sections 5 and 11 (the spec's RV-19(a) names only FR-13). | reviewer-agent (requirements) | Resolution (BA): the header now says links follow section 5 where sections 5 and 11 agree. A table at the top lists FR-3, FR-11 and FR-13 with both spec sections and the links used here, as an open point owned by the spec. Broader links kept. The spec is not changed. | Reopened (re-review: the new table and intro misstate the spec; see RV-7 and RV-8. The FR-3 and FR-13 cells are correct.) |
| RV-3 | US-3, Acceptance criteria | Minor | The group "400, `status` value" includes AC-9, which covers a missing, empty or malformed body. It does not cover a `status` value. Rename the group (for example "400, body or `status`") or move AC-9. | reviewer-agent (requirements) | Resolution (BA): AC-9 moved to its own group "400, body" in US-3. | Closed (re-review: AC-9 is in its own group "400, body". AC-7, AC-8 and AC-19 to AC-24 remain under "400, `status` value". All US-3 ACs equal spec section 11.) |
| RV-4 | personas.md, Dispatcher Role and Technician Goal and Needs | Minor | Dispatcher Role says the user "schedules and closes jobs". Spec section 1 says only that the dispatcher changes the status and reads the error. The Technician Goal ("See an accurate job status") and Needs are inferred. Spec section 1 says only that the technician is the person whose job is closed and does not call the API. The file says it adds no requirement, so mark these lines as derived from FR-3, AC-1 and AC-2, or trim them to the spec wording. | reviewer-agent (requirements) | Resolution (BA): personas.md trimmed to spec wording. "Schedules" removed from the Dispatcher role. The Technician goal and needs are removed ("The spec states none"). The Dispatcher needs now cite US-3 and US-5. | Closed (re-review: personas.md now matches spec sections 1, 2 (A-3), 4 and G-1 to G-4. No inferred technician goal or needs remain.) |
| RV-5 | personas.md, Technician; spec section 4 | Question | The spec names the Technician as a secondary persona, but no story has the Technician as its persona. personas.md says US-1, US-2 and US-5 cover the technician, yet all three are written "As a dispatcher". The guide includes multiple personas in its Execute IF. Confirm that no technician story is intended. A new story would need a spec change first, because stories may not add to spec section 4. | reviewer-agent (requirements) | Resolution (BA): none. This is a question for the human and stays open. personas.md no longer claims that US-1, US-2 and US-5 cover the technician. | Open (question for the human) |
| RV-6 | US-5, Non-functional | Minor | US-5 cites NFR-3, which spec section 11 verifies by AC-11 and AC-14. US-5 lists AC-11 but not AC-14 (AC-14 is under US-3). Add a pointer to AC-14 under the NFR-3 line, or state that NFR-3 is verified under US-3. | reviewer-agent (requirements) | Resolution (BA): US-5 now cites NFR-3 as verified by AC-11 and AC-14, with a note that AC-14 is listed under US-3. | Closed (re-review: US-5 cites NFR-3 as verified by AC-11 and AC-14 and notes AC-14 sits under US-3. This matches spec section 8 and section 11.) |
| RV-7 | Open point table (top of file), row FR-11; intro paragraph | Minor | The table gives spec section 11 for FR-11 as "US-1, US-2, US-5". Spec section 11 lists FR-11 under US-2 and US-5 only (US-1 row: FR-1, FR-2, FR-3, FR-13). Correct the cell. The intro also says "For FR-3, FR-11 and FR-13 ... the stories keep the broader links", but the stories use the narrower section 5 link for FR-13 (as the table and the Coverage note say). Reword the intro so it agrees. | reviewer-agent (requirements, re-review) | | Open |
| RV-8 | US-1 Acceptance criteria; difference notes | Minor | Spec section 11 lists AC-16 under US-1. US-1 here omits it. Neither the difference table (FR links only) nor the Coverage note records this. AC-16 is still covered under US-4 and US-5, so no coverage gap. Add the AC-16 difference to the note, or list AC-16 under US-1. | reviewer-agent (requirements, re-review) | | Open |

Counts (after re-review): Blocker 0, Major 0, Minor 2 open (RV-7, RV-8) plus RV-2 reopened (Minor), Question 1 open (RV-5). RV-1, RV-3, RV-4 and RV-6 are Closed. No finding changes a requirement. The stories have no approval status; this review does not approve them.

Re-review checks (against `spec.md` 0.2 sections 4, 5, 6, 8, 10, 11 and `planning/personas.md`): US-1 to US-5 text and priorities equal section 4. Every FR-1 to FR-13, AC-1 to AC-31 and EC-1 to EC-14 cited exists, and each appears in at least one story. Per-story FR, AC, EC and NFR lists equal section 11 except FR-13 and AC-16 under US-1 (RV-2, RV-8). The Coverage table agrees with the story requirement lists. Difference table cells for FR-3 (section 5: US-5; section 11: US-1, US-2, US-5) and FR-13 (section 5: US-5; section 11: US-1, US-5) are correct; the FR-11 cell is not (RV-7). Intro line on open spec rows (RV-16 to RV-20, minor, open) is accurate. Not checked: lint output was not supplied.
