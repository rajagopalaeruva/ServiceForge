# Plan mode

Checked against: the spec, the ADRs, the plan template, and the plan check output (`python ai-sdlc/scripts/pipeline.py plan --feature <n>`).

- The plan check passes; if it reports a finding, that is a Blocker. If it fails to run, record "not checked" and raise a Question.
- Every `Must` requirement and every accepted ADR is covered by a task whose done check would actually show it is met (not just "tests pass").
- Tasks are small enough to build and check alone; none mixes unrelated work.
- Dependencies are real and none is missing (a task that needs another task's output depends on it).
- Every unverified ADR claim has a verification task that runs before the work that relies on it.
- Owners are correct for the role (the Developer builds, the Tester writes and runs tests, an independent writer never sees the implementation).
- The blueprint says what each role may read and must not see, and every human gate is named.
- Nothing in the plan expands scope beyond the spec or contradicts an ADR.
- If the change adds, removes or renames a field of an existing response or schema, the plan names every existing test that pins that shape (field-name sets, exact JSON, field counts) and says whether the spec lets the task edit it; a search that missed such a test is a Major (F1-6).
- Risks and open questions have a proposed default and an owner.

Example item: `RV-2 | T-5 | Major | Done check is "tests pass" and does not show AC-17 is met; name the concurrency test. | reviewer-agent (plan) | | Open`
