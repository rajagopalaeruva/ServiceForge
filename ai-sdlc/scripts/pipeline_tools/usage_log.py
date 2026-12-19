"""Usage log: credits, agent time and tool calls per turn and per workflow stage, from Kiro's own session files.

Writes `sdlc-docs/usage-log.md` (rewritten each run, git-ignored). Runs by hand
(`pipeline.py usage-log`) or from the Stop hook (`pipeline.py usage-log --hook`, which never fails,
prints nothing and always exits 0). Reads the session files read-only. Only numbers, timestamps and
allowlisted names are written: no message text, arguments, notes, exception text or absolute paths.
Kiro does not record tokens, only credits.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import re
from . import run_summary
from . import trace as tr
from .common import repo_root
from .run_summary import SESSION_RE, SummaryError, _parse_time, _safe, read_turns

MAX_HOOK_BYTES = 20 * 1024 * 1024
MAX_HOOK_SESSIONS = 20
MAX_HOOK_TOTAL_BYTES = 100 * 1024 * 1024
LOG_REL = Path("sdlc-docs") / "usage-log.md"
WORKFLOWS_REL = Path("sdlc-docs") / "state" / "workflows"
OUTSIDE = "outside stages"
REASONS = {
    "no_session": "no Kiro session found for this repository",
    "no_file": "session file not found",
    "large": "skipped: large session file or too many sessions in range, run `python ai-sdlc/scripts/pipeline.py usage-log` by hand",
    "no_usage": "the session has no usage records yet",
    "error": "the session file could not be read",
}


def find_by_id(session_id: str, kiro_home: Path | None = None) -> Path | None:
    """Direct lookup `sessions/*/<id>/` (no scan of every session.json). None unless the id looks like a session id."""
    if not isinstance(session_id, str) or not SESSION_RE.match(session_id):
        return None
    base = run_summary._kiro_home(kiro_home) / "sessions"
    if not base.is_dir():
        return None
    for folder in base.glob(f"*/{session_id}"):
        if (folder / "messages.jsonl").is_file():
            return folder
    return None


def _hook_session_id(stdin_text: str) -> str:
    try:
        d = json.loads(stdin_text or "{}")
    except ValueError:
        return ""
    sid = d.get("session_id") if isinstance(d, dict) else None
    return sid if isinstance(sid, str) else ""


def stage_windows(root: Path, now: datetime) -> list[tuple[datetime, datetime, str, str]]:
    """(start, end, workflow id, stage id) per stage with a start time.

    State keeps only the last attempt's started/completed (rework resets them), so the window starts at
    `first_started` (or `started`) and ends at `completed`, or at `now` while the stage is open."""
    out: list[tuple[datetime, datetime, str, str]] = []
    base = Path(root) / WORKFLOWS_REL
    if not base.is_dir():
        return out
    for sj in sorted(base.glob("*/state.json")):
        try:
            s = json.loads(sj.read_text(encoding="utf-8-sig"))
            stages = s["stages"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not isinstance(stages, list):
            continue
        wf = _safe(sj.parent.name)
        for st in stages:
            if not isinstance(st, dict):
                continue
            a = _parse_time(st.get("first_started")) or _parse_time(st.get("started"))
            if a is None:
                continue
            b = _parse_time(st.get("completed")) or now
            out.append((a, max(a, b), wf, _safe(st.get("id"))))
    return out


def _largest_overlap(start: datetime, end: datetime, windows) -> tuple[datetime, datetime, str, str] | None:
    """The window the turn (start to end) overlaps for the longest time; a tie goes to the later-started window.
    None when no window overlaps it for more than zero seconds (F8-8: a turn that starts just before a stage and does
    its work inside it belongs to the stage)."""
    hit, best = None, 0.0
    for w in windows:
        ov = (min(end, w[1]) - max(start, w[0])).total_seconds()
        if ov > 0 and (ov > best or (ov == best and w[0] >= hit[0])):
            hit, best = w, ov
    return hit


def attribute(turns: list[dict[str, Any]], windows: list[tuple[datetime, datetime, str, str]]) -> dict[tuple[str, str], dict[str, Any]]:
    """Credits per (workflow, stage). A turn counts once, in the window it overlaps for the longest time (F8-8); a tie
    goes to the later-started window. A turn that overlaps no window (zero length, or it only touches one) goes to the
    latest-started window containing its start time.

    A turn that starts inside a workflow's range (its earliest stage start to its latest completion) but in no stage
    window is a human wait: it goes to the stage of that workflow that completed most recently before the turn (F2-20).
    A turn before the first start or after the last completion of every workflow stays `outside stages`.
    A turn may carry a `session` name; each row counts the distinct sessions in `sessions`."""
    ranges: dict[str, tuple[datetime, datetime]] = {}
    for a, b, wf, _ in windows:
        lo, hi = ranges.get(wf, (a, b))
        ranges[wf] = (min(lo, a), max(hi, b))
    acc: dict[tuple[str, str], dict[str, Any]] = {}
    for t in turns:
        start = t["start"] or t["end"]
        hit = None
        if start is not None:
            hit = _largest_overlap(start, t["end"] or start, windows)
            if hit is None:
                for w in windows:
                    if w[0] <= start <= w[1] and (hit is None or w[0] >= hit[0]):
                        hit = w
            if hit is None:
                for w in windows:
                    if w[1] < start <= ranges[w[2]][1] and (hit is None or (w[1], w[0]) > (hit[1], hit[0])):
                        hit = w
        key = (hit[2], hit[3]) if hit else ("", OUTSIDE)
        row = acc.setdefault(key, {"turns": 0, "credits": 0.0, "seconds": 0.0, "tools": 0, "names": set()})
        row["turns"] += 1
        row["credits"] += t["credits"]
        row["seconds"] += t["elapsed_ms"] / 1000
        row["tools"] += t["tools"]
        row["names"].add(t.get("session") or "")
    for row in acc.values():
        row["sessions"] = len(row.pop("names"))
    return acc


def in_ranges(turn: dict[str, Any], windows) -> bool:
    start = turn["start"] or turn["end"]
    if start is None:
        return False
    spans: dict[str, list[datetime]] = {}
    for a, b, wf, _ in windows:
        s = spans.setdefault(wf, [a, b])
        s[0], s[1] = min(s[0], a), max(s[1], b)
    return any(lo <= start <= hi for lo, hi in spans.values())


def _range_start(windows, now: datetime, hook: bool) -> datetime:
    """Earliest time a session can still matter. By hand: the earliest stage start of any workflow. In hook mode: the
    earliest start of the workflows that still have an open stage, or, when none is open, the start of the workflow that
    completed last (F3-20: using its completion time read only the current session, so the table lost the whole run).
    Finished workflows from weeks ago would otherwise let every session pass."""
    if hook:
        open_wf = {w[2] for w in windows if w[1] >= now}
        if not open_wf:
            open_wf = {max(windows, key=lambda w: w[1])[2]}
        return min(w[0] for w in windows if w[2] in open_wf)
    return min(w[0] for w in windows)


def collect_other_sessions(root: Path, kiro_home: Path | None, windows, selected: Path | None, hook: bool,
                           now: datetime | None = None) -> tuple[list[dict[str, Any]], int, bool]:
    """Turns of the other sessions that can overlap the workflow ranges: (turns, sessions read, over the hook cap).
    A session with at least one turn in a range contributes all its turns (those outside every range are listed as
    `outside stages`); a session with none contributes nothing.

    Sessions whose `messages.jsonl` was last written before the range start (see `_range_start`) are skipped without
    reading (mtime filter; hook and manual mode). In hook mode the other sessions that pass (the selected session is not
    counted) are capped at MAX_HOOK_SESSIONS files and MAX_HOOK_TOTAL_BYTES; above that nothing is read and `over` is True."""
    if not windows:
        return [], 0, False
    lo = _range_start(windows, now or datetime.now(timezone.utc), hook)
    cands: list[tuple[float, int, Path]] = []
    for f in run_summary.find_sessions(kiro_home, root):
        if selected is not None and f == selected:
            continue
        try:
            st = (f / "messages.jsonl").stat()
        except OSError:
            continue
        if st.st_mtime < lo.timestamp():
            continue
        cands.append((st.st_mtime, st.st_size, f))
    if hook and (len(cands) > MAX_HOOK_SESSIONS or sum(c[1] for c in cands) > MAX_HOOK_TOTAL_BYTES):
        return [], 0, True
    out: list[dict[str, Any]] = []
    n = 0
    for _, _, f in sorted(cands, reverse=True):
        n += 1
        turns = read_turns(f)["turns"]
        if any(in_ranges(t, windows) for t in turns):  # F8-8: then all its turns, so the table adds up to the session
            out.extend(dict(t, session=f.name) for t in turns)
    return out, n, False


def _ts(t: datetime | None) -> str:
    try:
        return t.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if t else "unknown"
    except (OverflowError, ValueError, OSError):
        return "unknown"


def render(session: str, data: dict[str, Any] | None, reason: str | None, windows, now: datetime,
           other_turns: list[dict[str, Any]] | None = None, others_read: int = 0, unpinned: bool = False) -> str:
    out = [
        "# Usage log",
        "",
        "Written by `python ai-sdlc/scripts/pipeline.py usage-log` (Stop hook `usage-log`) from the session's",
        "`usage_summary` records in `~/.kiro/sessions/`. Credits only: Kiro does not record tokens. This file is",
        "rewritten each run and is git-ignored. The hook can run before the last turn's record is saved, so run",
        "the command once by hand at the end of a run.",
        "",
        f"- Session: `{session}`",
        f"- Updated: {now.strftime('%Y-%m-%d %H:%M:%S')} UTC",
    ]
    if unpinned:  # F9-1
        out.append("- Note: this is the latest session of this folder, which may not be the session that ran the command. "
                   "Use `--session <id>` to read a given session.")
    if data is None:
        out.append(f"- Status: unavailable: {REASONS[reason or 'error']}")
        return "\n".join(out) + "\n"
    turns = data["turns"]
    per_turn_sum = sum(t["credits"] for t in turns)
    split = data["split"]
    out.append(f"- Turns: {len(turns)}")
    # F8-8: one total, the sum of the finished turns (the figure the table below uses). Kiro's session meter
    # (`creditSplit`) is updated while a turn runs, so it can be ahead by the turn still open.
    out.append(f"- Credits used: {per_turn_sum:.2f}")
    if split:
        meter = sum(split.values())
        if meter - per_turn_sum > 0.005:
            out.append(f"- Not in a finished turn yet: {meter - per_turn_sum:.2f} (session meter {meter:.2f}: main {split['main']:.2f}, "
                       f"delegated {split['delegated']:.2f}, auxiliary {split['auxiliary']:.2f}). A turn is still open or its record is not saved; run the command again after it ends.")
    out.append(f"- Agent time: {sum(t['elapsed_ms'] for t in turns) / 60000:.1f} minutes")
    ctx = data["context"]
    out.append(f"- Latest context use: {ctx:.1f}%" if isinstance(ctx, (int, float)) else "- Latest context use: unavailable")
    for p in data["problems"]:
        out.append(f"- Warning: {p}")
    if not turns:
        out.append(f"- Status: {REASONS['no_usage']}")
        if not other_turns:
            return "\n".join(out) + "\n"
    out.append("- The lines above and the per-turn table describe the latest session only; the table per workflow and stage adds the other sessions in range.")
    out += ["", "## Per workflow and stage (approximate)", "",
            "A turn is counted once, in the stage window it overlaps for the longest time (a tie goes to the later-started",
            "window); a turn that overlaps no window is counted in the latest-started window that contains its start. Windows run",
            "from the first start of the stage to its completion (rework time is inside). A turn that starts between two",
            "stages of a workflow (a human wait, the approval, the commit work) is counted in the stage that completed most",
            "recently before it. This rule is approximate. A turn that spans two stages is not split. Turns before the first",
            "start or after the last completion of every workflow are listed as `outside stages`. The latest session is read",
            "in full; every other session of this repository that has a turn inside a workflow's date range is read in full",
            "too, so the Total row is the sum of the finished turns of the sessions read.", ""]
    if windows:
        lo, hi = min(w[0] for w in windows), max(w[1] for w in windows)
        # F4-12: "Sessions read" counts the sessions that have at least one turn in range; the files opened from disk are
        # a second figure (by hand the floor is the earliest start of any workflow, in hook mode the start of the open one).
        in_range = {t.get("session") for t in (other_turns or [])} | ({session} if any(in_ranges(t, windows) for t in turns) else set())
        out += [f"Sessions read: {len(in_range)} (range {_ts(lo)} to {_ts(hi)} UTC); files opened: {1 + others_read}",
                "In hook mode only sessions that overlap an open workflow are opened, so the rows of finished workflows can be lower than in a by-hand run.", ""]
    out += ["| Workflow | Stage | Sessions | Turns | Credits | Agent time (s) | Tool calls |", "|---|---|---:|---:|---:|---:|---:|"]
    acc = attribute([dict(t, session=session) for t in turns] + list(other_turns or []), windows)
    for (wf, stage), r in sorted(acc.items(), key=lambda kv: (kv[0][1] == OUTSIDE, kv[0])):
        out.append(f"| {wf or '-'} | {stage} | {int(r['sessions'])} | {int(r['turns'])} | {r['credits']:.2f} | {r['seconds']:.0f} | {int(r['tools'])} |")
    if acc:  # F8-8: the rows add up to the sessions read
        names = {t.get("session") for t in (other_turns or [])} | ({session} if turns else set())
        out.append(f"| **Total** | all | {len(names)} | {sum(int(r['turns']) for r in acc.values())} | {sum(r['credits'] for r in acc.values()):.2f} | "
                   f"{sum(r['seconds'] for r in acc.values()):.0f} | {sum(int(r['tools']) for r in acc.values())} |")
    if not turns:
        return "\n".join(out) + "\n"
    out += ["", "## Per turn", "",
            "| Turn | Ended (UTC) | Credits | Running total | Agent time (s) | Tool calls | Status |",
            "|---:|---|---:|---:|---:|---:|---|"]
    running = 0.0
    for i, t in enumerate(turns, 1):
        running += t["credits"]
        out.append(f"| {i} | {_ts(t['end'])} | {t['credits']:.2f} | {running:.2f} | {t['elapsed_ms'] / 1000:.0f} | {t['tools']} | {t['status']} |")
    return "\n".join(out) + "\n"


SUB_ID_RE = re.compile(r"[0-9a-fA-F-]{8,40}")


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_sub_agents(msgs: Path) -> list[dict[str, Any]]:
    """Finished sub-agent runs of one session file: agent name, status, start, end and delegated credits. Kiro puts no
    credits on `sub_agent_start` or `sub_agent_complete`; the cost is the growth of the cumulative `creditSplit.delegated`
    between the two times. `approximate` is set when another run overlaps (the growth is then shared). Prompt and
    response text are never read into the result."""
    starts: dict[str, tuple[datetime, str]] = {}
    ends: dict[str, tuple[datetime, str]] = {}
    hist: list[tuple[datetime, float]] = []
    try:
        with open(msgs, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"sub_agent_' not in line and '"creditSplit"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                    p = rec["payload"]
                except (ValueError, KeyError, TypeError):
                    continue
                if not isinstance(p, dict):
                    continue
                t = _parse_time(rec.get("timestamp"))
                if t is None:
                    continue
                typ = p.get("type")
                sid = str(p.get("subSessionId") or "")
                if typ == "session_metadata" and p.get("key") == "creditSplit" and isinstance(p.get("value"), dict):
                    v = p["value"].get("delegated")
                    if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
                        hist.append((t, float(v)))
                elif typ == "sub_agent_start" and SUB_ID_RE.fullmatch(sid):
                    starts[sid] = (t, _safe(p.get("subAgentName")))
                elif typ == "sub_agent_complete" and SUB_ID_RE.fullmatch(sid):
                    ends[sid] = (t, _safe(p.get("status")))
    except OSError:
        return []
    hist.sort(key=lambda h: h[0])

    def at(t: datetime) -> float:
        best = 0.0
        for ts, v in hist:
            if ts > t:
                break
            best = v
        return best

    runs = []
    for sid, (t0, name) in starts.items():
        if sid in ends and ends[sid][0] >= t0:
            t1, status = ends[sid]
            runs.append({"sub": sid, "agent": name, "status": status, "start": t0, "end": t1,
                         "credits": max(0.0, at(t1) - at(t0))})
    for r in runs:
        r["approximate"] = any(o is not r and o["start"] < r["end"] and r["start"] < o["end"] for o in runs)
    return sorted(runs, key=lambda r: r["start"])


def record_sub_agents(root: Path, folder: Path, windows) -> int:
    """Write one `sub-agent` event per finished run into the trace of the stage it started in (`trace-unassigned.log`
    when none), skipping runs already written. Returns the number written. Never raises."""
    try:
        if not tr.enabled():
            return 0
        base = tr.state_dir(root)
        runs = read_sub_agents(folder / "messages.jsonl")
        n = 0
        for r in runs:
            hit = [w for w in windows if w[0] <= r["start"] <= w[1]]
            wf, stage = (max(hit, key=lambda w: w[0])[2:] if hit else ("-", "-"))
            path = base / "workflows" / wf / "trace.log" if hit else base / "trace-unassigned.log"
            try:
                if f'"sub":"{r["sub"]}"' in path.read_text(encoding="utf-8", errors="replace"):
                    continue
            except OSError:
                pass
            attrs = {"sub": r["sub"], "agent": r["agent"], "status": r["status"], "start": _iso(r["start"]), "end": _iso(r["end"]),
                     "seconds": round((r["end"] - r["start"]).total_seconds(), 1), "delegated_credits": round(r["credits"], 4)}
            if r["approximate"]:
                attrs["approximate"] = True
            tr.append_event_line(path, tr.sub_agent_event(wf, stage, attrs, _iso(r["end"])))
            n += 1
        return n
    except Exception:
        return 0


def write_log(root: Path, text: str) -> Path:
    """Temp file in the same folder, then os.replace, with LF endings."""
    path = Path(root) / LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".usage-log-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def run(root: Path | None = None, session: str = "latest", hook: bool = False, stdin_text: str = "",
        kiro_home: Path | None = None, now: datetime | None = None) -> tuple[int, str]:
    """Returns (exit code, one-line message). In hook mode nothing is raised and the code is always 0."""
    root = Path(root) if root else repo_root()
    now = now or datetime.now(timezone.utc)
    try:
        return _run(root, session, hook, stdin_text, kiro_home, now)
    except BaseException as e:  # noqa: BLE001  (a hook must never fail; by hand, re-raise Ctrl-C)
        if isinstance(e, KeyboardInterrupt) and not hook:
            raise
        return (0 if hook else 2), "usage-log: could not write the log"


def _run(root: Path, session: str, hook: bool, stdin_text: str, kiro_home: Path | None, now: datetime) -> tuple[int, str]:
    folder: Path | None = None
    reason: str | None = None
    if hook:
        folder = find_by_id(_hook_session_id(stdin_text), kiro_home)
        session = "latest" if folder is None else folder.name
    elif session != "latest":
        folder = find_by_id(session, kiro_home)
    unpinned = folder is None  # F9-1: the session was not found by its id, so "latest of this folder" is read
    if folder is None:
        try:
            folder = run_summary.find_session(session, kiro_home, root)
        except SummaryError:
            reason = "no_session"
    data = None
    label = folder.name if folder is not None and SESSION_RE.match(folder.name) else "unknown"
    if folder is not None:
        msgs = folder / "messages.jsonl"
        if hook and msgs.is_file() and msgs.stat().st_size > MAX_HOOK_BYTES:
            reason = "large"
        else:
            data = read_turns(folder)
            if not data["turns"] and any(p.startswith("messages.jsonl") for p in data["problems"]):
                data, reason = None, "no_file"
    windows = stage_windows(root, now) if data else []
    others: list[dict[str, Any]] = []
    others_read = 0
    if data:
        others, others_read, over = collect_other_sessions(root, kiro_home, windows, folder, hook, now)
        if over:  # too many session files for a hook run: ask for the manual run
            if (Path(root) / LOG_REL).is_file():  # keep the last good log instead of replacing it with a status page
                return 0, f"usage-log: kept {LOG_REL.as_posix()} (too many sessions for a hook run)"
            data, reason, windows, others, others_read = None, "large", [], [], 0
    if data and folder is not None:
        record_sub_agents(root, folder, windows)  # G item 4 (never raises)
    text = render(label, data, reason, windows, now, others, others_read, unpinned)
    write_log(root, text)
    n = len(data["turns"]) if data else 0
    return 0, f"usage-log: wrote {LOG_REL.as_posix()} ({n} turns)" if data else f"usage-log: wrote {LOG_REL.as_posix()} (unavailable)"
