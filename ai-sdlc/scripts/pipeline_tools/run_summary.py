"""ADR-009: summarise an agent run from Kiro's own session files, after the fact.

Reads `<kiro home>/sessions/<workspace id>/<session id>/session.json` and `messages.jsonl` read-only
(never takes or changes the lock file) and returns derived numbers only. No message text, command
arguments or tool results are copied into the result: every string that reaches the output is a
number, or a name that passes an allowlist pattern, or a repo-relative path inside the repo.
"""
from __future__ import annotations

import json
import os
import re
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .common import repo_root
from .guard_shell import _split

SUPPORTED_SCHEMA, SUPPORTED_MODEL = "1.0.0", 1
FORMAT_MSG = "Kiro session format changed; summary may be wrong"
KNOWN_TYPES = {"user", "assistant", "turn_start", "turn_end", "tool_call", "tool_result", "usage_summary",
               "session_metadata", "ContextualHookInvoked", "sub_agent_start", "sub_agent_complete", "session_event",
               "session_start", "steering_inclusion", "agent_note", "pending_interaction", "interaction_resolved"}
REQUIRED_TYPES = ("turn_start", "usage_summary", "tool_call")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,40}$")
HOOK_RE = re.compile(r"^[A-Za-z0-9 ,.()_:/-]{1,80}$")
LABEL_RE = re.compile(r"^[A-Za-z0-9-]{1,40}$")
SESSION_RE = re.compile(r"^sess_[0-9a-f-]{36}$")
GUARD_RE = re.compile(r"Blocked by guard rule (IR-\d)")
SHELL_TOOLS = {"execute_pwsh", "execute_bash"}
UNKNOWN_LIMIT = 0.10
OTHER = "<other>"


class SummaryError(Exception):
    """Bad input. The message is fixed text and never echoes data from the session file."""


def _safe(value: Any, rx: re.Pattern = NAME_RE) -> str:
    return value if isinstance(value, str) and rx.match(value) else OTHER


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _parse_time(text: Any) -> datetime | None:
    if not isinstance(text, str):
        return None
    try:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _bound(text: str | None) -> datetime | None:
    if text is None:
        return None
    t = _parse_time(text)
    if t is None:
        raise SummaryError("invalid time: use an ISO time such as 2026-11-25T11:08:25Z")
    return t


def _norm(p: str) -> str:
    return p.replace("\\", "/").rstrip("/")


def _rel_path(path: Any, root: Path) -> str | None:
    """Repo-relative path for a path inside the repo, else None."""
    if not isinstance(path, str) or not path or len(path) > 400:
        return None
    p, r = _norm(path), _norm(str(root))
    if re.match(r"^([A-Za-z]:)?/", p):
        if p.lower() != r.lower() and not p.lower().startswith(r.lower() + "/"):
            return None
        p = p[len(r):].lstrip("/")
    while p.startswith("./"):
        p = p[2:]
    if not p or ".." in p.split("/") or len(p) >= 200:
        return None
    return p


def _kiro_home(kiro_home: Path | None) -> Path:
    if kiro_home is not None:
        return Path(kiro_home)
    return Path(os.environ.get("KIRO_HOME") or (Path.home() / ".kiro"))


def find_sessions(kiro_home: Path | None = None, root: Path | None = None) -> list[Path]:
    """Every session folder whose `workspacePaths` holds the root and that has a `messages.jsonl` (unordered)."""
    root = root or repo_root()
    base = _kiro_home(kiro_home) / "sessions"
    want = _norm(str(root)).lower()
    found: list[Path] = []
    for sj in base.glob("*/*/session.json") if base.is_dir() else []:
        try:
            paths = json.loads(sj.read_text(encoding="utf-8-sig")).get("workspacePaths") or []
        except (OSError, ValueError, AttributeError):
            continue
        if any(isinstance(x, str) and _norm(x).lower() == want for x in paths) and (sj.parent / "messages.jsonl").exists():
            found.append(sj.parent)
    return found


def find_session(session: str, kiro_home: Path | None = None, root: Path | None = None) -> Path:
    found = find_sessions(kiro_home, root)
    if session != "latest":
        found = [f for f in found if f.name == session]
    if not found:
        raise SummaryError("no Kiro session found for this repository")
    return max(found, key=lambda f: (f / "messages.jsonl").stat().st_mtime)


def _nonneg(v: Any, cap: float) -> float:
    """A finite number clamped to 0..cap; anything else (text, NaN, infinity, negative) is 0."""
    n = _num(v)
    return n if n is not None and 0 <= n <= cap else 0.0


def read_turns(folder: Path) -> dict[str, Any]:
    """Per-turn usage for `usage-log`: one entry per `usage_summary` record, oldest first.

    Returns derived numbers only: `turns` (start, end as datetimes or None, credits, elapsed_ms, tools,
    status), `split` (last creditSplit as main/delegated/auxiliary, or None), `context` (last context
    percentage or None) and `problems` (fixed texts). Never raises on bad content."""
    folder = Path(folder)
    problems: list[str] = []
    try:
        meta = json.loads((folder / "session.json").read_text(encoding="utf-8-sig"))
        if not isinstance(meta, dict):
            raise ValueError
    except (OSError, ValueError):
        meta = {}
        problems.append("session.json is missing or unreadable")
    if meta and (meta.get("schemaVersion") != SUPPORTED_SCHEMA or meta.get("dataModelVersion") != SUPPORTED_MODEL):
        problems.append(FORMAT_MSG)
    turns: list[dict[str, Any]] = []
    split: dict[str, float] | None = None
    context: float | None = None
    try:
        raw = (folder / "messages.jsonl").read_bytes()
    except OSError:
        raw = b""
        problems.append("messages.jsonl is missing or unreadable")
    for line in raw.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        p = d.get("payload") if isinstance(d, dict) else None
        if not isinstance(p, dict):
            continue
        typ = p.get("type")
        if typ == "usage_summary":
            summaries = [s for s in (p.get("promptTurnSummaries") or []) if isinstance(s, dict)]
            credits = sum(_nonneg(s.get("usage"), 1e9) for s in summaries)
            tools = sum(len(s["usedTools"]) for s in summaries if isinstance(s.get("usedTools"), list))
            elapsed = _nonneg(p.get("elapsedTime"), 7 * 24 * 3600 * 1000)
            end = _parse_time(d.get("timestamp"))
            try:
                start = end - timedelta(milliseconds=elapsed) if end else None
            except (OverflowError, ValueError):
                start = None
            turns.append({"start": start, "end": end, "credits": credits, "elapsed_ms": elapsed,
                          "tools": tools, "status": _safe(p.get("status"))})
        elif typ == "session_metadata" and p.get("key") == "creditSplit" and isinstance(p.get("value"), dict):
            split = {k: _num(p["value"].get(k)) or 0.0 for k in ("main", "delegated", "auxiliary")}
        elif typ == "session_metadata" and p.get("key") == "contextUsage" and isinstance(p.get("value"), dict):
            n = _num(p["value"].get("usagePercentage"))
            if n is not None:
                context = n
    return {"turns": turns, "split": split, "context": context, "problems": problems}


def _stats(values: list[float]) -> dict[str, float]:
    if not values:
        return {"count": 0, "min": 0, "median": 0, "max": 0, "first_third_mean": 0, "last_third_mean": 0}
    k = max(1, len(values) // 3)
    return {"count": len(values), "min": min(values), "median": statistics.median(values), "max": max(values),
            "first_third_mean": sum(values[:k]) / k, "last_third_mean": sum(values[-k:]) / k}


SCRIPT_KEYWORDS = {"if", "else", "elseif", "foreach", "for", "while", "do", "until", "switch", "function", "return",
                   "try", "catch", "finally", "param", "begin", "process", "end", "break", "continue", "throw"}
NOT_A_COMMAND_START = ("$", "@", "[", "-", "%", "!", "#", "=", "+", "*", "<", ">", "|")


def _shell_name(seg: Any) -> str:
    """The command name of a segment, only if the token itself matches the allowlist.

    Not command-like tokens (variables, quoted strings, script keywords, numbers) are ignored.
    A path or NAME=value token that looks like a command shows as <other>.
    """
    for text, quoted in seg.tokens:
        if text.startswith("$") and "=" in text and not quoted:
            continue
        if quoted or not text or text[0] in NOT_A_COMMAND_START or text[0].isdigit() or text.lower() in SCRIPT_KEYWORDS:
            return ""
        name = text[:-4] if text.lower().endswith(".exe") else text
        return name.lower() if NAME_RE.match(name) else OTHER
    return ""


def _split_names(command: Any) -> list[str]:
    if not isinstance(command, str):
        return []
    return [n for n in (_shell_name(seg) for seg in _split(command)) if n]


def summarize(folder: Path, root: Path | None = None, start: str | None = None, end: str | None = None,
              force: bool = False) -> dict[str, Any]:
    root = root or repo_root()
    t0, t1 = _bound(start), _bound(end)
    folder = Path(folder)
    problems: list[str] = []
    models: set[str] = set()

    try:
        meta = json.loads((folder / "session.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        meta = {}
        problems.append("session.json is missing or unreadable")
    if meta.get("schemaVersion") != SUPPORTED_SCHEMA or meta.get("dataModelVersion") != SUPPORTED_MODEL:
        problems.append(FORMAT_MSG)
    if meta.get("modelId"):
        models.add(_safe(meta.get("modelId")))

    def inside(ts: datetime | None) -> bool:
        if t0 is None and t1 is None:
            return True
        if ts is None:
            return False
        return (t0 is None or ts >= t0) and (t1 is None or ts <= t1)

    total = skipped = unknown = 0
    seen_types: Counter = Counter()
    usage_numeric_anywhere = False
    call_names: dict[str, str] = {}
    turns = human = elapsed = 0
    per_turn: list[float] = []
    ctx: list[float] = []
    splits: list[tuple[datetime | None, dict]] = []
    calls: Counter = Counter()
    failed: Counter = Counter()
    denied: Counter = Counter()
    shell: Counter = Counter()
    reads: Counter = Counter()
    briefs: list[int] = []
    sub_status: Counter = Counter()
    hooks: Counter = Counter()
    guard: Counter = Counter()
    sub_count = 0

    try:
        raw = (folder / "messages.jsonl").read_bytes()
    except OSError:
        raw = b""
        problems.append("messages.jsonl is missing or unreadable")
    for line in raw.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        total += 1
        try:
            d = json.loads(line)
        except ValueError:
            skipped += 1
            continue
        p = d.get("payload") if isinstance(d, dict) else None
        if not isinstance(p, dict):
            skipped += 1
            continue
        typ = p.get("type")
        if typ not in KNOWN_TYPES:
            unknown += 1
            continue
        seen_types[typ] += 1
        ts = _parse_time(d.get("timestamp"))
        if typ == "tool_call" and isinstance(p.get("toolCallId"), str):
            call_names[p["toolCallId"]] = _safe(p.get("toolName"))
        if typ == "usage_summary":
            for s in p.get("promptTurnSummaries") or []:
                if isinstance(s, dict) and _num(s.get("usage")) is not None:
                    usage_numeric_anywhere = True
        if typ == "session_metadata" and p.get("key") == "creditSplit" and isinstance(p.get("value"), dict):
            splits.append((ts, p["value"]))
        if not inside(ts):
            continue
        if typ == "turn_start":
            turns += 1
        elif typ == "user":
            human += 1
        elif typ == "assistant":
            if p.get("reasoningModelId"):
                models.add(_safe(p.get("reasoningModelId")))
        elif typ == "usage_summary":
            credit = 0.0
            for s in p.get("promptTurnSummaries") or []:
                n = _num(s.get("usage")) if isinstance(s, dict) else None
                credit += n or 0.0
            per_turn.append(credit)
            e = _num(p.get("elapsedTime"))
            elapsed += int(e) if e else 0
        elif typ == "session_metadata" and p.get("key") == "contextUsage" and isinstance(p.get("value"), dict):
            n = _num(p["value"].get("usagePercentage"))
            if n is not None:
                ctx.append(n)
        elif typ == "tool_call":
            name = _safe(p.get("toolName"))
            calls[name] += 1
            args = p.get("args") if isinstance(p.get("args"), dict) else {}
            if p.get("toolName") in SHELL_TOOLS:
                for n in _split_names(args.get("command")):
                    shell[n] += 1
            if p.get("toolName") == "read_file":
                rel = _rel_path(args.get("path"), root)
                if rel:
                    reads[rel] += 1
        elif typ == "tool_result":
            status = p.get("status")
            if p.get("success") is False:
                name = call_names.get(p.get("toolCallId"), OTHER)
                (denied if status == "denied" else failed)[name] += 1
            content = p.get("content")
            if isinstance(content, str):
                for rule in GUARD_RE.findall(content):
                    guard[rule] += 1
        elif typ == "ContextualHookInvoked":
            hooks[_safe(p.get("name"), HOOK_RE)] += 1
        elif typ == "sub_agent_start":
            sub_count += 1
            prompt = p.get("prompt")
            briefs.append(len(prompt) if isinstance(prompt, str) else 0)
        elif typ == "sub_agent_complete":
            sub_status[_safe(p.get("status"))] += 1

    # Structure checks (D6).
    for t in REQUIRED_TYPES:
        if seen_types[t] == 0:
            problems.append(f"required event type missing: {t}")
    if seen_types["usage_summary"] and not usage_numeric_anywhere:
        problems.append("usage_summary events carry no numeric credits")
    if total and (skipped + unknown) / total > UNKNOWN_LIMIT:
        problems.append("more than 10 percent of lines are unreadable or unknown")

    def split_at(limit: datetime | None, strict: bool) -> dict[str, float]:
        best: dict[str, float] = {}
        for ts, v in splits:
            if limit is not None and (ts is None or (ts >= limit if strict else ts > limit)):
                continue
            best = {k: _num(v.get(k)) or 0.0 for k in ("main", "delegated", "auxiliary")}
        return best

    warnings: list[str] = []
    if splits:
        hi = split_at(t1, strict=False) if t1 else split_at(None, strict=False)
        lo = split_at(t0, strict=True) if t0 else {}
        cost = {k: max(0.0, hi.get(k, 0.0) - lo.get(k, 0.0)) for k in ("main", "delegated", "auxiliary")}
    else:
        cost = {"main": sum(per_turn), "delegated": 0.0, "auxiliary": 0.0}
        if turns:
            warnings.append("no creditSplit found; main credits are the sum of per-turn usage")
    cost["total"] = cost["main"] + cost["delegated"] + cost["auxiliary"]
    if turns and cost["total"] == 0 and sum(per_turn) == 0:
        problems.append(f"no credits found for {turns} turns")

    errors: list[str] = []
    if force:
        warnings += problems
    else:
        errors = problems

    return {
        "session": folder.name if SESSION_RE.match(folder.name) else OTHER,
        "window": {"start": start, "end": end},
        "models": sorted(models),
        "lines": {"total": total, "skipped": skipped, "unknown": unknown},
        "turns": turns,
        "human_messages": human,
        "cost": {**cost, "per_turn": _stats(per_turn), "elapsed_ms": elapsed,
                 "context_pct_end": ctx[-1] if ctx else 0, "context_pct_peak": max(ctx) if ctx else 0},
        "tools": {"calls": dict(calls), "failed": dict(failed), "denied": dict(denied), "shell_commands": dict(shell),
                  "repeated_reads": {k: v for k, v in reads.items() if v >= 2}},
        "sub_agents": {"count": sub_count,
                       "brief_chars": {"min": min(briefs) if briefs else 0, "median": statistics.median(briefs) if briefs else 0,
                                       "max": max(briefs) if briefs else 0},
                       "statuses": dict(sub_status)},
        "hooks": {"invocations": dict(hooks), "guard_denials": dict(guard)},
        "warnings": warnings,
        "errors": errors,
        "exit_code": 3 if errors else 0,
    }


def _fmt(n: Any) -> str:
    return f"{n:.2f}" if isinstance(n, float) else str(n)


def _kv(d: dict) -> str:
    return ", ".join(f"{k} {_fmt(v)}" for k, v in sorted(d.items())) or "none"


def format_text(r: dict[str, Any]) -> str:
    c, t, s, h = r["cost"], r["tools"], r["sub_agents"], r["hooks"]
    pt = c["per_turn"]
    lines = [
        f"Session {r['session']}  window {r['window']['start'] or 'start'} to {r['window']['end'] or 'end'}",
        f"Models: {', '.join(r['models']) or 'none'}",
        f"Lines: {r['lines']['total']} (skipped {r['lines']['skipped']}, unknown {r['lines']['unknown']})",
        f"Turns {r['turns']}, human messages {r['human_messages']}",
        f"Credits: total {_fmt(c['total'])} = main {_fmt(c['main'])} + delegated {_fmt(c['delegated'])} + auxiliary {_fmt(c['auxiliary'])}",
        f"Per turn (main): n {pt['count']}, min {_fmt(pt['min'])}, median {_fmt(pt['median'])}, max {_fmt(pt['max'])}, "
        f"first third mean {_fmt(pt['first_third_mean'])}, last third mean {_fmt(pt['last_third_mean'])} (session-length effect)",
        f"Elapsed ms {c['elapsed_ms']}; context use end {_fmt(c['context_pct_end'])}%, peak {_fmt(c['context_pct_peak'])}%",
        f"Tool calls: {_kv(t['calls'])}",
        f"Failed results: {_kv(t['failed'])}; denied: {_kv(t['denied'])}",
        f"Shell command names: {_kv(t['shell_commands'])}",
        f"Files read 2+ times: {_kv(t['repeated_reads'])}",
        f"Sub-agents: {s['count']}, brief chars min {s['brief_chars']['min']}, median {_fmt(s['brief_chars']['median'])}, "
        f"max {s['brief_chars']['max']}; statuses {_kv(s['statuses'])}",
        f"Hooks: {_kv(h['invocations'])}; guard denials: {_kv(h['guard_denials'])}",
    ]
    lines += [f"WARNING: {w}" for w in r["warnings"]] + [f"ERROR: {e}" for e in r["errors"]]
    return "\n".join(lines)


MANUAL_SECTIONS = """

## Phase windows
(times of each gate, for --from and --to)

## Quality and process (fill from `python ai-sdlc/scripts/pipeline.py status|gate|plan|traceability --json`)
- Gates passed first time:
- Review findings by severity:
- Re-review rounds:
- Tests passing:
- Human interventions:
- Rework loops:
"""


def write_summary(result: dict[str, Any], label: str, out_dir: Path) -> Path:
    if not isinstance(label, str) or not LABEL_RE.match(label):
        raise SummaryError("label must be 1 to 40 characters from A-Z, a-z, 0-9 and the hyphen")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{datetime.now(timezone.utc):%Y-%m-%d}-{label}.md"
    if path.exists():
        raise SummaryError("a summary with this date and label already exists")
    path.write_text(f"# Run summary {label}\n\n" + format_text(result) + MANUAL_SECTIONS, encoding="utf-8", newline="\n")
    return path
