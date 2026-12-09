"""`paths --check` (ADR-012 D4, stage S1). Read-only. Standard library only.
Two checks over the tracked files, driven by four reviewed files in the config folder
(pipeline/config/ until S3, then ai-sdlc/config/):
  path-map.txt          old-root tokens, one per line (# comments). Used only when the layout is v2,
                        because under `legacy` those roots are the real ones.
  path-allowlist.txt    globs of files allowed to name an old root (history, ADRs, the path map).
  product-tokens.txt    product names that must not appear under ai-sdlc/ (case-insensitive).
  product-exclusions.txt globs under ai-sdlc/ exempt from the product-token check, each with a reason comment.
Globs use fnmatch, so `*` also matches `/`. Exit 0 means no finding.
"""
from __future__ import annotations
import fnmatch
import subprocess
from pathlib import Path
from typing import Any
from . import resolver
CONFIG_DIRS = ("ai-sdlc/config", "pipeline/config")
def _lines(root: Path, name: str) -> list[str]:
    for d in CONFIG_DIRS:
        f = root / d / name
        if f.is_file():
            out = []
            for ln in f.read_text(encoding="utf-8-sig").splitlines():
                ln = ln.split(" #", 1)[0].strip()
                if ln and not ln.startswith("#"):
                    out.append(ln)
            return out
    return []
def _tracked(root: Path) -> list[str]:
    p = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root,
                       capture_output=True)
    if p.returncode == 0 and p.stdout:
        return [x for x in p.stdout.decode("utf-8", "replace").split("\0") if x]
    return [str(f.relative_to(root)).replace("\\", "/") for f in root.rglob("*")
            if f.is_file() and ".git" not in f.parts and "node_modules" not in f.parts]
def _text(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:4096]:
        return None
    return data.decode("utf-8", errors="replace")
def _matches(rel: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel, g) for g in globs)
def check_paths(root: Path | None = None, force: bool = False) -> dict[str, Any]:
    root = root or resolver._default_root()
    layout = resolver.layout(root)
    files = _tracked(root)
    old_hits: list[str] = []
    skipped_old = layout != "v2" and not force
    if not skipped_old:
        tokens, allow = _lines(root, "path-map.txt"), _lines(root, "path-allowlist.txt")
        if not tokens:
            old_hits.append("path-map.txt is missing or empty: the old-root check has nothing to look for")
        variants = [(t, [t] + ([f'"{a}" / "{b}"' for a, b in [t.split("/", 1)]] if t.count("/") == 1 else [])) for t in tokens]
        for rel in files:
            if _matches(rel, allow):
                continue
            text = _text(root / rel)
            if text is None:
                continue
            for t, forms in variants:
                if any(f in text for f in forms):
                    old_hits.append(f"{rel}: names old root '{t}'")
    product_hits: list[str] = []
    ptokens = [t.lower() for t in _lines(root, "product-tokens.txt")]
    excl = _lines(root, "product-exclusions.txt")
    for rel in files:
        if not rel.startswith("ai-sdlc/") or _matches(rel, excl):
            continue
        text = _text(root / rel)
        low = (text or "").lower()
        for t in ptokens:
            if t in low:
                product_hits.append(f"{rel}: names product token '{t}'")
    findings = old_hits + product_hits
    return {"layout": layout, "old_root_check": "skipped (layout is legacy; use --force to run)" if skipped_old else "ran",
            "files_scanned": len(files), "old_root_hits": old_hits, "product_hits": product_hits,
            "passed": not findings}
def format_text(r: dict) -> str:
    out = [f"layout: {r['layout']}; old-root check: {r['old_root_check']}; files scanned: {r['files_scanned']}"]
    out += [f"FAIL: {h}" for h in r["old_root_hits"] + r["product_hits"]]
    out.append("PATHS OK." if r["passed"] else "PATHS CHECK FAILED.")
    return "\n".join(out)
