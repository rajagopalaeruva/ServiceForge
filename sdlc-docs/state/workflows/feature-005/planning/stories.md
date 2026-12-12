# Feature 005 — User stories (work order list with filters, sorting and paging)

Stage status: revised for spec v2.2 after the first review; review rows answered below, not yet re-reviewed.

Source: `sdlc-docs/state/workflows/feature-005/spec.md` v2.2 (Approved). The story IDs, wording and priorities match spec section 4 (US-1 to US-6, all Must). Acceptance criteria are not restated or added here. Each story lists the spec's existing FR, NFR, AC and EC IDs, which stay in `spec.md`. If the spec version changes, these stories are stale until re-checked.

**Link rule (answers RV-9; proposed, the owner confirms).** Spec section 11 (traceability matrix) places every FR, NFR, AC and EC under a story. Where spec section 5 (FR table) gives an FR an extra story, the FR is also listed under that story, and its ACs are not copied there. Every difference is in the Coverage table. The spec is not edited.

**Dependencies and order.** US-1 first (endpoint, envelope, default `id` order). US-3 (paging) and US-2 (filters) build on US-1. US-6 (sorting) needs US-1 and US-3 (FR-26: filter, sort, then page) and the `sortBy` and `sortDir` input rules that US-4 states (FR-23, FR-24). US-4 (errors) spans every parameter and is accepted last. US-5 is a constraint, checked before the first change (baseline, A-6) and after the last. Suggested order: US-5 baseline, US-1, US-3, US-2, US-6, US-4, US-5 evidence.

Personas: dispatcher (primary), frontend developer (API consumer), maintainer (from spec US-5; spec section 1 names only the first two). No `personas.md` was requested for this run, and the earlier run did not create one.

Acceptance criteria are carried by reference to the spec IDs, which satisfies the guide's acceptance-criteria step without copying them.

## US-1 (Must)
As a dispatcher, I want to list all work orders, so that I can see work across technicians.
- Requirements: FR-1, FR-2 (default `id` order), NFR-5 (open access as for every existing endpoint, A-5), NFR-4 (non-gating timing observation, no AC: one timed request is recorded as evidence).
- Acceptance criteria: AC-1, AC-2, AC-6, AC-23, AC-26.
- Edge cases: EC-22.

## US-2 (Must)
As a dispatcher, I want to filter work orders by status and by technician, so that I see only the relevant ones.
- Requirements: FR-3, FR-4, FR-5, FR-30 (null `status` or `technicianId` never matches a filter, no 500).
- Acceptance criteria: AC-3, AC-4, AC-5, AC-6, AC-35, AC-37.
- Edge cases: EC-6, EC-9, EC-36.

## US-3 (Must)
As a dispatcher, I want results in pages, so that large lists stay manageable.
- Requirements: FR-1, FR-2, FR-6, FR-7, FR-8, FR-22 (tie-break so each job appears once across pages), FR-25 (size above 100 is 400, no clamping).
- Acceptance criteria: AC-1, AC-2, AC-7, AC-8, AC-9, AC-10, AC-21 (page at the 32-bit maximum returns 200 with empty `items`), AC-26, AC-27, AC-31, AC-35.
- Edge cases: EC-1, EC-2, EC-4, EC-12 (no AC in the spec), EC-19, EC-29, EC-30.

## US-4 (Must)
As a frontend developer, I want clear 400 and 404 errors for bad input, so that I can show useful messages.
- Depends on: US-1 (the endpoint), US-2 (404 for an unknown `technicianId`) and US-6 (the `sortBy` and `sortDir` rules). Kept as one story because the spec lists it as one (section 4) and FR-11 gives one error order across all parameters. It is large, so the workflow plan builds it in two slices: input rules (FR-9, FR-17, FR-18, FR-23, FR-24, FR-25, FR-29) and order, 404 and read-only (FR-10, FR-11, FR-12, FR-30). Splitting the story needs a spec change (owner question OQ-5 in the workflow plan).
- Requirements: FR-9, FR-10, FR-11, FR-12, FR-17, FR-18, FR-23, FR-24, FR-25, FR-29 (unknown parameters ignored), FR-30, NFR-1.
- Acceptance criteria: AC-11, AC-13, AC-14, AC-15, AC-20, AC-21, AC-22, AC-29, AC-30, AC-31, AC-32, AC-33, AC-36, AC-37.
- Edge cases: EC-2, EC-3, EC-5, EC-6, EC-7, EC-8, EC-10, EC-11, EC-13, EC-15, EC-16, EC-17, EC-18, EC-19, EC-20, EC-21, EC-23, EC-24, EC-25, EC-26, EC-27, EC-30, EC-31, EC-34, EC-35, EC-36.

## US-5 (Must)
As a maintainer, I want the per-technician list and its consumers unchanged, so that nothing existing breaks.
- Requirements: FR-13, FR-14, FR-15, NFR-2 (no AC: checked by code review of the diff only).
- Acceptance criteria: AC-12, AC-16, AC-17, AC-18, AC-19, AC-36 (sorted `GET /api/jobs` requests leave the per-technician route's output unchanged).
- Edge cases: EC-14, EC-35.

## US-6 (Must)
As a dispatcher, I want to sort work orders by a field in ascending or descending order, so that I can find the earliest, latest or grouped work orders without reading every page.
- Depends on: US-1 and US-3 (sorting happens before paging, FR-26), US-2 for AC-35 (filter, sort and page together), and the input rules of US-4 for invalid or repeated sort parameters.
- Note: AC-34 runs on an isolated data set below the HTTP layer (spec A-11, R-7; spec review RV-43 is carried to the ADR recheck and plan). No null-field job enters the shared store.
- Requirements: FR-19 (`sortBy` values), FR-20 (`sortDir`), FR-21 (`sortDir` without `sortBy`), FR-22 (tie-break by `id`), FR-23 (invalid sort values), FR-24 (repeated sort parameters), FR-26 (filter, then sort, then page), FR-27 (comparison rules per field), FR-28 (nulls last), FR-29 (misspelt sort parameters ignored).
- Acceptance criteria: AC-24, AC-25, AC-27, AC-28, AC-29, AC-30, AC-32, AC-33, AC-34, AC-35.
- Edge cases: EC-24, EC-25, EC-26, EC-27, EC-28, EC-29, EC-31, EC-32, EC-33, EC-34.

## Coverage
All 37 ACs (AC-1 to AC-37) and all 36 ECs (EC-1 to EC-36) appear under at least one story. EC-12 is in the spec's edge-case table with no AC and is not in section 11; it stays under US-3 as before. Every FR in spec section 5 (FR-1 to FR-15, FR-17 to FR-30; FR-16 is withdrawn) appears under each story that section 11 gives it, plus the extra links shown below. NFR-1, NFR-2, NFR-4 and NFR-5 are placed as in section 11; NFR-3 is withdrawn.

Mismatches between stories.md, the spec FR table (section 5) and the spec matrix (section 11). The spec is not edited.

| Item | Spec FR table (section 5) | Spec matrix (section 11) | This file |
|---|---|---|---|
| FR-1 | US-1, US-3 | US-1 | US-1 and US-3 (follows the FR table; the matrix row omits US-3) |
| NFR-4 | no story column in the NFR table | US-1 | US-1 (follows the matrix) |
| FR-2 | US-1, US-3 | US-1, US-3 | US-1 and US-3. The v0.3 mismatch (FR table US-3 only) is gone in v2.2 |
| FR-5 / AC-6 | US-2 | US-2 (AC-6 listed under FR-1 and FR-5) | US-1 and US-2 (AC-6 is "no filter: all jobs") |
| AC-6 / FR-7 | AC-6 verifies FR-5, FR-7 | FR-7 row omits AC-6 | AC-6 sits under US-1 and US-2 only; it is not placed under US-3 |
| EC-12 | EC table: no AC | not in matrix | US-3 |
| AC-1 | verifies FR-1, FR-6, FR-7 | FR-1, FR-6, FR-7 rows | US-1 and US-3 |
| EC-2 | EC table: verified by AC-11 | FR-6 row (US-3), FR-9 row (US-4) | US-3 and US-4 (AC-11, which verifies it, sits under US-4 only) |
| EC-6 | EC table: verified by AC-11 | FR-3 row (US-2), FR-9 row (US-4) | US-2 and US-4 (AC-11 itself sits under US-4 only) |
| EC-9 | EC table: verified by AC-9 | FR-5 row (US-2); AC-9 is under FR-7 (US-3) | EC-9 under US-2, AC-9 under US-3. AC-9 is not repeated under US-2 |
| AC-37 / FR-30 | AC-37 verifies FR-30, FR-5 | FR-30 row (US-2, US-4), FR-5 row | AC-37 under US-2 and US-4 |
| AC-34 / FR-28 | AC-34 verifies FR-28 | FR-28 row (US-6) | AC-34 under US-6 only; FR-30's null case is AC-37 under US-2 and US-4 |

Spec and stories now agree on every other FR row, including FR-19 to FR-30 and the new US-6 links (FR-22 US-6 and US-3; FR-23, FR-24, FR-29 US-4 and US-6; FR-25 US-3 and US-4; FR-30 US-2 and US-4).

## Review log

Changed in this redo (spec v0.3 to v2.2): added US-6; added FR-19 to FR-30, AC-24 to AC-37 and EC-24 to EC-36 to the stories they map to; added FR-2, AC-2 and AC-26 to US-1; added FR-22, FR-25, AC-26, AC-27, AC-31, AC-35, EC-29 and EC-30 to US-3; added FR-23, FR-24, FR-25, FR-29, FR-30 and their AC and EC to US-4; added FR-30 to US-2; added AC-36 and EC-35 to US-5, US-4 and the matrix link FR-12. Header now states the spec version and stage status.

Not checked: scripts (state check and lint to be run by the orchestrator).

The earlier review rows are kept. RV-2, RV-3 and RV-4 are addressed in the header text above and need the reviewer to close them.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| RV-1 | Personas line, guide step 5 | Question | The guide says to create `personas.md`; this file says none was requested. Judgement: not required here. The spec section 1 already names the personas, there are two real users, and the file adds no persona detail. Skipping is a deviation from an unconditional step, so the orchestrator or owner should record it (for example in `audit.md`) so the next gate reader sees it. | reviewer-agent (requirements) | Kept as a deliberate deviation (two personas, no extra detail). Asked of the orchestrator as OQ-7 in the workflow plan: record it in `audit.md`. | Resolved |
| RV-2 | Personas line vs spec section 1 | Minor | "Maintainer" is a persona here (US-5) but spec section 1 lists only dispatcher and frontend developer. Say that maintainer comes from spec US-5, or leave it out of the persona list. | reviewer-agent (requirements) | Personas line now says maintainer comes from spec US-5. | Resolved |
| RV-3 | Guide step 4 (acceptance criteria per story) | Minor | Stories carry AC IDs by reference only, and the file states that choice. This is acceptable as the criteria stay in `spec.md`. Add one line noting it satisfies step 4. | reviewer-agent (requirements) | One line added under Personas. | Resolved |
| RV-4 | File header | Minor | No status or version field. Add the stage status and the spec version relied on so a later spec change shows the stories as stale. | reviewer-agent (requirements) | Header states stage status, spec v2.2 and the staleness rule. | Resolved |
| RV-5 | US-4 (INVEST: Independent, Small) | Major | US-4 carries 12 FRs, 14 ACs and 26 ECs, about half of all edge cases, and it validates the `sortBy` and `sortDir` parameters (FR-23, FR-24, AC-29, AC-30, AC-32), which exist only after US-6, and the endpoint itself (US-1). It cannot be built or accepted alone and is too large to estimate as one story. Add a dependency line (US-4 after US-1, US-3, US-6) and either split it (for example input validation FR-9, FR-17, FR-18, FR-23, FR-24, FR-25, FR-29 versus error precedence, 404 and read-only FR-10, FR-11, FR-12) or record why one story is kept. | reviewer-agent (requirements) | Dependency line added (header and US-4). One story kept: the spec lists it as US-4 and FR-11 gives one error order. The workflow plan builds it in two slices. Splitting needs a spec change, left to the owner (OQ-5). | Resolved |
| RV-6 | US-6 (INVEST: Independent, Small) | Minor | US-6 has 10 FRs, 10 ACs and 10 ECs and needs paging (FR-26 with US-3), the endpoint (US-1) and the filters (AC-35 with US-2). The file states no story order or dependencies anywhere. Add a short dependency line for US-1 to US-6 so the planner can sequence them. | reviewer-agent (requirements) | "Dependencies and order" paragraph added to the header, with a suggested order; US-4 and US-6 carry their own Depends on lines. | Resolved |
| RV-7 | US-5, US-1 (INVEST: Testable, Valuable) | Minor | US-5 is a regression constraint written as a story. NFR-2 (US-5) has no AC and is checked by code review only, and NFR-4 (US-1) is non-gating with no AC; spec section 11 says so. Say in the story lines that these two have no AC, so a reader does not look for one. US-4's "clear" and "useful messages" are measured only by the ACs in the spec, which is acceptable. | reviewer-agent (requirements) | NFR-2 and NFR-4 now say in their story lines that they have no AC. | Resolved |
| RV-8 | US-2, US-3 Edge cases vs Acceptance criteria | Minor | Three ECs sit under a story that does not hold the AC that verifies them: EC-2 under US-3 (verified by AC-11, US-4 only), EC-6 under US-2 (AC-11, US-4 only) and EC-9 under US-2 (AC-9, US-3 only). All 36 ECs are assigned, so coverage holds. Each placement follows the spec matrix (FR-3, FR-5, FR-9 rows), so they are not in the mismatch table. Add them there, or place the matching AC under the same story. | reviewer-agent (requirements) | EC-2, EC-6 and EC-9 are in the mismatch table with the reason for each placement (spec section 11). | Resolved |
| RV-9 | Header rule vs Coverage table (FR-1, NFR-4, AC-6) | Question | The header says links follow spec section 11. The mismatch table shows the file follows section 5 for FR-1 (US-1 and US-3) but follows section 11 for NFR-4 and for AC-6 (not under US-3, although section 6 says AC-6 verifies FR-7 and US-3 owns FR-7). One rule is not applied throughout. The table rows for FR-1, NFR-4, AC-6 and EC-12 do match the spec (checked). Owner or BA to decide: follow section 5 for all, or section 11 for all, and state it in the header. If section 5 governs, AC-6 belongs under US-3 as well. | reviewer-agent (requirements) | The header now states one rule: section 11 places every item, and an FR also appears under any extra story that section 5 gives it (FR-1 under US-3). AC-6 stays under US-1 and US-2. Proposed, not decided: the owner confirms (OQ-4 in the workflow plan). If section 5 is chosen, AC-6 moves under US-3 as well. | Open |
