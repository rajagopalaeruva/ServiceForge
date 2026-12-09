# Adaptive Depth

**Core principle:** when a stage executes it creates ALL its defined artifacts.
"Depth" is the level of detail and rigor within those artifacts, not whether an
artifact exists.

## Stage selection vs detail level

- **Stage selection is binary.** Workflow Planning decides EXECUTE or SKIP per
  CONDITIONAL stage. If EXECUTE, the stage creates its full artifact set.
- **Detail level is adaptive.** Simple problems get concise artifacts; complex
  problems get comprehensive ones.

## Levels

- **Minimal** — clear, low-risk, isolated change. Essential detail only.
- **Standard** — typical complexity. Full functional + non-functional coverage.
- **Comprehensive** — complex, high-risk, multi-stakeholder. Traceability,
  alternatives considered, acceptance criteria, detailed diagrams.

## Factors that drive the level

1. Request clarity and completeness
2. Problem complexity
3. Scope (single file -> system-wide)
4. Risk and blast radius
5. Greenfield vs brownfield and available docs
6. Any explicit user preference for brevity or detail

## Guiding rule

"Create exactly the detail the problem needs — no more, no less." Do not inflate
simple problems or shortchange complex ones. All required artifacts are always
created when a stage executes.
