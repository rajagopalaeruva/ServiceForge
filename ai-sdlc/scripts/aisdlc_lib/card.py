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
    """Return (tracked, finding_files, notes, optional). tracked and finding_files map label -> Path; `optional` holds
    the labels that may be absent (an `optional: true` output, a file named only in the stage's `findings:` list).
    The stage key `findings:` (workflow 0.5.0) names more files to read: folder-relative paths, or `adr`.
    `file` and `adr` outputs are tracked (hash, snapshot, diff). A `section` hosted in an `adr` output tracks the
    ADR files; a section hosted in a file only adds that file to the findings. `product` outputs are not tracked."""
    stages = {x.get("id"): x for x in wf.get("stages") or []}
    by_id = {o.get("id"): o for x in stages.values() for o in x.get("outputs") or []}
    folder = Path(folder)
    tracked, findings, notes, optional = {}, {}, [], set()

    def add_adr():
        for f in _adr_files(adr_dir, number):
            tracked[f"adr/{f.name}"] = f
            findings[f"adr/{f.name}"] = f

    for o in (stages.get(stage_id) or {}).get("outputs") or []:
        kind, oid = o.get("kind"), o.get("id")
        if kind == "file":
            label = _safe_label(str(o.get("file")))
            tracked[label] = findings[label] = folder / label
            if o.get("optional") is True:
                optional.add(label)  # F2-8: an optional output (decisions.md) is not a problem while it is absent
        elif kind == "adr":
            add_adr()
        elif kind == "section":
            host = o.get("in")
            h = by_id.get(host)
            if h is not None and h.get("kind") == "adr":
                add_adr()
            elif "findings" not in (stages.get(stage_id) or {}):  # a `findings:` key replaces the host file (F2-16)
                name = _safe_label(str(h.get("file") if h is not None and h.get("file") else host))
                findings[name] = folder / name
                notes.append(f"section '{oid}' lives in {name}: findings read, no snapshot")
        else:
            notes.append(f"output '{oid}' ({kind}): not tracked (files outside the workflow folder)")
    extra = (stages.get(stage_id) or {}).get("findings") or []
    for name in extra if isinstance(extra, list) else []:
        if str(name) == "adr":
            add_adr()
        else:
            label = _safe_label(str(name))
            if label not in findings:
                findings[label] = folder / label
                optional.add(label)
    return tracked, findings, notes, optional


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


ITEM_NAMES = ("item", "question", "finding", "title", "topic", "check", "description")
COMMENT_NAMES = ("comment", "comments", "detail", "details", "note", "notes")
CLOSED_WORDS = ("resolved", "rejected", "closed", "withdrawn")


def _header(cells):
    """A review table header has an ID column and a Severity column. Returns the column positions, else None."""
    low = [c.strip("*` ").lower() for c in cells]
    if "severity" not in low or not any(x in ("id", "#") for x in low):
        return None
    pick = lambda names: next((i for i, x in enumerate(low) if x in names), None)  # noqa: E731
    return {"id": pick(("id", "#")), "sev": low.index("severity"), "item": pick(ITEM_NAMES),
            "comment": pick(COMMENT_NAMES), "status": pick(("status",))}


def parse_findings(findings, optional=()):
    """Read RV/DR rows from the finding files by header name (F2-2, F2-6). Only tables with ID and Severity columns
    count, so RV rows in other tables are ignored. Returns (rows, problems, found_table, no_status). A row is `open`, or closed
    by its Status (a table with no Status column: by the first word of the Comment; those files are the 4th value); a `Carried` row (accepted at an earlier gate) is closed and marked `carried`. A missing file in
    `optional` is skipped; any other missing file is a problem."""
    rows, problems, found_table, no_status = [], [], False, []
    for label, p in findings.items():
        if not Path(p).is_file():
            if label not in optional:
                problems.append(f"{label}: file missing")
            continue
        prefix = Path(label).name.split("-")[0:2]
        tag = "-".join(prefix) + "/" if label.startswith("adr/") else ""
        head = None
        for line in _text(p).split("\n"):
            if not line.lstrip().startswith("|"):
                head = None
                continue
            c = _cells(line)
            h = _header(c)
            if h:
                head, found_table = h, True
                continue
            m = ROW.match(line)
            if not m or head is None:
                continue
            need = max(i for i in head.values() if i is not None)
            if len(c) <= need:
                problems.append(f"{label}: row {c[0]} has {len(c)} cells, the header has {need + 1}")
                continue
            words = c[head["sev"]].split()
            sev = words[0].lower().strip("*`.,;:") if words else ""
            if sev in ("n/a", "na", "none", "-"):
                sev = "minor"  # a check row with no severity counts as Minor
            if sev not in SEVERITIES:
                problems.append(f"{label}: row {c[0]} has severity {c[head['sev']]!r}")
                continue
            if head["status"] is not None:
                status = c[head["status"]].lower().strip("*` ")
            else:  # a table with no Status column (4-column review files of run 2): the Comment starts with the status
                status = c[head["comment"]].lower().strip("*` ") if head["comment"] is not None else ""
                if label not in no_status:
                    no_status.append(label)
            carried = status.startswith("carried")
            # "Resolved, to verify" and "Resolved, awaiting owner answer" (F5-12) stay open
            closed = carried or (status.startswith(CLOSED_WORDS) and not any(w in status for w in ("verify", "awaiting")))
            rows.append({"id": tag + c[0], "item": c[head["item"]] if head["item"] is not None else c[0],
                         "severity": sev, "comment": c[head["comment"]] if head["comment"] is not None else "",
                         "open": not closed, "carried": carried, "file": label})
    seen = {}
    for r in rows:
        seen.setdefault(r["id"], set()).add(r["file"])
    for r in rows:  # the same id in two files (DR-1 in design-review.md and in an ADR) gets the file name
        if len(seen[r["id"]]) > 1 and "/" not in r["id"]:
            r["id"] = Path(r["file"]).stem + "/" + r["id"]
    return rows, problems, found_table, no_status


FOREIGN_ID = re.compile(r"^\|\s*([A-Za-z]{1,6}-\d+)\s*\|")


def _foreign_id_notes(findings, optional=()):
    """F6-6: a review table (ID and Severity columns) whose rows carry ids other than RV-n or DR-n (for example CR-1) is not
    counted by the card. Return one note per file naming those ids, so a silent count of 0 cannot pass for 'no findings'."""
    notes = []
    for label, p in findings.items():
        if not Path(p).is_file():
            continue
        in_table, ids = False, []
        for line in _text(p).split("\n"):
            if not line.lstrip().startswith("|"):
                in_table = False
                continue
            if _header(_cells(line)):
                in_table = True
                continue
            m = FOREIGN_ID.match(line)
            if in_table and m and not ROW.match(line):
                ids.append(m.group(1))
        if ids:
            shown = ", ".join(ids[:5]) + (f" and {len(ids) - 5} more" if len(ids) > 5 else "")
            notes.append(f"{label}: {len(ids)} review row(s) with ids other than RV-n or DR-n ({shown}) are NOT counted; "
                         "rename them to RV-n")
    return notes


SPEC_ID_ROW = re.compile(r"^\|\s*(AC|EC)-(\d+)\s*\|", re.I)  # the same row shape traceability reads


def _spec_id_lines(folder, stage_id):
    """F11-2: at requirements the card names the AC and EC ids of spec.md, so the owner sees what the gate covers.
    Returns [] at other stages or when the spec is missing or has no such rows."""
    p = Path(folder) / "spec.md"
    if stage_id != "requirements" or not p.is_file():
        return []
    ids = {"AC": [], "EC": []}
    for line in _text(p).split("\n"):
        m = SPEC_ID_ROW.match(line)
        if m and int(m.group(2)) not in ids[m.group(1).upper()]:
            ids[m.group(1).upper()].append(int(m.group(2)))
    out = []
    for kind, label in (("AC", "Acceptance criteria"), ("EC", "Edge cases")):
        n = sorted(ids[kind])
        out.append(f"{label} in spec.md ({len(n)}): " + (", ".join(f"{kind}-{i}" for i in n) if n else "none found"))
    return out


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
    tracked, findings, notes, optional = resolve(wf, stage_id, folder, adr_dir, s["number"])
    hashes = {label: _sha(p) for label, p in tracked.items()}
    return stage_id, entry, sdef, tracked, findings, notes, hashes, optional


def card(args, kit, root, adr_dir, folder, s):
    """Build, print and (unless --dry-run) store the card. Returns the text. The whole run holds the
    workflow lock, so two runs cannot lose a version or a review count."""
    if getattr(args, "dry_run", False):
        return _card(args, kit, root, adr_dir, folder, s)
    with st.Lock(folder):
        return _card(args, kit, root, adr_dir, folder, s)


def _card(args, kit, root, adr_dir, folder, s):
    stage_id, entry, sdef, tracked, findings, notes, hashes, optional = _context(args, kit, root, adr_dir, folder, s)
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
    rows, problems, found_table, no_status = parse_findings(findings, optional)
    notes = notes + [f"no Status column in {x}: status read from the start of the Comment" for x in no_status]
    notes = notes + _foreign_id_notes(findings, optional)
    openrows = [r for r in rows if r["open"]]
    count = {k: sum(1 for r in openrows if r["severity"] == k) for k in SEVERITIES}
    carried = sum(1 for r in rows if r["carried"])
    resolved_minor = sum(1 for r in rows if r["severity"] == "minor" and not r["open"] and not r["carried"])
    checks, waived = script_checks(s, kit, root, folder, adr_dir, stage_id, str(sdef.get("gate") or ""), getattr(args, "waive", None))
    bad = [n for n, stt, _ in checks if stt in ("FAIL", "NOT CHECKED")]

    out = [f"GATE CARD  {s['id']}  stage {stage_id}  attempt {entry['attempts']}  version {head_ver}"]
    if not sdef.get("approval"):
        out.append("(this stage has no human gate; the card is for information)")
    why = ([f"{count['blocker']} open Blocker(s)"] if count["blocker"] else []) + ([f"script check: {', '.join(bad)}"] if bad else [])
    if why:  # F2-2: never "ready" when the findings could not be read
        out.append("Result: NOT READY FOR APPROVAL (" + "; ".join(why + ([f"{len(problems)} parse problem(s)"] if problems else [])) + ")")
    elif problems:
        out.append(f"Result: NOT READABLE ({len(problems)} parse problem(s); the counts below are incomplete)")
    elif not found_table:
        out.append("Result: NOT CHECKED (no review table found)")
    else:
        out.append("Result: ready for the owner to review")
    out.append("Script checks:")
    for name, stt, reason in checks:
        out.append(f"- {name}: {stt}" + (f" ({_short(reason, 160)})" if reason else ""))
    if ver is None:
        out.append("Review of this version: not tracked (no file or ADR output in this stage)")
    else:
        n_rev = ver.get("reviews", 0)
        prior = [e for e in mine if e["k"] < ver["k"] and e.get("reviews", 0) > 0]
        line = f"Review of this version: {n_rev} run(s), limit {REVIEW_LIMIT} (advisory)"
        if n_rev == 0:  # F2-4: only `state card-review` counts a run
            line += "; recorded only when the orchestrator calls `state card-review` after a reviewer run"
        if n_rev > REVIEW_LIMIT:
            line += ": over the limit, go to the human"
        if n_rev == 0 and prior:
            line = f"Review of this version: STALE, the artifact changed after v{prior[-1]['k']} was reviewed; counts below may be from the older version"
        out.append(line)
    out += _spec_id_lines(folder, stage_id)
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
    if carried:
        out.append(f"Carried: {carried} (accepted at an earlier gate, closed, not listed)")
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
    stage_id, entry, sdef, tracked, findings, notes, hashes, _optional = _context(args, kit, root, adr_dir, folder, s)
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
