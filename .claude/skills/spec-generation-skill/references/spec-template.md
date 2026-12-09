# Spec template

Copy this into `sdlc-docs/state/workflows/feature-NNN/spec.md`. Sections may say "None" but may not be omitted.

````markdown
# Feature N — <Name>

| Field | Value |
|---|---|
| **Status** | Draft \| In Review \| Approved \| Implemented \| Verified |
| **Version** | <major.minor, e.g. 0.3> |
| **One-line intent** | <one sentence, nothing else> |
| **Depends on** | <named decision(s) from a specific prior feature's decision log, or "None"> |
| **In scope** | <summary of what this build must do; detail lives in the sections below> |
| **Out of scope** | <what it must NOT do — name the next, tempting, related feature> |
| **Definition of Done** | <objective statement, e.g. "Every Must AC passes and the Feature 1 regression suite is unchanged"; the AC list is the checklist> |

## 1. Business context
Problem, goal, personas/stakeholders, and why now.

## 2. Glossary, assumptions and constraints
Terms (`Term | Meaning`); assumptions `A-n` (each: statement, status Confirmed/Proposed); constraints (repo rules from AGENTS.md such as no database).

## 3. Dependencies
`DEP-n | Upstream artifact (file + named decision/rule) | What this feature relies on | What this feature must not change`

## 4. User stories
`US-n | As a <persona> I want <capability> so that <value> | Priority (MoSCoW)`

## 5. Functional requirements
`FR-n | The system shall … | Source story | Priority | Status (Proposed/Confirmed)`

## 6. Acceptance criteria
`AC-n` Given / When / Then, each tagged with the FR(s) it verifies and its priority.

## 7. Edge cases and error handling
`EC-n | Scenario | Expected outcome | Verifies / linked AC`

## 8. Non-functional requirements
`NFR-n | The system shall … (measurable) | ISO 25010 characteristic | How verified`

## 9. Success metrics
`M-n | Metric | Definition | Target | How measured`. Separate *delivery/quality metrics* (measurable in this build) from *outcome KPIs* (business value, not measurable in the mock build).

## 10. Risks and open questions
`R-n | Risk | Impact | Mitigation` and `Q-n | Question | Proposed default | Owner | Status`. Also a **deferred decisions** table, `D-n | Deferred item | Why deferred | Revisit when | How to handle it later`, for good ideas deliberately not built now (so they are recorded, not lost or silently built).

## 11. Traceability matrix
`US → FR → AC / EC → Test | Code`. The Test and Code columns read "pending" until the Tester and Developer fill them in.

## 12. Review and approval
Annotation log `RV-n | Section/ID | Comment | Raised by | Resolution | Status (Open/Resolved/Rejected)`, then a sign-off table `Role | Name | Decision | Date`.

## 13. Change log
`Version | Date | Author | Summary` — one row per revision, newest last.

## Artifacts this feature touches
<filled in later, by the developer and tester agents>
````
