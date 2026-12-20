"""Product-config check for a migration (F5-9, F5-18, F5-23): read-only, never edits project.yaml or .gitignore.

`aisdlc.py migration check-config [--root DIR]` reads `sdlc-docs/knowledge/development/project.yaml` from the working tree and reports:
  error    a validation command whose executable is not allowed, whose `cwd` folder does not exist, or that is malformed;
           a `discovery_roots` folder that does not exist;
  warning  a test command run with `-q` or `--quiet` and no `count` pattern (the totals line is hidden, F5-9);
           a `tester_write_paths` folder that does not exist;
           untracked files under a build or test output folder that .gitignore does not cover (F5-18).
Exit 1 on an error, 0 otherwise (warnings are printed, not blocking).
"""
import re
import subprocess
from pathlib import Path

from . import discovery as dc

QUIET = ("-q", "--quiet")
OUTPUT_DIRS = ("node_modules", "dist", "target", "test-results", "playwright-report", "coverage", ".angular")


def quiet_without_count(cmds):
    """Names of validation commands that hide their totals line (`-q` or `--quiet`) and carry no `count` pattern."""
    out = []
    for c in cmds or []:
        if isinstance(c, dict) and isinstance(c.get("run"), list) and any(x in QUIET for x in c["run"]) and c.get("count") is None:
            out.append(str(c.get("name")))
    return out


def untracked_output(root):
    """Untracked, not-ignored files that sit under a build or test output folder (at most 5 distinct top folders)."""
    p = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=str(root), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        return []
    found = []
    for f in p.stdout.splitlines():
        parts = f.strip('"').split("/")
        for i, seg in enumerate(parts[:-1]):
            if seg in OUTPUT_DIRS:
                d = "/".join(parts[:i + 1]) + "/"
                if d not in found:
                    found.append(d)
                break
    return found[:5]


def check_config(root):
    """Return (errors, warnings), each a list of strings."""
    root = Path(root)
    errs, warns = [], []
    try:
        pv = dc.project_values(root)
    except dc.DiscoveryError as e:
        return [str(e)], []
    if not pv:
        return ["%s is missing or empty" % dc.PROJECT_FILE], []
    try:
        allowed = dc.allowed_exes(pv)
    except dc.DiscoveryError as e:
        errs.append(str(e))
        allowed = dc.ALLOWED_EXE
    cmds = pv.get("validation_commands")
    if not isinstance(cmds, list) or not cmds:
        errs.append("validation_commands: needs a non-empty list")
        cmds = []
    for c in cmds:
        if not isinstance(c, dict) or not c.get("name") or not isinstance(c.get("run"), list) or not c["run"] \
                or not all(isinstance(x, str) for x in c["run"]):
            errs.append("validation_commands: each entry needs name and run (a list of words), got %r" % (c,))
            continue
        n = c["name"]
        if c["run"][0] not in allowed:
            errs.append("validation command %s: %r is not an allowed executable" % (n, c["run"][0]))
        cwd = str(c.get("cwd", "."))
        if cwd != "." and not dc.safe_path(cwd):
            errs.append("validation command %s: cwd %r is not project-relative" % (n, cwd))
        elif not (root / cwd).is_dir():
            errs.append("validation command %s: cwd folder %r does not exist (stale after the migration? F5-23)" % (n, cwd))
    for c in cmds:  # a `count` pattern needs the named groups, or run-commands records no totals and says nothing
        if isinstance(c, dict) and c.get("count") is not None and c.get("name"):
            try:
                groups = re.compile(str(c["count"]), re.M).groupindex
            except re.error as e:
                errs.append("validation command %s: invalid count pattern (%s)" % (c["name"], e))
                continue
            missing = [g for g in dc.COUNT_GROUPS if g not in groups]
            if missing:
                warns.append("validation command %s: count has no named group %s; no test totals are recorded (use (?P<tests>..), (?P<failures>..), (?P<skipped>..))"
                             % (c["name"], ", ".join(missing)))
    for n in quiet_without_count(cmds):
        warns.append("validation command %s: -q hides the totals line and there is no `count` pattern; remove -q or add `count` (F5-9)" % n)
    try:
        for r in dc._list(pv.get("discovery_roots"), "discovery_roots"):
            if not (root / r).exists():
                errs.append("discovery_roots: %r does not exist" % r)
        for t in dc._list(pv.get("tester_write_paths"), "tester_write_paths"):
            if not (root / t).exists():
                warns.append("tester_write_paths: %r does not exist yet" % t)
    except dc.DiscoveryError as e:
        errs.append(str(e))
    for d in untracked_output(root):
        warns.append("%s has untracked files that .gitignore does not cover; add an entry (F5-18)" % d)
    return errs, warns
