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

KINDS = {
    "bug": ("pipeline/bugs", r"^bug-(\d+)-", "BUG-{n}", "pipeline/bugs/bug-{n}-<slug>.md"),
    "adr": ("pipeline/decisions/adr", r"^ADR-(\d+)-", "ADR-{n}", "pipeline/decisions/adr/ADR-{n}-<slug>.md"),
}


def repo_root():
    for p in [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]:
        if (p / "pipeline").is_dir():
            return p
    return None


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or args[0] not in KINDS:
        print(__doc__)
        return 2
    root = repo_root()
    if root is None:
        print("cannot find the repo root (no pipeline/ folder)")
        return 2
    folder, pattern, label, path = KINDS[args[0]]
    nums = [int(m.group(1)) for f in (root / folder).glob("*.md")
            if (m := re.match(pattern, f.name))]
    nxt = f"{(max(nums) if nums else -1) + 1:03d}"
    result = {"kind": args[0], "highest": max(nums) if nums else None,
              "next_id": label.format(n=nxt), "path": path.format(n=nxt)}
    print(json.dumps(result, indent=2) if "--json" in argv else f"{result['next_id']}  {result['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
