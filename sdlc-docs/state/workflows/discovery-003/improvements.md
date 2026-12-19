# Improvement proposals (discovery-003)
Source: candidates.md (11 rows). Recommend-only: the owner approves each item before anything changes.

| Id | Cites | Likely cause | Fix | Framework file | Confidence |
|---|---|---|---|---|---|
| I-1 | C-5, C-6, C-7, C-8, C-9, C-10, C-11 | Seven done stages (architecture-runtime, build-test-deploy, code-analysis, debt-risk, push-review, repository-discovery, validation) have no audit entry, so audit writing is probably not tied to marking a stage done. | Make the stage-done step write the audit entry itself, and refuse to mark a stage done when the entry is missing. | file: not known, owner to locate | medium |
| I-2 | C-2, C-3 | The stages baseline-approval and commit are done but have no metrics block, so metrics are probably not written for every stage type. | Have the stage-done step write the metrics block for every stage, including these two. | file: not known, owner to locate | medium |
| I-3 | C-1 | The architect-agent used 75.74 of 104.56 delegated credits (share 0.72) over 5 runs, which may mean its work is large or repeated, but the row does not say which. | Owner to review the 5 architect-agent runs in trace.log (lines 3, 5, 11, 17, 26) and decide whether to split or cap that work. | file: not known, owner to locate | low |

## Rows without an explanation
C-4: S7 gate card problem (NOT CHECKED) at baseline-approval, no guess.
