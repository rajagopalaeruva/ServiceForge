"""Gate card (design note GATE-CARD-DESIGN.md): a one-page summary for a human gate, built by script.

`state card <workflow> [--stage S] [--waive IDS]` prints the card and writes it under
`sdlc-docs/state/workflows/<id>/gates/`. `state card-review <workflow> [--stage S]` counts one review run
for the current artifact version. Neither command changes state.json (no schema bump), and the card never
approves anything. Standard library only (ADR-006, ADR-014).
"""
import difflib
import hashlib
import importlib
import json
import re
from pathlib import Path

from . import state as st
from .miniyaml import YamlError, loads

REVIEW_LIMIT = 1           # review runs per artifact version (advisory)
DIFF_LINES = 30            # diff lines shown on the card; the full diff goes to a file
LIST_MAX = 10              # findings listed per severity
ROW = re.compile(r"^\|\s*((?:RV|DR)-\d+)\s*\|", re.I)
SEVERITIES = ("blocker", "major", "minor", "question")


# ---------- workflow outputs ----------
def _workflow(kit, wf_id, version):
    kit = Path(kit)
    cur = kit / "workflows" / f"{wf_id}.yaml"
    for path in ([cur] if cur.is_file() else []) + [kit / "workflows" / "history" / f"{wf_id}-{version}.yaml"]:
        if path.is_file():
            try:
                w = loads(path.read_text(encoding="utf-8-sig"))
            except YamlError as e:
                raise st.StateError(f"{path.name}: {e}") from None
            if str(w.get("version")) == str(version):
                return w
    raise st.StateError(f"no definition of workflow '{wf_id}' version '{version}'")


def _adr_files(adr_dir, number):
    res = []
    d = Path(adr_dir) if adr_dir else None
    for f in sorted(d.glob("ADR-*.md")) if d and d.is_dir() else []:
        fm = re.match(r"^---\n(.*?)\n---", f.read_text(encoding="utf-8-sig").replace("\r\n", "\n"), re.S)
        feat = re.search(r"^feature:\s*(\S+)", fm.group(1), re.M) if fm else None
        if feat and feat.group(1) == str(number):
            res.append(f)
    return res


def _safe_label(label):
    p = Path(label)
    if p.is_absolute() or p.anchor or p.drive or label.startswith(("/", "\\")) or ".." in p.parts:
        raise st.StateError(f"unsafe artifact path in the workflow definition: {label}")
    return label.replace("\\", "/")


def resolve(wf, stage_id, folder, adr_dir, number):
    """Return (tracked, finding_files, notes). tracked and finding_files map label -> Path.
    `file` and `adr` outputs are tracked (hash, snapshot, diff). A `section` hosted in an `adr` output tracks the
    ADR files; a section hosted in a file only adds that file to the findings. `product` outputs are not tracked."""
    stages = {x.get("id"): x for x in wf.get("stages") or []}
    by_id = {o.get("id"): o for x in stages.values() for o in x.get("outputs") or []}
    folder = Path(folder)
    tracked, findings, notes = {}, {}, []

    def add_adr():
        for f in _adr_files(adr_dir, number):
            tracked[f"adr/{f.name}"] = f
            findings[f"adr/{f.name}"] = f

    for o in (stages.get(stage_id) or {}).get("outputs") or []:
        kind, oid = o.get("kind"), o.get("id")
        if kind == "file":
            label = _safe_label(str(o.get("file")))
            tracked[label] = findings[label] = folder / label
        elif kind == "adr":
            add_adr()
        elif kind == "section":
            host = o.get("in")
            h = by_id.get(host)
            if h is not None and h.get("kind") == "adr":
                add_adr()
            else:
                name = _safe_label(str(h.get("file") if h is not None and h.get("file") else host))
                findings[name] = folder / name
                notes.append(f"section '{oid}' lives in {name}: findings read, no snapshot")
        else:
            notes.append(f"output '{oid}' ({kind}): not tracked (files outside the workflow folder)")
    return tracked, findings, notes


# ---------- hashing, ledger, snapshots ----------
def _text(path):
    return Path(path).read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")


def _sha(path):
    p = Path(path)
    return hashlib.sha256(_text(p).encode("utf-8")).hexdigest() if p.is_file() else "missing"


def _ledger_path(folder):
    return Path(folder) / "gates" / "ledger.json"


def _load_ledger(folder):
    p = _ledger_path(folder)
    if not p.is_file():
        return {"version": 1, "entries": []}
    try:
        led = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(led.get("entries"), list):
            raise ValueError("entries")
        return led
    except (ValueError, OSError):
        raise st.StateError(f"{p.name} is unreadable; fix or remove it") from None


def _save_ledger(folder, led):
    p = _ledger_path(folder)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(led, indent=2) + "\n", encoding="utf-8", newline="\n")


def _snapshot(folder, stage_id, k, tracked):
    base = Path(folder) / "gates" / f"{stage_id}-{k}.snapshot"
    for label, p in tracked.items():
        if Path(p).is_file():
            dest = base / label
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(_text(p), encoding="utf-8", newline="\n")


def _diff(folder, stage_id, prev, tracked, hashes):
    """Unified diff of the tracked files against the snapshot of the previous version."""
    if prev is None:
        return None
    base = Path(folder) / "gates" / f"{stage_id}-{prev['k']}.snapshot"
    out, stats = [], []
    for label in sorted(set(hashes) | set(prev["files"])):
        old = (base / label).read_text(encoding="utf-8").splitlines() if (base / label).is_file() else []
        new = _text(tracked[label]).splitlines() if label in tracked and Path(tracked[label]).is_file() else []
        if old == new:
            continue
        d = list(difflib.unified_diff(old, new, f"v{prev['k']}/{label}", f"now/{label}", lineterm="", n=1))
        plus = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
        minus = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
        stats.append(f"{label} +{plus} -{minus}")
        out += d
    return stats, out


# ---------- findings ----------
def _cells(line):
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") else body
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def parse_findings(findings):
    """Read RV/DR rows from the finding files. Returns (rows, problems); rows keep only open ones in `open`."""
    rows, problems, found_table = [], [], False
    for label, p in findings.items():
        if not Path(p).is_file():
            problems.append(f"{label}: file missing")
            continue
        prefix = Path(label).name.split("-")[0:2]
        tag = "-".join(prefix) + "/" if label.startswith("adr/") else ""
        for line in _text(p).split("\n"):
            m = ROW.match(line)
            if not m:
                continue
            found_table = True
            c = _cells(line)
            if len(c) < 5:
                problems.append(f"{label}: row {c[0]} has {len(c)} cells, expected at least 5")
                continue
            sev = c[2].split()[0].lower().strip("*") if c[2].split() else ""
            if sev not in SEVERITIES:
                problems.append(f"{label}: row {c[0]} has severity {c[2]!r}")
                continue
            status = c[-1].lower()
            closed = status.startswith(("resolved", "rejected", "closed")) and "verify" not in status  # "Resolved, to verify" stays open
            rows.append({"id": tag + c[0], "item": c[1], "severity": sev, "comment": c[3], "open": not closed})
    return rows, problems, found_table


def _short(text, n=110):
    t = re.sub(r"\s+", " ", text.replace("\\|", "|")).strip()
    return t if len(t) <= n else t[: n - 3] + "..."


# ---------- script checks ----------
def _call(modname, func, *a, **kw):
    mod = importlib.import_module(f"pipeline_tools.{modname}")
    return getattr(mod, func)(*a, **kw)


def script_checks(s, kit, root, folder, adr_dir, stage_id, gate_text, waive):
    """Return (checks, waived): checks is a list of (name, status, reason). Never reports PASS for a check that did not run."""
    checks, waived = [], []
    try:
        defn = st.definition(kit, s["workflow"]["id"], s["workflow"]["version"])
        errs = st.validate(s, defn, Path(folder).name) + st.consistency(s, folder, adr_dir) + st.hash_findings(s, root)
        checks.append(("state check", "FAIL" if errs else "PASS", "; ".join(errs[:3])))
    except Exception as e:  # noqa: BLE001 - a broken check is "not checked", never a pass
        checks.append(("state check", "NOT CHECKED", f"{type(e).__name__}: {e}"))
    if s["type"] != "feature":
        checks.append(("gate, plan and traceability checks", "SKIPPED", "feature workflow only"))
        return checks, waived
    n = s["number"]
    roles = re.findall(r"--role\s+(\w+)", gate_text or "")
    todo = [(f"entry gate {r}", "gates", "check_gate", (r, n)) for r in roles]
    if stage_id == "plan":
        todo.append(("plan coverage", "plan", "check_plan", (n,)))
    if stage_id == "test":
        todo.append(("traceability", "traceability", "check_traceability", (n,)))
    for name, mod, func, a in todo:
        try:
            kw = {"root": Path(root)}
            if func == "check_traceability":
                kw["waive"] = list(waive or [])
            r = _call(mod, func, *a, **kw)
            if r.get("skipped"):
                checks.append((name, "SKIPPED", str(r.get("message") or "")))
            elif r.get("passed"):
                checks.append((name, "PASS", ""))
            else:
                why = r.get("failures") or r.get("problems") or r.get("missing_required") or r.get("message") or ""
                checks.append((name, "FAIL", "; ".join(map(str, why[:3])) if isinstance(why, list) else str(why)))
            waived += list(r.get("waived") or [])
        except Exception as e:  # noqa: BLE001
            checks.append((name, "NOT CHECKED", f"{type(e).__name__}: {e}"))
    return checks, waived


# ---------- the card ----------
def _entries(led, stage_id):
    return [e for e in led["entries"] if e["stage"] == stage_id]


def _context(args, kit, root, adr_dir, folder, s):
    stage_id = args.stage or s["current_stage"]
    if not stage_id:
        raise st.StateError("the workflow has no current stage; give --stage")
    entry = next((x for x in s["stages"] if x["id"] == stage_id), None)
    if entry is None:
        raise st.StateError(f"no stage '{stage_id}'")
    wf = _workflow(kit, s["workflow"]["id"], s["workflow"]["version"])
    sdef = next((x for x in wf.get("stages") or [] if x.get("id") == stage_id), {})
    tracked, findings, notes = resolve(wf, stage_id, folder, adr_dir, s["number"])
    hashes = {label: _sha(p) for label, p in tracked.items()}
    return stage_id, entry, sdef, tracked, findings, notes, hashes


def card(args, kit, root, adr_dir, folder, s):
    """Build, print and (unless --dry-run) store the card. Returns the text. The whole run holds the
    workflow lock, so two runs cannot lose a version or a review count."""
    if getattr(args, "dry_run", False):
        return _card(args, kit, root, adr_dir, folder, s)
    with st.Lock(folder):
        return _card(args, kit, root, adr_dir, folder, s)


def _card(args, kit, root, adr_dir, folder, s):
    stage_id, entry, sdef, tracked, findings, notes, hashes = _context(args, kit, root, adr_dir, folder, s)
    at = args.at or st.now()
    led = _load_ledger(folder)
    mine = _entries(led, stage_id)
    last = mine[-1] if mine else None
    if hashes:
        if last and last["files"] == hashes:
            ver, new = last, False
        else:
            ver, new = {"stage": stage_id, "k": (last["k"] + 1) if last else 1, "at": at, "files": hashes,
                        "reviews": 0}, True
        key = str(ver["k"])
        head_ver = f"v{ver['k']} ({hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:8]})"
    else:
        ver, new, key, head_ver = None, False, f"a{entry['attempts']}", "not tracked"
    rows, problems, found_table = parse_findings(findings)
    openrows = [r for r in rows if r["open"]]
    count = {k: sum(1 for r in openrows if r["severity"] == k) for k in SEVERITIES}
    resolved_minor = sum(1 for r in rows if r["severity"] == "minor" and not r["open"])
    checks, waived = script_checks(s, kit, root, folder, adr_dir, stage_id, str(sdef.get("gate") or ""), getattr(args, "waive", None))
    bad = [n for n, stt, _ in checks if stt in ("FAIL", "NOT CHECKED")]

    out = [f"GATE CARD  {s['id']}  stage {stage_id}  attempt {entry['attempts']}  version {head_ver}"]
    if not sdef.get("approval"):
        out.append("(this stage has no human gate; the card is for information)")
    why = ([f"{count['blocker']} open Blocker(s)"] if count["blocker"] else []) + ([f"script check: {', '.join(bad)}"] if bad else [])
    out.append("Result: NOT READY FOR APPROVAL (" + "; ".join(why) + ")" if why else
               "Result: ready for the owner to review" + ("" if found_table else " (findings NOT CHECKED: no review table found)"))
    out.append("Script checks:")
    for name, stt, reason in checks:
        out.append(f"- {name}: {stt}" + (f" ({_short(reason, 160)})" if reason else ""))
    if ver is None:
        out.append("Review of this version: not tracked (no file or ADR output in this stage)")
    else:
        n_rev = ver.get("reviews", 0)
        prior = [e for e in mine if e["k"] < ver["k"] and e.get("reviews", 0) > 0]
        line = f"Review of this version: {n_rev} run(s), limit {REVIEW_LIMIT} (advisory)"
        if n_rev > REVIEW_LIMIT:
            line += ": over the limit, go to the human"
        if n_rev == 0 and prior:
            line = f"Review of this version: STALE, the artifact changed after v{prior[-1]['k']} was reviewed; counts below may be from the older version"
        out.append(line)
    if not found_table:
        out.append("Findings: not checked (no RV or DR review table found)")
    for k in ("blocker", "major", "question"):
        items = [r for r in openrows if r["severity"] == k]
        out.append(f"Open {k.capitalize()}s ({len(items)}):" if k != "question" else f"Open Questions ({len(items)}):")
        for r in items[:LIST_MAX]:
            out.append(f"- {r['id']} {_short(r['item'], 60)}: {_short(r['comment'])}")
        if len(items) > LIST_MAX:
            out.append(f"- ... {len(items) - LIST_MAX} more in the artifact")
    out.append(f"Minors: {count['minor']} open, {resolved_minor} resolved (not listed)")
    for pr in problems[:5]:
        out.append(f"Parse problem: {pr}")
    prev = None
    if ver is not None:
        prev = next((e for e in reversed(mine) if e["k"] < ver["k"]), None)
    gates_dir = Path(folder) / "gates"
    if ver is None:
        out.append("Changed since last gate: not tracked")
    elif prev is None:
        out.append("Changed since last gate: first card for this stage, no earlier version")
    else:
        stats, dl = _diff(folder, stage_id, prev, tracked, hashes)
        if not stats:
            out.append(f"Changed since last gate (v{prev['k']}): no change")
        else:
            out.append(f"Changed since last gate (v{prev['k']}): " + ", ".join(stats))
            out += ["    " + x for x in dl[:DIFF_LINES]]
            if len(dl) > DIFF_LINES:
                out.append(f"    ... full diff: gates/{stage_id}-{ver['k']}.diff")
            if not getattr(args, "dry_run", False):
                gates_dir.mkdir(parents=True, exist_ok=True)
                (gates_dir / f"{stage_id}-{ver['k']}.diff").write_text("\n".join(dl) + "\n", encoding="utf-8", newline="\n")
    for nt in notes:
        out.append(f"Note: {nt}")
    out.append("Waivers needing owner sign-off: " + (", ".join(sorted(set(waived))) if waived else "none")
               + (" (sign-off is recorded in audit.md as the human's reply)" if waived else ""))
    text = "\n".join(out) + "\n"
    if not getattr(args, "dry_run", False):
        gates_dir.mkdir(parents=True, exist_ok=True)
        if new:
            _snapshot(folder, stage_id, ver["k"], tracked)
            led["entries"].append(ver)
            _save_ledger(folder, led)
        (gates_dir / f"{stage_id}-{key}.card.md").write_text(text, encoding="utf-8", newline="\n")
    return text


def review_done(args, kit, root, adr_dir, folder, s):
    """Count one review run for the current artifact version. Refused without a card or after the artifact changed."""
    stage_id, entry, sdef, tracked, findings, notes, hashes = _context(args, kit, root, adr_dir, folder, s)
    if not hashes:
        raise st.StateError(f"stage {stage_id} has no tracked artifact; nothing to count")
    with st.Lock(folder):
        led = _load_ledger(folder)
        mine = _entries(led, stage_id)
        if not mine:
            raise st.StateError(f"no card for stage {stage_id}; run 'state card' first")
        ver = mine[-1]
        if ver["files"] != hashes:
            raise st.StateError(f"the artifact changed since card v{ver['k']}; run 'state card' first")
        ver["reviews"] = ver.get("reviews", 0) + 1
        ver["reviewed_at"] = args.at or st.now()
        if not getattr(args, "dry_run", False):
            _save_ledger(folder, led)
    over = ": over the limit, go to the human" if ver["reviews"] > REVIEW_LIMIT else ""
    return f"card-review ok ({s['id']}, stage {stage_id}, version v{ver['k']}: {ver['reviews']} review run(s), limit {REVIEW_LIMIT}{over})"
