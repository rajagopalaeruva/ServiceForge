"""Port of the retired scripts/guard-accepted-adr script (tag pre-S0). Hook helper: asks before an accepted ADR is edited.

Reads the hook JSON on stdin. Prints a permissionDecision of "ask" if a path field of the tool input
names an accepted ADR, otherwise prints nothing. Always exits 0.

Only path fields are read (GD-1, wave 9): text that merely mentions an ADR path, such as the content
being written to another file, does not trigger the rule. If the input is not valid JSON the whole
text is scanned instead, so an unreadable payload still fails safe.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator

from . import resolver
from .common import adr_info, repo_root

# Same field names as guard_protected.PATH_KEYS.
PATH_KEYS = {"path", "file_path", "filepath", "file", "filename", "target", "destination", "paths", "files"}
# Fields whose string value may hold the tool arguments as a JSON string (Copilot hook format).
ARG_KEYS = {"toolargs", "tool_args", "arguments", "args", "input", "tool_input"}
_MAX_DEPTH = 6


def _path_values(node: Any, depth: int = 0) -> Iterator[str]:
    """Yield the strings found under path-named keys, looking through nested objects and argument strings."""
    if depth > _MAX_DEPTH:
        return
    if isinstance(node, list):
        for item in node:
            yield from _path_values(item, depth + 1)
    elif isinstance(node, dict):
        for key, value in node.items():
            k = str(key).lower()
            if k in PATH_KEYS:
                if isinstance(value, str):
                    yield value
                elif isinstance(value, list):
                    yield from (v for v in value if isinstance(v, str))
            elif isinstance(value, (dict, list)):
                yield from _path_values(value, depth + 1)
            elif k in ARG_KEYS and isinstance(value, str) and value.lstrip().startswith(("{", "[")):
                try:
                    yield from _path_values(json.loads(value), depth + 1)
                except ValueError:
                    pass


def _texts(raw: str) -> list[str]:
    """The strings to search: path fields if the input is JSON, else the whole text."""
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if isinstance(data, (dict, list)):
        paths = [p.replace("\\", "/") for p in _path_values(data)]
        if paths:
            return paths
        # JSON with no path-named field (a tool this guard does not know): scan the whole text, as before.
    # Not JSON: JSON escapes backslashes as \\ ; normalise to forward slashes before matching a path.
    return [raw.replace("\\\\", "/").replace("\\/", "/")]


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
