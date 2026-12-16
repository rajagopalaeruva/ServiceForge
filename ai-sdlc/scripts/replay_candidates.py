"""Replay check for the candidate finder (final pass, step 3). Run by hand, not part of the unit suite:
    python ai-sdlc/scripts/replay_candidates.py [--truth <replay-truth.json>] [--json]
Reads the workflow files of runs 1 to 5 from git refs with `git show` / `git ls-tree` (no checkout, no branch switch, nothing
written), builds the candidates of each workflow with `pipeline_tools.candidates.build`, and compares them with the labels in
`replay-truth.json` (kit, `handoff/`). The truth file has no stage per finding, so the match is by signal and run:
  recall     visible findings whose signal fired at least once in their run (workflows of that run)
  noise      rows of a run whose signal is not the signal of any visible finding of that run, over all rows
  invisible  findings labelled not visible (listed, they are what only the LLM pass or later logs can find)
Standard library only.
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline_tools import candidates  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402
# run -> (git ref, workflow ids). Run 2 is feature-005, run 3 feature-006 (checked against the demo branches, 2026-12-14).
RUNS = {
    "1": ("demo/sla-tracking", ["feature-004"]),
    "2": ("demo/wo-list-filter", ["feature-005"]),
    "3": ("demo/tech-jobs-paging", ["feature-006"]),
    "4": ("demo/discovery-rescan", ["discovery-002"]),
    "5": ("demo/migration-react", ["migration-001", "migration-002", "migration-003"]),
}
BASE = "sdlc-docs/state/workflows"
MIN_RECALL = 0.7   # owner-approved 2026-12-14; noise is reported, not a gate
def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else None
def load(root: Path, ref: str, wid: str) -> dict[str, str]:
    """The same dict `candidates.read_folder` makes, read from a git ref."""
    files: dict[str, str] = {}
    for name in ("state.json", "audit.md", "metrics.md", "trace.log"):
        t = git(root, "show", f"{ref}:{BASE}/{wid}/{name}")
        if t is not None:
            files[name] = t
    listing = git(root, "ls-tree", "--name-only", f"{ref}:{BASE}/{wid}/gates") or ""
    for n in listing.splitlines():
        if n == "ledger.json" or n.endswith(".card.md"):
            t = git(root, "show", f"{ref}:{BASE}/{wid}/gates/{n}")
            if t is not None:
                files["gates/" + n] = t
    return files
def replay(root: Path, truth: dict, runs: dict = RUNS) -> dict:
    by_run: dict[str, list[dict]] = {}
    for f in truth["findings"]:
        by_run.setdefault(f["id"].split("-")[0][1:], []).append(f)
    out = {"runs": {}, "visible": 0, "recalled": 0, "rows": 0, "noise": 0, "invisible": [], "missed": []}
    for run, (ref, wids) in sorted(runs.items()):
        rows = []
        for wid in wids:
            files = load(root, ref, wid)
            rows += [dict(r, workflow=wid) for r in candidates.build(files)] if files.get("state.json") else []
        fired = {r["signal"] for r in rows}
        vis = [f for f in by_run.get(run, []) if f["visible"]]
        want = {f["signal"] for f in vis}
        got = [f for f in vis if f["signal"] in fired]
        noise = [r for r in rows if r["signal"] not in want]
        out["runs"][run] = {"ref": ref, "workflows": wids, "rows": len(rows), "by_signal": {s: sum(1 for r in rows if r["signal"] == s) for s in sorted(fired)},
                            "visible": len(vis), "recalled": len(got), "noise_rows": len(noise)}
        out["visible"] += len(vis)
        out["recalled"] += len(got)
        out["rows"] += len(rows)
        out["noise"] += len(noise)
        out["missed"] += [f["id"] for f in vis if f["signal"] not in fired]
        out["invisible"] += [f["id"] for f in by_run.get(run, []) if not f["visible"]]
    out["recall"] = round(out["recalled"] / out["visible"], 3) if out["visible"] else None
    out["noise_share"] = round(out["noise"] / out["rows"], 3) if out["rows"] else None
    return out
def text(r: dict) -> str:
    out = ["Replay of the candidate finder on runs 1 to 5 (match by signal and run, not by stage)", ""]
    for run, d in r["runs"].items():
        out.append(f"run {run}  {d['ref']}  {','.join(d['workflows'])}: rows {d['rows']} {d['by_signal']}, visible findings {d['visible']}, "
                   f"recalled {d['recalled']}, noise rows {d['noise_rows']}")
    out += ["", f"Recall: {r['recalled']} of {r['visible']} visible findings = {r['recall']}",
            f"Noise: {r['noise']} of {r['rows']} rows have a signal no visible finding of the run has = {r['noise_share']}",
            f"Visible but missed: {', '.join(r['missed']) or 'none'}",
            f"Not visible in these logs ({len(r['invisible'])}): {', '.join(r['invisible'])}"]
    return "\n".join(out)
def main() -> int:
    root = repo_root()
    p = argparse.ArgumentParser(prog="replay_candidates")
    p.add_argument("--truth", default=str(root.parent / "ai-sdlc-kit" / "handoff" / "replay-truth.json"))
    p.add_argument("--json", action="store_true")
    p.add_argument("--min-recall", type=float, default=MIN_RECALL, help="exit 1 when recall is below this (default %(default)s); noise is only reported")
    a = p.parse_args()
    try:
        truth = json.loads(Path(a.truth).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        sys.stderr.write(f"replay: cannot read {a.truth}: {e}\n")
        return 2
    r = replay(root, truth)
    print(json.dumps(r, indent=2) if a.json else text(r))
    return 0 if (r["recall"] or 0) >= a.min_recall else 1
if __name__ == "__main__":
    sys.exit(main())
