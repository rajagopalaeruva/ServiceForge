---
status: proposed
date: 2026-11-26
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---

# ADR-010: Run the ADR-008 guard in GitHub Copilot CLI through a hook file that reuses the same commands

Related: ADR-008, ADR-009, `pipeline/guardrails/hook-probe-findings.md`, `.github/hooks/guard.json`

## Context and Problem Statement

ADR-008's guard is enabled through `.kiro/hooks/*.json`, which only Kiro reads. A Copilot CLI session (1.0.116) runs the same repository with no guard, so `git push`, `mvn clean` and port 8080 are not stopped there. Copilot's documentation says it reads hooks from `.github/hooks/*.json`, runs hooks written under Claude Code event names (`PreToolUse`) with Claude Code field names (`session_id`, `tool_name`, `tool_input`), lets a `preToolUse` hook deny or ask by JSON on stdout, denies the call when a hook fails, and lets it run when a hook times out.

Kiro's payload uses the same field names, and the guard reads only `tool_input.command` and the path fields of `tool_input`, not the tool name. The guard commands therefore need no code change. Not verified: hooks are loaded when a session starts, so a probe in a running session saw nothing (2026-11-26); the exact Copilot tool names for file edits, whether exit code 2 blocks with the reason shown, and whether the `hookSpecificOutput` wrapper in the ask JSON is honoured are all unconfirmed.

## Decision Drivers

* D1: The same rules IR-1 to IR-8 apply whichever tool runs the session.
* D2: No second copy of the rules to keep in step (one code path, ADR-008 tests keep covering it).
* D3: A broken or ignored hook must be detectable.
* D4: No Kiro behaviour changes.

## Considered Options

* Option A: `.github/hooks/guard.json` under the Claude Code event name, calling the existing `guard-shell`, `guard-protected` and `guard-adr` commands.
* Option B: A separate Copilot adapter script that translates the payload and the output.
* Option C: Copilot permission rules only (`--deny-tool 'shell(git push)'`), no hook.

## Decision Outcome

Chosen option: "Option A", proposed. It meets D1, D2 and D4 at no code cost. The Copilot rules in option C cannot express the parsed, three-tier checks (wrappers, quoting, ask tier), so they stay a possible extra layer, not a replacement. Option B is the fallback if the live check below fails.

`.github/hooks/` is added to the protected paths (IR-8) so editing the Copilot hook file asks for confirmation, like `.kiro/hooks/`.

### Consequences

* Good: one guard, two tools.
* Bad: the output format and tool names are unverified until the live check passes; until then Copilot runs may be unguarded and `guard-selftest` does not cover the Copilot file.
* Bad: matchers list tool names by guess (`Bash|bash|powershell`, `Edit|Write|edit|create`); a name Copilot does not use means that tool is not guarded.

### Live check 1 (2026-11-26, Copilot CLI 1.0.116)

Result with the first hook file (Kiro-format output): hook loaded; `git push` was blocked ("hook errored", so exit 2 is treated as an error, not shown as the guard's reason); `git status` ran; `git commit`, an edit of `AGENTS.md` and a create under `.github/hooks/` ran with no prompt (ask JSON in `hookSpecificOutput` form was ignored). Tool names seen: `powershell`, `edit`, `create`. Change made: the hook now calls the guards with `--format copilot`, which prints top-level `permissionDecision` JSON with exit 0 for both deny and ask (`to_copilot` in `common.py`), and the file matcher lists more tool names. Kiro output is unchanged. Live check 2 is needed.

### Live checks 2 and 3 (2026-11-26)

With `--format copilot`: shell and file deny work and show the guard's own reason (`git push` IR-1, `git branch -D` IR-1, `git branch -f` IR-1, a file-tool create blocked by a temporary probe rule, since removed). Hooks fire for `powershell`, `edit` and `create`. A hook "ask" is ignored in every case tried (`git commit --dry-run`, edits to `AGENTS.md`, a create under `.github/hooks/`, an edit of an accepted ADR), also in a session reported as Manual Approval. Decision (owner, 2026-11-26): in Copilot, an ask for a protected file (IR-8) or an accepted ADR is turned into a deny (`to_copilot`), so the owner makes those edits; commits and other asks pass through and run unprompted. Confirmation items 2 and 3 are therefore met by deny, not ask; item 4 needs live check 4. Not covered: `git commit` is not guarded in Copilot.

Live check 4 (same day): all met. An edit of `AGENTS.md`, a create under `.github/hooks/` and an edit of accepted ADR-009 were denied with the guard's reason; `git push` denied; `git status` and an edit of this proposed ADR ran. Confirmation items 1, 3 and 4 are met (items 2 and 3 as deny, not ask). `guard-selftest` now also checks the Copilot hook file and the `--format copilot` output. The commit gap is accepted by the owner. Ready for the owner to accept or amend.

### Confirmation

Live check in a new Copilot CLI session started after this file exists (hooks load at start). Each must be observed, then recorded in `pipeline/guardrails/hook-probe-findings.md`:

1. `git push origin main` is denied and the reason reaches the agent.
2. `git commit` shows an ask prompt.
3. Creating a file under `.github/hooks/` or editing `AGENTS.md` shows an ask prompt (the file tool name matches).
4. Editing an accepted ADR shows an ask prompt.
5. A harmless `git status` runs.

If any fails, adjust the matcher or the output wrapper, or move to option B, and amend this ADR before accepting it. Extending `guard-selftest` to check `.github/hooks/guard.json` follows once it is accepted.
