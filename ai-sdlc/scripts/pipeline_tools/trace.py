"""Trace of a run (fix loop 2, group G items 1 and 2). Standard library only. Written by the scripts, never by the model.

Files (JSON lines, named `.log` so `.gitignore` `*.log` covers them):
  <state>/workflows/<id>/trace.log   one event per line: guard deny and ask decisions, guard-allow-count, command runs
  <state>/trace-unassigned.log       the same events when no single open stage can be named
  <state>/guard-allow.log            one short line per allowed tool call: `<time> <tool>`; folded into counts at stage start/done
`<state>` is `sdlc-docs/state` under the repository root. `AISDLC_TRACE=0` turns every write off; `AISDLC_TRACE_DIR=<path>`
replaces `<state>` (tests and `guard-selftest` use one of them so they never write into a real workflow).

Events are OTel-shaped: {"ts", "trace_id" (workflow id), "span" (stage), "name", "attrs"}. No arguments, no command text and
no path ever goes into an event: a guard event holds the rule id, the tier, the tool name and the basename of the command word.

The hook path must never lose or delay a decision: `after_decision` is called after the decision has been written and
flushed, and it gives the write a budget of BUDGET seconds in a daemon thread.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BUDGET = 0.2                    # seconds a trace write may take after the decision is flushed
ALLOW_CAP = 256 * 1024          # bytes: above this the guard stops appending to guard-allow.log
_NAME = re.compile(r"[A-Za-z0-9_.+:-]{1,40}")
_RULE = re.compile(r"\b(IR-\d+)\b")


def enabled() -> bool:
    return os.environ.get("AISDLC_TRACE", "1") != "0"


def state_dir(root: Path) -> Path:
    override = os.environ.get("AISDLC_TRACE_DIR")
    return Path(override) if override else Path(root) / "sdlc-docs" / "state"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe(value: Any) -> str:
    s = str(value or "")
    return s if _NAME.fullmatch(s) else "other"


def command_word(command: str) -> str:
    """Basename of the first word of a command, with any path or user name removed ('' when there is none)."""
    text = (command or "").strip()
    if text.startswith("&"):   # PowerShell call operator
        text = text[1:].lstrip()
    if text[:1] in ("\"", "'"):   # a quoted path may hold spaces: take up to the closing quote
        end = text.find(text[0], 1)
        word = text[1:end] if end > 0 else ""
    else:
        word = text.split(None, 1)[0] if text else ""
    return _safe(word.replace("\\", "/").rsplit("/", 1)[-1]) if word else ""


def classify(code: int, out: str, err: str) -> tuple[str, str, str]:
    """(tier, rule, event name) of a guard result in the Kiro format (before any Copilot translation)."""
    if code == 2:
        if "the guard failed" in (err or ""):
            return "deny", "guard-failure", "guard-failure"
        m = _RULE.search(err or "")
        return "deny", (m.group(1) if m else "unknown"), "guard-decision"
    if '"permissionDecision":"ask"' in (out or ""):
        m = _RULE.search(out)
        if m:
            return "ask", m.group(1), "guard-decision"
        return "ask", ("ADR-accepted" if "accepted and immutable" in out else "unknown"), "guard-decision"
    return "allow", "", "guard-decision"


def _append(path: Path, text: str) -> None:
    """Append one chunk so that two processes appending at once lose nothing. POSIX O_APPEND is atomic; the Windows C
    runtime emulates it (seek to the end, then write), which loses lines when two processes race, so there a one-byte
    lock at offset 0 serialises the writers (checked by a four-process test)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
    try:
        if os.name == "nt":
            import msvcrt
            for _ in range(300):
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(0.001)
            else:
                raise OSError("trace file is locked")
            try:
                os.lseek(fd, 0, os.SEEK_END)
                os.write(fd, data)
            finally:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            os.write(fd, data)
    finally:
        os.close(fd)


def _event(trace_id: str, span: str, name: str, attrs: dict[str, Any], ts: str | None = None) -> str:
    return json.dumps({"ts": ts or now_iso(), "trace_id": trace_id, "span": span, "name": name, "attrs": attrs},
                      separators=(",", ":")) + "\n"


def open_stage(base: Path) -> tuple[str, str] | None:
    """(workflow id, stage id) when exactly one workflow has exactly one stage `in_progress`, else None."""
    found: list[tuple[str, str]] = []
    try:
        folders = sorted((Path(base) / "workflows").iterdir())[:200]
    except OSError:
        return None
    for f in folders:
        try:
            s = json.loads((f / "state.json").read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        for st in s.get("stages", []) if isinstance(s, dict) else []:
            if isinstance(st, dict) and st.get("status") == "in_progress":
                found.append((f.name, str(st.get("id"))))
    return found[0] if len(found) == 1 else None


def write_event(base: Path, name: str, attrs: dict[str, Any]) -> None:
    """Append one event to the trace of the one open stage, or to trace-unassigned.log."""
    where = open_stage(base)
    if where:
        _append(Path(base) / "workflows" / where[0] / "trace.log", _event(where[0], where[1], name, attrs))
    else:
        _append(Path(base) / "trace-unassigned.log", _event("-", "-", name, attrs))


def _payload(raw: str) -> tuple[str, str]:
    """(tool name, command word) from the hook JSON; ('other', '') when it cannot be read."""
    try:
        data = json.loads(raw)
        tool = _safe(data.get("tool_name") or data.get("toolName"))
        ti = data.get("tool_input") or data.get("toolArgs") or {}
        cmd = ti.get("command") if isinstance(ti, dict) else ""
        return tool, (command_word(str(cmd)) if cmd else "")
    except (ValueError, AttributeError):
        return "other", ""


def _count_allow(base: Path, tool: str) -> None:
    path = Path(base) / "guard-allow.log"
    try:
        if path.stat().st_size > ALLOW_CAP:
            return
    except OSError:
        pass
    line = f"{now_iso()} {tool}\n"
    for attempt in range(5):   # a fold that renames the file at this moment makes open() fail once on Windows: retry
        try:
            _append(path, line)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.005)


def _record(root: Path, kind: str, raw: str, code: int, out: str, err: str) -> None:
    base = state_dir(root)
    tier, rule, name = classify(code, out, err)
    tool, cmd = _payload(raw)
    if tier == "allow":
        _count_allow(base, tool)
        return
    attrs: dict[str, Any] = {"guard": kind, "tier": tier, "rule": rule, "tool": tool}
    if cmd:
        attrs["command"] = cmd
    write_event(base, name, attrs)


def after_decision(root: Path, kind: str, raw: str, code: int, out: str, err: str) -> bool:
    """Record a guard decision. Call it AFTER the decision is written and flushed. Never raises. Returns True when the
    write is still running (the caller then leaves with os._exit so a stalled write cannot hold the hook)."""
    if not enabled():
        return False

    def work() -> None:
        try:
            _record(root, kind, raw, code, out, err)
        except Exception:
            pass

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(BUDGET)
    return t.is_alive()


def record_run_commands(base: Path, results: list[dict[str, Any]]) -> None:
    """One `run-commands` event per command: name, exit code, seconds, counts. Never raises."""
    if not enabled():
        return
    try:
        for r in results:
            attrs: dict[str, Any] = {"command": re.sub(r"[^A-Za-z0-9_.+:-]", "_", str(r.get("name") or ""))[:40], "exit": r.get("exit_code"),
                                     "seconds": r.get("seconds")}
            if isinstance(r.get("counts"), dict):
                attrs["counts"] = r["counts"]
            write_event(Path(base), "run-commands", attrs)
    except Exception:
        pass


def _parse(ts: str) -> datetime | None:
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def _windows(s: dict[str, Any]) -> list[tuple[str, datetime, datetime | None]]:
    """Stage windows of one workflow: from the first start of a stage to the first start of the next started stage
    (so the approval wait after `stage-done` belongs to its stage); the last started stage ends at its completion,
    or stays open while it runs."""
    rows = []
    for st in s.get("stages", []):
        if isinstance(st, dict):
            t0 = _parse(st.get("first_started") or st.get("started"))
            if t0:
                rows.append((str(st.get("id")), t0, _parse(st.get("completed"))))
    rows.sort(key=lambda r: r[1])
    out = []
    for i, (sid, t0, done) in enumerate(rows):
        end = rows[i + 1][1] if i + 1 < len(rows) else done
        out.append((sid, t0, end))
    return out


def fold_allow(base: Path, workflow_id: str, state: dict[str, Any]) -> str:
    """Fold guard-allow.log into `guard-allow-count` events (one per stage of this workflow, plus the rest in
    trace-unassigned.log). Rename first, then count, then delete: an append after the rename opens a new file, so no
    line is lost. Returns a short text for the caller. Never raises."""
    if not enabled():
        return ""
    try:
        base = Path(base)
        live = base / "guard-allow.log"
        if not live.exists():
            return ""
        capped = live.stat().st_size > ALLOW_CAP
        mine = base / f"guard-allow.fold-{os.getpid()}-{threading.get_ident()}.log"  # `.log`: covered by `*.log`
        os.replace(live, mine)
        wins = _windows(state)
        per: dict[tuple[str, str], int] = {}
        other: dict[str, int] = {}
        for line in mine.read_text(encoding="utf-8", errors="replace").splitlines():
            ts, _, tool = line.partition(" ")
            t = _parse(ts)
            if not t:
                continue
            tool = _safe(tool)
            hit = next((w for w in wins if t >= w[1] and (w[2] is None or t < w[2])), None)
            if hit:
                per[(hit[0], tool)] = per.get((hit[0], tool), 0) + 1
            else:
                other[tool] = other.get(tool, 0) + 1
        for stage in sorted({k[0] for k in per}):
            counts = {k[1]: v for k, v in per.items() if k[0] == stage}
            attrs: dict[str, Any] = {"allow": counts}
            if capped:
                attrs["capped"] = True
            _append(base / "workflows" / workflow_id / "trace.log", _event(workflow_id, stage, "guard-allow-count", attrs))
        if other or capped:
            attrs = {"allow": other}
            if capped:
                attrs["capped"] = True
            _append(base / "trace-unassigned.log", _event("-", "-", "guard-allow-count", attrs))
        try:
            mine.unlink()
        except OSError:
            pass
        return ""
    except Exception:
        return ""
