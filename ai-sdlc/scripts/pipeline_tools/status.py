"""Port of the retired scripts/pipeline-status script (tag pre-S0). Read-only: reports phase, owner, gate and task progress."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import resolver
from .common import adr_files, adr_info, canon, no_adr_needed, read_lines, repo_root, status_word
from .gates import check_gate


def run_gate(root: Path, role: str, feature: int) -> dict[str, Any]:
    r = check_gate(role, feature, root)
    return {"role": role, "passed": r["passed"], "failures": r["failures"]}


def parse_tasks(plan: Path) -> list[dict[str, Any]]:
    tasks = []
    for line in read_lines(plan):
        if re.match(r"^\|\s*(T-[\w]+)\s*\|", line, re.I):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 10:
                deps = [d for d in re.split(r"[,;\s]+", cells[3]) if re.match(r"^T-", d, re.I)]
                tasks.append({"id": cells[0], "deps": deps, "status": canon(cells[9])})
    return tasks


def task_summary(plan: Path) -> dict[str, Any] | None:
    tasks = parse_tasks(plan)
    if not tasks:
        return None
    done = {t["id"].upper() for t in tasks if t["status"] in ("Built", "Verified")}
    groups: dict[str, list] = {}  # like Group-Object: case-insensitive, named by the first spelling seen
    for t in tasks:
        groups.setdefault(t["status"].lower(), [t["status"], 0])[1] += 1
    return {
        "total": len(tasks),
        "by_status": {name: n for _, (name, n) in sorted(groups.items())},
        "in_progress": [t["id"] for t in tasks if t["status"] == "Doing"],
        "ready": [t["id"] for t in tasks
                  if t["status"] == "Todo" and all(d.upper() in done for d in t["deps"])],
    }


def _state_slug(spec: Path) -> str | None:
    """Slug from the workflow folder's state.json (ADR-015); None when there is no readable one."""
    try:
        return json.loads((spec.parent / "state.json").read_text(encoding="utf-8")).get("slug") or None
    except (OSError, ValueError, AttributeError):
        return None


# F2-14: owner, entry-gate role and next action per feature workflow stage (ai-sdlc/workflows/feature.yaml).
STAGE_INFO = {
    "requirements": ("BA agent", None, "BA writes the spec; reviewer checks it; the human approves the gate."),
    "user-stories": ("BA agent", None, "BA writes the stories or the orchestrator records the skip."),
    "workflow-planning": ("Architect agent", None, "Architect writes the workflow plan; the human approves it."),
    "adr": ("Architect agent", "Architect", "Architect writes the ADRs for this feature."),
    "design-review": ("Reviewer agent, then human", None, "Resolve review rows, then the human accepts the ADRs."),
    "plan": ("Architect agent (planner duty)", "Planner", "Architect writes the plan; the human approves it."),
    "build": ("Developer agent", "Developer", "Developer starts with a context-gatherer, then builds the next ready task."),
    "test": ("Tester agent", "Tester", "Tester writes tests from the spec, runs them, then runs python ai-sdlc/scripts/pipeline.py traceability."),
    "review": ("Code review agent", None, "Code review agent reviews the diff; the human approves the result."),
    "commit": ("Developer agent", None, "Developer makes commits C and R1; the human approves."),
    "push-review": ("Git push review agent", None, "Push review agent scans the range; the human pushes."),
    "pull-request": ("Developer agent", None, "Developer prepares the pull request text; the human opens the PR."),
}


def _state_phase(spec: Path) -> dict[str, Any] | None:
    """Phase from the workflow's state.json (F2-14). None when there is no readable state.json or no current stage."""
    try:
        s = json.loads((spec.parent / "state.json").read_text(encoding="utf-8-sig"))
        if not isinstance(s, dict):
            return None
        if s.get("status") == "done":
            return {"phase": "complete (workflow done)", "owner": "nobody", "waiting": "nobody",
                    "next": "Workflow done. The human merges the pull request.", "gate": None}
        if s.get("status") in ("abandoned", "deferred", "blocked"):
            w = s["status"]
            human = {"abandoned": "Workflow abandoned. Nothing to do unless the human reopens it.",
                     "deferred": "Workflow deferred. The human decides when to resume it.",
                     "blocked": "Workflow blocked. The human clears the block (see state resume)."}[w]
            return {"phase": f"workflow {w} (from state.json)", "owner": "-",
                    "waiting": "HUMAN: unblock" if w == "blocked" else "nobody", "next": human, "gate": None}
        cur = s.get("current_stage")
        stage = next((x for x in s.get("stages") or [] if isinstance(x, dict) and x.get("id") == cur), None)
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    if not isinstance(cur, str) or stage is None:
        return None
    st, ph = stage.get("status") or "unknown", stage.get("phase") or "unknown"
    owner, gate, nxt = STAGE_INFO.get(cur, ("-", None, "See python ai-sdlc/scripts/aisdlc.py state resume."))
    waiting = {"awaiting_approval": f"HUMAN: approve {cur}", "failed": f"HUMAN: decide on failed {cur}",
               "blocked": f"HUMAN: unblock {cur}"}.get(st, "nobody")
    return {"phase": f"{cur} ({st}; phase {ph}; from state.json)", "owner": owner, "waiting": waiting,
            "next": nxt, "gate": gate}


def build_status(feature: int, root: Path | None = None) -> tuple[dict[str, Any], int]:
    """Return (result, exit_code). Exit 2 means bad input or an unrecognised status. The result names the root it used (WF-5)."""
    root = root or repo_root()
    r, code = _build_status(feature, root)
    r["root"] = str(root)
    return r, code


def _build_status(feature: int, root: Path) -> tuple[dict[str, Any], int]:
    specs = resolver.spec_files(root, feature)
    if not specs:
        return ({
            "feature": feature, "slug": None, "spec_status": None,
            "phase": "1 Requirements (not started)", "owner": "BA agent",
            "waiting_on": "nobody", "gate": None, "tasks": None,
            "next_action": "BA agent writes the spec from the intent.",
            "error": f"No spec file {resolver.spec_display(root, feature)}.",
        }, 2)

    spec = specs[0]
    slug = _state_slug(spec) or re.sub(rf"^feature-{feature}-", "", spec.stem)
    spec_status = status_word(read_lines(spec))

    adrs = [a for a in (adr_info(p) for p in adr_files(root)) if a and a.feature == str(feature)]
    proposed = [a for a in adrs if a.status == "proposed"]
    no_adr = no_adr_needed(root, feature)

    plan = resolver.plan_path(root, feature)
    plan = plan if plan.exists() else None
    plan_status = status_word(read_lines(plan)) if plan else None

    def report(phase, owner, waiting, nxt, gate_role=None, error=None):
        return {
            "feature": feature, "slug": slug, "spec_status": spec_status,
            "phase": phase, "owner": owner, "waiting_on": waiting,
            "gate": run_gate(root, gate_role, feature) if gate_role else None,
            "next_action": nxt,
            "tasks": task_summary(plan) if plan else None,
            "error": error,
        }

    sp = _state_phase(spec)
    if sp is not None:  # F2-14: a workflow with state.json reports its current stage, not a phase guessed from status words
        return report(sp["phase"], sp["owner"], sp["waiting"], sp["next"], sp["gate"]), 0

    s = spec_status
    if s == "Pre":
        return report("None (pre-baked reference, already built)", "-", "nobody",
                      "Nothing to build. Use it as a reference."), 0
    if s == "Draft":
        return report("1 Requirements", "BA agent", "nobody",
                      "BA finishes the spec and sets In Review."), 0
    if s == "In Review":
        return report("1 Requirements (review)", "Reviewer agent, then human",
                      "HUMAN: resolve annotations, complete the sign-off table, set Approved",
                      "Human approves the scope and acceptance criteria."), 0
    if s == "Approved":
        if not adrs and not no_adr:
            return report("2 ADR", "Architect agent", "nobody",
                          "Architect writes ADRs (or records the feature as needing none).",
                          "Architect"), 0
        if proposed:
            names = ", ".join(re.sub(r"^(ADR-\d+).*$", r"\1", a.name) for a in proposed)
            return report("3 Design review / ADR acceptance", "Reviewer agent, then human",
                          f"HUMAN: accept, change or reject {names}",
                          "Resolve review questions, then the human accepts the ADRs."), 0
        if plan is None:
            return report("4 Work plan", "Architect agent (planner duty)", "nobody",
                          f"Write {resolver.plan_pattern(root)} from the template, then run python ai-sdlc/scripts/pipeline.py plan.",
                          "Planner"), 0
        if plan_status == "Draft":
            return report("4 Work plan", "Architect agent (planner duty)", "nobody",
                          "Finish the plan, run python ai-sdlc/scripts/pipeline.py plan, set In Review."), 0
        if plan_status == "In Review":
            return report("4 Work plan (review)", "Reviewer agent, then human",
                          "HUMAN: approve the plan",
                          "Resolve review items, then the human approves the plan."), 0
        return report(f"5 Build (plan {plan_status or ''})", "Developer agent", "nobody",
                      "Developer starts with a context-gatherer, then builds the next ready task.",
                      "Developer"), 0
    if s == "Implemented":
        return report("6 Test", "Tester agent", "nobody",
                      "Tester writes tests from the spec, runs them, then runs python ai-sdlc/scripts/pipeline.py traceability.",
                      "Tester"), 0
    if s == "Verified":
        if plan_status == "Done":
            return report("7 Review and merge (complete)", "nobody", "nobody",
                          "Feature merged. Start the next feature or a recorded follow-up."), 0
        return report("7 Review and merge", "Developer prepares summary", "HUMAN: approve merge",
                      "Open the change summary for human approval."), 0
    return report("unknown", "-", "-", "Stop and report.",
                  error=f"Unrecognised spec status '{s or ''}' in {spec.name}."), 2


def format_text(r: dict[str, Any]) -> str:
    root_line = f"\nRepo root     : {r['root']}" if r.get("root") else ""
    if r.get("error") and r["slug"] is None:
        return f"{r['error']} Phase 1 (Requirements) has not started.\nNext action   : {r['next_action']}{root_line}"
    if r.get("error"):
        return f"{r['error']} Stop and report.{root_line}"
    out = [
        f"Feature {r['feature']} : {r['slug']}",
        f"Spec status   : {r['spec_status']}",
        f"Current phase : {r['phase']}",
        f"Owner         : {r['owner']}",
        f"Waiting on    : {r['waiting_on']}",
    ]
    g = r["gate"]
    if g:
        out.append("Gate          : " + ("PASS" if g["passed"] else "FAIL")
                   + (f" ({'; '.join(g['failures'])})" if g["failures"] else ""))
    out.append(f"Next action   : {r['next_action']}")
    t = r["tasks"]
    if t:
        counts = ", ".join(f"{k} {v}" for k, v in t["by_status"].items())
        out.append(f"Tasks         : {t['total']} total ({counts})")
        if t["in_progress"]:
            out.append(f"In progress   : {', '.join(t['in_progress'])}")
        out.append(f"Ready to start: {', '.join(t['ready']) if t['ready'] else 'none'}")
    out.append(f"Repo root     : {r['root']}" if r.get("root") else "Repo root     : unknown")
    return "\n".join(out)
