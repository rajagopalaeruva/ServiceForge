# Design review: feature-004 (ADRs 025, 026, 027)

Mode: design. Maker of this stage: reviewer-agent. Date: 2026-12-18. Branch: final/sla-react.
Artifacts: ADR-025, ADR-026, ADR-027 (status `proposed`, decision-makers empty) in `sdlc-docs/knowledge/architecture/decisions/`.
Checked against: `spec.md` (Approved, v1.0), `AGENTS.md`, ADR-004, ADR-016, ADR-017, `_index.md`, `stack-conventions.md`, `backend/src/main`, `backend/src/test` (read-only searches), `audit.md` (stage adr entry 2026-12-18T07:35:01Z).
The DR rows live in each ADR's `## Design review` table; the tables below repeat only the rows touched in this run. Earlier rows (ADR-025 DR-1..5, 7..10; ADR-026 DR-1..7; none for ADR-027) were Resolved before this run and are not repeated.

## Result per ADR

| ADR | Open Blocker | Ready to accept? |
|---|---|---|
| ADR-025 derive `slaState` when a job is read | 0 | Yes, with carried items. One Major (DR-11) is carried and needs the human's reading of AC-28 (DR-14); accept with a recorded reason. |
| ADR-026 one injected `Clock` | 0 | Yes, with carried items. Q-F is answered (yes). Only Minors remain; the unverified `@Primary` claim has task T-v-clock. |
| ADR-027 `priority` as untyped value plus flag | 0 | Yes, with carried items. The Major (DR-1) is resolved by the owner's order decision; only Minors remain; the unverified Jackson claim has task T-v-jackson. |

"Ready" means no Blocker is open (review-skill: a human accepts when no Blocker is open; a Major may be accepted with a recorded reason). I did not accept anything and set no decision-maker.

## Counts (open or carried after this run)

| ADR | Blocker | Major | Minor | Question |
|---|---|---|---|---|
| ADR-025 | 0 | 1 (DR-11) | 2 (DR-12, DR-13) | 1 (DR-14) |
| ADR-026 | 0 | 0 | 3 (DR-8, DR-9, DR-10) | 0 |
| ADR-027 | 0 | 0 | 5 (DR-2, DR-3, DR-4, DR-5, DR-6) | 0 |
| Total | 0 | 1 | 10 | 1 |

Closed in this run: ADR-025 DR-6 (Question), ADR-027 DR-1 (Major). ADR-026 Q-F is answered (see below).

## Owner decisions recorded

Source: chat, recorded in `audit.md` stage adr, 2026-12-18T07:35:01Z, user input "1; 2; yes, yes, before". The audit entry is terse; the mapping of the three answers to the questions is as the owner gave it in chat, and the entry's Context field is "-".

| Decision | Closes | Where recorded |
|---|---|---|
| Carry the open items to design-review and plan | Status Carried below | this file |
| Q-F yes: four old constructors and the six-argument `Job` stay in production code, test-only | ADR-026 Q-F (index row) and the premise of ADR-026 DR-8 | ADR-026 DR-8 resolution text |
| Mock-job `slaDueAt` by the same rules from `createdAt` = yes | ADR-025 DR-6 (Resolved) | ADR-025 DR-6 |
| Priority 400 before the `endTime` check, after `@Valid` field errors | ADR-027 DR-1 (Resolved) | ADR-027 DR-1 |

The index row Q-F still says Open and ADR-026 More Information still lists open question 1; I may not edit `_index.md` (ADR-026 DR-10).

## ADR-025 rows

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-6 | Mock `slaDueAt` (Open question 1) | Question | Owner answer recorded; Confirmation names the mock `slaDueAt` and `slaState` test. FR-12 still omits `slaDueAt` (BA wording, spec not edited). | reviewer-agent (design) | Owner decision, audit.md stage adr 2026-12-18 | Resolved |
| DR-11 | Consequences, tests pinning the six fields | Major | Verified: Feature2RegressionHttpTest lines 131-132, 152; Feature3CompatibilityHttpTest lines 107-108, 116, 136. No test pins the six fields of a status-change response. ADR text still does not name them. | reviewer-agent (design) | Carried to plan test-update task (T-p-pins) and the Developer | Carried |
| DR-12 | `model` holds `SlaCalculator`; layering rule | Minor | `stack-conventions.md` line 7 says `model` is plain data classes; the layering rule is written only in this ADR. | reviewer-agent (design) | Carried to the Developer and the plan docs task | Carried |
| DR-13 | Drivers list | Minor | AC-5 to AC-11, AC-15, AC-18, EC-1 to EC-5 missing from drivers and index. | reviewer-agent (design) | Carried to ADR clean-up at acceptance | Carried |
| DR-14 | AC-28 reading | Question | Does "assertion that compares the whole job body" include the six-field name-set assertions? Default: yes. | reviewer-agent (design) | Human decides at acceptance | Open |

## ADR-026 rows

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-8 | Fallback wording if Q-F is no | Minor | Q-F answered yes; wording (K3 alone does not keep AC-28) stays wrong but is not decisive. | reviewer-agent (design) | Carried to ADR clean-up | Carried |
| DR-9 | Precedent ADR-018 | Minor | No ADR-018 under `decisions/`; precedent unverifiable. | reviewer-agent (design) | Carried to ADR clean-up | Carried |
| DR-10 | Q-F answer not in ADR or index | Minor | ADR text and `_index.md` row Q-F still show the question open. | reviewer-agent (design) | Architect records it at acceptance, on the human's instruction | Open |

## ADR-027 rows

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | Order against the `endTime` check | Major | Check is at `TechnicianAvailabilityService.java` lines 58-59, after the technician lookup. Owner decided: priority 400 first, after `@Valid`. | reviewer-agent (design) | Owner decision, audit.md stage adr 2026-12-18 | Resolved |
| DR-2 | Reason wording; Jackson fallback | Minor | `Adr017JacksonPremiseTest` uses a public field, not a setter; it does not prove the claim. | reviewer-agent (design) | Carried to T-v-jackson | Carried |
| DR-3 | Flag setter exposed to the body | Minor | `BookJobRequest` has plain setters, no Jackson annotations. | reviewer-agent (design) | Carried to the Developer under T-v-jackson | Carried |
| DR-4 | Drivers: front matter vs index | Minor | NFR-1 listed, NFR-2 and EC-6 missing. | reviewer-agent (design) | Carried to ADR clean-up | Carried |
| DR-5 | Duplicate `T-v`; index intro line | Minor | Plan uses distinct IDs; intro line omits ADR-027. | reviewer-agent (design) | Carried: plan IDs; Architect fixes index line | Carried |
| DR-6 | Order decision not in ADR text or Confirmation | Minor | Add the case (endTime not after startTime plus priority P4 gives the priority message; valid priority still gives the endTime message). A-5 does not mention the `endTime` check (BA wording). | reviewer-agent (design) | Plan test task T-p-order; ADR sentence at clean-up | Open |

## Verification of unverified claims

| Claim | ADR | Named task for the plan | What it must prove |
|---|---|---|---|
| A test `@TestConfiguration` with a differently named `@Primary` `Clock` bean overrides the production `Clock` on Spring Boot 4.0.10 (`backend/pom.xml` line 10) | ADR-026 DR-3 | T-v-clock | Full-context test (style of `Feature3HttpSupport`) with a fixed `Clock`: `createdAt` on booking, `closedAt` on status change, `slaState` on listing. Fallback: `allow-bean-definition-overriding=true`. No test uses `@Primary`, `TestConfiguration` or `Clock` today (searched), so there is no precedent in the repo. |
| Jackson 3 (`tools.jackson`) calls the `priority` setter with `null` for a JSON `null` and does not call it for a missing key | ADR-027 DR-2 | T-v-jackson | Setter-based body class; missing gives flag false, `null` gives flag true; also that a flag key in the body is ignored (DR-3). The ADR-017 test is not a substitute. Run before the Developer relies on it; choose the fallback if it fails. |

Not an unverified claim, covered by AC-19 to AC-21 HTTP tests: serialisation of the `JobView` subclass with the five new fields.

## Carried items

| ID | Severity | Carried to |
|---|---|---|
| ADR-025 DR-11 | Major | Plan test-update task T-p-pins; Developer edits only the listed lines and lists each edit |
| ADR-025 DR-12 | Minor | Developer and plan docs task (stack-conventions.md) |
| ADR-025 DR-13 | Minor | ADR clean-up at acceptance |
| ADR-026 DR-8 | Minor | ADR clean-up |
| ADR-026 DR-9 | Minor | ADR clean-up |
| ADR-027 DR-2 | Minor | T-v-jackson |
| ADR-027 DR-3 | Minor | Developer, under T-v-jackson |
| ADR-027 DR-4 | Minor | ADR clean-up |
| ADR-027 DR-5 | Minor | Plan (distinct IDs); Architect (index intro line) |

Open, not carried: ADR-025 DR-14 (Question), ADR-026 DR-10 (Minor), ADR-027 DR-6 (Minor).
Task names T-v-clock, T-v-jackson, T-p-pins and T-p-order are proposed labels for the plan; the plan owner may rename them.

## What the human must decide to accept

1. ADR-025 DR-14: confirm that AC-28 allows editing the six-field name-set assertions (default: yes). If no, the spec needs a change before ADR-025 can be built.
2. ADR-025 DR-11: accept the Major with the recorded reason "carried to the plan test-update task", or ask the Architect to name the tests in Consequences first.
3. ADR-026: Q-F is answered yes in chat; the human confirms at acceptance and has the index row and ADR text updated (DR-10).
4. Accept the carried Minors as open, or ask for the ADR clean-up pass (ADR-025 DR-13; ADR-026 DR-8, DR-9; ADR-027 DR-4, DR-5, DR-6).
5. Set `accepted` and decision-makers on each ADR; I did neither.

## What was not checked

- Nothing was run: no build, no tests; the two library claims are untested.
- ADR-018 (other branch) was not read, by instruction.
- Whether the audit entry mapping ("1; 2; yes, yes, before") matches the three questions rests on the owner's statement in chat.