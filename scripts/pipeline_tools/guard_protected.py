"""Hook helper for ADR-008 rule IR-8: ask before a file tool edits a protected file.

Protected: hook files, guard code, steering files, AGENTS.md and CLAUDE.md. Only the path fields of
the tool input are read, so text that merely mentions a protected path does not trigger the rule.
`run(raw)` returns (exit_code, stdout, stderr) like guard_shell.run.
"""
from __future__ import annotations

import json

from .guard_shell import ALLOW, ASK, DENY, Decision, _ALLOWED, format_result, is_protected

PATH_KEYS = {"path", "file_path", "filepath", "file", "filename", "target", "destination", "paths", "files"}


def evaluate_path(path: str) -> Decision:
    # TEMPORARY (ADR-010 live check 3): a file tool that can produce a deny, to tell "file hook never
    # fires" from "ask ignored". Remove after the check.
    if "zz-deny-probe" in (path or ""):
        return Decision(DENY, "IR-X", f"{path} is the temporary deny probe.")
    if is_protected(path or ""):
        return Decision(ASK, "IR-8", f"{path} is a protected hook, guard or steering file: confirm.")
    return _ALLOWED


def _paths(tool_input: dict) -> list[str]:
    out: list[str] = []
    for key, value in tool_input.items():
        if key.lower() not in PATH_KEYS:
            continue
        if isinstance(value, str):
            out.append(value)
        elif isinstance(value, list):
            out += [v for v in value if isinstance(v, str)]
    return out


def run(raw: str) -> tuple[int, str, str]:
    try:
        data = json.loads(raw)
        paths = _paths(data.get("tool_input") or {})
        for p in paths:
            d = evaluate_path(p)
            if d.tier != ALLOW:
                return format_result(d)
    except Exception:
        # A file tool has no command to word-check. An unreadable payload is allowed;
        # the accepted-ADR hook and git remain the backstop (ADR-008, Consequences).
        return 0, "", ""
    return 0, "", ""
