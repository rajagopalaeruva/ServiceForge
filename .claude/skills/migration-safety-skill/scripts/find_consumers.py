#!/usr/bin/env python3
"""List every consumer of a model so none is missed when its shape changes.

Usage: python find_consumers.py <Model> [<Model> ...] [--json]

Searches backend/ and frontend/src/app/ for the whole word (case-sensitive). It is a starting list, not proof:
it misses lowercase or derived names (`jobs`, `technicianId`) and endpoint paths, so also grep those by hand.
The change is not done until every file listed here is either updated or confirmed unaffected.
"""
import json
import re
import sys
from pathlib import Path

ROOTS = ["backend", "frontend/src/app"]
SKIP = {"target", "node_modules", ".angular", "dist"}
EXTS = {".java", ".ts", ".html", ".json", ".md"}


def repo_root():
    for p in [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]:
        if (p / "backend").is_dir():
            return p
    return None


def main(argv):
    models = [a for a in argv if not a.startswith("--")]
    if not models:
        print(__doc__)
        return 2
    root = repo_root()
    if root is None:
        print("cannot find the repo root (no backend/ folder)")
        return 2
    results = {}
    for model in models:
        pat = re.compile(r"\b" + re.escape(model) + r"\b")
        hits = []
        for r in ROOTS:
            base = root / r
            if not base.is_dir():
                continue
            for f in base.rglob("*"):
                if not f.is_file() or f.suffix not in EXTS or SKIP & set(f.relative_to(root).parts):
                    continue
                try:
                    text = f.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                for n, line in enumerate(text.splitlines(), 1):
                    if pat.search(line):
                        hits.append({"file": f.relative_to(root).as_posix(), "line": n, "text": line.strip()[:120]})
        results[model] = hits
    if "--json" in argv:
        print(json.dumps(results, indent=2))
    else:
        for model, hits in results.items():
            files = sorted({h["file"] for h in hits})
            print(f"{model}: {len(hits)} references in {len(files)} files")
            for h in hits:
                print(f"  {h['file']}:{h['line']}  {h['text']}")
            if not hits:
                print("  no consumers found (state this in the change summary)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
