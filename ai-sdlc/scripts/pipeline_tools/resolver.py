"""Path resolver (ADR-012, stage S1). Standard library only. Read-only.
Every script, gate and guard reads its record paths through this module, so a layout switch (`legacy`
or `v2`) in the config file moves them all. Config file: ai-sdlc/config/paths.json (from S3; before that pipeline/config/paths.json). If neither exists the built-in legacy layout is used, so a bare
copy of scripts/ still works. The environment variable PIPELINE_LAYOUT overrides the file.
Templates use {n} (feature or bug number) and {nnn} (the number padded to three digits).
"""
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any
CONFIG_CANDIDATES = ("ai-sdlc/config/paths.json", "pipeline/config/paths.json")
DEFAULT_PROTECTED = [
    r"(^|/)\.kiro/hooks(/|$)", r"(^|/)\.github/hooks(/|$)", r"(^|/)\.githooks(/|$)",
    r"(^|/)scripts/pipeline_tools/guard[^/]*$", r"^(AGENTS|CLAUDE)\.md$", r"(^|/)\.kiro/steering(/|$)", r"(^|/)ai-sdlc/(hooks|steering)(/|$)",  # framework sources of installed hooks and steering (S3)
    r"(^|/)(pipeline|ai-sdlc)/config/[^/]+$",  # the resolver config sets layout and ADR folders: editing it is a protected change
    r"(^|/)scripts/pipeline_tools/resolver\.py$",  # holds DEFAULT_PROTECTED: editing it can shrink the guard
    r"(^|/)sdlc-docs/state/workflows/[^/]+/state\.json$",  # ADR-015: only the state command writes it
    r"^\.pushscan-allow$",  # KADR-006: reviewed push-scan overrides; an agent edit asks the human
]
LEGACY: dict[str, Any] = {
    "spec": "pipeline/features/feature-{n}-*.md",
    "plan": "pipeline/plans/feature-{n}-plan.md",
    "bug": "pipeline/bugs/bug-{nnn}-*.md",
    "product_adr_dir": "pipeline/decisions/adr",
    "framework_adr_dir": "pipeline/decisions/adr",
    "product_adr_index": "pipeline/decisions/adr/_index.md",
    "run_summaries": "pipeline/runs/summaries",
    "memory_dir": "pipeline/memory",
}
V2: dict[str, Any] = {
    "spec": "sdlc-docs/state/workflows/feature-{nnn}/spec.md",
    "plan": "sdlc-docs/state/workflows/feature-{nnn}/plan.md",
    "bug": "sdlc-docs/state/workflows/bug-{nnn}/bug.md",
    "product_adr_dir": "sdlc-docs/knowledge/architecture/decisions",
    "framework_adr_dir": "ai-sdlc/docs/decisions",
    "product_adr_index": "sdlc-docs/knowledge/architecture/decisions/_index.md",
    "run_summaries": "sdlc-docs/state/runs/summaries",
    "memory_dir": "sdlc-docs/memory",
}
def _default_root() -> Path:
    return Path(__file__).resolve().parents[3]
def load(root: Path | None = None) -> dict[str, Any]:
    """Return {'layout': name, 'paths': {...}, 'protected': [...]} for this repo root."""
    root = root or _default_root()
    data: dict[str, Any] = {}
    for rel in CONFIG_CANDIDATES:
        f = root / rel
        if f.is_file():
            data = json.loads(f.read_text(encoding="utf-8-sig"))
            break
    layout = os.environ.get("PIPELINE_LAYOUT") or data.get("layout") or "legacy"
    layouts = {"legacy": dict(LEGACY), "v2": dict(V2)}
    for name, values in (data.get("layouts") or {}).items():
        layouts.setdefault(name, {}).update(values)
    if layout not in layouts:
        raise ValueError(f"unknown layout {layout!r}; choose from {', '.join(sorted(layouts))}")
    extra = [p for p in (data.get("extra_adr_dirs") or []) if isinstance(p, str) and p]
    return {"layout": layout, "paths": layouts[layout], "protected": data.get("protected") or DEFAULT_PROTECTED,
            "extra_adr_dirs": extra}
def layout(root: Path | None = None) -> str:
    return load(root)["layout"]
def _is_regex(p: Any) -> bool:
    """A config entry is used only if it is a non-empty string that compiles; others are ignored."""
    import re
    if not isinstance(p, str) or not p:
        return False
    try:
        re.compile(p, re.I)
    except re.error:
        return False
    return True
def protected_patterns(root: Path | None = None) -> list[str]:
    """Built-in list plus any extra patterns from the config. A config can add protection, never remove it;
    an unreadable config leaves the built-in list (the guard must not fail to load)."""
    try:
        extra = [p for p in load(root)["protected"] if p not in DEFAULT_PROTECTED and _is_regex(p)]
    except Exception:
        extra = []
    return DEFAULT_PROTECTED + extra
def _fmt(template: str, n: int) -> str:
    return template.replace("{nnn}", f"{int(n):03d}").replace("{n}", str(int(n)))
def _p(root: Path | None, key: str) -> str:
    return load(root)["paths"][key]
def spec_display(root: Path | None, n: int) -> str:
    """Spec path or glob as written in messages, relative to the repo root."""
    return _fmt(_p(root, "spec"), n)
def plan_display(root: Path | None, n: int) -> str:
    return _fmt(_p(root, "plan"), n)
def plan_pattern(root: Path | None = None) -> str:
    """Plan path with the number left as N (for hints such as 'Write <plan> from the template')."""
    return _p(root, "plan").replace("{nnn}", "NNN").replace("{n}", "N")
def spec_files(root: Path, n: int) -> list[Path]:
    rel = spec_display(root, n)
    return sorted(root.glob(rel)) if any(c in rel for c in "*?[") else ([root / rel] if (root / rel).is_file() else [])
def plan_path(root: Path, n: int) -> Path:
    return root / plan_display(root, n)
def bug_files(root: Path, n: int) -> list[Path]:
    rel = _fmt(_p(root, "bug"), n)
    return sorted(root.glob(rel)) if any(c in rel for c in "*?[") else ([root / rel] if (root / rel).is_file() else [])
def adr_dirs(root: Path | None = None) -> list[str]:
    """Relative ADR folders to search, product first, without duplicates."""
    cfg = load(root)
    p = cfg["paths"]
    return list(dict.fromkeys([p["product_adr_dir"], p["framework_adr_dir"], *cfg["extra_adr_dirs"]]))
def product_index_rel(root: Path | None = None) -> str:
    return _p(root, "product_adr_index")
def summaries_dir(root: Path) -> Path:
    return root / _p(root, "run_summaries")
def memory_dir(root: Path) -> Path:
    return root / _p(root, "memory_dir")
