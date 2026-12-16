"""Port of the retired scripts/guard-accepted-adr script (tag pre-S0). Hook helper: asks before an accepted ADR is edited.

Reads the hook JSON on stdin. Prints a permissionDecision of "ask" if the tool input names an accepted ADR
as a target, otherwise prints nothing. Always exits 0.

What is searched (GD-1, wave 9):
* Every string in the tool input except the content fields (the text being written, replaced or inserted).
  Unknown fields are searched too, so a tool that names its target under another key (`source`, `old_path`,
  `uri`) still asks. A file that only mentions an ADR path in its content does not.
* For a patch or diff field only the header lines (the ones that name a file) are searched, not the body.
* A tool-argument string (Copilot `toolArgs`) is parsed as JSON; if it cannot be parsed it is searched as text.
* If the input is not JSON, or nests deeper than the limit, the whole text is searched.
"""
from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path
from typing import Any, Iterator

from . import resolver
from .common import adr_info, repo_root

# Fields that hold the text being written; their value is not a target and is not searched.
# A field with an unknown name is searched, so an unknown tool fails towards asking, not towards a miss.
CONTENT_KEYS = {"content", "file_text", "filetext", "text", "new_str", "old_str", "newstr", "oldstr",
                "new_string", "old_string", "newstring", "oldstring", "new_text", "old_text", "insert_text",
                "newtext", "oldtext", "body", "data", "contents"}
# Fields that hold a patch or diff: only its file-naming header lines are searched.
PATCH_KEYS = {"patch", "diff", "input_patch", "unified_diff", "patch_text", "patchtext"}
_PATCH_HEADER = re.compile(r"^(\*\*\* |--- |\+\+\+ |diff |Index:|rename |copy )", re.M)
# Fields whose string value may hold the tool arguments as a JSON string (Copilot hook format).
ARG_KEYS = {"toolargs", "tool_args", "arguments", "args", "input", "tool_input"}
_MAX_DEPTH = 24


class _TooDeep(Exception):
    pass


def _strings(node: Any, key: str = "", depth: int = 0) -> Iterator[str]:
    """Yield the strings to search. Raises _TooDeep when the input nests beyond the limit."""
    if depth > _MAX_DEPTH:
        raise _TooDeep
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, str(k).lower(), depth + 1)
    elif isinstance(node, list):
        for item in node:
            yield from _strings(item, key, depth + 1)
    elif isinstance(node, str):
        if key in CONTENT_KEYS:
            return
        if key in PATCH_KEYS:
            if "\n" in node:  # a multi-line patch: only its header lines; a single line is a plain value
                yield "\n".join(ln for ln in node.splitlines() if _PATCH_HEADER.match(ln))
                return
        if key in ARG_KEYS and node.lstrip().startswith(("{", "[")):
            try:
                yield from _strings(json.loads(node), key, depth + 1)
                return
            except (ValueError, RecursionError):
                pass  # not valid JSON (or nested too deep to parse): search it as text below
        yield node


def _variants(s: str) -> list[str]:
    """The string with backslashes as slashes (a run of them counts as one, so JSON-escaped paths match),
    and again with `.` and `..` segments resolved."""
    out = [re.sub(r"\\+", "/", s)]
    if ".." in s or "./" in out[0]:
        out.append(posixpath.normpath(out[0]))
    return out


def _texts(raw: str) -> list[str]:
    """The strings to search: the target-bearing fields if the input is JSON, else the whole text."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):  # RecursionError: nested far deeper than the walker limit
        data = None
    if isinstance(data, (dict, list)):
        try:
            return [v for s in _strings(data) for v in _variants(s)]
        except _TooDeep:
            pass  # nests too deep to walk: search the whole text instead
    # Not JSON: JSON escapes backslashes as \\ ; normalise to forward slashes before matching a path.
    return _variants(raw.replace("\\/", "/"))


def guard(raw: str, root: Path | None = None) -> str | None:
    """Return the JSON line to print, or None."""
    if not raw.strip():
        return None
    root = root or repo_root()
    hits = [(rel, m) for text in _texts(raw) for rel in resolver.adr_dirs(root)
            for m in re.finditer(re.escape(rel) + r'/(ADR-\d+[^"/\s\\]*\.md)', text, re.I)]
    for rel, m in hits:
        name = m.group(1)
        path = root / rel / name
        if not path.exists():
            continue
        info = adr_info(path)
        if info and (info.status or "").startswith("accepted"):
            reason = (f"{name} is accepted and immutable. Only its status line may change, "
                      "to deprecated or superseded by a new ADR. Confirm this edit.")
            return json.dumps({"hookSpecificOutput": {"permissionDecision": "ask",
                                                      "permissionDecisionReason": reason}},
                              separators=(",", ":"))
    return None
