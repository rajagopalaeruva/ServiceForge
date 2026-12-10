# Architecture and Runtime
> Framework mapping: stage `architecture-runtime`. Maker: architect-agent. Checker: reviewer-agent. Reference: sections 4.3 and 4.6.
**Assume the role** of a software architect describing the system as built, not as intended.
## Prerequisites
* `code-analysis` done.
## Execution Steps
### Step 1: Components and dependencies
From the module facts, derive the components and how they depend on each other. Each dependency is an `Inferred` fact that lists the facts it rests on, or `Discovered` when an import or configuration states it.
### Step 2: Flows and integrations
Trace the main flows from entry point to storage. Record external systems, queues and files read or written. Runtime behaviour that only a running system shows (load, timing, failure modes) is `Unknown` unless a log, a test or a recorded command result shows it.
### Step 3: Write the documents
Write `architecture/current-architecture.md`, `component-diagram.md`, `service-dependencies.md`, `data-flow.md` and `integration-map.md`. A diagram is text (Mermaid) and each node or edge is followed by a fact citation. Do not write `target-architecture.md`; that belongs to the migration workflow. Do not touch `architecture/decisions/`.
### Step 4: Check
Ask the orchestrator to run `discovery check` and fix every finding it reports.
## Completion
Report the components, the flows and the open unknowns.