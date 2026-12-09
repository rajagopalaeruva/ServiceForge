---
status: accepted
date: 2026-11-25
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---

# ADR-008: Guard irreversible agent actions with a PreToolUse hook

Related: ADR-006, ADR-007, `pipeline/guardrails/hook-probe-findings.md`, `pipeline/rules/security-baseline.md`, `.kiro/hooks/guard-accepted-adr.json`, `scripts/pipeline_tools/adr_guard.py`

## Context and Problem Statement

Agents in this pipeline run shell commands and edit files. Some actions cannot be undone or leave the repository in a state nobody asked for: deleting files, discarding changes, rewriting or force-pushing history, committing or pushing without being asked, using the owner's running server on port 8080, running code downloaded from the network. The rules against these actions exist only as prose (the agent files and the owner's working agreement). A prose rule failed once: on 2026-11-17 a sub-agent helper named `Rd` resolved to the PowerShell alias `rd` (`Remove-Item`) and deleted the Feature 2 plan and spec. They were restored from git.

Only one hook-based guard exists today: it asks before an accepted ADR is edited. Probing Kiro CLI 3.5.0 on 2026-11-25 (`pipeline/guardrails/hook-probe-findings.md`) showed that a `PreToolUse` hook on the shell tool receives the full command, can block the call with exit code 2 or ask the user with a JSON decision, applies to sub-agents too, and cannot tell which agent made the call. The same probe showed that a guard matching any substring blocks harmless commands that only mention a word. Hook failure behaviour (fail open or closed) was not tested.

## Decision Drivers

* D1: The listed irreversible actions are blocked or confirmed before they run, including through aliases and wrappers (`rd`, `ri`, `del`, `powershell -Command`).
* D2: A blocked agent is told which rule fired and what to do instead, so it does not retry the same command.
* D3: Harmless commands that only mention a word (`echo "git push"`, `git log`, `Select-String rd`) are not blocked.
* D4: The guard covers sub-agents (probe: it does).
* D5: A guard that fails does not silently open the dangerous cases.
* D6: Python standard library only, read-only, unit-testable, one `pipeline.py` command per guard (ADR-006).
* D7: The owner stays in control. Anything the guard denies, the owner can still run in his own terminal.

## Considered Options

* Option A: A `PreToolUse` hook on the shell tool that parses the command and applies rules in three tiers (allow, ask, deny), plus a second hook that asks before guard, hook and steering files are edited.
* Option B: One regular-expression deny list over the raw command text.
* Option C: Keep the rules in prose and rely on the `pre-push` hook as the only backstop.
* Option D: Use Kiro's agent tool-permission settings instead of a hook. Not evaluated; see Open questions.

## Decision Outcome

Chosen option: "Option A".

**Mechanism**

* New commands `py scripts/pipeline.py guard-shell` (shell tool) and `py scripts/pipeline.py guard-protected` (file tools). Both are hook helpers that read the hook JSON on stdin and take no arguments. Two hook files: `.kiro/hooks/guard-shell.json` (matcher `shell`) and `.kiro/hooks/guard-protected.json` (matcher `fs_write|str_replace|fs_append|delete_file`). The existing accepted-ADR hook is left unchanged.
* **Deny** is exit code 2 with the reason on stderr, which works in every Kiro version. **Ask** is the JSON `permissionDecision: ask` with a reason, as `guard-adr` already does. Both were observed working on 2026-11-25, except that the ask prompt itself was not confirmed (see Confirmation). `guard-adr` always exits 0; the new guards exit 2 to deny. Exit 2 is also what a command-line usage error gives, so a broken hook command line reads as a deny. That is accepted: it shows up at once and fails safe.
* **Parsing, not substring matching.** In this order: (1) find the payload of wrappers (`-Command "..."`, `bash -c '...'`, `cmd /c "..."`, `iex "..."`, `Invoke-Expression "..."`) and treat each payload as one more command, one level deep; (2) in each command remove quoted strings and here-strings; (3) split on `;`, `|`, `&&`, `||`, newlines and a lone `&` (not `&&`, `2>&1` or `>&`); (4) read each segment's command name and arguments, with aliases mapped to one name (`rd`, `ri`, `rm`, `rmdir`, `del`, `erase` and `Remove-Item`). A "write" in IR-5 and IR-8 means a redirection (`>`, `>>`), `Set-Content`, `Add-Content`, `Out-File`, `New-Item`, `Copy-Item`, `Move-Item`, `cp`, `mv`, `tee` or `sed -i`.
* **Failure handling.** `guard-shell` and `guard-protected` wrap everything in a top-level `try/except`. On an error they run a cheap word check on the raw command and deny (exit 2) when it contains one of: `git push|reset|clean|rebase|commit|add|checkout|restore|stash|branch|reflog`, `Remove-Item`, `rm`, `del`, `rd`, `ri`, `rmdir`, `erase`, `iex`, `Invoke-Expression`, `8080`; otherwise they allow. Read-only git commands (`status`, `diff`, `log`) stay available when the guard is broken. Failures outside the script (missing `py`, a timeout, a bad install) are fail-open until the Confirmation fail-open check shows what Kiro does. That residual risk is accepted, and the `pre-push` hook and git remain the backstop.

**Rules** (each has an ID, a test that must be blocked or confirmed, and a look-alike test that must pass)

| ID | Tier | Rule |
|---|---|---|
| IR-1 | deny | `git push` in any form (the owner pushes from his own terminal; the `pre-push` hook still scans there), and history rewrite or discarding work: `git reset --hard`, `git clean -f` (any `-f` form; `-n` is allowed), `git filter-branch`, `git rebase` (`--abort` is allowed), `git commit --amend`, `git checkout -- .`, `git checkout .`, `git restore .` (also with `--worktree`), `git stash drop`, `git stash clear`, `git branch -D`, `git reflog expire`. `git restore --staged <file>` and `git checkout <branch>` are allowed. |
| IR-2 | deny | Delete with a wildcard or a recursive switch (`-Recurse`, `/s`, `-r`, `-rf`), or of a path outside the repo and the system temp folder, unless every target is a git-ignored build folder (`target`, `node_modules`, `__pycache__`, `dist`, `.angular`). A path that cannot be resolved (`$dir`, an environment variable other than `$env:TEMP` and `$env:TMP`) is treated as outside the repo. |
| IR-3 | ask | Delete of a single file or folder inside the repo (any alias), except the git-ignored build folders in IR-2, which are allowed. An unresolved path in a non-recursive delete is asked. |
| IR-4 | deny | Download and run: a download command piped to `iex`, `Invoke-Expression`, `sh` or `bash`, or `iex` on a downloaded string. |
| IR-5 | deny | A shell write, delete or move under `.git/` by anything other than `git` itself. |
| IR-6 | deny | A command that calls `localhost` or `127.0.0.1` on port 8080 (`curl`, `Invoke-RestMethod`, `Invoke-WebRequest`, a script argument), sets `--server.port=8080`, or runs `mvn spring-boot:run` without a `server.port` argument (it binds 8080 by default). The reason points to the skill's port 8089 command. The read-only checks `Get-NetTCPConnection -LocalPort 8080 -State Listen` and `netstat` are allowed. |
| IR-7 | ask | `git commit` (only when the owner asked), `git add -A`, `git add .`, `git add --all`, `git add -u` (files are staged by name), `mvn clean` (a dev server may be running). |
| IR-8 | ask | A write or delete, by a file tool or a shell command, of `.kiro/hooks/*`, `.githooks/*`, `scripts/pipeline_tools/guard*`, `AGENTS.md`, `CLAUDE.md` or `.kiro/steering/*`. One tier for both paths, so a shell command cannot do what a file tool cannot. |
| IR-9 | allow | Everything else, including reads, builds, tests and `git add <file>`. |

Setting a status to Approved, accepted, Verified or Done is not covered here. That needs its own deterministic check, planned for the next step.

### Consequences

* Good: The 2026-11-17 deletion would have raised an ask at IR-3, and a recursive delete would be denied. The agent sees the rule and the alternative (ask the owner), and the owner is never prevented from acting.
* Good: Sub-agents are covered by the same hook without extra setup.
* Bad: A parser for PowerShell and bash syntax is never complete. A command built at run time (`py -c "shutil.rmtree(...)"`, a build plugin that deletes, a script file that contains `rm -rf`) passes. This is a safety net against mistakes, not a security boundary. The `pre-push` hook and git remain the backstop.
* Bad: Each ask costs one confirmation, and each shell call starts a Python process. Latency per call must be measured.
* Bad: The hook cannot tell which agent called, so rules are the same for every agent. Role-specific scope limits need another mechanism (the Orchestrator writing the current role to a file the guard reads, or a check on `git diff`).
* Bad: Kiro CLI only. Claude Code and Copilot sessions are not guarded until their own configuration calls the same command.
* Neutral / follow-up: The guard should write one line per decision (rule ID, tier, command length, not the command text) for the run log planned after this ADR. Rule changes need a test pair, and a rule that blocks real work is fixed by editing the rule, not by switching the guard off.

### Confirmation

* Unit tests in `scripts/tests/` (standard library `unittest`): for each rule ID, at least one command that must be denied or asked and one look-alike that must be allowed. Required look-alikes: `echo "git push"`, `git log --oneline`, `git status`, `Select-String -Pattern rd file.txt`, `git add path/to/file`, `Get-ChildItem`, a delete under `target/` (allowed by IR-3), `git restore --staged file`, `git checkout main`, `git rebase --abort`, `git clean -n`, `Get-NetTCPConnection -LocalPort 8080 -State Listen`. Required pair for wrappers: `powershell -Command "rd x"` is asked and `echo "rd x"` is allowed. Alias coverage: `rd`, `ri`, `rm`, `del`, `erase`, `rmdir`, `Remove-Item`.
* A failure test: with an injected error the guard denies a command containing `git push --force` and `git status` is allowed (read-only git is not in the word list).
* Live check in one Kiro CLI session after the hook file exists: one denied command, one asked command (and the owner says whether a prompt appeared), one allowed command, and the same denied command inside a sub-agent.
* Fail-open check: remove the script or make `py` unavailable in a throwaway copy and record what Kiro does with the call. If Kiro allows it, this ADR's failure handling covers only errors inside the script, and the gap is written in the guard's documentation.
* Latency: the median and the slowest of 20 allowed calls, with the hook on and off.
* After adoption, `git grep -n "Remove-Item\|rd " scripts/` shows no guard rule without a test (reviewed in the code review).

## Pros and Cons of the Options

### Option A: parsed three-tier guard on the shell tool, plus a protected-files hook

* Good, because it meets D1 to D6 and reuses the `guard-adr` pattern.
* Bad, because the parser needs maintenance and tests, and is incomplete by nature.

### Option B: one regular-expression deny list

* Good, because it is the smallest change.
* Bad, because the probe showed it blocks harmless commands that mention a word (D3), it has no ask tier, and aliases need one pattern each.

### Option C: prose and the `pre-push` hook only

* Good, because nothing new is built.
* Bad, because a prose rule already failed once, and `pre-push` only sees pushes, not deletes or discarded work (D1).

### Option D: Kiro agent tool-permission settings

* Good, because it may need no code.
* Bad, because it is not evaluated, and such settings usually match command prefixes, not the parsed content (D1, D3). Check before the first revisit.

## More Information

* Revisit when: Kiro changes the hook payload or adds an agent identity (role rules become possible), the guard blocks real work more than rarely, or Claude Code or Copilot sessions become a main way of running the pipeline.
* Open questions:
  * Q1. Should `git push` be ask or deny? Answered 2026-11-25: deny (IR-1). Rajagopal Aeruva chose it in chat; recorded by the assistant on his instruction.
  * Q2. Should `git commit` be ask? Answered 2026-11-25: ask (IR-7), so a sub-agent cannot commit unnoticed. Same record.
  * Q3. Does Kiro's own tool-permission setting cover this (Option D)? Default: check once before the Developer builds, record the answer here.
  * Q4. The ask prompt from the 2026-11-25 probe is unconfirmed. Default: confirmed in the live check above.

## Design review

Filled in by the Reviewer agent (design mode); the Architect writes each Resolution while the ADR is `proposed`. A human accepts only when no Blocker is open.

| ID | Item | Severity | Comment | Raised by | Resolution | Status |
|---|---|---|---|---|---|---|
| DR-1 | D5, Failure handling, Confirmation | Major | The probe did not test hook failure (findings, "Not tested"), yet the text says "a broken guard does not wave through the listed actions". An uncaught Python error exits 1, and a missing `py` exits non-zero but not 2; Kiro may treat both as allow. The design must say that `guard-shell` wraps everything in a top-level try/except that applies the risky-word check and exits 2 itself. Also state that any other failure (missing `py`, timeout, bad install) is fail-open until the Confirmation fail-open check shows otherwise. Say whether the unknown cases are accepted risk. | Reviewer agent | Accepted. Failure handling now names the top-level `try/except` and exit 2, states that failures outside the script are fail-open until the Confirmation check, and records that as accepted risk. | resolved |
| DR-2 | Parsing | Major | The order is ambiguous. "Remove quoted strings" first would delete the payload of `powershell -Command "..."`, `bash -c '...'` and `cmd /c "..."`, so the one-level wrapper parse (D1) never sees it. State the order: extract wrapper payloads, then strip quotes in each. Add a test pair: `powershell -Command "rd x"` is asked; `echo "rd x"` is allowed. | Reviewer agent | Accepted. Parsing now lists the order (wrapper payloads first, then quote stripping, then splitting) and Confirmation has the test pair. | resolved |
| DR-3 | IR-1, D1 | Major | The rule misses common ways of discarding work that the context names ("discarding changes"): `git checkout -- .`, `git checkout .`, `git restore .` / `--worktree`, `git stash drop` / `clear`, `git branch -D`, `git reflog expire`. Add them (deny or ask), with look-alikes `git restore --staged file` and `git checkout branch`. Also `git rebase --abort` and `git clean -n` are harmless and should be tested as allowed. | Reviewer agent | Accepted. IR-1 now covers all the listed commands, and the harmless look-alikes are in the Confirmation list. | resolved |
| DR-4 | IR-6 vs `build-code-skill` / `test-verification-skill` | Major | The skills tell agents to run `Get-NetTCPConnection -LocalPort 8080 -State Listen` (read-only check), and the skills and AGENTS.md list `mvn spring-boot:run` which binds 8080 by default. As written, "targets port 8080" denies the check the skills prescribe, and misses the start command that does not mention 8080. Define "targets" (client call to localhost:8080, `--server.port=8080`) and allow the read-only listen check. Decide what happens to a bare `mvn spring-boot:run`. | Reviewer agent | Accepted (checked against the build and test skills). IR-6 now defines the targets, denies a bare `mvn spring-boot:run` with a pointer to the port 8089 command, and allows the read-only listen check. | resolved |
| DR-5 | IR-2 / IR-3 | Minor | The two rules overlap. A single delete of a git-ignored folder such as `target` is exempt from IR-2 but falls under IR-3 (ask), while Confirmation lists "a delete under `target/`" as a look-alike that must be allowed. Say whether build folders are allow or ask. Also say what happens when a path cannot be resolved (`Remove-Item $dir`, `$env:TEMP\x`): deny or ask is safer than allow. | Reviewer agent | Accepted. Build folders are allowed (IR-3 states it, matching the Confirmation list); unresolved paths count as outside the repo for recursive deletes and are asked for single deletes. | resolved |
| DR-6 | IR-5 vs IR-8 | Minor | The same paths are denied for shell writes (IR-5) and only asked for file-tool edits (IR-8). The Developer then cannot create a hook file with a shell command, but can with `fs_write`. Pick one tier per path, or explain the difference. Also IR-5 needs a defined way to detect a "write" in a segment (redirection `>`, `Set-Content`, `Out-File`, `cp`, `mv`), and the splitter on `&` must not break `2>&1` and `>&`. | Reviewer agent | Accepted. IR-5 is now `.git/` only (deny). IR-8 is one ask tier for hook, guard and steering files for both file tools and the shell. Parsing defines a write and a lone `&`. | resolved |
| DR-7 | Mechanism, hook files | Minor | "Added to the existing hook's tool list, or runs as its own hook" is undecided, and the existing hook runs `guard-adr` only, so adding `guard-protected` to it would need a different command. Choose: a second hook file (`guard-protected.json`) with the same matcher. Also note that `guard-adr` always exits 0 while the new guards exit 2 (ADR-006 gives 2 a different meaning for other commands, and argparse usage errors also exit 2, so a bad hook command line reads as a deny). | Reviewer agent | Accepted. Mechanism now chooses a second hook file `guard-protected.json` and notes that exit 2 differs from `guard-adr` and that a usage error reads as a deny, which is accepted. | resolved |
| DR-8 | Failure handling, risky words | Minor | On an error, the risky-word list contains `git`, so every `git status`, `git diff` and `git log` is denied until the guard is fixed, and the agent cannot inspect the repo. Narrow the list to the verbs in IR-1, IR-7 (`git push\|reset\|clean\|rebase\|commit\|add\|checkout\|restore`) or accept this and say so. | Reviewer agent | Accepted. The word list now uses the git verbs from IR-1 and IR-7, so `git status`, `diff` and `log` stay available. | resolved |

## History

| Date | Change | By |
|---|---|---|
| 2026-11-25 | Proposed | Assistant, acting as Architect |
| 2026-11-25 | Owner answered Q1 (deny `git push`) and Q2 (ask on `git commit`) in chat; recorded by the assistant on his instruction | Assistant |
| 2026-11-25 | Design review by Reviewer agent: approve with changes (DR-1 to DR-4 Major, DR-5 to DR-8 Minor); all eight resolved in the text | Assistant, acting as Architect |
| 2026-11-25 | Accepted. Recorded by the assistant on his instruction. | Rajagopal Aeruva |
