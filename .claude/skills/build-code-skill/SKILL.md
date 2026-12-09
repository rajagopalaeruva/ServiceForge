---
name: build-code-skill
description: Use whenever writing or modifying application code (backend or frontend) in this project. Covers the build procedure (gate check, what to read, safe commands, checks before hand-off). The stack conventions come from the project's own file. Load this before implementing any feature spec.
---
# Build Code Skill
Procedure for building a feature or fix. The stack facts (languages, layout, error contract, commands, ports) are not in this skill: they are in `sdlc-docs/knowledge/development/stack-conventions.md`. Read that file first. If it is missing, stop and ask the human for it.
## When NOT to use this, and on failure
- Do not use it for documentation-only, spec, ADR or plan work, or for reviews.
- For a new feature, do not start building until the spec is `Approved`, the ADRs are `accepted` and the plan is `Approved` (the gate check below enforces this).
- If the gate check fails, stop and report which gate failed; do not work around it.
- If a build or test fails, read the first error, fix your own change, and re-run. If it fails twice for the same reason, or the failure is in code you did not change, stop and report it with the command and output.
- If a port check shows the application's default port is in use, choose another port (see "Run commands safely"); never stop a process you did not start.
- If the code would need to deviate from an `accepted` ADR, stop and return to the Architect; never edit the ADR.
## Conventions
Follow the project's stack conventions exactly (file above): layout, injection style, response shapes, error handling, data stores, component structure. Do not introduce a new external dependency (a database driver, an auth library, a UI kit) without checking whether it should first be a recorded decision. For a change to the shape of a data model, also load `migration-safety-skill`.
## What to read before building
Read the smallest set that is enough, in this order, and open a file in full only when it applies to what you are building:
1. The spec sections for the requirements in scope (by `FR-`/`AC-`/`EC-` ID), plus its dependencies and out-of-scope rows.
2. `sdlc-docs/knowledge/architecture/decisions/_index.md`, then Decision Outcome, Consequences and Confirmation of each ADR the index lists for the feature.
3. `sdlc-docs/knowledge/development/*.md`: the stack conventions, then the Required invariant of each rule that touches your layer.
4. Only the existing code you will change or call.
## Tests and commands
Build, test and start commands, and where tests live, are in the stack conventions file. How to write, tag and record tests is in `test-verification-skill`.
**Run commands safely (Windows PowerShell):**
- Do things in order: write the code, then compile and test, in separate steps. Do not start a build in the same step as the edit it depends on.
- Do not use the application's default port for your own checks; it may be the user's running server. Check whether it is listening (for example `Get-NetTCPConnection -LocalPort <port> -State Listen`) and pick another port.
- Do not run a clean build while a dev server is running from the build output folder; run the plain test command unless a clean build is needed, and say so when you do.
- Stop only processes you started, and confirm the port is closed afterwards.
- Chain with `;`, not `&&`. Quote build-tool `-D` arguments.
## Checks to run
- Before building: `python ai-sdlc/scripts/pipeline.py gate --role Developer --feature <n>` (launcher `python`, ADR-014).
- Before handing to the Tester: the full test suite for the layer you changed passes, and the tests of earlier features are unchanged.
