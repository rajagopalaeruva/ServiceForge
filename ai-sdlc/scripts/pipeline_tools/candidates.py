"""Candidate finder (final pass, step 3). Standard library only. Deterministic: the same input files give the same text.
`pipeline.py candidates <workflow-id>` reads one workflow folder and writes `candidates.md` in it: one row per signal that
fired (C-1, C-2, ...), with numbers and a pointer to the evidence file and place. A row never holds text from a note,
a prompt, an audit entry, a card or a log: only stage ids, rule ids, agent names, counts, times and fixed words.
Signals (S1 to S9) are described in `handoff/replay-truth.json` of the kit. A source that does not exist gives no rows.
The input is a dict `files` of relative name to text (`state.json`, `audit.md`, `metrics.md`, `trace.log`,
`retrieval.log`, `gates/ledger.json`, `gates/<stage>-<k>.card.md`), so the replay script can fill it from `git show`.
"""
from __future__ import annotations
import json
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
NAME = re.compile(r"[A-Za-z0-9_.+:-]{1,40}")
WORKFLOW_ID = re.compile(r"[a-z][a-z0-9-]{0,30}-\d{1,6}")
SLOW_FACTOR = 2.0            # S4: a stage over this multiple of the median elapsed time
SLOW_MIN_SECONDS = 3600      # S4: and above one hour (a 5 minute stage twice the median is not a finding)
SLOW_MIN_STAGES = 3          # S4: needs this many timed stages for a median
SHARE_MIN = 0.3              # S5: a sub-agent with at least this share of delegated credits
SIGNALS = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9")
def _name(v: Any) -> str:
    s = str(v if v is not None else "")
    return s if NAME.fullmatch(s) else "other"
def _time(v: Any) -> datetime | None:
    try:
        return datetime.strptime(str(v), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
def _json(text: str | None) -> Any:
    try:
        return json.loads((text or "").lstrip("\ufeff"))
    except ValueError:
        return None
def _events(text: str | None) -> list[tuple[int, dict]]:
    """(line number, event) pairs of a JSON-lines file; lines that do not parse are skipped."""
    out = []
    for n, line in enumerate((text or "").splitlines(), 1):
        e = _json(line) if line.strip() else None
        if isinstance(e, dict):
            out.append((n, e))
    return out
def _attrs(e: dict) -> dict:
    return e["attrs"] if isinstance(e.get("attrs"), dict) else {}
def _num(v: Any) -> float:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
def _stages(state: Any) -> list[dict]:
    rows = state.get("stages") if isinstance(state, dict) else None
    return [r for r in rows if isinstance(r, dict) and NAME.fullmatch(str(r.get("id") or ""))] if isinstance(rows, list) else []
def _elapsed(row: dict) -> float | None:
    a, b = _time(row.get("started")), _time(row.get("completed"))
    return (b - a).total_seconds() if a and b and b >= a else None
def _hms(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}h {s % 3600 // 60:02d}m"
def _row(signal: str, stage: str, what: str, numbers: str, evidence: str) -> dict:
    return {"signal": signal, "stage": stage, "what": what, "numbers": numbers, "evidence": evidence}
# ---------- signals ----------
def s1(state: Any) -> list[dict]:
    out = []
    for i, r in enumerate(_stages(state)):
        bad = []
        att, rw = r.get("attempts"), r.get("rework_cycles")
        ap = (r.get("approval") or {}).get("state") if isinstance(r.get("approval"), dict) else None
        if isinstance(rw, int) and rw > 0:   # attempts above 1 alone is normal in this flow: shown as context, never a trigger
            bad.append(f"rework_cycles {rw}")
            if isinstance(att, int) and att > 1:
                bad.append(f"attempts {att}")
        if isinstance(ap, str) and ap.lower() in ("rejected", "changes_requested"):
            bad.append(f"approval {_name(ap)}")
        if bad:
            out.append(_row("S1", r["id"], "rework or repeated attempts", ", ".join(bad), f"state.json stages[{i}] (id {r['id']})"))
    return out
def s2(events: list[tuple[int, dict]]) -> list[dict]:
    groups: dict[tuple, list[int]] = {}
    for n, e in events:
        a = _attrs(e)
        if e.get("name") == "guard-failure":
            groups.setdefault((_name(e.get("span")), "deny", "guard-failure"), []).append(n)
        elif e.get("name") == "guard-decision" and a.get("tier") in ("deny", "ask"):
            groups.setdefault((_name(e.get("span")), a["tier"], _name(a.get("rule"))), []).append(n)
    return [_row("S2", st, "guard " + tier, f"rule {rule}, {len(ns)} time(s)", f"trace.log lines {_lines(ns)}")
            for (st, tier, rule), ns in sorted(groups.items())]
def _lines(ns: list[int]) -> str:
    return ",".join(str(n) for n in ns[:8]) + (",..." if len(ns) > 8 else "")
def s3(events: list[tuple[int, dict]]) -> list[dict]:
    groups: dict[tuple, list[int]] = {}
    for n, e in events:
        a = _attrs(e)
        if e.get("name") == "run-commands" and isinstance(a.get("exit"), int) and a["exit"] != 0:
            groups.setdefault((_name(e.get("span")), _name(a.get("command")), a["exit"]), []).append(n)
    return [_row("S3", st, "command run with a non-zero exit", f"command {cmd}, exit {code}, {len(ns)} time(s)", f"trace.log lines {_lines(ns)}")
            for (st, cmd, code), ns in sorted(groups.items())]
def s4(state: Any) -> list[dict]:
    timed = [(r["id"], _elapsed(r)) for r in _stages(state) if r.get("status") == "done" and _elapsed(r) is not None]
    if len(timed) < SLOW_MIN_STAGES:
        return []
    med = statistics.median(t for _, t in timed)
    if med <= 0:
        return []
    return [_row("S4", sid, "stage much slower than the median (elapsed time includes waiting for the owner)",
                 f"elapsed {_hms(t)}, median {_hms(med)}, ratio {t / med:.1f}", f"state.json stages (id {sid}), started and completed")
            for sid, t in timed if t > SLOW_FACTOR * med and t > SLOW_MIN_SECONDS]
def s5(events: list[tuple[int, dict]]) -> list[dict]:
    per: dict[str, list] = {}
    for n, e in events:
        if e.get("name") == "sub-agent":
            a = _attrs(e)
            p = per.setdefault(_name(a.get("agent")), [0, 0.0, []])
            p[0] += 1
            p[1] += _num(a.get("delegated_credits"))
            p[2].append(n)
    total = sum(p[1] for p in per.values())
    if total <= 0:
        return []
    return [_row("S5", "-", "sub-agent share of delegated credits",
                 f"agent {ag}, {p[0]} run(s), credits {p[1]:.2f} of {total:.2f}, share {p[1] / total:.2f}", f"trace.log lines {_lines(p[2])}")
            for ag, p in sorted(per.items()) if p[1] / total >= SHARE_MIN]
def s6(state: Any, metrics: str | None) -> list[dict]:
    if metrics is None:
        return []
    out, blocks, cur = [], {}, None
    for line in metrics.splitlines():
        m = re.match(r"## (\S+)\s*$", line)
        if m:
            cur = m.group(1)
            blocks[cur] = blocks.get(cur) or {}
        elif cur and line.startswith("- Elapsed:"):
            blocks[cur]["elapsed"] = line.split(":", 1)[1].strip()
    for r in _stages(state):
        if r.get("status") == "done" and r["id"] not in blocks:
            out.append(_row("S6", r["id"], "done stage has no metrics block", "blocks 0", f"metrics.md (no heading `## {r['id']}`)"))
    for sid, b in sorted(blocks.items()):
        if b.get("elapsed") == "unavailable":
            out.append(_row("S6", _name(sid), "metrics block with Elapsed unavailable", "Elapsed unavailable", f"metrics.md block `## {_name(sid)}`"))
    return out
CARD_NAME = re.compile(r"(?P<stage>[A-Za-z0-9_.+-]+?)-(?P<k>a?\d+)\.card\.md")
def s7(files: dict[str, str]) -> list[dict]:
    out = []
    for name in sorted(files):
        m = CARD_NAME.fullmatch(name.rsplit("/", 1)[-1]) if name.startswith("gates/") else None
        if not m:
            continue
        t, flags = files[name], []
        r = re.search(r"^Result:\s*(NOT READY|NOT CHECKED|READY)", t, re.M)
        if r and r.group(1) != "READY":
            flags.append(r.group(1))
        rv = re.search(r"^Review of this version:\s*(.*)$", t, re.M)
        if rv and re.search(r"\bSTALE\b", rv.group(1)):
            flags.append("STALE")
        c = re.search(r"(\d+) run\(s\), limit (\d+)", t)
        if c and int(c.group(1)) > int(c.group(2)):
            flags.append(f"reviews {c.group(1)} over limit {c.group(2)}")
        for label, key in (("Blockers", "blocker"), ("Majors", "major")):
            o = re.search(rf"^Open {label} \((\d+)\)", t, re.M)
            if o and int(o.group(1)) > 0 and (key == "blocker" or (r and r.group(1) == "NOT READY")):
                flags.append(f"open {key}s {o.group(1)}")
        w = re.search(r"^Waivers needing owner sign-off:\s*(\S+)", t, re.M)
        if w and w.group(1).lower() != "none":
            flags.append("waivers listed")
        if flags:
            out.append(_row("S7", _name(m.group("stage")), "gate card problem", "; ".join(flags), f"gates/{name.rsplit('/', 1)[-1]}"))
    return out
def s8(state: Any, audit: str | None, metrics: str | None, events: list[tuple[int, dict]]) -> list[dict]:
    out = []
    heads = set(re.findall(r"^## (\S+)\s*$", audit or "", re.M))
    done = [r for r in _stages(state) if r.get("status") == "done"]
    for r in done:
        if r["id"] not in heads:
            out.append(_row("S8", r["id"], "done stage has no audit entry", "entries 0", "audit.md" if audit is not None else "audit.md (missing)"))
    if isinstance(state, dict) and state.get("status") == "done" and metrics is None:
        out.append(_row("S8", "-", "workflow is done but has no metrics.md", "file missing", "metrics.md (missing)"))
    for i, r in enumerate(_stages(state)):
        if r.get("status") != "skipped" and str(r.get("note") or "").strip():
            out.append(_row("S8", r["id"], "a note is set on the stage (text not copied)", "note present", f"state.json stages[{i}].note"))
    seen = {_name(e.get("span")) for _, e in events if e.get("name") == "stage-done"}
    for sid in sorted(seen):
        ev = [(n, e) for n, e in events if e.get("name") == "stage-done" and _name(e.get("span")) == sid]
        if not any(_attrs(e).get("commit") for _, e in ev):
            out.append(_row("S8", sid, "stage-done event has no commit", "commit none", f"trace.log lines {_lines([n for n, _ in ev])}"))
    return out
def s9(state: Any, retrieval: str | None) -> list[dict]:
    if not retrieval:
        return []
    lo = _time(state.get("created")) if isinstance(state, dict) else None
    hi = _time(state.get("updated")) if isinstance(state, dict) else None
    zero, over = [], []
    for n, e in _events(retrieval):
        at = _time(e.get("at"))
        if (lo and at and at < lo) or (hi and at and at > hi):
            continue
        ids = e.get("ids")
        if isinstance(ids, list) and not ids:
            zero.append(n)
        if _num(e.get("tokens")) > _num(e.get("budget")) > 0:
            over.append(n)
    out = []
    if zero:
        out.append(_row("S9", "-", "memory queries with no result", f"{len(zero)} query(ies)", f"retrieval.log lines {_lines(zero)}"))
    if over:
        out.append(_row("S9", "-", "memory queries over the token budget", f"{len(over)} query(ies)", f"retrieval.log lines {_lines(over)}"))
    return out
# ---------- build and render ----------
def build(files: dict[str, str]) -> list[dict]:
    """Rows in a fixed order (signal, stage, text), numbered C-1.. by `render`."""
    state = _json(files.get("state.json"))
    events = _events(files.get("trace.log"))
    rows = (s1(state) + s2(events) + s3(events) + s4(state) + s5(events) + s6(state, files.get("metrics.md"))
            + s7(files) + s8(state, files.get("audit.md"), files.get("metrics.md"), events) + s9(state, files.get("retrieval.log")))
    return sorted(rows, key=lambda r: (r["signal"], r["stage"], r["what"], r["numbers"], r["evidence"]))
def render(workflow_id: str, files: dict[str, str], rows: list[dict] | None = None) -> str:
    rows = build(files) if rows is None else rows
    have = sorted(k for k in ("state.json", "audit.md", "metrics.md", "trace.log", "retrieval.log", "gates/ledger.json") if k in files)
    cards = sum(1 for k in files if k.startswith("gates/") and k.endswith(".card.md"))
    out = [f"# Candidates ({_name(workflow_id)})", "",
           "Generated by `pipeline.py candidates`. Do not edit. A row is a signal, not a finding: it says where to look.",
           f"Sources read: {', '.join(have) or 'none'}; gate cards {cards}.",
           "Sources not listed are missing, so their signals cannot fire.", ""]
    if not rows:
        return "\n".join(out + ["No signal fired.", ""])
    out += ["| Id | Signal | Stage | What | Numbers | Evidence |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        out.append(f"| C-{i} | {r['signal']} | {r['stage']} | {r['what']} | {r['numbers']} | {r['evidence']} |")
    return "\n".join(out + [""])
def read_folder(folder: Path, retrieval: Path | None = None) -> dict[str, str]:
    files: dict[str, str] = {}
    for name in ("state.json", "audit.md", "metrics.md", "trace.log"):
        p = folder / name
        if p.is_file():
            files[name] = p.read_text(encoding="utf-8-sig", errors="replace")
    g = folder / "gates"
    if g.is_dir():
        for p in sorted(g.iterdir()):
            if p.is_file() and (p.name == "ledger.json" or p.name.endswith(".card.md")):
                files["gates/" + p.name] = p.read_text(encoding="utf-8-sig", errors="replace")
    if retrieval is not None and retrieval.is_file():
        files["retrieval.log"] = retrieval.read_text(encoding="utf-8-sig", errors="replace")
    return files
def run(root: Path, workflow_id: str) -> tuple[int, str]:
    if not WORKFLOW_ID.fullmatch(workflow_id or ""):
        return 2, f"candidates: bad workflow id {workflow_id!r} (expected for example feature-004)"
    base = Path(root) / "sdlc-docs" / "state"
    folder = base / "workflows" / workflow_id
    if not (folder / "state.json").is_file():
        return 1, f"candidates: {folder / 'state.json'} not found"
    files = read_folder(folder, base / "retrieval.log")
    rows = build(files)
    text = render(workflow_id, files, rows)
    (folder / "candidates.md").write_bytes(text.encode("utf-8"))
    return 0, f"candidates: {len(rows)} row(s) written to {folder / 'candidates.md'}"
