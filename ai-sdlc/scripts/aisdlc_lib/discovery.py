"""Brownfield discovery (KADR-002): facts ledger, validator verdicts, human approvals, scan, check, impact, run-commands.

Files (all under sdlc-docs/knowledge/discovery/):
  facts.jsonl        one JSON object per line, written by the maker agents and by `scan`. Status: Discovered, Inferred or Unknown.
  verdicts/*.jsonl   written by the validator-agent: validated, contradicted or unverifiable, with method and evidence.
  approvals.jsonl    written only by `discovery approve --by <person>` after a human said so.
  discovery-version.json  written only by `discovery baseline <workflow> --by <person>` once the baseline is approved.
The effective status of a fact (Validated, Human Approved) is computed from the three files, never stored in facts.jsonl.
"""
import calendar
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from .miniyaml import YamlError, loads

KNOW = "sdlc-docs/knowledge"
DDIR = KNOW + "/discovery"
LEDGER = DDIR + "/facts.jsonl"
VERDICTS = DDIR + "/verdicts"
APPROVALS = DDIR + "/approvals.jsonl"
RESULTS = DDIR + "/validation-commands.json"
VERSION = DDIR + "/discovery-version.json"
PROJECT_FILE = KNOW + "/development/project.yaml"
MEMORY = "sdlc-docs/memory/memory_store.json"
HISTORY = DDIR + "/history"
# Executables a validation command may start (the list in project.yaml is read from the committed version, then checked against this).
ALLOWED_EXE = ("mvn", "mvnw", "gradle", "gradlew", "npm", "npx", "node", "python", "py", "pytest", "dotnet", "go", "cargo", "make",
               "uv", "poetry", "pip", "pnpm", "yarn", "bun", "tox", "nox")
# A project may add its own tools with `validation_executables` in project.yaml; shells and command runners never.
SHELL_EXE = ("sh", "bash", "zsh", "dash", "fish", "csh", "ksh", "cmd", "powershell", "pwsh", "env", "xargs")


def allowed_exes(pv):
    """The default allowlist plus the project's `validation_executables` (plain names only; a shell or a path is refused)."""
    extra = (pv or {}).get("validation_executables")
    if extra is None:
        return ALLOWED_EXE
    if not isinstance(extra, list) or not all(isinstance(x, str) for x in extra):
        raise DiscoveryError("%s: 'validation_executables' must be a list of executable names" % PROJECT_FILE)
    for x in extra:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", x):
            raise DiscoveryError("%s: validation_executables: %r is not a plain executable name (no path, no spaces)" % (PROJECT_FILE, x))
        if re.sub(r"\.(exe|cmd|bat|com)$", "", x.lower()) in SHELL_EXE:
            raise DiscoveryError("%s: validation_executables: %r is a shell or command runner and is never allowed" % (PROJECT_FILE, x))
    return ALLOWED_EXE + tuple(x for x in extra if x not in ALLOWED_EXE)

MAKER_STATUS = ("Discovered", "Inferred", "Unknown")
EFFECTIVE = ("Human Approved", "Validated", "Discovered", "Inferred", "Unknown")
CONFIDENCE = ("high", "medium", "low")
VERDICT_KINDS = ("validated", "contradicted", "unverifiable")
METHODS = ("cross-check", "command", "test")
VALIDATOR = "validator-agent"
FACT_ID = re.compile(r"^F-\d{4,}$")
CITE = re.compile(r"\[(F-\d{4,})\]")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}Z)?$")
LINES = re.compile(r"^(\d+)(-(\d+))?$")
DOC_HEADER = re.compile(r"^<!--\s*discovery:")
FACT_REQUIRED = ("id", "claim", "status", "confidence")
FACT_OPTIONAL = ("source", "origin", "derived_from", "evidence", "note", "superseded_by", "depends_on")
SOURCE_REQUIRED = ("repo", "branch", "commit", "path", "timestamp")
SOURCE_OPTIONAL = ("symbol", "lines")
BUILD_FILES = ("pom.xml", "package.json", "build.gradle", "build.gradle.kts", "pyproject.toml", "requirements.txt", "Dockerfile")
FULL_PATTERNS = re.compile(r"(^|/)(pom\.xml|package\.json|build\.gradle(\.kts)?|pyproject\.toml|Dockerfile|docker-compose[^/]*\.ya?ml)$"
                           r"|(^|/)(db|migrations?|schema)(/|$)|\.sql$|(^|/)application[^/]*\.(ya?ml|properties)$")


class DiscoveryError(Exception):
    pass
def future(stamp, slack=300):
    """True when a date or UTC timestamp lies after now. A date is future only when it is a later day; a timestamp gets `slack` seconds."""
    try:
        if re.match(r"^\d{4}-\d{2}-\d{2}$", stamp):
            return stamp > time.strftime("%Y-%m-%d", time.gmtime())
        return calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")) > time.time() + slack
    except ValueError:
        return False


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---------- git ----------
def git(root, *args, check=True):
    p = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, timeout=300)
    if check and p.returncode != 0:
        raise DiscoveryError("git %s failed: %s" % (" ".join(args[:3]), (p.stderr or p.stdout).strip()[:200]))
    return p


def read_blobs(root, specs):
    """{spec: (type, bytes) or None} for specs like 'abc1234:path', through one `git cat-file --batch`."""
    specs = list(dict.fromkeys(specs))
    if not specs:
        return {}
    p = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input="".join(s + "\n" for s in specs).encode("utf-8"),
                       capture_output=True, timeout=300)
    data, i, out = p.stdout, 0, {}
    for s in specs:
        j = data.find(b"\n", i)
        if j < 0:
            out[s] = None
            continue
        parts = data[i:j].decode("utf-8", "replace").split(" ")
        i = j + 1
        if len(parts) != 3 or not parts[2].isdigit():
            out[s] = None
            continue
        size = int(parts[2])
        out[s] = (parts[1], data[i:i + size])
        i += size + 1
    return out


def safe_path(p):
    return isinstance(p, str) and p != "" and "\\" not in p and ":" not in p and not p.startswith("/") \
        and ".." not in p.split("/") and not any(ord(c) < 32 for c in p)


def spec(commit, path):
    return "%s:%s" % (commit, "" if path == "." else path)


# ---------- files ----------
def _jsonl(path, errs, where):
    rows = []
    if not path.is_file():
        return rows
    for n, ln in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            o = json.loads(ln)
        except ValueError as e:
            errs.append("%s line %d: not JSON (%s)" % (where, n, str(e)[:60]))
            continue
        if not isinstance(o, dict):
            errs.append("%s line %d: not an object" % (where, n))
            continue
        o["_line"] = n
        rows.append(o)
    return rows


def load(root):
    """(facts, verdicts, approvals, errors) from disk. Rows carry _line (and _file for verdicts)."""
    root = Path(root)
    errs = []
    facts = _jsonl(root / LEDGER, errs, LEDGER)
    verdicts = []
    vd = root / VERDICTS
    for f in sorted(vd.glob("*.jsonl")) if vd.is_dir() else []:
        for r in _jsonl(f, errs, "%s/%s" % (VERDICTS, f.name)):
            r["_file"] = f.name
            verdicts.append(r)
    approvals = _jsonl(root / APPROVALS, errs, APPROVALS)
    return facts, verdicts, approvals, errs


def _clean(o):
    return {k: v for k, v in o.items() if not k.startswith("_")}


def _write_rows(p, lines):
    """Write one JSON line per entry with the line ending the file already has (LF for a new file) and do not touch the
    file when the bytes would not change (F4-5: a refresh must not rewrite files whose rows are the same)."""
    p = Path(p)
    old = p.read_bytes() if p.is_file() else None
    nl = "\r\n" if old is not None and b"\r\n" in old else "\n"
    new = "".join(ln + nl for ln in lines).encode("utf-8")
    if old == new:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(new)
    return True


def _write_facts(root, facts):
    _write_rows(Path(root) / LEDGER, [json.dumps(_clean(f), ensure_ascii=False, separators=(", ", ": ")) for f in facts])


def next_id(*lists):
    top = 0
    for rows in lists:
        for r in rows:
            for key in ("id", "fact"):
                m = re.match(r"^F-(\d+)$", str(r.get(key, "")))
                top = max(top, int(m.group(1))) if m else top
    return top + 1


def project_values(root):
    f = Path(root) / PROJECT_FILE
    if not f.is_file():
        return {}
    try:
        return loads(f.read_text(encoding="utf-8-sig")) or {}
    except YamlError as e:
        raise DiscoveryError("%s: %s" % (PROJECT_FILE, e))


def _list(v, key):
    if v is None:
        return []
    if not isinstance(v, list) or not all(isinstance(x, str) and safe_path(x.rstrip("/")) for x in v):
        raise DiscoveryError("%s: '%s' must be a list of project-relative paths" % (PROJECT_FILE, key))
    return [x.rstrip("/") for x in v]


def scope(root):
    pv = project_values(root)
    return _list(pv.get("discovery_roots"), "discovery_roots"), _list(pv.get("discovery_exclude"), "discovery_exclude")


def in_scope(path, roots, excl):
    under = lambda p, base: p == base or p.startswith(base + "/")  # noqa: E731
    return (not roots or any(under(path, r) for r in roots)) and not any(under(path, e) for e in excl)


def doc_citations(root):
    """{doc path: set of cited ids}, and the docs that carry a discovery header."""
    cites, headed = {}, set()
    base = Path(root) / KNOW
    for f in sorted(base.rglob("*.md")) if base.is_dir() else []:
        rel = f.relative_to(Path(root)).as_posix()
        text = f.read_text(encoding="utf-8-sig", errors="replace")
        ids = set(CITE.findall(text))
        if ids:
            cites[rel] = ids
        if DOC_HEADER.match(text):
            headed.add(rel)
    return cites, headed


# ---------- check ----------
def check(root, strict=False):
    """List of findings; empty means the ledger, verdicts, approvals and document citations are consistent.
    strict also requires a verdict for every fact that is not Unknown or superseded (the baseline-approval gate)."""
    root = Path(root)
    facts, verdicts, approvals, errs = load(root)
    ids = {}
    for f in facts:
        w = "%s line %d" % (LEDGER, f["_line"])
        unknown = [k for k in f if not k.startswith("_") and k not in FACT_REQUIRED + FACT_OPTIONAL]
        miss = [k for k in FACT_REQUIRED if k not in f]
        if unknown or miss:
            errs.append("%s: missing %s, unknown %s" % (w, miss, unknown))
            continue
        fid = f["id"]
        if not isinstance(fid, str) or not FACT_ID.match(fid):
            errs.append("%s: id %r must look like F-0001" % (w, fid))
            continue
        if fid in ids:
            errs.append("%s: duplicate id %s" % (w, fid))
        ids[fid] = f
        if f["status"] not in MAKER_STATUS:
            errs.append("%s: status %r is not allowed here (%s); Validated comes from verdicts, Human Approved from approvals" % (w, f["status"], list(MAKER_STATUS)))
        if f["confidence"] not in CONFIDENCE:
            errs.append("%s: confidence must be one of %s" % (w, list(CONFIDENCE)))
        if not isinstance(f["claim"], str) or not f["claim"].strip():
            errs.append("%s: claim is empty" % w)
        if f["status"] == "Unknown":
            if f["confidence"] != "low":
                errs.append("%s: an Unknown fact has confidence low" % w)
            if not str(f.get("note") or "").strip():
                errs.append("%s: an Unknown fact needs a note saying what is missing" % w)
        elif not isinstance(f.get("source"), dict):
            errs.append("%s: a %s fact needs a source" % (w, f["status"]))
        if f["status"] == "Inferred":
            d = f.get("derived_from")
            if not isinstance(d, list) or not d or not all(isinstance(x, str) for x in d):
                errs.append("%s: an Inferred fact needs derived_from (a list of fact ids)" % w)
        elif "derived_from" in f:
            errs.append("%s: derived_from is only for Inferred facts" % w)
        if "depends_on" in f:  # F10-2: other paths the claim counts or describes; a change under one makes the fact stale
            dp = f["depends_on"]
            if not isinstance(f.get("source"), dict):
                errs.append("%s: depends_on needs a source (only a fact with a source path is judged by `impact`)" % w)
            elif not isinstance(dp, list) or not dp or not all(isinstance(x, str) and x != "." and safe_path(x) for x in dp):
                errs.append("%s: depends_on must be a non-empty list of project-relative paths (not `.`)" % w)
    for f in facts:
        sb = f.get("superseded_by")
        if sb is not None and (sb not in ids or sb == f.get("id")):
            errs.append("%s line %d: superseded_by %r is not another fact in the ledger" % (LEDGER, f["_line"], sb))
        dl = f.get("derived_from")
        for d in dl if isinstance(dl, list) else []:
            if d not in ids or d == f.get("id"):
                errs.append("%s line %d: derived_from %r is not another fact in the ledger" % (LEDGER, f["_line"], d))
    # citations: path, commit, symbol, lines resolve at the recorded commit
    need = []
    for fid, f in ids.items():
        s = f.get("source")
        if s is None:
            continue
        w = "%s %s" % (LEDGER, fid)
        if not isinstance(s, dict):
            errs.append("%s: source must be an object" % w)
            continue
        bad = [k for k in s if k not in SOURCE_REQUIRED + SOURCE_OPTIONAL] + [k for k in SOURCE_REQUIRED if k not in s]
        if bad:
            errs.append("%s: source has missing or unknown keys %s" % (w, bad))
            continue
        if not safe_path(s["path"]) and s["path"] != ".":
            errs.append("%s: source.path %r is not a project-relative path" % (w, s["path"]))
            continue
        if not isinstance(s["commit"], str) or not SHA.match(s["commit"]):
            errs.append("%s: source.commit must be a hex commit id" % w)
            continue
        if not isinstance(s["timestamp"], str) or not STAMP.match(s["timestamp"]):
            errs.append("%s: source.timestamp must be YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ" % w)
        elif future(s["timestamp"]):
            errs.append("%s: source.timestamp %s is in the future (write UTC, not local time)" % (w, s["timestamp"]))
        if not all(isinstance(s[k], str) and s[k].strip() for k in ("repo", "branch")):
            errs.append("%s: source.repo and source.branch must be non-empty text" % w)
        if "lines" in s and not (isinstance(s["lines"], str) and LINES.match(s["lines"])):
            errs.append("%s: source.lines must look like 12 or 12-30" % w)
        need.append((fid, s))
    blobs = read_blobs(root, [spec(s["commit"], s["path"]) for _, s in need])
    for fid, s in need:
        b = blobs.get(spec(s["commit"], s["path"]))
        w = "%s %s" % (LEDGER, fid)
        if b is None:
            errs.append("%s: %s does not exist at commit %s" % (w, s["path"], s["commit"]))
            continue
        kind, data = b
        text = data.decode("utf-8", "replace") if kind == "blob" else ""
        if kind != "blob" and ("symbol" in s or "lines" in s):
            errs.append("%s: symbol and lines need a file, but %s is a folder" % (w, s["path"]))
            continue
        if "symbol" in s and (not isinstance(s["symbol"], str) or not s["symbol"] or s["symbol"] not in text):
            errs.append("%s: symbol %r not found in %s at %s" % (w, s.get("symbol"), s["path"], s["commit"]))
        if isinstance(s.get("lines"), str) and LINES.match(s["lines"]):
            m = LINES.match(s["lines"])
            a, z = int(m.group(1)), int(m.group(3) or m.group(1))
            if a < 1 or z < a or z > len(text.splitlines()):
                errs.append("%s: lines %s are outside %s (%d lines)" % (w, s["lines"], s["path"], len(text.splitlines())))
    # verdicts
    for v in verdicts:
        w = "%s/%s line %d" % (VERDICTS, v["_file"], v["_line"])
        if v.get("fact") not in ids:
            errs.append("%s: fact %r is not in the ledger" % (w, v.get("fact")))
        if v.get("verdict") not in VERDICT_KINDS:
            errs.append("%s: verdict must be one of %s" % (w, list(VERDICT_KINDS)))
        if v.get("by") != VALIDATOR:
            errs.append("%s: only %s writes verdicts (by=%r)" % (w, VALIDATOR, v.get("by")))
        if v.get("method") not in METHODS:
            errs.append("%s: method must be one of %s" % (w, list(METHODS)))
        if not str(v.get("evidence") or "").strip():
            errs.append("%s: evidence is empty" % w)
        if not isinstance(v.get("at"), str) or not STAMP.match(v["at"]):
            errs.append("%s: at must be a date or timestamp" % w)
        elif future(v["at"]):
            errs.append("%s: at %s is in the future (write UTC, not local time)" % (w, v["at"]))
        if v.get("verdict") == "validated" and ids.get(v.get("fact"), {}).get("status") == "Unknown":
            errs.append("%s: an Unknown fact cannot be validated; the maker must restate it first" % w)
    for a in approvals:
        w = "%s line %d" % (APPROVALS, a["_line"])
        by = str(a.get("by") or "").strip()
        if a.get("fact") not in ids:
            errs.append("%s: fact %r is not in the ledger" % (w, a.get("fact")))
        if not by or by.endswith("-agent"):
            errs.append("%s: 'by' must name a person, not an agent" % w)
        if not isinstance(a.get("at"), str) or not STAMP.match(a["at"]):
            errs.append("%s: at must be a date or timestamp" % w)
        elif future(a["at"]):
            errs.append("%s: at %s is in the future (write UTC, not local time)" % (w, a["at"]))
    # documents
    cites, headed = doc_citations(root)
    for doc, cs in cites.items():
        for c in sorted(cs - set(ids)):
            errs.append("%s: cites %s, which is not in the ledger" % (doc, c))
    for doc in sorted(headed - set(cites)):
        errs.append("%s: a discovery document must cite at least one fact [F-0001]" % doc)
    if strict:
        eff = effective(facts, verdicts, approvals)
        for f in facts:
            e = eff.get(f.get("id"))
            if e is None or f.get("superseded_by") or f.get("status") == "Unknown":
                continue
            if e["verdict"] is None:
                errs.append("%s %s: no verdict yet (validation is required)" % (LEDGER, f["id"]))
            elif e["verdict"] == "contradicted":
                errs.append("%s %s: contradicted by the validator; restate it and set superseded_by" % (LEDGER, f["id"]))
    try:
        v = read_version(root)
    except DiscoveryError as e:
        errs.append(str(e))
        v = None
    if v is not None:
        w = VERSION
        if not isinstance(v, dict) or set(v) != set(VERSION_KEYS):
            errs.append("%s: keys must be exactly %s" % (w, list(VERSION_KEYS)))
        else:
            if not isinstance(v["version"], int) or isinstance(v["version"], bool) or v["version"] < 1:
                errs.append("%s: version must be an integer, 1 or more" % w)
            if not isinstance(v["commit"], str) or not SHA.match(v["commit"]):
                errs.append("%s: commit must be a git hash" % w)
            if not isinstance(v["date"], str) or not STAMP.match(v["date"]):
                errs.append("%s: date must be a date or timestamp" % w)
            if not isinstance(v["facts"], int) or isinstance(v["facts"], bool) or v["facts"] < 0:
                errs.append("%s: facts must be a count" % w)
            for k in ("workflow", "by"):
                if not isinstance(v[k], str) or not v[k].strip():
                    errs.append("%s: %s must be a non-empty string" % (w, k))
    return errs


# ---------- effective status ----------
def effective(facts, verdicts, approvals):
    """{id: {status, confidence, verdict}} computed from the three files. The last verdict per fact wins."""
    last = {}
    nat = lambda s: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]  # noqa: E731  (file -2 before -10)
    stamp = lambda a: a if len(a) > 10 else a + "T00:00:00Z"  # noqa: E731  (a date sorts as the start of that day)
    for v in sorted(verdicts, key=lambda r: (stamp(str(r.get("at"))), nat(r.get("_file", "")), r.get("_line", 0))):
        last[v.get("fact")] = v
    approved = {a.get("fact") for a in approvals}
    out = {}
    for f in facts:
        v = last.get(f.get("id"))
        status = f.get("status")
        if status not in MAKER_STATUS:
            status = "Invalid"  # a maker cannot write Validated or Human Approved; check reports it
        if f.get("superseded_by"):
            out[f.get("id")] = {"status": "Superseded", "confidence": f.get("confidence"), "verdict": v.get("verdict") if v else None}
            continue
        if v and v.get("verdict") == "validated" and status not in ("Unknown", "Invalid"):
            status = "Validated"
        if f.get("id") in approved and not (v and v.get("verdict") == "contradicted") and status not in ("Unknown", "Invalid"):
            status = "Human Approved"
        out[f.get("id")] = {"status": status, "confidence": f.get("confidence"), "verdict": v.get("verdict") if v else None}
    return out


def status_report(root):
    facts, verdicts, approvals, errs = load(root)
    eff = effective(facts, verdicts, approvals)
    counts = {s: 0 for s in EFFECTIVE}
    counts["Superseded"] = 0
    for e in eff.values():
        counts[e["status"]] = counts.get(e["status"], 0) + 1
    byid = {f["id"]: f for f in facts if "id" in f}
    gaps = [{"id": i, "reason": "invalid status in facts.jsonl", "claim": byid[i]["claim"], "note": ""} for i, e in eff.items() if e["status"] == "Invalid"]
    gaps += [{"id": i, "reason": "Unknown", "claim": byid[i]["claim"], "note": byid[i].get("note", "")} for i, e in eff.items() if e["status"] == "Unknown"]
    gaps += [{"id": i, "reason": "contradicted by the validator", "claim": byid[i]["claim"], "note": ""} for i, e in eff.items() if e["verdict"] == "contradicted"]
    gaps += [{"id": i, "reason": "unverifiable", "claim": byid[i]["claim"], "note": ""} for i, e in eff.items() if e["verdict"] == "unverifiable"]
    gaps += [{"id": i, "reason": "low confidence, not validated", "claim": byid[i]["claim"], "note": ""} for i, e in eff.items()
             if e["confidence"] == "low" and e["status"] in ("Discovered", "Inferred")]
    return {"facts": len(facts), "counts": counts, "gaps": gaps, "ledger_errors": errs}


# ---------- approve ----------
def approve(root, fact_ids, by, note=None, at=None):
    by = (by or "").strip()
    if not by or by.endswith("-agent"):
        raise DiscoveryError("approve needs --by with the name of the person who approved (not an agent)")
    facts, _, approvals, errs = load(root)
    have = {f.get("id") for f in facts}
    miss = [i for i in fact_ids if i not in have]
    if miss or not fact_ids:
        raise DiscoveryError("unknown or no fact ids: %s" % (miss or "none given"))
    done = {a.get("fact") for a in approvals}
    rows = [{"fact": i, "by": by, "at": at or now(), **({"note": note} if note else {})} for i in fact_ids if i not in done]
    p = Path(root) / APPROVALS
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(", ", ": ")) + "\n")
    return len(rows)


# ---------- baseline version ----------
VERSION_KEYS = ("version", "commit", "date", "workflow", "facts", "by")
def read_version(root):
    p = Path(root) / VERSION
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise DiscoveryError("%s is not valid JSON: %s" % (VERSION, e))
def baseline(root, workflow, by, at=None):
    """Record the approved baseline in discovery-version.json (KADR-002). Returns the document written.
    Needs a person, `check --strict` clean, the workflow's baseline-approval stage awaiting approval or done, and no uncommitted
    change under sdlc-docs/knowledge/ (the baseline describes committed files). An earlier baseline's ledger moves to history/<version>/."""
    root = Path(root)
    by = (by or "").strip()
    if not by or by.endswith("-agent"):
        raise DiscoveryError("baseline needs --by with the name of the person who approved (not an agent)")
    if not workflow:
        raise DiscoveryError("baseline needs the workflow id, for example discovery-001")
    errs = check(root, strict=True)
    if errs:
        raise DiscoveryError("check --strict must pass first (%d findings, first: %s)" % (len(errs), errs[0]))
    sp = root / "sdlc-docs/state/workflows" / workflow / "state.json"
    if not sp.exists():
        raise DiscoveryError("no state file for workflow %r" % workflow)
    st = {s.get("id"): s for s in json.loads(sp.read_text(encoding="utf-8")).get("stages", [])}.get("baseline-approval")
    if not st or st.get("status") not in ("awaiting_approval", "done"):
        raise DiscoveryError("stage baseline-approval of %s must be awaiting_approval or done (it is %s)" % (workflow, (st or {}).get("status", "missing")))
    dirty = [l for l in git(root, "status", "--porcelain", "-uall", "--", KNOW).stdout.splitlines() if l.strip()]
    if dirty:
        raise DiscoveryError("commit these first; the baseline describes committed files: %s" % "; ".join(dirty[:3]))
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    prev = read_version(root)
    version = 1
    if prev is not None:
        pv, pc = prev.get("version"), prev.get("commit")
        if not isinstance(pv, int) or not isinstance(pc, str) or not SHA.match(pc):
            raise DiscoveryError("%s is malformed; fix it before a new baseline" % VERSION)
        version = pv + 1
        old = git(root, "show", "%s:%s" % (pc, LEDGER), check=False)
        if old.returncode == 0:
            dest = root / HISTORY / str(pv)
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "facts.jsonl").write_text(old.stdout, encoding="utf-8", newline="\n")
    facts = sum(1 for l in (root / LEDGER).read_text(encoding="utf-8").splitlines() if l.strip())
    doc = {"version": version, "commit": head, "date": (at or now())[:10], "workflow": workflow, "facts": facts, "by": by}
    p = root / VERSION
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return doc
# ---------- scan ----------
def _repo_name(root):
    p = git(root, "config", "--get", "remote.origin.url", check=False)
    u = p.stdout.strip().rstrip("/")
    name = re.split(r"[/:\\]", u)[-1] if u else Path(root).resolve().name
    return re.sub(r"\.git$", "", name) or Path(root).resolve().name


def _pom_facts(text):
    out = {}
    m = re.search(r"<java\.version>\s*([^<\s]+)\s*</java\.version>|<maven\.compiler\.(?:release|source)>\s*([^<\s]+)\s*<", text)
    if m:
        out["java"] = m.group(1) or m.group(2)
    m = re.search(r"<parent>.*?<artifactId>\s*([^<\s]+)\s*</artifactId>\s*<version>\s*([^<\s]+)\s*</version>", text, re.S)
    if m:
        out["parent"] = "%s %s" % m.groups()
    deps = re.findall(r"<dependency>.*?<artifactId>\s*([^<\s]+)\s*</artifactId>", re.sub(r"(?s)<dependencyManagement>.*?</dependencyManagement>", "", text), re.S)
    out["dependencies"] = deps
    return out


def _package_facts(text):
    try:
        o = json.loads(text)
    except ValueError:
        return {"unreadable": True}
    runtime, dev = o.get("dependencies") or {}, o.get("devDependencies") or {}
    deps = {**runtime, **dev}
    return {"name": o.get("name"), "scripts": sorted((o.get("scripts") or {}).keys()), "dependencies": sorted(runtime), "devDependencies": sorted(dev),
            "frameworks": {k: deps[k] for k in ("@angular/core", "react", "vue", "next") if k in deps}}


def scan(root, at=None, roots=None, excl=None):
    """Mechanical facts from `git ls-files` at HEAD (no model involved): returns a list of fact dicts without ids."""
    root = Path(root)
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    branch = git(root, "branch", "--show-current", check=False).stdout.strip() or "detached"
    if roots is None:
        roots, excl = scope(root)
    repo, ts = _repo_name(root), at or now()
    files = [f for f in git(root, "ls-files").stdout.splitlines() if in_scope(f, roots, excl or [])]
    if not files:
        raise DiscoveryError("no tracked files under the discovery roots %s; check discovery_roots in %s" % (roots, PROJECT_FILE))

    def fact(claim, path, conf="high", evidence="git ls-files and file contents at the recorded commit", symbol=None):
        s = {"repo": repo, "branch": branch, "commit": head, "path": path, "timestamp": ts}
        if symbol:
            s["symbol"] = symbol
        return {"claim": claim, "status": "Discovered", "confidence": conf, "origin": "scan", "source": s, "evidence": evidence}
    out = [fact("Repository %s is at branch %s, commit %s; %d tracked files are in the discovery scope (%s)." % (
        repo, branch, head[:10], len(files), ", ".join(roots) if roots else "whole repository"), ".")]
    tops = {}
    for f in files:
        top = f.split("/")[0] if "/" in f else "."
        tops.setdefault(top, []).append(f)
    for top, fs in sorted(tops.items()):
        if top == ".":
            continue
        ext = {}
        for f in fs:
            e = Path(f).suffix.lower() or "(none)"
            ext[e] = ext.get(e, 0) + 1
        mix = ", ".join("%s %d" % kv for kv in sorted(ext.items(), key=lambda kv: (-kv[1], kv[0]))[:6])
        tests = [f for f in fs if re.search(r"(^|/)(test|tests|__tests__)/|\.(spec|test)\.[jt]sx?$|(Test|Tests|IT)\.java$|(^|/)test_[^/]*\.py$", f)]
        out.append(fact("%s holds %d files (largest types: %s); %d of them are test files." % (top, len(fs), mix, len(tests)), top))
    for f in files:
        base = f.rsplit("/", 1)[-1]
        if base not in BUILD_FILES and not re.match(r"docker-compose[^/]*\.ya?ml$", base) and not f.startswith(".github/workflows/"):
            continue
        blob = read_blobs(root, [spec(head, f)]).get(spec(head, f))
        text = blob[1].decode("utf-8", "replace") if blob else ""
        if base == "pom.xml":
            d = _pom_facts(text)
            claim = "%s is a Maven build%s%s; it declares %d dependencies: %s." % (
                f, " using Java %s" % d["java"] if d.get("java") else "", " with parent %s" % d["parent"] if d.get("parent") else "",
                len(d["dependencies"]), ", ".join(d["dependencies"][:25]) + (" and more" if len(d["dependencies"]) > 25 else ""))
            out.append(fact(claim, f, symbol="<dependencies>" if d["dependencies"] else None))
        elif base == "package.json":
            d = _package_facts(text)
            if d.get("unreadable"):
                out.append({"claim": "%s exists but is not valid JSON." % f, "status": "Unknown", "confidence": "low", "origin": "scan",
                            "note": "package.json could not be parsed"})
            else:
                out.append(fact("%s is the package %s; scripts: %s; %d dependencies and %d devDependencies%s." % (
                    f, d.get("name") or "(unnamed)", ", ".join(d["scripts"]) or "none", len(d["dependencies"]), len(d["devDependencies"]),
                    "; frameworks: " + ", ".join("%s %s" % kv for kv in d["frameworks"].items()) if d["frameworks"] else ""), f))
        elif base == "requirements.txt" and _requirements_names(text):
            names = _requirements_names(text)
            out.append(fact("%s lists %d Python dependencies: %s." % (f, len(names), _name_list(names)), f))
        elif base == "pyproject.toml" and _pyproject_facts(text)["dependencies"]:
            d = _pyproject_facts(text)
            out.append(fact("%s is a Python project%s%s; it declares %d dependencies: %s%s." % (
                f, " named %s" % d["name"] if d["name"] else "", " requiring Python %s" % d["python"] if d["python"] else "",
                len(d["dependencies"]), _name_list(d["dependencies"]),
                "; %d more in optional or dev groups" % len(d["optional"]) if d["optional"] else ""), f))
        else:
            out.append(fact("%s exists (%d lines)." % (f, len(text.splitlines())), f))
    return out


_PKG_NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*"


def _name_list(names, cap=25):
    return ", ".join(names[:cap]) + (" and more" if len(names) > cap else "")


def _requirements_names(text):
    """Package names of a requirements.txt, in file order, no versions. Skips comments, blank lines, options (-r, -e, --index-url) and URLs."""
    names = []
    for line in text.splitlines():
        line = line.split(" #")[0].strip()
        if not line or line.startswith(("#", "-")) or "://" in line.split(";")[0].split("@")[0]:
            continue
        m = re.match("(%s)" % _PKG_NAME, line)
        if m and m.group(1) not in names:
            names.append(m.group(1))
    return names


def _toml_sections(text):
    """Split TOML text into {header: body} by [header] lines. A regex pass, not a parser (tomllib needs Python 3.11; the floor is 3.9)."""
    parts = re.split(r"(?m)^\[+([^\]\n]+)\]+[ \t]*(?:#.*)?$", text)
    sections = {"": parts[0]}
    for i in range(1, len(parts) - 1, 2):
        sections[parts[i].strip()] = sections.get(parts[i].strip(), "") + parts[i + 1]
    return sections


def _toml_array_names(body, key):
    """Package names inside `key = [ "name>=1", ... ]`; the array may span lines and its strings may hold `[extra]`."""
    m = re.search(r"(?m)^[ \t]*%s[ \t]*=[ \t]*\[((?:\s|,|#[^\n]*|\"[^\"\n]*\"|'[^'\n]*')*)\]" % re.escape(key), body)
    if not m:
        return []
    names = []
    for s in re.findall(r"\"([^\"\n]*)\"|'([^'\n]*)'", re.sub(r"#[^\n]*", "", m.group(1))):
        n = re.match(r"\s*(%s)" % _PKG_NAME, s[0] or s[1])
        if n and n.group(1) not in names:
            names.append(n.group(1))
    return names


def _pyproject_facts(text):
    """Name, Python requirement and dependency names of a pyproject.toml ([project] and [tool.poetry] layouts), read with regexes."""
    secs = _toml_sections(text)
    proj, poetry = secs.get("project", ""), secs.get("tool.poetry", "")
    out = {"name": None, "python": None, "dependencies": [], "optional": []}
    for body in (proj, poetry):
        m = re.search(r"(?m)^[ \t]*name[ \t]*=[ \t]*[\"']([^\"'\n]+)[\"']", body)
        if m and not out["name"]:
            out["name"] = m.group(1)
    m = re.search(r"(?m)^[ \t]*requires-python[ \t]*=[ \t]*[\"']([^\"'\n]+)[\"']", proj)
    if m:
        out["python"] = m.group(1)
    out["dependencies"] = _toml_array_names(proj, "dependencies")
    for h, body in secs.items():
        if h == "project.optional-dependencies":
            for k in re.findall(r"(?m)^[ \t]*([A-Za-z0-9_.-]+)[ \t]*=[ \t]*\[", body):
                out["optional"] += [n for n in _toml_array_names(body, k) if n not in out["optional"]]
        elif re.fullmatch(r"tool\.poetry(\.group\.[^.]+)?\.(dev-)?dependencies", h):
            names = [n for n in re.findall(r"(?m)^[ \t]*(%s)[ \t]*=" % _PKG_NAME, body) if n.lower() != "python"]
            if h == "tool.poetry.dependencies":
                out["dependencies"] += [n for n in names if n not in out["dependencies"]]
            else:
                out["optional"] += [n for n in names if n not in out["optional"]]
    out["optional"] = [n for n in out["optional"] if n not in out["dependencies"]]
    return out


def _scan_key(f):
    """Key of a scan fact across refreshes: its source path, else the first word of the claim (the unreadable package.json fact has no source)."""
    return (f.get("source") or {}).get("path") or str(f.get("claim", "")).split(" ")[0]


def _history_next_id(root):
    """One above the highest fact id named in history/scan-*.jsonl (facts: id, verdicts and approvals: fact)."""
    top = 0
    hd = Path(root) / HISTORY
    for f in sorted(hd.glob("scan-*.jsonl")) if hd.is_dir() else []:
        for ln in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            m = re.match(r"^F-(\d+)$", str(r.get("id") if r.get("kind") == "fact" else r.get("fact", "")))
            top = max(top, int(m.group(1))) if m else top
    return top + 1


def scan_into_ledger(root, refresh=False, at=None, report=None):
    root = Path(root)
    facts, verdicts, approvals, errs = load(root)
    if errs:
        raise DiscoveryError("the ledger has errors; run `discovery check` first: %s" % errs[0])
    old = [f for f in facts if f.get("origin") == "scan"]
    if old and not refresh:
        raise DiscoveryError("the ledger already has %d scan facts; use --refresh to update them (unchanged facts keep their ids)" % len(old))
    keep = [f for f in facts if f.get("origin") != "scan"]
    new = scan(root, at)
    # Match each new scan fact to an old one by key (source.path, else the first word of the claim): same claim keeps the
    # old record untouched, a different claim keeps the id with the new content, no match gets a new id (F4-2).
    by_key = {}
    for f in old:
        by_key.setdefault(_scan_key(f), []).append(f)
    matched = {}  # old id -> the record that replaces it
    added = []
    changed = []
    for nf in new:
        cands = by_key.get(_scan_key(nf)) or []
        if not cands:
            added.append(nf)
            continue
        of = cands.pop(0)
        if of.get("claim") == nf.get("claim"):
            matched[of["id"]] = of
        else:
            matched[of["id"]] = {"id": of["id"], **nf}
            changed.append(of["id"])
    removed = sorted(f["id"] for f in old if f["id"] not in matched)
    used = {d for f in keep for d in (f.get("derived_from") or [])}
    held = sorted(i for i in removed if i in used)
    if held:
        raise DiscoveryError("scan facts %s are used by derived_from of other facts; restate those first" % held)
    gone = set(changed) | set(removed)
    old_by_id = {f["id"]: f for f in old}
    archive = [{"kind": "fact", **_clean(old_by_id[i])} for i in sorted(gone)] + [{"kind": "verdict", **_clean(v)} for v in verdicts if v.get("fact") in gone] \
        + [{"kind": "approval", **_clean(a)} for a in approvals if a.get("fact") in gone]
    if gone:  # the replaced scan facts and the verdicts and approvals about them are kept in history/, not deleted
        hp = root / HISTORY / ("scan-%s.jsonl" % (at or now()).replace(":", "").replace("-", ""))
        hp.parent.mkdir(parents=True, exist_ok=True)
        with open(hp, "a", encoding="utf-8", newline="\n") as fh:  # append: two refreshes in the same second must not overwrite the first archive
            fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in archive))
        vd = root / VERDICTS
        for f in sorted(vd.glob("*.jsonl")) if vd.is_dir() else []:
            if not any(v.get("_file") == f.name and v.get("fact") in gone for v in verdicts):
                continue  # F4-5: a verdict file that loses no row is left exactly as it is
            rows = [v for v in verdicts if v.get("_file") == f.name and v.get("fact") not in gone]
            _write_rows(f, [json.dumps(_clean(v), ensure_ascii=False) for v in rows])
        if (root / APPROVALS).is_file() and any(a.get("fact") in gone for a in approvals):
            _write_rows(root / APPROVALS, [json.dumps(_clean(a), ensure_ascii=False) for a in approvals if a.get("fact") not in gone])
    n = max(next_id(facts, verdicts, approvals), _history_next_id(root))  # an archived id is never given to a new fact
    new_ids = []
    out = []
    for f in facts:  # the ledger keeps its order: scan facts stay where they were, new ones go last
        if f.get("origin") != "scan":
            out.append(f)
        elif f["id"] in matched:
            out.append(matched[f["id"]])
    for i, f in enumerate(added):
        out.append({"id": "F-%04d" % (n + i), **f})
        new_ids.append("F-%04d" % (n + i))
    _write_facts(root, out)
    if report is not None:
        review = sorted(f["id"] for f in keep if set(f.get("derived_from") or []) & set(changed))
        paths = {f["id"]: (f.get("source") or {}).get("path") or "" for f in out if f.get("origin") == "scan"}  # F8-2
        paths.update({i: (old_by_id[i].get("source") or {}).get("path") or "" for i in removed})  # F8-2 (G2): a removed fact keeps its old path
        paths.update({f["id"]: (f.get("source") or {}).get("path") or "" for f in keep if f["id"] in review})  # F8-2 (G3)
        report.update(kept=sorted(i for i in matched if i not in changed), changed=sorted(changed), added=new_ids, removed=removed, review=review, paths=paths)
    return len(new), len(old)


# ---------- impact ----------
def _changed_between(root, a, b, roots, excl):
    """{path: A, M or D} for `git diff a..b`, limited to the discovery scope (a rename is D of the old path and A of the new)."""
    changed = {}
    for ln in git(root, "diff", "--name-status", "-M", "%s..%s" % (a, b)).stdout.splitlines():
        p = ln.split("\t")
        if p[0].startswith("R") and len(p) == 3:
            changed[p[1]], changed[p[2]] = "D", "A"
        elif len(p) >= 2:
            changed[p[-1]] = {"T": "M", "C": "A"}.get(p[0][0], p[0][0])
    return {k: v for k, v in changed.items() if in_scope(k, roots, excl)}


def _rev(root, ref):
    """Full commit id of a ref, or None when it does not name a commit here."""
    p = git(root, "rev-parse", "--verify", "-q", ref + "^{commit}", check=False)
    return p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else None


def _is_ancestor(root, a, b):
    """True when commit a is b or one of its ancestors."""
    return git(root, "merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def impact(root, since, to="HEAD", threshold=0.30):
    root = Path(root)
    if not re.match(r"^[0-9A-Za-z._/~^-]+$", since or "") or since.startswith("-") or not re.match(r"^[0-9A-Za-z._/~^-]+$", to) or to.startswith("-"):
        raise DiscoveryError("--since and --to must be commit ids or ref names")
    roots, excl = scope(root)
    changed = _changed_between(root, since, to, roots, excl)  # path -> A, M, D (a rename is D of the old path and A of the new)
    changed_all = _changed_between(root, since, to, [], excl)  # F10-2 (b): facts may cite files outside discovery_roots; excluded paths still do not count
    facts, _, _, errs = load(root)
    under = lambda p, base: base == "." or p == base or p.startswith(base.rstrip("/") + "/")  # noqa: E731
    stale, cited = {}, 0
    tracked = git(root, "ls-tree", "-r", "--name-only", to).stdout.splitlines()
    dirs = {"."} | {"/".join(f.split("/")[:i]) for f in tracked for i in range(1, f.count("/") + 1)}
    since_id, to_id = _rev(root, since), _rev(root, to)
    kinds = {}  # F8-7: source commit -> (how it is judged, the changes that happened after it)

    def after(c):
        if c in kinds:
            return kinds[c]
        full = _rev(root, c) if isinstance(c, str) and SHA.match(c) else None
        if not full or not since_id or not to_id:
            kinds[c] = ("unresolved", changed_all)  # not in this repository (shallow clone, pruned branch): the old rule
        elif _is_ancestor(root, to_id, full):
            kinds[c] = ("fresh", {})  # written at or after the end of the range: nothing happened to it yet
        elif full != since_id and _is_ancestor(root, since_id, full) and _is_ancestor(root, full, to_id):
            kinds[c] = ("mid", _changed_between(root, full, to_id, [], excl))  # written inside the range: only later changes count
        else:
            kinds[c] = ("old", changed_all)
        return kinds[c]
    fresh_skipped, unresolved, carry, repo_wide, unsourced, via_depends, cover = 0, 0, [], [], [], {}, []
    for f in facts:
        s = f.get("source")
        if f.get("superseded_by"):
            continue
        if not isinstance(s, dict) or "path" not in s:
            unsourced.append(f["id"])  # F10-1: no source path (Unknown), so no file can make it stale; the maker reads it
            continue
        if s["path"] == ".":
            repo_wide.append(f["id"])
            continue  # a fact about the whole repository changes with every commit; it would inflate the ratio
        cited += 1
        kind, ch = after(s.get("commit"))
        cover.append((s["path"], ch))  # F10-3: a fact covers a file added in the range only if the fact was written after the file existed
        deps = [d for d in (f.get("depends_on") if isinstance(f.get("depends_on"), list) else []) if isinstance(d, str)]  # F10-2 (a): declared paths

        def hit_of(chg, bases):
            return [(p, k) for p, k in chg.items() if any(under(p, b) and (k in ("M", "D") or b in dirs) for b in bases)]
        hit = hit_of(ch, [s["path"]] + deps)
        if kind == "unresolved":
            unresolved += 1
        elif not hit and hit_of(changed_all, [s["path"]] + deps):
            fresh_skipped += 1  # the old rule counted it stale
        if hit:
            stale[f["id"]] = [("%s %s" % (k, p)) for p, k in hit[:3]]
            if not hit_of(ch, [s["path"]]):
                via_depends[f["id"]] = [p for p, k in hit[:3]]  # stale only because of a declared depends_on path
        else:
            carry.append(f["id"])  # F8-3: no changed file under its path, safe to carry
    cites, _ = doc_citations(root)
    docs = sorted(d for d, cs in cites.items() if cs & set(stale))
    unseen = sorted(p for p, k in changed.items() if k == "A" and not any(under(p, c) and ch.get(p) != "A" for c, ch in cover))
    groups = {}
    for p in unseen:
        groups.setdefault(p.rpartition("/")[0] or ".", []).append(p.rpartition("/")[2])
    full = sorted(p for p in changed if FULL_PATTERNS.search(p))
    ratio = (len(stale) / cited) if cited else 0.0
    mem = []
    mp = root / MEMORY
    if mp.is_file():
        try:
            recs = json.loads(mp.read_text(encoding="utf-8-sig")).get("records") or []
            mem = sorted(r["id"] for r in recs if isinstance(r, dict) and str(r.get("source_path", "")).split("#")[0] in changed and r.get("status") == "current")
        except ValueError:
            pass
    return {"since": since, "to": to, "changed": len(changed), "stale_facts": stale, "docs_to_update": docs, "unseen_additions": unseen[:50],
            "unseen_total": len(unseen), "full_triggers": full[:20], "stale_ratio": round(ratio, 3), "threshold": threshold,
            "advice": "full rediscovery" if full or ratio >= threshold else "selective rediscovery", "memory_records": mem, "ledger_errors": errs[:3],
            "advice_reason": ("build or dependency files changed in the range: " + ", ".join(full[:5]) + (" ..." if len(full) > 5 else "")) if full else
            ("stale ratio %s is at or above the threshold %s" % (round(ratio, 3), threshold) if ratio >= threshold else
             "stale ratio %s is below the threshold %s and no build or dependency file changed" % (round(ratio, 3), threshold)),
            "fresh_skipped": fresh_skipped, "unresolved_commit": unresolved, "carry": carry, "repo_wide": repo_wide,
            "unsourced": unsourced, "stale_via_depends": via_depends, "unseen_groups": {k: {"count": len(v), "names": v[:5]} for k, v in sorted(groups.items())},
            "changed_files": dict(sorted(changed.items())), "changed_outside_roots": sorted({e.split(" ", 1)[1] for v in stale.values() for e in v} - set(changed))}


def impact_brief(root, r):
    """F8-3: the hand-off for the maker of a refresh, as markdown, built from an `impact` result. The orchestrator gives it to the maker before the stage."""
    facts, _, _, _ = load(root)
    by_id = {f["id"]: f for f in facts}
    one = lambda i: "%s (%s) %s" % (i, by_id.get(i, {}).get("status", "?"), " ".join(str(by_id.get(i, {}).get("claim", "")).split())[:110])  # noqa: E731
    out = ["# Refresh brief", "",
           "Range %s..%s. Changed files in scope: %d. Stale facts: %d of %d cited (ratio %s, threshold %s). Advice: %s." % (
               r["since"], r["to"], r["changed"], len(r["stale_facts"]), len(r["stale_facts"]) + len(r["carry"]), r["stale_ratio"], r["threshold"], r["advice"]) + (" Reason: %s." % r["advice_reason"] if r.get("advice_reason") else ""),
           "Facts written after the range started and not touched since are not counted stale (skipped: %d). Commit not found here: %d." % (
               r["fresh_skipped"], r["unresolved_commit"]), "",
           "Rules for the maker: carry a fact only if it is in the carry list below (no changed file under its path or its depends_on paths). Never carry by id range. "
           "Read the claim of every carried fact: if it counts things, says no, only or all, or describes code in a folder other than the cited path, "
           "check it with one search of the current tree before you carry it (F10-2). "
           "Read every fact with no source path in its own section (F10-1). "
           "Every stale fact is re-read at the current commit, then confirmed (new source commit), restated, or superseded. "
           "Set depends_on on a new fact whose claim counts, says no or only, or spans files other than the cited one. "
           "Look at the added files with no fact, and at the full triggers, before you decide what to rescan.", ""]
    outside = set(r.get("changed_outside_roots") or [])
    mark = lambda e: e + (" (outside the discovery roots)" if e.split(" ", 1)[-1] in outside else "")  # noqa: E731
    claim = lambda i: " ".join(str(by_id.get(i, {}).get("claim", "")).split())[:110]  # noqa: E731
    if r["full_triggers"]:
        out += ["## Full triggers (build or dependency files changed)"] + ["- " + p for p in r["full_triggers"]] + [""]
    files = list(r["changed_files"].items())
    out += ["## Changed files in scope (%d)" % len(files)] + ["- %s %s" % (k, p) for p, k in files[:200]]
    if len(files) > 200:
        out.append("- ... and %d more (run `git diff --name-status %s..%s`)" % (len(files) - 200, r["since"], r["to"]))
    out += ["", "## Stale facts, by the file they cite (%d)" % len(r["stale_facts"])]
    groups = {}
    for i in r["stale_facts"]:
        groups.setdefault((by_id.get(i, {}).get("source") or {}).get("path", "?"), []).append(i)
    for path in sorted(groups):
        out.append("### %s (changed: %s)" % (path, "; ".join(mark(e) for e in r["stale_facts"][groups[path][0]])))
        out += ["- " + one(i) + (" [stale through depends_on: %s]" % ", ".join(r["stale_via_depends"][i]) if i in r.get("stale_via_depends", {}) else "") for i in groups[path]]
    out += ["", "## Carry list (%d): no changed file under the cited path or its depends_on paths. Read each claim." % len(r["carry"])]
    out += ["- %s  %s  (%s) %s" % (i, (by_id.get(i, {}).get("source") or {}).get("path", "?"), by_id.get(i, {}).get("status", "?"), claim(i)) for i in r["carry"]]
    uns = r.get("unsourced") or []
    out += ["", "## Facts with no source path (%d): no file can make them stale; read each claim and note against the current tree" % len(uns)]
    out += ["- %s  note: %s" % (one(i), " ".join(str(by_id.get(i, {}).get("note", "")).split())[:120]) for i in uns]
    out += ["", "## Facts about the whole repository (%d), review if the architecture or build changed" % len(r["repo_wide"]), ", ".join(r["repo_wide"]) or "none",
            "", "## Added files with no fact (%d)" % r["unseen_total"],
            "A folder fact written before a file existed does not cover it. Files are grouped by folder."]
    out += ["- %s/ (%d): %s%s" % (k, g["count"], ", ".join(g["names"]), ", ..." if g["count"] > len(g["names"]) else "") for k, g in sorted((r.get("unseen_groups") or {}).items())]
    return "\n".join(out) + "\n"


# ---------- run-commands ----------
COUNT_GROUPS = ("tests", "failures", "skipped")


def _out_path(root, out):
    """`--out` (F5-1): a relative file path under sdlc-docs/, no `..`, no drive or leading slash, not a directory."""
    if out is None:
        return Path(root) / RESULTS
    s = str(out).replace("\\", "/")
    parts = s.split("/")
    if (not s or s.startswith("/") or re.match(r"^[A-Za-z]:", s) or ".." in parts or "" in parts or "." in parts
            or parts[0] != "sdlc-docs" or len(parts) < 2 or any("\x00" in x for x in parts)):
        raise DiscoveryError("--out must be a relative file path under sdlc-docs/ (no '..', no drive), got %r" % (out,))
    p = Path(root) / s
    if p.is_dir():
        raise DiscoveryError("--out %r is a directory" % (out,))
    return p


def _counts(pattern, text):
    """Counts from the LAST match of the command's `count` regex; None when there is no match or a group is missing (never zeros)."""
    last = None
    for m in pattern.finditer(text):
        last = m
    if last is None:
        return None
    d = last.groupdict()
    if any(d.get(g) is None or not str(d[g]).isdigit() for g in COUNT_GROUPS):
        return None
    return {g: int(d[g]) for g in COUNT_GROUPS}


def run_commands(root, at=None, out=None):
    root = Path(root)
    target = _out_path(root, out)  # checked before any command runs
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    blob = read_blobs(root, [spec(head, PROJECT_FILE)]).get(spec(head, PROJECT_FILE))
    if not blob:
        raise DiscoveryError("%s is not committed; commands are read from the committed version only" % PROJECT_FILE)
    try:
        committed = loads(blob[1].decode("utf-8-sig")) or {}
    except YamlError as e:
        raise DiscoveryError("%s: %s" % (PROJECT_FILE, e))
    cmds = committed.get("validation_commands")
    allowed = allowed_exes(committed)  # committed version only, like the commands
    if not isinstance(cmds, list) or not cmds:
        raise DiscoveryError("%s needs a non-empty list 'validation_commands'" % PROJECT_FILE)
    dirty = [ln for ln in git(root, "status", "--porcelain").stdout.splitlines()
             if not ln[3:].startswith("sdlc-docs/") or ln[3:].strip('"') == PROJECT_FILE]
    if dirty:
        raise DiscoveryError("the working tree is not clean outside sdlc-docs/ (%s ...); commit or stash first" % dirty[0].strip())
    res = []
    patterns = {}
    for c in cmds:  # an invalid `count` regex is an error that names the command, before anything runs
        if isinstance(c, dict) and c.get("count") is not None:
            try:
                if not isinstance(c["count"], str):
                    raise ValueError("not a string")
                patterns[c.get("name")] = re.compile(c["count"], re.M)
            except (re.error, ValueError) as e:
                raise DiscoveryError("validation command %s: invalid count pattern (%s)" % (c.get("name"), e))
    for c in cmds:
        if not isinstance(c, dict) or not isinstance(c.get("run"), list) or not c["run"] or not all(isinstance(x, str) for x in c["run"]) or not c.get("name"):
            raise DiscoveryError("each validation command needs name and run (a list of words), got %r" % (c,))
        exe = c["run"][0]
        if exe not in allowed:
            raise DiscoveryError("validation command %s: %r is not an allowed executable %s (a project can add tools with validation_executables in project.yaml)" % (c["name"], exe, list(allowed)))
        cwd = str(c.get("cwd", "."))
        if cwd != "." and not safe_path(cwd):
            raise DiscoveryError("validation command %s: cwd %r is not project-relative" % (c["name"], cwd))
        t0 = time.time()
        try:
            found = shutil.which(exe, path=None)  # resolves npm.cmd and mvn.cmd on Windows
            if not found:
                raise FileNotFoundError(exe)
            p = subprocess.run([found] + c["run"][1:], cwd=str(root / cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               stdin=subprocess.DEVNULL, timeout=int(c.get("timeout", 900)),
                               env={**{k: v for k, v in os.environ.items() if k != "FORCE_COLOR"}, "NO_COLOR": "1"})  # no ANSI colour codes in the recorded tail
            row = {"name": c["name"], "command": c["run"], "cwd": cwd, "exit_code": p.returncode, "seconds": round(time.time() - t0, 1),
                   "tail": (p.stdout + p.stderr).strip().splitlines()[-20:]}
            if c["name"] in patterns:
                counts = _counts(patterns[c["name"]], p.stdout + "\n" + p.stderr)
                if counts is not None:
                    row["counts"] = counts
            res.append(row)
        except (OSError, subprocess.TimeoutExpired) as e:
            res.append({"name": c["name"], "command": c["run"], "cwd": cwd, "exit_code": None, "seconds": round(time.time() - t0, 1),
                        "tail": ["unavailable: %s" % type(e).__name__], "unavailable": True})
    doc = {"commit": head, "at": at or now(), "results": res}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    return doc

