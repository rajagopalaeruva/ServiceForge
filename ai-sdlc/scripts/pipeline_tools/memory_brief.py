"""Memory injection for a stage (final pass, step 5). Standard library only.
`pipeline.py memory-brief --role Architect --feature N --as-of YYYY-MM-DD` builds one query from the feature's spec, runs the memory
pipeline's `query --extracted --brief --json` with fixed flags, prints the block (for the orchestrator to paste unchanged into the
architect's prompt, because the architect has no shell) and writes it to `memory-block.md` in the workflow folder.
The same spec, store and as-of date give the same block. The query text is cut from the spec (title, intent, scope and dependency
rows), never typed by hand. The command stops with a non-zero code when the block is empty, so a run never starts with a silent miss.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Callable

from pipeline_tools import resolver

ROLES = ("Architect",)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
FIELDS = ("One-line intent", "In scope", "Out of scope", "Depends on")
MAX_QUERY_CHARS = 1200
CLI = Path("ai-sdlc") / "tools" / "memory_pipeline" / "src" / "cli.mjs"
Runner = Callable[[list, dict, Path], "subprocess.CompletedProcess"]


def build_query(spec_text: str) -> str:
    """Title plus the intent, scope and dependency rows of the spec's header table, cut to MAX_QUERY_CHARS."""
    parts: list[str] = []
    for line in spec_text.splitlines():
        s = line.strip()
        if not parts and s.startswith("# "):
            parts.append(s[2:].strip())
            continue
        if s.startswith("|"):
            cells = [c.strip().strip("*").strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and cells[0] in FIELDS:
                parts.append(cells[1])
    return " ".join(" ".join(parts).split())[:MAX_QUERY_CHARS]


def feature_filter(workflows: Path, own: int) -> str:
    """Feature numbers that have a workflow folder, except the feature itself (its own records must not come back), plus `all`."""
    nums = sorted({int(m.group(1)) for d in workflows.glob("feature-*") if d.is_dir()
                   for m in [re.fullmatch(r"feature-(\d+)", d.name)] if m and int(m.group(1)) != own}) if workflows.is_dir() else []
    return ",".join([str(n) for n in nums] + ["all"])


def _node(cmd: list, env: dict, cwd: Path) -> "subprocess.CompletedProcess":
    return subprocess.run(cmd, env=env, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", timeout=120)


def run(root: Path, role: str, feature: int, as_of: str, features: str | None = None, runner: Runner = _node) -> tuple[int, str]:
    root = Path(root)
    if role.lower() not in [r.lower() for r in ROLES]:
        return 2, f"memory-brief: role {role!r} is not supported (only {', '.join(ROLES)})"
    if not DATE.fullmatch(as_of or ""):
        return 2, f"memory-brief: --as-of must be YYYY-MM-DD, got {as_of!r}"
    specs = resolver.spec_files(root, feature)
    if len(specs) != 1:
        return 1, f"memory-brief: expected one spec for feature {feature}, found {len(specs)}"
    query = build_query(specs[0].read_text(encoding="utf-8-sig"))
    if not query:
        return 1, f"memory-brief: no title or header rows found in {specs[0]}"
    workflow = specs[0].parent
    flt = features or feature_filter(workflow.parent, feature)
    cmd = ["node", str(root / CLI), "query", "--text", query, "--extracted", "--as-of", as_of, "--features", flt, "--brief", "--json"]
    env = dict(os.environ, MEMORY_CALLER="arm-on")
    try:
        cp = runner(cmd, env, root)
    except (OSError, subprocess.SubprocessError) as e:
        return 2, f"memory-brief: could not run node: {e}"
    if cp.returncode != 0:
        return 2, f"memory-brief: query failed (exit {cp.returncode}): {(cp.stderr or '').strip()[:300]}"
    try:
        res = json.loads(cp.stdout)
    except ValueError:
        return 2, "memory-brief: query output is not JSON"
    block = res.get("block") or ""
    ids = [i.get("id", "") for i in res.get("items", [])]
    if not block.strip() or not ids:
        return 3, "memory-brief: nothing relevant found, the block is empty (a memory-on run must not start without a block)"
    digest = hashlib.sha256(block.encode("utf-8")).hexdigest()
    (workflow / "memory-block.md").write_bytes((block.rstrip("\n") + "\n").encode("utf-8"))
    footer = f"[memory-brief as-of={as_of} features={flt} records={len(ids)} tokens={res.get('tokens')} sha256={digest[:16]}]"
    return 0, block.rstrip("\n") + "\n" + footer
