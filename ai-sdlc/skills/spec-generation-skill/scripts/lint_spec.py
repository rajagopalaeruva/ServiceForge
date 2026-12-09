#!/usr/bin/env python3
"""Deterministic checks for a feature spec (spec-generation-skill quality gate).

Usage: python lint_spec.py <spec.md> [--json]

Errors (exit 1): duplicate IDs, an FR with no AC, an AC that names no FR or an unknown FR.
Warnings (exit 0): banned vague wording in FR / AC / NFR rows (text in backticks is ignored).
"""
import json
import re
import sys
from collections import Counter

BANNED = [
    "fast", "quickly", "user-friendly", "appropriate", "adequate", "etc",
    "and/or", "as needed", "robust", "flexible", "easy", "support", "handle",
]
ROW_ID = re.compile(r"^\|\s*((?:US|FR|AC|EC|NFR|M|DEP|A|R|Q|D|RV)-\d+)\s*\|")


def sections(lines):
    """Map each line index to its '## N.' section number (None before section 1)."""
    current, out = None, []
    for line in lines:
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            current = int(m.group(1))
        out.append(current)
    return out


def lint(path):
    with open(path, encoding="utf-8-sig") as fh:
        lines = fh.read().splitlines()
    sec = sections(lines)
    errors, warnings = [], []
    ids_seen = Counter()
    frs, acs = {}, {}

    for i, line in enumerate(lines):
        line = line.replace("**", "")
        m = ROW_ID.match(line)
        # Section 11 (traceability) repeats IDs by design; sections 12+ are logs.
        if not m or sec[i] is None or sec[i] >= 11:
            continue
        rid = m.group(1)
        ids_seen[rid] += 1
        if rid.startswith("FR-"):
            frs[rid] = i + 1
        elif rid.startswith("AC-"):
            acs[rid] = (i + 1, set(re.findall(r"FR-\d+", line.split("|", 2)[2])))
        if rid.split("-")[0] in ("FR", "AC", "NFR"):
            text = re.sub(r"`[^`]*`", "", line).lower()
            for word in BANNED:
                if re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", text):
                    warnings.append(f"line {i + 1}: {rid} uses banned wording '{word}' (quantify it)")

    for rid, n in ids_seen.items():
        if n > 1:
            errors.append(f"{rid} appears {n} times in sections 1-10 (IDs must be unique)")

    covered = set()
    for rid, (line_no, refs) in acs.items():
        if not refs:
            errors.append(f"line {line_no}: {rid} names no FR")
        for fr in refs:
            covered.add(fr)
            if fr not in frs:
                errors.append(f"line {line_no}: {rid} names unknown {fr}")
    for fr, line_no in frs.items():
        if fr not in covered:
            errors.append(f"line {line_no}: {fr} has no AC")
    if not frs or not acs:
        errors.append("no FR or no AC rows found; this checker needs the full-spec table format (not Feature 1's short format)")

    return {
        "file": path,
        "counts": {"FR": len(frs), "AC": len(acs)},
        "errors": errors,
        "warnings": warnings,
    }


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        result = lint(args[0])
    except OSError as exc:
        print(f"cannot read {args[0]}: {exc}")
        return 2
    if "--json" in argv:
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['file']}: {result['counts']['FR']} FR, {result['counts']['AC']} AC")
        for e in result["errors"]:
            print("ERROR  " + e)
        for w in result["warnings"]:
            print("WARN   " + w)
        if not result["errors"] and not result["warnings"]:
            print("OK")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
