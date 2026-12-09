#!/usr/bin/env python3
"""Print the next free bug or ADR number.

Usage: python next_id.py bug|adr [--json]

Run from anywhere inside the repo. Numbers are never reused: the next one is the
highest existing number plus one, zero-padded to three digits.
"""
import json
import re
import sys
from pathlib import Path

# (folders to scan, pattern for a file or folder name, label, path of the next record). Framework and product ADR
# folders are both scanned, so numbers are never reused (ADR-012, ADR-015). The ADR path shown is the product folder;
# framework ADRs (feature: all) are in ai-sdlc/docs/decisions (S3); they share the number space.
KINDS = {
    "bug": (("sdlc-docs/state/workflows",), r"^bug-(\d+)(?:-|\.md$|$)", "BUG-{n}",
            "sdlc-docs/state/workflows/bug-{n}/bug.md"),
    "adr": (("ai-sdlc/docs/decisions", "sdlc-docs/knowledge/architecture/decisions"), r"^ADR-(\d+)-", "ADR-{n}",
            "sdlc-docs/knowledge/architecture/decisions/ADR-{n}-<slug>.md"),
}


def repo_root():
    for p in [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]:
        if (p / "ai-sdlc").is_dir():
            return p
    return None


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or args[0] not in KINDS:
        print(__doc__)
        return 2
    root = repo_root()
    if root is None:
        print("cannot find the repo root (no ai-sdlc/ folder)")
        return 2
    folders, pattern, label, path = KINDS[args[0]]
    nums = [int(m.group(1)) for folder in folders if (root / folder).is_dir() for f in (root / folder).iterdir()
            if (m := re.match(pattern, f.name)) and (f.is_dir() or f.suffix == ".md")]
    nxt = f"{(max(nums) if nums else -1) + 1:03d}"
    result = {"kind": args[0], "highest": max(nums) if nums else None,
              "next_id": label.format(n=nxt), "path": path.format(n=nxt)}
    print(json.dumps(result, indent=2) if "--json" in argv else f"{result['next_id']}  {result['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
