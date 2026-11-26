# Hook probe findings for the pipeline guardrails

Checked 2026-11-25 on Kiro CLI 3.5.0, Windows, in one live session. A temporary hook file (`.kiro/hooks/zz-probe-temporary.json`) ran a small Python script that logged the shape of each payload (field names, lengths, 100-character previews) and applied test rules to the shell tool. The hook file, the script and the log were deleted afterwards. Documentation facts come from the Kiro docs (hooks/types.md, via the `introspect` agent); everything marked "observed" was seen in this probe.

## Results

| Question | Result | Basis |
|---|---|---|
| Does `PreToolUse` fire for the shell tool, and with what payload? | Yes. Fields: `session_id`, `hook_event_name`, `cwd`, `tool_name` (`execute_pwsh`), `tool_input` (the full `command`, plus `description`, `cwd`, `run_in_background`, `timeout`). | Observed |
| Does `PostToolUse` fire, and what does it carry? | Yes, after a tool that ran. Same fields plus `tool_response`, which is a string holding the tool's text output (3,006 characters for one call). The exit code is only inside that text, not a separate field. | Observed |
| Is there token usage, a transcript path or an agent name in any payload? | No. | Observed; docs agree |
| Can a hook block a call with exit code 2? | Yes. The call did not run, and the hook's stderr text came back to the agent. | Observed |
| Can a hook block with JSON (`permissionDecision: deny`)? | Yes. The call did not run, and the reason text came back to the agent. | Observed (CLI 3.5.0; docs say 3.4.0 or later) |
| Can a hook ask the user (`permissionDecision: ask`)? | Yes. The owner saw the confirmation prompt on 2026-11-25 (second test, `echo ASKPROBE_1`, hook reason text shown) and the command ran after the answer. The first test (`PROBE_ASK_JSON`) had a 63 second gap that fits the same prompt. | Observed; owner confirmed in chat |
| Does `PostToolUse` fire for a blocked call? | No. A blocked call has a `PreToolUse` entry only. | Observed |
| Does the matcher `shell` select the shell tool? | Yes. A hook with `"matcher": "shell"` fired for `execute_pwsh`; a hook with no matcher fired for every tool, including `invoke_sub_agent`. | Observed |
| Do hooks apply to a sub-agent's tool calls? | Yes. A sub-agent's shell commands were logged, and a test command was blocked inside the sub-agent. | Observed |
| Can a hook tell which agent made the call? | No. The sub-agent's calls carry the parent's `session_id`, and no agent field exists. | Observed |
| Are hook files read mid-session? | Yes, in both directions. A new file took effect on the next call, and deleting it stopped it on the next call. | Observed |
| Is the tool's start and end time available? | Only by comparing the hook's own timestamps for `PreToolUse` and `PostToolUse`. The payload has no timestamp. | Observed |
| What happens when a `PreToolUse` hook script exits 1 (a script error)? | The command runs. Fail open. | Observed 2026-11-25, Kiro CLI 3.5.0 |
| What happens when the hook's executable does not exist? | The command runs. Fail open. | Observed 2026-11-25 |
| What happens when a hook exceeds its timeout (3 s limit, 20 s sleep)? | The command runs. Fail open. | Observed 2026-11-25 |
| Does the file-tool guard (`guard-protected`) see the file path? | Yes. An edit of `.kiro/hooks/guard-shell.json` through `str_replace` raised the IR-8 confirmation prompt, so the path is in the `path` field of `tool_input`. | Observed; owner confirmed the prompt |
| Does the shell guard ask and deny in a live session? | Yes. `git commit --dry-run` raised the IR-7 prompt (owner confirmed). `git push origin main` was denied with rule IR-1, in the main session and inside a sub-agent. `git status` ran with no prompt. | Observed 2026-11-25 |

## What this means for the guardrails and logging

- **Irreversibility guard (feasible).** A `PreToolUse` hook with matcher `shell` can read the whole command and deny it with a reason the agent sees. Exit code 2 and the JSON `deny` both work. It also covers sub-agents.
- **False positives.** The probe matched marker text anywhere in the command, so two of the assistant's own commands that only mentioned the marker were blocked. A deny list needs to match command names and arguments, not any substring, and each rule needs a test with a harmless command that mentions the word.
- **Scope limits per role.** The payload has no agent identity, so a role-scoped rule ("the Tester may not edit `backend/src/main`") cannot read the role from the hook. Options: the Orchestrator writes the current task and role to a small file that the hook reads, or the scope is checked afterwards from `git diff`.
- **Logging.** A `PreToolUse` and `PostToolUse` pair gives tool name, target, input size, output size (`tool_response` length) and duration. It gives no tokens, so cost stays a proxy (characters divided by 4) plus numbers read by hand from the client.
- **Blocked calls** leave no `PostToolUse`. A guard that logs its own decision (allow, deny, ask) is needed so blocked attempts are counted.
- **Output status.** The exit code is text inside `tool_response`. A log should store the length and the last lines, not rely on a parsed code.
- **Sensitive data.** `tool_input` holds the full command and file content, and `tool_response` holds the output. A run log must store sizes and short previews, with secrets scrubbed, not the full payloads.

## Consequence of the fail-open results

- **A broken guard is invisible.** If `py` is removed from PATH, the script is moved, or the hook file has a typo in the command, every shell command runs unguarded and Kiro shows no error. ADR-008 accepted this risk; it is now confirmed. The try/except inside the script only helps for errors inside the script.
- **Suggested follow-up (not built, needs the owner's decision):** a self-test command (`py scripts/pipeline.py guard-selftest`) that feeds a known-bad command to `guard-shell` and checks for exit code 2, run at session start or by `pipeline-status`. It would show the guard is alive. It cannot show that Kiro is calling it, so a periodic live check (one denied command) stays useful.

## Copilot CLI findings (ADR-010, live checks 1 to 4, 2026-11-26, Copilot CLI 1.0.116, Windows)

Hook file `.github/hooks/guard.json`, event name `PreToolUse`, commands `py scripts/pipeline.py guard-* --format copilot`. Hooks load at session start only: a hook file created mid-session did nothing.

| Question | Answer | Status |
|---|---|---|
| Does a `PreToolUse` hook fire for the shell and file tools? | Yes: tools `powershell`, `edit`, `create`. | Observed |
| Does exit code 2 deny with the guard's reason? | It denies, but the agent sees only "hook errored". | Observed (check 1) |
| Does `{"permissionDecision":"deny","permissionDecisionReason":...}` with exit 0 deny with the reason shown? | Yes: "Denied by preToolUse hook: Blocked by guard rule IR-1 ...". | Observed |
| Does a hook "ask" prompt the user? | No. Ignored in every case tried (`git commit`, edits to `AGENTS.md`, a hook file, an accepted ADR), in both default and a session reported as Manual Approval. The `hookSpecificOutput` form (check 1) and the top-level form (checks 2, 3) were both ignored. | Observed |
| Does the guard see the file path for `edit` and `create`? | Yes: protected-file and accepted-ADR rules fired on them. | Observed |
| Does a harmless command or an edit of a proposed ADR run? | Yes. | Observed |

Consequence: in Copilot the guard denies shell actions IR-1 and file edits of protected files and accepted ADRs (asks turned into denies by `to_copilot`); it does not stop `git commit`, `git add -A`, single deletes or `mvn clean` (their asks run unprompted).

## Not tested

- The `fs_write` and `str_replace` payloads (expected to hold the path and the content), MCP tools, and the `Stop` payload in 3.5.0.
- Behaviour in Claude Code or Copilot. These findings are Kiro CLI only; the pre-push git hook remains the backstop.
