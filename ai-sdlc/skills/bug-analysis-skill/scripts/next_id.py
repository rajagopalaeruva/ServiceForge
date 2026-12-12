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
    local = max(nums) if nums else None
    seen_on, note = None, None
    if args[0] == "adr" and "--no-git" not in argv:  # F2-5: another branch may already hold the next number
        refs = other_branch_numbers(root, folders, pattern)
        if refs is None:
            note = "other branches not checked (git failed)"
        elif refs:
            ref, n = max(refs.items(), key=lambda kv: kv[1])
            if local is None or n > local:
                seen_on = ref
            nums.append(n)
    highest = max(nums) if nums else None
    nxt = f"{(-1 if highest is None else highest) + 1:03d}"
    result = {"kind": args[0], "highest": highest, "next_id": label.format(n=nxt), "path": path.format(n=nxt)}
    if args[0] == "adr":
        result["seen_on"] = seen_on
    if note:
        result["note"] = note
    if "--json" in argv:
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['next_id']}  {result['path']}")
        if seen_on:
            print(f"highest number {highest:03d} is on branch {seen_on}, not in this checkout")
        if note:
            print(note)
    return 0


def other_branch_numbers(root, folders, pattern):
    """Highest number per local and remote branch, read with `git ls-tree` (no checkout). None when git fails."""
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=30, check=True).stdout
    try:
        # full ref names go to git (a branch and a tag with the same short name would be ambiguous); only the display is shortened
        refs = [r for r in git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").split()
                if not r.endswith("/HEAD") and r != "refs/remotes/origin"]
        out = {}
        for ref in refs:
            names = git("ls-tree", "-r", "--name-only", ref, "--", *folders).splitlines()
            found = [int(m.group(1)) for n in names if (m := re.match(pattern, n.rsplit("/", 1)[-1])) and n.endswith(".md")]
            if found:
                out[re.sub(r"^refs/(heads|remotes)/", "", ref)] = max(found)
        return out
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
