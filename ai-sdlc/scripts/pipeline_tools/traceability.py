"""Port of the retired scripts/check-traceability script (tag pre-S0). Read-only: finds AC/EC IDs with no tagged test."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import resolver
from .common import read_lines, read_text, repo_root


# F6-5: the test files a project's tagged tests may live in. The two folders below are the ServiceForge defaults and are
# always scanned; the folders named by `tester_write_paths` in sdlc-docs/knowledge/development/project.yaml are added.
TEST_NAME = re.compile(r"(\.java|\.(spec|test|cy)\.(ts|tsx|js|jsx|mjs)|(^|/)test_[^/]*\.py|_test\.py)$", re.I)
SKIP_DIRS = {"node_modules", "__pycache__", ".git", "target", "dist", "build", ".venv", "venv"}


def _project_test_paths(root: Path) -> list[str]:
    """`tester_write_paths` of project.yaml as project-relative folders; [] when the file or key is missing or unreadable."""
    f = root / "sdlc-docs" / "knowledge" / "development" / "project.yaml"
    try:
        from aisdlc_lib.miniyaml import loads  # same folder tree as pipeline_tools; any failure means "use the defaults"
        v = (loads(f.read_text(encoding="utf-8-sig")) or {}).get("tester_write_paths")
    except Exception:  # noqa: BLE001
        return []
    out = []
    for x in v if isinstance(v, list) else []:
        p = str(x).replace("\\", "/").strip().rstrip("/")
        if p and not p.startswith("/") and ".." not in p.split("/") and ":" not in p:
            out.append(p)
    return out


def _test_files(root: Path) -> list[Path]:
    files: dict[Path, None] = {}
    defaults = [("backend/src/test", re.compile(r"\.java$", re.I)), ("frontend/src", re.compile(r"\.spec\.ts$", re.I))]
    for rel, pat in defaults:
        d = root / rel
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and pat.search(p.name) and not SKIP_DIRS.intersection(p.relative_to(d).parts[:-1]):
                    files[p] = None
    for rel in _project_test_paths(root):
        d = root / rel
        if d.is_file() and TEST_NAME.search(d.name):
            files[d] = None
        elif d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and TEST_NAME.search(p.as_posix()[len(d.as_posix()):]) \
                        and not SKIP_DIRS.intersection(p.relative_to(d).parts[:-1]):
                    files[p] = None
    return list(files)


def check_traceability(feature: int, strict: bool = False, waive: list[str] | None = None,
                       root: Path | None = None) -> dict[str, Any]:
    root = root or repo_root()
    waived_ids = {w.strip().upper() for item in (waive or []) for w in item.split(",") if w.strip()}

    base: dict[str, Any] = {
        "feature": feature, "passed": True, "skipped": False, "spec": None, "ids": 0,
        "covered": 0, "test_files": 0, "missing_required": [], "missing_optional": [],
        "waived": [], "message": None,
    }

    specs = resolver.spec_files(root, feature)
    if not specs:
        return {**base, "passed": False,
                "message": f"no spec file {resolver.spec_display(root, feature)}"}
    spec = specs[0]

    items = []
    seen: set[tuple[str, int]] = set()
    for line in read_lines(spec):
        m = re.match(r"^\|\s*(AC|EC)-(\d+)\s*\|", line, re.I)
        if m:
            kind, num = m.group(1), int(m.group(2))  # ids are printed as written in the spec
            # F2-13: an id counts once, from its first row (the requirements table); later rows that repeat it
            # (test evidence, matrix) are ignored, so the count and the waived list hold each id once.
            if (kind.upper(), num) in seen:
                continue
            seen.add((kind.upper(), num))
            cells = [c.strip() for c in line.split("|") if c.strip()]
            priority = cells[-1] if kind.upper() == "AC" else "Must"
            items.append((kind, num, f"{kind}-{num}", priority))

    if not items:
        return {**base, "skipped": True, "spec": spec.name,
                "message": f"{spec.name} has no AC-n or EC-n rows (legacy format). "
                           "Use its Definition of Done instead."}

    files = _test_files(root)
    text = "\n".join(read_text(p) for p in files)

    covered = 0
    missing_required: list[str] = []
    missing_optional: list[str] = []
    waived: list[str] = []
    for kind, num, item_id, priority in items:
        if re.search(rf"F{feature}[_-]{kind}[_-]{num}(?!\d)", text, re.I):
            covered += 1
        elif item_id.upper() in waived_ids:
            waived.append(item_id)
        elif priority.lower() == "must":
            missing_required.append(item_id)
        else:
            missing_optional.append(f"{item_id} ({priority})")

    failed = bool(missing_required) or (strict and bool(missing_optional))
    return {**base, "passed": not failed, "spec": spec.name, "ids": len(items),
            "covered": covered, "test_files": len(files),
            "missing_required": missing_required, "missing_optional": missing_optional,
            "waived": waived}


def format_text(r: dict[str, Any]) -> str:
    if r["skipped"]:
        return f"SKIP: {r['message']}"
    if r["message"]:
        return f"FAIL: {r['message']}"
    out = [f"Spec: {r['spec']}. IDs: {r['ids']}. With a tagged test: {r['covered']}. "
           f"Test files scanned: {r['test_files']}."]
    if r["missing_required"]:
        out.append(f"FAIL: no tagged test for required: {', '.join(r['missing_required'])}")
    if r["waived"]:
        out.append("WAIVED (no automated test, needs recorded human sign-off): " + ", ".join(r["waived"]))
    if r["missing_optional"]:
        out.append(f"WARN: no tagged test for optional: {', '.join(r['missing_optional'])}")
    if r["passed"]:
        out.append("TRACEABILITY OK.")
    return "\n".join(out)
