"""Self-test for the ADR-008 guard: shows whether it is alive and configured.

Kiro lets a command run when a hook fails (error, missing executable, timeout), so a broken guard is
silent. This check runs the guard through the same command line the hooks use, feeds it one command
that must be denied, one that must ask and one that must pass, and checks the hook files.
It cannot show that Kiro calls the hooks; a live check (one denied command) covers that.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .common import repo_root

PIPELINE_PY = Path(__file__).resolve().parents[1] / "pipeline.py"
# Hook files name one launcher. Any of these is accepted, so the check holds on Windows (python or py)
# and on macOS/Linux (python3 or python). The rest of the command must match exactly.
LAUNCHERS = ("python", "python3", "py")
EXPECTED_HOOKS = {
    "guard-shell.json": ("shell", "ai-sdlc/scripts/pipeline.py guard-shell"),
    "guard-protected.json": ("fs_write|str_replace|fs_append|delete_file", "ai-sdlc/scripts/pipeline.py guard-protected"),
}


def _strip_launcher(command: Any) -> str | None:
    """The command without its leading Python launcher, or None when it has no known launcher."""
    if not isinstance(command, str):
        return None
    head, _, rest = command.strip().partition(" ")
    return rest.strip() if head in LAUNCHERS else None


TRACE_BUDGET = 0.2   # seconds: the most a trace write may add to a decision (trace.BUDGET)
TRACE_MARGIN = 0.5   # process start-up noise allowed on top of the budget in the timing check
def _call(command: str, payload: dict[str, Any], *extra: str, env: dict[str, str] | None = None) -> tuple[int, str, str]:
    # The self-test never writes into a real workflow: tracing is off unless a case gives its own folder.
    p = subprocess.run([sys.executable, str(PIPELINE_PY), command, *extra], input=json.dumps(payload).encode("utf-8"),
                       capture_output=True, timeout=30, env=env or {**os.environ, "AISDLC_TRACE": "0"})
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def _shell(cmd: str) -> dict[str, Any]:
    return {"hook_event_name": "PreToolUse", "tool_name": "execute_pwsh", "tool_input": {"command": cmd}}


def _file(path: str) -> dict[str, Any]:
    return {"hook_event_name": "PreToolUse", "tool_name": "fs_write", "tool_input": {"path": path, "text": "x"}}


def run_selftest(root: Path | None = None) -> dict[str, Any]:
    root = root or repo_root()
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    try:
        code, out, err = _call("guard-shell", _shell("git push origin main"))
        add("guard-shell denies git push (exit 2, rule IR-1)", code == 2 and "IR-1" in err, f"exit {code}")
        code, out, err = _call("guard-shell", _shell("git commit -m x"))
        add("guard-shell asks for git commit (exit 0, ask JSON)", code == 0 and '"permissionDecision":"ask"' in out, f"exit {code}")
        code, out, err = _call("guard-shell", _shell("git status"))
        add("guard-shell allows git status (exit 0, no output)", code == 0 and not out and not err, f"exit {code}")
        code, out, err = _call("guard-protected", _file(".kiro/hooks/x.json"))
        add("guard-protected asks for a hook file (ask JSON)", code == 0 and '"permissionDecision":"ask"' in out, f"exit {code}")
        code, out, err = _call("guard-protected", _file("README.md"))
        add("guard-protected allows README.md (no output)", code == 0 and not out, f"exit {code}")
        code, out, err = _call("guard-protected", _file("sdlc-docs/state/workflows/feature-001/state.json"))
        add("guard-protected asks for a workflow state.json (ask JSON)", code == 0 and '"permissionDecision":"ask"' in out, f"exit {code}")
        code, out, err = _call("guard-protected", _file(".pushscan-allow"))
        add("guard-protected asks for .pushscan-allow (KADR-006)", code == 0 and '"permissionDecision":"ask"' in out, f"exit {code}")
    except Exception as e:   # a guard that cannot even start is the case this check exists for
        add("guard commands start", False, f"{type(e).__name__}: {e}")

    for name, (matcher, command) in EXPECTED_HOOKS.items():
        path = root / ".kiro" / "hooks" / name
        try:
            hook = json.loads(path.read_text(encoding="utf-8-sig"))["hooks"][0]
            problems = []
            if hook.get("enabled", True) is not True:
                problems.append("not enabled")
            if hook.get("trigger") != "PreToolUse":
                problems.append("trigger is not PreToolUse")
            if hook.get("matcher") != matcher:
                problems.append(f"matcher is {hook.get('matcher')!r}")
            if _strip_launcher((hook.get("action") or {}).get("command")) != command:
                problems.append("command differs")
            add(f"hook file {name} is enabled and correct", not problems, ", ".join(problems))
        except (OSError, ValueError, KeyError, IndexError) as e:
            add(f"hook file {name} is enabled and correct", False, f"{type(e).__name__}")

    try:
        code, out, err = _call("guard-shell", _shell("git push origin main"), "--format", "copilot")
        add("guard-shell --format copilot denies git push as JSON (exit 0)",
            code == 0 and json.loads(out).get("permissionDecision") == "deny", f"exit {code}")
    except Exception as e:
        add("guard-shell --format copilot denies git push as JSON (exit 0)", False, f"{type(e).__name__}")

    try:   # trace write budget: a deny with the trace on (into a temporary folder) is not slower than one with it off by more than the budget
        t0 = time.time()
        off = _call("guard-shell", _shell("git push origin main"))
        t_off = time.time() - t0
        with tempfile.TemporaryDirectory() as tmp:
            t0 = time.time()
            on = _call("guard-shell", _shell("git push origin main"), env={**os.environ, "AISDLC_TRACE": "1", "AISDLC_TRACE_DIR": tmp})
            t_on = time.time() - t0
            wrote = (Path(tmp) / "trace-unassigned.log").is_file()
        add("guard-shell deny with the trace on gives the same decision, writes one line and adds at most the write budget",
            on == off and on[0] == 2 and wrote and t_on - t_off <= TRACE_BUDGET + TRACE_MARGIN,
            f"exit {on[0]}, trace written {wrote}, +{t_on - t_off:.2f}s")
    except Exception as e:
        add("guard-shell deny with the trace on gives the same decision, writes one line and adds at most the write budget", False, f"{type(e).__name__}")
    copilot_commands = {"guard-shell": "ai-sdlc/scripts/pipeline.py guard-shell --format copilot",
                        "guard-protected": "ai-sdlc/scripts/pipeline.py guard-protected --format copilot",
                        "guard-adr": "ai-sdlc/scripts/pipeline.py guard-adr --format copilot"}
    try:
        entries = json.loads((root / ".github" / "hooks" / "guard.json").read_text(encoding="utf-8-sig"))["hooks"]["PreToolUse"]
        have = {_strip_launcher(e.get("command")) for e in entries}
        missing = [n for n, c in copilot_commands.items() if c not in have]
        add("Copilot hook file .github/hooks/guard.json lists the three guard commands", not missing,
            "missing: " + ", ".join(missing))
    except FileNotFoundError:   # init installs this file from ai-sdlc/hooks/copilot/guard.json
        add("Copilot hook file .github/hooks/guard.json lists the three guard commands", False,
            ".github/hooks/guard.json is missing; run python ai-sdlc/scripts/aisdlc.py init, or restore it from git (git checkout -- .github/hooks/guard.json); see ADR-010")
    except (OSError, ValueError, KeyError, AttributeError) as e:
        add("Copilot hook file .github/hooks/guard.json lists the three guard commands", False, f"{type(e).__name__}")

    return {"passed": all(c["ok"] for c in checks), "checks": checks}


def format_text(r: dict[str, Any]) -> str:
    lines = [f"{'PASS' if c['ok'] else 'FAIL'}  {c['name']}" + (f"  ({c['detail']})" if c["detail"] and not c["ok"] else "")
             for c in r["checks"]]
    lines.append("guard-selftest: " + ("PASS" if r["passed"] else "FAIL (the guard may not be working)"))
    return "\n".join(lines)
