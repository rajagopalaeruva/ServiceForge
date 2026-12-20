"""Workflow state (ADR-015): validator, commands, consistency check, writer. Standard library only."""
import copy
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .miniyaml import YamlError, loads

SCHEMA_VERSION = 2   # KADR-003: version 2 adds the optional `delivery` record; version 1 states stay valid
SCHEMA_VERSIONS = (1, 2, 3)  # KADR-007: version 3 adds `spec_changes`; written only by `state spec-change`
DELIVERY_STAGES = ("commit", "push-review", "pull-request")
DELIVERY_KEYS = ("commit", "branch", "base", "pr")
PR_STATUS = ("not_configured", "prepared", "opened")
SPEC_CHANGE_KEYS = ("version", "reason", "by", "at", "from_stage", "cycle")  # KADR-007
DEFAULT_MAX_REWORK = 2  # KADR-007: used when config/policies.yaml has no max_rework
HEX_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
TYPES = ("feature", "bug", "migration", "discovery", "tech-debt")
STATE_TYPES = ("feature", "bug", "discovery", "migration")  # types that get a state.json now (ADR-015 D-1; discovery added by KADR-002, migration by flow 3)
TOP_REQUIRED = ("schema_version", "id", "type", "number", "slug", "workflow", "status", "created",
                "updated", "current_stage", "stages", "checkpoint")
TOP_OPTIONAL = ("title", "migrated_from", "project_type", "depth", "units", "delivery", "spec_changes")
PROJECT_TYPES = ("greenfield", "brownfield")  # KADR-001
DEPTHS = ("minimal", "standard", "comprehensive")
UNIT_STATUS = ("pending", "in_progress", "done")
STAGE_REQUIRED = ("id", "phase", "status", "attempts", "rework_cycles", "approval")
SKIP_NOTE_MIN = 15
STAGE_OPTIONAL = ("started", "first_started", "completed", "artifacts", "note")  # F1-13: `artifacts` is accepted but no longer written; first_started: time metric
APPROVAL_KEYS = ("state", "by", "at")
CHECKPOINT_KEYS = ("stage", "step", "at", "commit")
ARTIFACT_KEYS = ("path", "anchor", "sha256")
MIGRATED_KEYS = ("paths", "commit", "note")
WORKFLOW_KEYS = ("id", "version")
STAGE_STATUS = ("pending", "in_progress", "awaiting_approval", "done", "skipped", "failed", "blocked")
ACTIVE = ("in_progress", "awaiting_approval", "failed", "blocked")
APPROVAL_STATE = ("not_required", "pending", "approved", "rejected", "migrated")
WF_STATUS = ("not_started", "in_progress", "blocked", "deferred", "done", "abandoned")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
SHA = re.compile(r"^[0-9a-f]{64}$")
STALE_LOCK_SECONDS = 600


class StateError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- workflow definitions ----------
def _stage_def(s):
    return {"id": s.get("id"), "phase": s.get("phase"), "approval": bool(s.get("approval")),
            "conditional": s.get("conditional") is True, "criteria": str(s.get("criteria") or "").strip()}


def definition(kit, wf_id, version=None):
    """Stage list of a workflow at one version: current file if it matches, else the history copy."""
    kit = Path(kit)
    cur = kit / "workflows" / f"{wf_id}.yaml"
    for path in ([cur] if cur.is_file() else []) + [kit / "workflows" / "history" / f"{wf_id}-{version}.yaml"]:
        if path.is_file():
            try:
                w = loads(path.read_text(encoding="utf-8-sig"))
            except YamlError as e:
                raise StateError(f"{path.name}: {e}") from None
            if version is None or str(w.get("version")) == str(version):
                return [_stage_def(s) for s in w.get("stages") or []]
    raise StateError(f"no definition of workflow '{wf_id}' version '{version}'")


def current_version(kit, wf_id):
    p = Path(kit) / "workflows" / f"{wf_id}.yaml"
    if not p.is_file():
        raise StateError(f"no workflow file {p.name}")
    return str(loads(p.read_text(encoding="utf-8-sig")).get("version"))


# ---------- validator ----------
def _keys(obj, required, optional, where, errs):
    if not isinstance(obj, dict):
        errs.append(f"{where}: must be an object")
        return False
    for k in required:
        if k not in obj:
            errs.append(f"{where}: missing key '{k}'")
    for k in obj:
        if k not in required and k not in optional:
            errs.append(f"{where}: unknown key '{k}'")
    return True


def _ts(v, where, errs, allow_none=True):
    if v is None and allow_none:
        return
    if not isinstance(v, str) or not TS.match(v):
        errs.append(f"{where}: must be ISO 8601 UTC like 2026-01-01T00:00:00Z")


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _delivery_findings(s, errs):
    """KADR-003: the `delivery` record (schema version 2 only) and the stage rules that need it."""
    dv = s.get("delivery")
    if dv is not None:
        if not _int(s.get("schema_version")) or s["schema_version"] < 2:
            errs.append("delivery needs schema_version 2")
        if _keys(dv, (), DELIVERY_KEYS, "delivery", errs):
            if "commit" in dv and not (isinstance(dv["commit"], str) and HEX_COMMIT.match(dv["commit"])):
                errs.append("delivery.commit must be 7 to 40 lower-case hex characters")
            for k in ("branch", "base"):
                if k in dv and not (isinstance(dv[k], str) and dv[k].strip()):
                    errs.append(f"delivery.{k} must be a non-empty string")
            pr = dv.get("pr")
            if "pr" in dv and _keys(pr, ("status",), ("url",), "delivery.pr", errs):
                if pr.get("status") not in PR_STATUS:
                    errs.append(f"delivery.pr.status must be one of {list(PR_STATUS)}")
                url = pr.get("url")
                if url is not None and not (isinstance(url, str) and url.strip()):
                    errs.append("delivery.pr.url must be a non-empty string or null")
                if pr.get("status") == "opened" and not url:
                    errs.append("delivery.pr.status 'opened' needs a url")
    if s.get("migrated_from") is not None or not isinstance(s.get("stages"), list):
        return
    have = dv if isinstance(dv, dict) else {}
    for st in s["stages"]:
        if not isinstance(st, dict):
            continue
        sid, status = st.get("id"), st.get("status")
        if sid == "commit" and status == "done":
            for k in ("commit", "branch"):
                if not have.get(k):
                    errs.append(f"stage commit: done needs delivery.{k}")
        if sid == "pull-request" and status in ("awaiting_approval", "done") and not have.get("base"):
            errs.append(f"stage pull-request: {status} needs delivery.base")


def _spec_change_findings(s, errs):
    """KADR-007: the `spec_changes` list (schema version 3 only)."""
    sc = s.get("spec_changes")
    if sc is None:
        return
    if not _int(s.get("schema_version")) or s["schema_version"] < 3:
        errs.append("spec_changes needs schema_version 3")
    if not isinstance(sc, list) or not sc:
        errs.append("spec_changes must be a non-empty list")
        return
    ids = [x.get("id") for x in s.get("stages") or [] if isinstance(x, dict)]
    for i, e in enumerate(sc):
        w = f"spec_changes[{i}]"
        if not _keys(e, SPEC_CHANGE_KEYS, (), w, errs):
            continue
        for k in ("version", "reason", "by"):
            if not (isinstance(e.get(k), str) and e[k].strip()):
                errs.append(f"{w}.{k} must be a non-empty string")
        _ts(e.get("at"), f"{w}.at", errs, False)
        if e.get("from_stage") not in ids:
            errs.append(f"{w}.from_stage is not a stage of this workflow")
        if not _int(e.get("cycle")) or e["cycle"] < 1:
            errs.append(f"{w}.cycle must be an integer >= 1")


def validate(s, defn, folder=None):
    """Return a list of findings (empty means valid). defn is the stage list of the recorded version."""
    errs = []
    if not _keys(s, TOP_REQUIRED, TOP_OPTIONAL, "state", errs):
        return errs
    if s.get("schema_version") not in SCHEMA_VERSIONS or isinstance(s.get("schema_version"), bool):
        errs.append(f"schema_version must be one of {list(SCHEMA_VERSIONS)}")
    _delivery_findings(s, errs)
    _spec_change_findings(s, errs)
    t, n = s.get("type"), s.get("number")
    if t not in TYPES:
        errs.append(f"type must be one of {list(TYPES)}")
    if not _int(n) or not 1 <= n <= 999:
        errs.append("number must be an integer from 1 to 999")
    elif t in TYPES and s.get("id") != f"{t}-{n:03d}":
        errs.append(f"id '{s.get('id')}' must equal '{t}-{n:03d}'")
    if folder is not None and s.get("id") != folder:
        errs.append(f"id '{s.get('id')}' differs from folder name '{folder}'")
    if not isinstance(s.get("slug"), str) or not SLUG.match(s["slug"]):
        errs.append("slug must match ^[a-z0-9]+(-[a-z0-9]+)*$")
    wf = s.get("workflow")
    if _keys(wf, WORKFLOW_KEYS, (), "workflow", errs) and wf.get("id") != t:
        errs.append(f"workflow.id '{wf.get('id')}' must equal type '{t}'")
    _ts(s.get("created"), "created", errs, False)
    _ts(s.get("updated"), "updated", errs, False)
    mig = s.get("migrated_from")
    if mig is not None:
        _keys(mig, ("paths", "commit"), ("note",), "migrated_from", errs)
    if s.get("project_type") is not None and s["project_type"] not in PROJECT_TYPES:
        errs.append(f"project_type must be one of {list(PROJECT_TYPES)}")
    if s.get("depth") is not None and s["depth"] not in DEPTHS:
        errs.append(f"depth must be one of {list(DEPTHS)}")
    if s.get("units") is not None:
        if not isinstance(s["units"], list):
            errs.append("units must be a list")
        else:
            names = []
            for u in s["units"]:
                if _keys(u, ("name", "status"), (), "unit", errs):
                    if not isinstance(u.get("name"), str) or not SLUG.match(u["name"]):
                        errs.append(f"unit name {u.get('name')!r} must match ^[a-z0-9]+(-[a-z0-9]+)*$")
                    if u.get("status") not in UNIT_STATUS:
                        errs.append(f"unit status must be one of {list(UNIT_STATUS)}")
                    names.append(u.get("name"))
            if len(set(names)) != len(names):
                errs.append("unit names must be unique")
    wstatus = s.get("status")
    if wstatus not in WF_STATUS:
        errs.append(f"status must be one of {list(WF_STATUS)}")
    stages = s.get("stages")
    if not isinstance(stages, list) or not stages:
        errs.append("stages must be a non-empty list")
        return errs
    ids = [x.get("id") if isinstance(x, dict) else None for x in stages]
    want = [(d["id"], d["phase"]) for d in defn]
    have = [(x.get("id"), x.get("phase")) if isinstance(x, dict) else (None, None) for x in stages]
    if have != want:
        errs.append(f"stage list differs from the workflow definition: have {have}, want {want}")
    adef = {d["id"]: d["approval"] for d in defn}
    seen_open = False
    active = 0
    for st in stages:
        if not isinstance(st, dict):
            errs.append("stage: must be an object")
            continue
        sid = st.get("id")
        w = f"stage {sid}"
        _keys(st, STAGE_REQUIRED, STAGE_OPTIONAL, w, errs)
        status = st.get("status")
        if status not in STAGE_STATUS:
            errs.append(f"{w}: status must be one of {list(STAGE_STATUS)}")
        for k in ("attempts", "rework_cycles"):
            if not _int(st.get(k)) or st.get(k) < 0:
                errs.append(f"{w}: {k} must be an integer >= 0")
        for k in ("started", "first_started", "completed"):
            _ts(st.get(k), f"{w}: {k}", errs)
        ap = st.get("approval")
        astate = None
        if _keys(ap, ("state",), ("by", "at"), f"{w}: approval", errs):
            astate = ap.get("state")
            if astate not in APPROVAL_STATE:
                errs.append(f"{w}: approval.state must be one of {list(APPROVAL_STATE)}")
            needs = adef.get(sid)
            if needs is False and astate in ("pending", "approved", "rejected"):
                errs.append(f"{w}: approval '{astate}' on a stage that needs no approval")
            if needs is True and astate == "not_required":
                errs.append(f"{w}: 'not_required' on a stage that needs approval")
            if astate == "approved":
                if not ap.get("by") or not ap.get("at"):
                    errs.append(f"{w}: approved needs 'by' and 'at'")
                _ts(ap.get("at"), f"{w}: approval.at", errs)
            if astate == "migrated" and mig is None:
                errs.append(f"{w}: approval 'migrated' needs migrated_from")
        for a in st.get("artifacts") or []:
            if _keys(a, ("path",), ARTIFACT_KEYS[1:], f"{w}: artifact", errs) and a.get("sha256") is not None \
                    and not SHA.match(str(a["sha256"])):
                errs.append(f"{w}: artifact sha256 must be 64 hex characters")
        if status in ("done", "skipped"):
            if seen_open:
                errs.append(f"{w}: '{status}' after a stage that is not done or skipped")
        else:
            seen_open = True
        if status in ACTIVE:
            active += 1
        if status == "done":
            if st.get("completed") is None and mig is None:
                errs.append(f"{w}: done needs 'completed'")
            if astate not in ("approved", "not_required", "migrated"):
                errs.append(f"{w}: done needs approval approved, not_required or migrated")
        if status == "awaiting_approval" and astate != "pending":
            errs.append(f"{w}: awaiting_approval needs approval 'pending'")
        if status == "skipped":
            if not str(st.get("note") or "").strip():
                errs.append(f"{w}: skipped needs a note")
            if adef.get(sid) and astate not in ("approved", "migrated"):
                errs.append(f"{w}: skipping an approval stage needs approval approved or migrated")
    if active > 1:
        errs.append("more than one stage is in_progress, awaiting_approval, failed or blocked")
    sts = [st.get("status") for st in stages if isinstance(st, dict)]
    open_ids = [st.get("id") for st in stages if isinstance(st, dict) and st.get("status") not in ("done", "skipped")]
    all_closed = not open_ids
    expect_cur = open_ids[0] if open_ids else None
    if s.get("current_stage") != expect_cur:
        errs.append(f"current_stage must be {expect_cur!r}")
    if all_closed and wstatus != "done":
        errs.append("all stages are done or skipped, so status must be 'done'")
    if wstatus == "done" and not all_closed:
        errs.append("status 'done' needs every stage done or skipped")
    if wstatus == "not_started" and any(x != "pending" for x in sts):
        errs.append("status 'not_started' needs every stage pending")
    if any(x in ("failed", "blocked") for x in sts) and wstatus != "blocked":
        errs.append("a failed or blocked stage needs workflow status 'blocked'")
    cp = s.get("checkpoint")
    if cp is None:
        if wstatus not in ("not_started", "done", "abandoned") and mig is None:
            errs.append("checkpoint may be null only for not_started, done, abandoned or migrated workflows")
    elif _keys(cp, CHECKPOINT_KEYS, (), "checkpoint", errs):
        if cp.get("stage") not in ids:
            errs.append("checkpoint.stage is not a stage of this workflow")
        _ts(cp.get("at"), "checkpoint.at", errs, False)
    return errs


# ---------- consistency with the Markdown rows (D-5 table) ----------
SPEC_WORDS = ("In Review", "In Progress", "Implemented", "Approved", "Verified", "Pre", "Draft", "Done")
SPEC_OK = {"Approved", "In Progress", "Implemented", "Verified", "Done"}
PLAN_OK = {"Approved", "In Progress", "Done"}
BUG_ORDER = ["New", "Triaged", "Reproduced", "Analysed", "Fix Proposed", "Approved", "Regression Reproduced",
             "Implemented", "Verified", "Closed"]
BUG_NEED = {"triage": "Triaged", "reproduce": "Reproduced", "fix-proposal": "Approved",
            "regression-test": "Regression Reproduced", "implement": "Implemented", "verify": "Verified"}


def _status_cell(path):
    try:
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\|\s*\*\*Status\*\*\s*\|\s*([^|]*?)\s*\|", line)
            if m:
                return m.group(1).strip("` ")
    except OSError:
        pass
    return None


def _word(cell, words):
    for w in sorted(words, key=len, reverse=True):
        if cell and cell.lower().startswith(w.lower()):
            return w
    return None


def _row_cells(line):
    """Raw cells of a Markdown table row (padding kept). An escaped `\\|` stays inside its cell; the leading and
    trailing pipe are optional."""
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return re.split(r"(?<!\\)\|", body)


def _tasks(plan):
    """Plan task rows as (id, status, stage). stage is the optional 11th column `Stage` (F1-9), else ""."""
    out = []
    try:
        lines = Path(plan).read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return out
    for line in lines:
        if re.match(r"^\|\s*(T-[\w]+)\s*\|", line, re.I):
            cells = [c.strip() for c in _row_cells(line)]
            if len(cells) >= 10 and not cells[9].lower().startswith("withdrawn"):  # a withdrawn task is never built
                stage = cells[10].strip("`* ").lower() if len(cells) > 10 else ""
                out.append((cells[0], cells[9], "" if stage in ("-", "—", "n/a") else stage))
    return out


def _task_findings(tasks, st, done):
    """F1-9: a task counts against the stage named in its Stage cell (empty means build).
    A plan without any Stage cell keeps the earlier rule: every task counts against build and test."""
    ok = ("Built", "Verified")
    status = [t[1] for t in tasks]
    if not any(t[2] for t in tasks):
        errs = []
        if done("build") and any(x not in ok for x in status):
            errs.append("build is done but a plan task is not Built or Verified")
        if done("test") and (any(x not in ok for x in status) or "Verified" not in status):
            errs.append("test is done but a plan task is still open or none is Verified")
        return errs
    errs, open_by = [], {}
    for tid, stat, stage in tasks:
        stage = stage or "build"
        if stage not in st:
            errs.append(f"plan task {tid} has Stage {stage!r}, which is not a stage of this workflow")
        elif done(stage) and stat not in ok:
            open_by.setdefault(stage, []).append(tid)
    for stage, ids in open_by.items():
        errs.append(f"{stage} is done but a plan task is not Built or Verified: {', '.join(ids)}")
    if done("test") and not any(t[1] == "Verified" for t in tasks if done(t[2] or "build")):
        errs.append("test is done but no plan task of a done stage is Verified")
    return errs


TASK_SET = ("Todo", "Doing", "Built")  # A2: values `state task` sets; Verified is set only by `approve`


def _set_cell(raw, value):
    """Replace the text of one raw table cell and keep its padding."""
    lead = len(raw) - len(raw.lstrip())
    trail = len(raw) - len(raw.rstrip())
    return raw[:lead] + value + (raw[len(raw) - trail:] if trail else "") if raw.strip() else f" {value} "


def _edit_tasks(plan, edit):
    """Call edit(task_id, status, stage) for each task row; it returns a new status or None. Writes plan.md only
    when something changed, keeping its line endings. Returns the list of (task_id, old, new)."""
    p = Path(plan)
    try:
        text = p.read_text(encoding="utf-8-sig", newline="")
    except OSError as e:
        raise StateError(f"cannot read {p.name}: {e}") from None
    changed, out = [], []
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        if re.match(r"^\|\s*(T-[\w]+)\s*\|", body, re.I):
            cells = _row_cells(body)  # same cells as _tasks reads
            if len(cells) >= 10:
                old = cells[9].strip("` *")
                if not old.lower().startswith("withdrawn"):
                    stage = cells[10].strip("`* ").lower() if len(cells) > 10 else ""
                    new = edit(cells[0].strip(), old, "" if stage in ("-", "—", "n/a") else stage)
                    if new and new != old:
                        cells[9] = _set_cell(cells[9], new)
                        changed.append((cells[0].strip(), old, new))
                        lead = body[: len(body) - len(body.lstrip())]
                        s = body.strip()
                        tail = "|" if s.endswith("|") and not s.endswith("\\|") else ""
                        line = lead + "|" + "|".join(cells) + tail + line[len(body):]
        out.append(line)
    if changed:
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text("".join(out), encoding="utf-8", newline="")
        os.replace(tmp, p)
    return changed


def set_task_status(plan, task, new):
    """A2: `state task`. Todo, Doing and Built are set here, Verified never. Returns (old, new)."""
    new = next((x for x in TASK_SET if x.lower() == str(new).strip().lower()), new)
    if new not in TASK_SET:
        raise StateError(f"task status must be one of {list(TASK_SET)}; Verified is set only when the owner approves the stage")
    seen = []

    def edit(tid, old, _stage):
        if tid.lower() != task.lower():
            return None
        seen.append(old)
        if old == "Verified":
            raise StateError(f"task {tid} is Verified; it is not changed here")
        if old not in TASK_SET:
            raise StateError(f"task {tid} has status {old!r}; expected one of {list(TASK_SET)}")
        return new
    _edit_tasks(plan, edit)
    if not seen:
        raise StateError(f"no task {task} (or it is withdrawn) in {Path(plan).name}")
    return seen[0], new


def open_tasks(plan, stage):
    """F11-17: ids of the tasks of `stage` that are not Built or Verified (same ownership rule as verify_tasks), read
    only. `approve` refuses while this list is not empty, because a task set Built afterwards is never Verified."""
    if not Path(plan).is_file():
        return []
    rows = _tasks(plan)
    legacy = not any(t[2] for t in rows)
    left = []

    def edit(tid, old, row_stage):
        mine = (stage == "test") if legacy else ((row_stage or "build") == stage)
        if mine and old not in ("Built", "Verified"):
            left.append(tid)
        return None
    _edit_tasks(plan, edit)
    return left


def verify_tasks(plan, stage):
    """A2: approving a human gate marks the Built tasks of that stage Verified. A task whose Stage cell is empty
    belongs to build; in a plan with no Stage cell at all the tasks belong to build and test. Returns (verified, left open)."""
    if not Path(plan).is_file():
        return [], []
    rows = _tasks(plan)
    legacy = not any(t[2] for t in rows)
    left = []

    def mine(row_stage):
        return stage == "test" if legacy else (row_stage or "build") == stage

    def edit(tid, old, row_stage):
        if not mine(row_stage):
            return None
        if old == "Built":
            return "Verified"
        if old != "Verified":
            left.append(tid)
        return None
    done = _edit_tasks(plan, edit)
    return [t[0] for t in done], left


def _adr_info(adr_dir, number):
    """Statuses of the product ADRs written for one feature (front matter `feature:`)."""
    res = []
    for f in sorted(Path(adr_dir).glob("ADR-*.md")) if Path(adr_dir).is_dir() else []:
        fm = re.match(r"^---\n(.*?)\n---", f.read_text(encoding="utf-8-sig").replace("\r\n", "\n"), re.S)
        if not fm:
            continue
        feat = re.search(r"^feature:\s*(\S+)", fm.group(1), re.M)
        stat = re.search(r"^status:\s*(\S+)", fm.group(1), re.M)
        if feat and feat.group(1) == str(number):
            res.append(stat.group(1) if stat else "")
    return res


def _no_adr_row(adr_dir, number):
    idx = Path(adr_dir) / "_index.md"
    if not idx.is_file():
        return False
    t = idx.read_text(encoding="utf-8-sig")
    m = re.search(r"## Features without ADRs(.*?)(\n## |\Z)", t, re.S)
    return bool(m and re.search(rf"^\|\s*{number}\s*\|", m.group(1), re.M))


def consistency(s, folder, adr_dir=None):
    """Compare stages marked done with the Markdown rows (ADR-015 D-5). Returns findings."""
    folder = Path(folder)
    errs = []
    mig = s.get("migrated_from") is not None
    st = {x["id"]: x["status"] for x in s["stages"]}

    def done(i):
        return st.get(i) == "done"
    if s["type"] == "feature":
        if done("requirements"):
            w = _word(_status_cell(folder / "spec.md"), SPEC_WORDS)
            if not (w in SPEC_OK or (w == "Pre" and mig)):
                errs.append(f"requirements is done but spec.md Status is {w!r}")
        if adr_dir is not None and (done("adr") or done("design-review")):
            adrs = _adr_info(adr_dir, s["number"])
            if done("adr") and not adrs and not _no_adr_row(adr_dir, s["number"]):
                errs.append("adr is done but the feature has no ADR file and no 'Features without ADRs' row")
            if done("design-review") and "proposed" in adrs:
                errs.append("design-review is done but an ADR of the feature is still 'proposed'")
        if done("plan"):
            w = _word(_status_cell(folder / "plan.md"), ("In Progress", "Approved", "Done", "Draft", "In Review"))
            if w not in PLAN_OK:
                errs.append(f"plan is done but plan.md Status is {w!r}")
        tasks = _tasks(folder / "plan.md")
        if tasks:
            errs += _task_findings(tasks, st, done)
    elif s["type"] == "bug":
        cell = _status_cell(folder / "bug.md")
        w = _word(cell, BUG_ORDER + ["Deferred", "Routed to BA", "Cannot Reproduce", "Duplicate", "Rejected", "Reopened"])
        if w in BUG_ORDER:
            for sid, need in BUG_NEED.items():
                if done(sid) and BUG_ORDER.index(w) < BUG_ORDER.index(need):
                    errs.append(f"{sid} is done but bug.md Status is {w!r} (needs {need} or later)")
        elif any(done(sid) for sid in BUG_NEED) and not mig and w is None:
            errs.append("a stage is done but bug.md has no Status row")
    return errs


# ---------- frozen-artifact hash ----------
def adr_hash(path):
    t = Path(path).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    t = re.sub(r"^(status|date|decision-makers):.*\n", "", t, count=3, flags=re.M)
    t = re.split(r"^## Design review", t, maxsplit=1, flags=re.M)[0]
    import hashlib
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def hash_findings(s, repo):
    errs = []
    for st in s["stages"]:
        for a in st.get("artifacts") or []:
            if a.get("sha256"):
                p = Path(repo) / a["path"]
                if not p.is_file():
                    errs.append(f"{st['id']}: artifact {a['path']} is missing")
                elif adr_hash(p) != a["sha256"]:
                    errs.append(f"{st['id']}: {a['path']} changed after approval (sha256 mismatch)")
    return errs


# ---------- locking and writing ----------
def _pid_alive(pid):
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, 0, pid)
        if h:
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class Lock:
    def __init__(self, folder):
        self.path = Path(folder) / "state.json.lock"

    def __enter__(self):
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {int(time.time())}".encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    pid, ts = self.path.read_text().split()
                    stale = time.time() - int(ts) > STALE_LOCK_SECONDS or not _pid_alive(int(pid))
                except (OSError, ValueError):
                    stale = True
                if not stale:
                    raise StateError(f"{self.path.name} is held by another writer") from None
                self.path.unlink(missing_ok=True)
        raise StateError(f"cannot take {self.path.name}")

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def render_md(s):
    out = [f"# {s['id']}: {s.get('title') or s['slug']}", "",
           f"Generated from `state.json`; do not edit. Workflow `{s['workflow']['id']}` {s['workflow']['version']}. "
           f"Status: **{s['status']}**. Current stage: {s['current_stage'] or 'none'}. Updated {s['updated']}.", "",
           "| Stage | Phase | Status | Approval | Attempts | Rework |", "|---|---|---|---|---|---|"]
    for st in s["stages"]:
        out.append(f"| {st['id']} | {st['phase']} | {st['status']} | {st['approval']['state']} | "
                   f"{st['attempts']} | {st['rework_cycles']} |")
        if st.get("note"):
            out.append(f"|  | note | {st['note']} |  |  |  |")
    plan = [f"project type {s['project_type']}" if s.get("project_type") else "",
            f"depth {s['depth']}" if s.get("depth") else "",
            ("units " + ", ".join(f"{u['name']} ({u['status']})" for u in s["units"])) if s.get("units") else ""]
    if any(plan):
        out += ["", "Plan: " + "; ".join(p for p in plan if p)]
    cp = s.get("checkpoint")
    out += ["", "Checkpoint: " + (f"{cp['stage']}, {cp['step']} ({cp['at']}, commit {cp['commit']})" if cp else "none")]
    dv = s.get("delivery")
    if dv:
        pr = dv.get("pr") or {}
        out.append("Delivery: " + "; ".join(x for x in (
            f"commit {dv['commit']}" if dv.get("commit") else "", f"branch {dv['branch']}" if dv.get("branch") else "",
            f"base {dv['base']}" if dv.get("base") else "",
            (f"pull request {pr.get('status')}" + (f" {pr['url']}" if pr.get("url") else "")) if pr else "") if x))
    if s.get("migrated_from"):
        m = s["migrated_from"]
        out.append(f"Migrated from: {', '.join(m['paths'])} at commit {m['commit']}. {m.get('note') or ''}".rstrip())
    return "\n".join(out) + "\n"


def write(folder, s, defn):
    """Validate, then write state.json atomically and regenerate state.md. Caller holds the lock."""
    errs = validate(s, defn, Path(folder).name)
    if errs:
        raise StateError("; ".join(errs))
    folder = Path(folder)
    tmp = folder / "state.json.tmp"
    tmp.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, folder / "state.json")
    (folder / "state.md").write_text(render_md(s), encoding="utf-8", newline="\n")


def load(folder):
    p = Path(folder) / "state.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise StateError(f"cannot read {p}: {e}") from None


# ---------- commands (pure: take a state, return a new state) ----------
def new_state(kit, typ, number, slug, title=None, at=None):
    if typ not in STATE_TYPES:
        raise StateError(f"state.json is created only for {list(STATE_TYPES)} now")
    at = at or now()
    ver = current_version(kit, typ)
    defn = definition(kit, typ, ver)
    s = {"schema_version": SCHEMA_VERSION, "id": f"{typ}-{number:03d}" if _int(number) else None, "type": typ,
         "number": number, "slug": slug, "workflow": {"id": typ, "version": ver}, "status": "not_started",
         "created": at, "updated": at, "current_stage": defn[0]["id"] if defn else None,
         "stages": [_blank(d) for d in defn], "checkpoint": None, "migrated_from": None}
    if title:
        s["title"] = title
    return s, defn


def _blank(d):
    return {"id": d["id"], "phase": d["phase"], "status": "pending", "attempts": 0, "rework_cycles": 0,
            "approval": {"state": "pending" if d["approval"] else "not_required"}, "note": ""}


def _stage(s, sid):
    for st in s["stages"]:
        if st["id"] == sid:
            return st
    raise StateError(f"no stage '{sid}'")


def _expect(st, *allowed):
    if st["status"] not in allowed:
        raise StateError(f"stage {st['id']} is '{st['status']}', needs one of {list(allowed)}")


def _refresh(s, at):
    open_ids = [x["id"] for x in s["stages"] if x["status"] not in ("done", "skipped")]
    s["current_stage"] = open_ids[0] if open_ids else None
    if not open_ids:
        s["status"] = "done"
    s["updated"] = at


def _apply_delivery(s, delivery):
    """KADR-003: merge the given delivery fields into the record. The caller validates the result."""
    if not _int(s.get("schema_version")) or s["schema_version"] < 2:
        raise StateError("delivery needs schema_version 2 (run migrate-workflow first)")
    if not any(x["id"] in DELIVERY_STAGES for x in s["stages"]):
        raise StateError(f"workflow {s['workflow']['id']} {s['workflow']['version']} has no delivery stages")
    if s["status"] == "abandoned":
        raise StateError("workflow is abandoned")
    given = {k: v for k, v in (delivery or {}).items() if v is not None}  # an empty value reaches the validator
    if not given:
        raise StateError("delivery needs at least one of --commit, --branch, --base, --pr-status, --pr-url")
    if ("pr_status" in given or "pr_url" in given or "base" in given) and not any(x["id"] == "pull-request" for x in s["stages"]):
        raise StateError(f"workflow {s['workflow']['id']} has no pull-request stage: --base, --pr-status and --pr-url do not apply")
    d = dict(s.get("delivery") or {})
    for k in ("commit", "branch", "base"):
        if k in given:
            d[k] = given[k]
    if "pr_status" in given or "pr_url" in given:
        pr = dict(d.get("pr") or {})
        if "pr_status" in given:
            pr["status"] = given["pr_status"]
        if "pr_url" in given:
            pr["url"] = given["pr_url"]
        if "status" not in pr:
            raise StateError("--pr-url needs --pr-status (or an earlier pr status)")
        pr.setdefault("url", None)
        d["pr"] = pr
    s["delivery"] = d


def _rework(s, adef, to, cap=None, override=False, by=None, note=None, at=None):
    """Return the target stage to `in_progress` and reset every later stage (KADR-007: cap check with a human override)."""
    if not to:
        raise StateError("rework needs --to <stage>")
    target = _stage(s, to)
    _expect(target, "done")
    cycles = target["rework_cycles"]
    over = None
    if cap is not None and cycles >= cap:
        if not override:
            raise StateError(f"rework cap reached for stage {to}: rework_cycles {cycles}, cap {cap}. Stop, write the root "
                             f"cause and the options, ask the human. The human may allow one more cycle with "
                             f"--override --by <human> --note <reason>")
        if not by or not note:
            raise StateError("--override needs both --by (the human) and --note (the reason)")
        over = f"cap override by {by}: {note}"
    elif override and not (by and note):
        raise StateError("--override needs both --by (the human) and --note (the reason)")
    later = False
    for st in s["stages"]:
        if st["id"] == to:
            later = True
            first = st.get("first_started") or st.get("started")
            if first:
                st["first_started"] = first
            st.update(status="in_progress", attempts=st["attempts"] + 1, rework_cycles=cycles + 1,
                      started=at or now(),  # time metric: `started` is the last attempt, `first_started` the first one
                      completed=None, note="", approval={"state": "pending" if adef[to] else "not_required"})  # F1-4: a note from the earlier cycle no longer applies
            if over:
                st["note"] = f"{st['note']}; {over}" if st.get("note") else over
        elif later:
            st.update(status="pending", completed=None, started=None, note="",  # F1-5: same as F1-4 for the reset stages
                      approval={"state": "pending" if adef[st["id"]] else "not_required"})
    s["status"] = "in_progress"
    order = [x["id"] for x in s["stages"]]
    cp = s.get("checkpoint")
    if isinstance(cp, dict) and cp.get("stage") in order and order.index(cp["stage"]) >= order.index(to):
        s["checkpoint"] = None  # F1-3: the work it pointed at was reset; apply() sets a fresh auto checkpoint
    return target["rework_cycles"]


def apply(s, defn, cmd, at=None, stage=None, by=None, note=None, step=None, commit=None, to=None, delivery=None,
          cap=None, override=False, spec=None):
    """Apply one writer command to a copy of the state. The result is not yet validated.
    cap: the rework cap (None means no check). override: a human allowed one more cycle (needs by and note).
    spec: {"version", "reason", "requested_by"} for spec-change (KADR-007)."""
    s = copy.deepcopy(s)
    at = at or now()
    sid = stage or s["current_stage"]
    adef = {d["id"]: d["approval"] for d in defn}
    if cmd in ("stage-start", "stage-done", "approve", "reject", "skip", "fail", "block", "unblock") and not sid:
        raise StateError("workflow has no current stage")
    if cmd == "stage-start":
        st = _stage(s, sid)
        _expect(st, "pending", "failed")
        if s["status"] in ("deferred", "abandoned", "done"):
            raise StateError(f"workflow is {s['status']}")
        for prev in s["stages"]:  # F1-10: stages run in workflow order; a stage's gate assumes the earlier stages are finished
            if prev["id"] == sid:
                break
            if prev["status"] not in ("done", "skipped"):
                raise StateError(f"cannot start {sid}: earlier stage {prev['id']} is {prev['status']} "
                                 f"(finish or skip it first)")
        st.update(status="in_progress", attempts=st["attempts"] + 1, started=at,
                  first_started=st.get("first_started") or at)
        s["status"] = "in_progress"
    elif cmd == "stage-done":
        st = _stage(s, sid)
        _expect(st, "in_progress")
        if adef[sid]:
            st["status"] = "awaiting_approval"
            st["approval"] = {"state": "pending"}
        else:
            st.update(status="done", completed=at)
    elif cmd == "approve":
        st = _stage(s, sid)
        _expect(st, "awaiting_approval")
        if not by:
            raise StateError("approve needs --by")
        st.update(status="done", completed=at, approval={"state": "approved", "by": by, "at": at})
    elif cmd == "reject":
        st = _stage(s, sid)
        _expect(st, "awaiting_approval")
        if not note:
            raise StateError("reject needs --note")
        st.update(status="in_progress", approval={"state": "rejected"}, note=note)
    elif cmd == "skip":
        st = _stage(s, sid)
        _expect(st, "pending", "in_progress")
        if not note:
            raise StateError("skip needs --note")
        cdef = next((d for d in defn if d["id"] == sid and d.get("conditional")), None)
        if cdef and len(note.strip()) < SKIP_NOTE_MIN:  # F1-12: the reason names the Skip IF criterion that applies
            raise StateError(f"skip note for conditional stage {sid} must be at least {SKIP_NOTE_MIN} characters and name the "
                             f"criterion that applies. Criteria: {cdef.get('criteria') or '(none recorded)'}")
        if not adef[sid] and not any(d["id"] == sid and d.get("conditional") for d in defn):
            if not by:  # KADR-001: only a conditional stage is skipped on the orchestrator's record alone
                raise StateError("skipping a stage that is not conditional needs --by (the human who decided)")
            note = f"{note} (skip decided by {by})"
        st.update(status="skipped", note=note)
        if adef[sid]:
            if not by:
                raise StateError("skipping an approval stage needs --by (the approver)")
            st["approval"] = {"state": "approved", "by": by, "at": at}
        if s["status"] == "not_started":
            s["status"] = "in_progress"
    elif cmd in ("fail", "block"):
        st = _stage(s, sid)
        _expect(st, "in_progress") if cmd == "fail" else _expect(st, "pending", "in_progress")
        if not note:
            raise StateError(f"{cmd} needs --note")
        st.update(status="failed" if cmd == "fail" else "blocked", note=note)
        s["status"] = "blocked"
    elif cmd == "unblock":
        st = _stage(s, sid)
        _expect(st, "blocked")
        st["status"] = "in_progress" if st.get("started") else "pending"
        s["status"] = "in_progress"
    elif cmd == "rework":
        _rework(s, adef, to, cap, override, by, note, at)
    elif cmd == "spec-change":
        spec = spec or {}
        if s.get("type") != "feature" or not any(d["id"] == "requirements" for d in defn):
            raise StateError("spec-change is for the feature workflow (it targets the stage requirements); "
                             "use rework --to <stage> on other workflows")
        if s["status"] in ("done", "abandoned", "deferred"):
            raise StateError(f"workflow is {s['status']}")
        for k, flag in (("version", "--version"), ("reason", "--reason"), ("requested_by", "--requested-by")):
            if not str(spec.get(k) or "").strip():
                raise StateError(f"spec-change needs {flag}")
        from_stage = s["current_stage"]
        cycle = _rework(s, adef, "requirements", cap, override, by, note, at)
        s["spec_changes"] = list(s.get("spec_changes") or []) + [
            {"version": spec["version"].strip(), "reason": spec["reason"].strip(), "by": spec["requested_by"].strip(),
             "at": at, "from_stage": from_stage, "cycle": cycle}]
        s["schema_version"] = max(s["schema_version"], 3)
    elif cmd == "defer":
        if s["status"] in ("done", "abandoned"):
            raise StateError(f"workflow is {s['status']}")
        s["status"] = "deferred"
    elif cmd == "undefer":
        if s["status"] != "deferred":
            raise StateError("workflow is not deferred")
        s["status"] = "not_started" if all(x["status"] == "pending" for x in s["stages"]) else "in_progress"
    elif cmd == "abandon":
        if s["status"] == "done":
            raise StateError("workflow is done")
        s["status"] = "abandoned"
    elif cmd == "delivery":
        _apply_delivery(s, delivery)
    elif cmd == "checkpoint":
        if s["status"] in ("done", "abandoned"):
            raise StateError(f"workflow is {s['status']}")
        if not step or not commit:
            raise StateError("checkpoint needs --step and --commit")
        s["checkpoint"] = {"stage": sid, "step": step, "at": at, "commit": commit}
    else:
        raise StateError(f"unknown command '{cmd}'")
    _refresh(s, at)
    auto = isinstance(s["checkpoint"], dict) and str(s["checkpoint"].get("step", "")).startswith("auto:") and cmd != "checkpoint"  # F1-3: an auto checkpoint follows the workflow; one set with `checkpoint` is kept
    if (s["checkpoint"] is None or auto) and s["status"] not in ("not_started", "done", "abandoned"):
        # an open workflow always has a resume point; commands that start work set one automatically
        old = s["checkpoint"]["commit"] if auto else None
        s["checkpoint"] = {"stage": s["current_stage"], "step": "auto: after " + cmd, "at": at,
                           "commit": commit or old or "unknown"}
    return s


def touch_checkpoint(s, cmd, at=None):
    """F1-3 (loop 2): audit and metrics write files after the last state command; an auto checkpoint records them.
    A checkpoint set with `checkpoint` is kept. Returns a new state, or None when nothing changes."""
    cp = s.get("checkpoint")
    if not (isinstance(cp, dict) and str(cp.get("step", "")).startswith("auto:")) or s["status"] in ("not_started", "done", "abandoned"):
        return None
    s = copy.deepcopy(s)
    s["checkpoint"] = {"stage": s["current_stage"], "step": "auto: after " + cmd, "at": at or now(),
                       "commit": cp.get("commit") or "unknown"}  # the commit of the last state command; audit and metrics do not commit
    return s


def migrate_workflow(s, kit, at=None):
    """Move a state to the current workflow version; new stages start pending. Removing a stage is refused."""
    ver = current_version(kit, s["type"])
    defn = definition(kit, s["type"], ver)
    s = copy.deepcopy(s)
    old = {st["id"]: st for st in s["stages"]}
    gone = set(old) - {d["id"] for d in defn}
    if gone:
        raise StateError(f"stages removed by the new version are not supported: {sorted(gone)}")
    new = []
    for d in defn:
        st = old.get(d["id"]) or _blank(d)
        st["phase"] = d["phase"]
        new.append(st)
    s["stages"] = new
    if any(d["id"] in DELIVERY_STAGES and d["id"] not in old for d in defn) and s.get("schema_version", 1) < 2:
        s["schema_version"] = 2  # KADR-003: the delivery record needs version 2
    s["workflow"]["version"] = ver
    _refresh(s, at or now())
    if s["status"] == "done" and any(x["status"] == "pending" for x in new):
        s["status"] = "in_progress"
        _refresh(s, s["updated"])
    return s, defn


def migration_hints(s, before):
    """F1-10: a stage added before later work blocks stage-start of the later stages until it is run or skipped."""
    out, seen_new = [], []
    for st in s["stages"]:
        if st["id"] not in before:
            seen_new.append(st["id"])
            out.append(f"added stage {st['id']} (pending)")
        elif seen_new and st["status"] != "pending":
            out.append(f"stage {', '.join(seen_new)} was added before {st['id']} ({st['status']}): run it, or "
                       f"`state skip <id> --stage <stage> --note <reason>` (add --by <human> if it is not "
                       f"conditional), before the next stage-start")
            break
    return out


def resume_text(s, cap=None):
    st = next((x for x in s["stages"] if x["id"] == s["current_stage"]), None)
    cp = s.get("checkpoint")
    lines = [f"{s['id']} ({s['status']}), workflow {s['workflow']['id']} {s['workflow']['version']}"]
    if st:
        nxt = {"pending": "run stage-start", "in_progress": "continue the stage, then stage-done",
               "awaiting_approval": "wait for approve or reject", "failed": "fix, then stage-start",
               "blocked": "resolve, then unblock"}[st["status"]]
        lines.append(f"stage {st['id']} is {st['status']}; next: {nxt}")
        if cap is not None:
            lines.append(f"rework: cycle {st['rework_cycles']} of cap {cap} for stage {st['id']}")
    if s["status"] in ("deferred", "abandoned"):
        lines.append(f"workflow is {s['status']}")
    lines.append("checkpoint: " + (f"{cp['stage']} / {cp['step']} at {cp['at']} (commit {cp['commit']})" if cp else "none"))
    if cp and s.get("current_stage") and cp["stage"] != s["current_stage"]:  # F1-3 (loop 2): never present an old stage as the resume point
        lines.append(f"WARNING: the checkpoint names stage {cp['stage']}, the current stage is {s['current_stage']}; "
                     f"trust the stage line above and set a new checkpoint")
    return "\n".join(lines)


# ---------- schema documentation ----------
def set_plan(s, project_type=None, depth=None, units=None, at=None):
    """Set the planning fields (KADR-001). units is a list of names, or "name:status". Returns a new state, not yet validated."""
    if project_type is None and depth is None and units is None:
        raise StateError("set-plan needs at least one of --project-type, --depth, --units")
    s = copy.deepcopy(s)
    if project_type is not None:
        s["project_type"] = project_type
    if depth is not None:
        s["depth"] = depth
    if units is not None and not units:
        raise StateError("--units needs at least one name (the list replaces the current one)")
    if units is not None:
        old = {u.get("name"): u.get("status") for u in s.get("units") or [] if isinstance(u, dict)}
        out = []
        for x in units:
            name, _, status = x.partition(":")
            out.append({"name": name.strip(), "status": status.strip() or old.get(name.strip(), "pending")})
        s["units"] = out
    s["updated"] = at or now()
    return s
def _audit_value(v):
    """One line stays in quotes; several lines become a quote block, so no line can start a heading or a --- rule."""
    v = str(v).replace("\r\n", "\n").strip("\n")
    if "\n" not in v:
        return f'"{v}"'
    return "\n" + "\n".join("> " + ln for ln in v.split("\n"))
def audit_entry(stage, user_input, response, context=None, at=None):
    """One audit.md entry in the template format (KADR-001). The caller appends it; nothing is rewritten."""
    stage = " ".join(str(stage or "Interaction").split())
    context = " ".join(str(context or "-").split())
    return (f"\n## {stage}\n**Timestamp**: {at or now()}\n**User Input**: {_audit_value(user_input)}\n"
            f"**AI Response**: {_audit_value(response)}\n**Context**: {context}\n---\n")
METRICS_HEADER = ("# Metrics\n\nOne block per recorded stage. A value that was not measured is `unavailable`; nothing is estimated.\n\n"
                  "The `Credits` line is read from `sdlc-docs/usage-log.md` when the block is written and can be stale: turns after "
                  "that moment (the approval turn, rework, a stage that is redone) can belong to the stage. Run "
                  "`python ai-sdlc/scripts/pipeline.py usage-log` by hand before `state metrics` for a fresh number.\n")
METRICS_COUNTS = (("tokens_in", "Input tokens"), ("tokens_out", "Output tokens"), ("files_searched", "Files searched"),
                  ("files_opened", "Files opened"), ("files_changed", "Files changed"))


def _elapsed(started, completed):
    try:
        a = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
        b = datetime.fromisoformat(str(completed).replace("Z", "+00:00"))
        if (a.tzinfo is None) != (b.tzinfo is None) or b < a:
            return "unavailable"
        secs = int((b - a).total_seconds())
    except (TypeError, ValueError):
        return "unavailable"
    return f"{secs // 3600}h {secs % 3600 // 60}m {secs % 60}s"


def credits_from_usage_log(log_path, workflow_id, stage):
    """Credits of one workflow stage, read from the per-stage table of `sdlc-docs/usage-log.md` by column name (the log
    is the interface; nothing is imported from pipeline_tools). Returns the text after `- Credits: `. `unavailable`
    when the log is missing, unreadable, or has no row for this workflow and stage."""
    na = "unavailable"
    try:
        lines = Path(log_path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        return na
    updated, cols = None, None
    for ln in lines:
        if ln.startswith("- Updated:"):
            updated = ln[len("- Updated:"):].strip()
        elif ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if cols is None:
                if {"Workflow", "Stage", "Sessions", "Credits"} <= set(cells):
                    cols = {name: i for i, name in enumerate(cells)}
                continue
            if len(cells) == len(cols) and cells[cols["Workflow"]] == workflow_id and cells[cols["Stage"]] == stage:
                credits, n = cells[cols["Credits"]], cells[cols["Sessions"]]
                if not re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,3})?", credits) or not re.fullmatch(r"[0-9]{1,6}", n):
                    return na
                when = updated if updated and re.fullmatch(r"[0-9: UTC-]{1,40}", updated) else "an unknown time"
                return f"{credits} (from usage-log at {when}, {int(n)} session{'' if int(n) == 1 else 's'})"
    return na


CREDITS_HEAD = "## Credits (final, run "


def _log_time(text):
    try:
        return datetime.strptime(str(text).strip(), "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def credits_final_entry(s, log_path, run_no, at=None):
    """F4-11: one appended block with the credits of every stage of the workflow, read from `sdlc-docs/usage-log.md` by
    column name (the log is the interface). Returns (text, warning or None). A missing log gives `unavailable` rows. The
    warning says the log is older than the last stage completion, or that its time is unknown. Turns after the last
    stage completion are not in any stage row (the log's `outside stages` row), so the last stage can be low."""
    na = "unavailable"
    rows, updated = {}, None
    try:
        lines = Path(log_path).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        lines = []
    cols = None
    wid = s.get("id")  # the folder name, e.g. migration-001, as the log's Workflow column
    for ln in lines:
        if ln.startswith("- Updated:"):
            updated = ln[len("- Updated:"):].strip()
        elif ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if cols is None:
                if {"Workflow", "Stage", "Sessions", "Credits"} <= set(cells):
                    cols = {name: i for i, name in enumerate(cells)}
                continue
            if len(cells) == len(cols) and cells[cols["Workflow"]] == wid:
                cr, n = cells[cols["Credits"]], cells[cols["Sessions"]]
                if re.fullmatch(r"[0-9]{1,12}(\.[0-9]{1,3})?", cr) and re.fullmatch(r"[0-9]{1,6}", n):
                    rows[cells[cols["Stage"]]] = (float(cr), int(n))
    when = updated if updated and re.fullmatch(r"[0-9: UTC-]{1,40}", updated) else None
    done = [d for d in (_parse_iso(x.get("completed")) for x in s.get("stages", []) if isinstance(x, dict)) if d]
    logt = _log_time(when) if when else None
    warn = None
    if lines and logt is None:
        warn = "WARNING: the usage-log time is unknown; run `python ai-sdlc/scripts/pipeline.py usage-log` first."
    elif logt is not None and done and logt < max(done):
        warn = (f"WARNING: usage-log.md ({when}) is older than the last stage completion of {wid}; "
                f"run `python ai-sdlc/scripts/pipeline.py usage-log` by hand and repeat `state credits`.")
    out = [f"\n{CREDITS_HEAD}{run_no})", f"- Recorded: {at or now()}",
           f"- Source: usage-log at {when or 'an unknown time'}" if lines else f"- Source: {na} (no usage-log.md)",
           "- Stages with no usage-log row are `unavailable`. Turns after the last stage completion are not in any stage row, so the last stage can be lower than a by-hand count.",
           "", "| Stage | Sessions | Credits |", "|---|---:|---:|"]
    total = 0.0
    for x in s.get("stages", []):
        sid = x.get("id") if isinstance(x, dict) else None
        if sid in rows:
            total += rows[sid][0]
            out.append(f"| {sid} | {rows[sid][1]} | {rows[sid][0]:.2f} |")
        else:
            out.append(f"| {sid} | {na} | {na} |")
    out.append(f"\n- Total: {total:.2f}" if rows else f"\n- Total: {na}")
    return "\n".join(out) + "\n", warn


def _parse_iso(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")) if v else None
    except ValueError:
        return None


def metrics_entry(s, stage, vals, at=None, credits=None):
    """One metrics.md block for a stage (ST-6). Time, attempts, rework and gate come from state.json; the rest from
    `vals` (tokens_in, tokens_out, files_*, index_status, verify). Unset values are written 'unavailable'.
    `credits` is the text of the `- Credits:` line (see `credits_from_usage_log`); None means unavailable."""
    sd = _stage(s, stage)
    na = "unavailable"
    for k, _ in METRICS_COUNTS:
        v = vals.get(k)
        if v is not None and not re.fullmatch(r"[0-9]{1,15}", str(v)):
            raise StateError(f"--{k.replace('_', '-')} must be a whole number of at most 15 digits, got {v!r}")
    tin, tout = vals.get("tokens_in"), vals.get("tokens_out")
    total = str(int(tin) + int(tout)) if tin is not None and tout is not None else na

    def txt(v):  # a value from state.json or the command line: one line of text, or unavailable
        return " ".join(str(v).split()) if isinstance(v, (str, int)) and not isinstance(v, bool) and str(v).strip() else na
    ap = sd.get("approval")
    ap = ap if isinstance(ap, dict) else {}
    gate = txt(ap.get("state")) + (f" by {txt(ap['by'])}" if txt(ap.get("by")) != na else "")
    lines = [f"\n## {txt(stage)}", f"- Recorded: {txt(at) if at else now()}",
             f"- Started: {txt(sd.get('started'))}", f"- Completed: {txt(sd.get('completed'))}",
             f"- First started: {txt(sd.get('first_started') or sd.get('started'))}",
             f"- Elapsed (last attempt): {_elapsed(sd.get('started'), sd.get('completed'))}",
             f"- Elapsed (since first start): {_elapsed(sd.get('first_started') or sd.get('started'), sd.get('completed'))}",
             f"- Input tokens: {na if tin is None else int(tin)}", f"- Output tokens: {na if tout is None else int(tout)}",
             f"- Total tokens: {total}",
             f"- Attempts: {txt(sd.get('attempts'))}", f"- Rework cycles: {txt(sd.get('rework_cycles'))}"]
    for k, label in METRICS_COUNTS[2:]:
        v = vals.get(k)
        lines.append(f"- {label}: {na if v is None else int(v)}")
    lines.append(f"- Credits: {credits if credits else na}")
    lines.append(f"- Index status: {' '.join(str(vals['index_status']).split()) if vals.get('index_status') else na}")
    ver = [" ".join(str(x).split()) for x in (vals.get("verify") or [])]
    lines.append("- Verification: " + ("; ".join(ver) if ver else na))
    lines.append(f"- Gate decision: {gate}")
    return "\n".join(lines) + "\n"


def metrics_duplicate(old, stage, entry):
    """F10-7: (start, end, key) of the latest `## <stage>` block in the text of metrics.md when it records the same attempt as `entry`
    (same Started, Completed and Attempts lines), else None. A rework run has another Started or Attempts, so it is not a duplicate."""
    def key(blk):
        return tuple(next((ln for ln in blk.splitlines() if ln.startswith(p)), None) for p in ("- Started:", "- Completed:", "- Attempts:"))
    heads = list(re.finditer(r"^## (.+?)\s*$", old, re.M))
    for i in range(len(heads) - 1, -1, -1):
        if heads[i].group(1) == stage:
            end = heads[i + 1].start() if i + 1 < len(heads) else len(old)
            k = key(old[heads[i].start():end])
            return (heads[i].start(), end, k) if k == key(entry) else None
    return None


def schema_doc():
    """JSON Schema for editors. Documentation only: the validator enforces the rules (ADR-015 D-6)."""
    def obj(req, opt):
        return {"type": "object", "required": list(req), "additionalProperties": False,
                "properties": {k: {} for k in list(req) + list(opt)}}
    stage = obj(STAGE_REQUIRED, STAGE_OPTIONAL)
    stage["properties"]["status"] = {"enum": list(STAGE_STATUS)}
    stage["properties"]["approval"] = obj(("state",), ("by", "at"))
    stage["properties"]["approval"]["properties"]["state"] = {"enum": list(APPROVAL_STATE)}
    stage["properties"]["artifacts"] = {"type": "array", "items": obj(("path",), ARTIFACT_KEYS[1:])}
    top = obj(TOP_REQUIRED, TOP_OPTIONAL)
    top["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    top["title"] = f"AI SDLC workflow state (ADR-015, KADR-003), schema_version {SCHEMA_VERSION}"
    top["properties"].update({"type": {"enum": list(TYPES)}, "status": {"enum": list(WF_STATUS)},
                              "stages": {"type": "array", "items": stage},
                              "workflow": obj(WORKFLOW_KEYS, ()), "checkpoint": {"anyOf": [{"type": "null"}, obj(CHECKPOINT_KEYS, ())]},
                              "migrated_from": {"anyOf": [{"type": "null"}, obj(("paths", "commit"), ("note",))]},
                              "project_type": {"enum": list(PROJECT_TYPES)}, "depth": {"enum": list(DEPTHS)},
                              "units": {"type": "array", "items": obj(("name", "status"), ())},
                              "schema_version": {"enum": list(SCHEMA_VERSIONS)},
                              "delivery": obj((), DELIVERY_KEYS),
                              "spec_changes": {"type": "array", "items": obj(SPEC_CHANGE_KEYS, ())}})
    top["properties"]["delivery"]["properties"]["pr"] = obj(("status",), ("url",))
    top["properties"]["delivery"]["properties"]["pr"]["properties"]["status"] = {"enum": list(PR_STATUS)}
    return json.dumps(top, indent=2) + "\n"
