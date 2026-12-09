#!/usr/bin/env python3
"""List every consumer of a model so none is missed when its shape changes.
Usage: python find_consumers.py <Model> [<Model> ...] [--json] [--root DIR ...]
Searches the folders in sdlc-docs/knowledge/development/consumer-roots.txt (or the --root folders) for the whole word
(case-sensitive). It is a starting list, not proof: it misses lowercase or derived names and endpoint paths, so also grep those by hand.
The change is not done until every file listed here is either updated or confirmed unaffected.

consumer-roots.txt: one folder per line, relative to the repo root. '#' starts a comment. Optional lines
  skip: name1 name2     folder names that are not searched
  ext: .java .ts        file types that are searched
"""
import json
import re
import sys
from pathlib import Path

ROOTS_FILE = "sdlc-docs/knowledge/development/consumer-roots.txt"
DEFAULT_SKIP = {"node_modules", "dist", "target", ".git"}
DEFAULT_EXTS = {".java", ".ts", ".html", ".json", ".md"}


def repo_root():
    for p in [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]:
        if (p / "sdlc-docs").is_dir() or (p / ".git").exists():
            return p
    return None


def read_roots(root):
    """(roots, skip, exts) from the project file, or None if it does not exist."""
    f = root / ROOTS_FILE
    if not f.is_file():
        return None
    roots, skip, exts = [], set(DEFAULT_SKIP), set(DEFAULT_EXTS)
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("skip:"):
            skip = set(line[5:].split())
        elif line.startswith("ext:"):
            exts = set(line[4:].split())
        else:
            roots.append(line)
    return roots, skip, exts


def main(argv):
    args, roots_arg, i = [], [], 0
    while i < len(argv):
        if argv[i] == "--root" and i + 1 < len(argv):
            roots_arg.append(argv[i + 1])
            i += 2
        else:
            args.append(argv[i])
            i += 1
    models = [a for a in args if not a.startswith("--")]
    if not models:
        print(__doc__)
        return 2
    root = repo_root()
    if root is None:
        print("cannot find the repo root (no sdlc-docs/ folder and no .git)")
        return 2
    cfg = read_roots(root)
    if roots_arg:
        roots, skip, exts = roots_arg, cfg[1] if cfg else set(DEFAULT_SKIP), cfg[2] if cfg else set(DEFAULT_EXTS)
    elif cfg and cfg[0]:
        roots, skip, exts = cfg
    else:
        print("no folders to search: create %s (one folder per line) or pass --root DIR" % ROOTS_FILE)
        return 2
    results = {}
    for model in models:
        pat = re.compile(r"\b" + re.escape(model) + r"\b")
        hits = []
        for r in roots:
            base = root / r
            if not base.is_dir():
                continue
            for f in sorted(base.rglob("*")):
                if not f.is_file() or f.suffix not in exts or skip & set(f.relative_to(root).parts):
                    continue
                try:
                    text = f.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                for n, line in enumerate(text.splitlines(), 1):
                    if pat.search(line):
                        hits.append({"file": f.relative_to(root).as_posix(), "line": n, "text": line.strip()[:120]})
        results[model] = hits
    if "--json" in args:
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
