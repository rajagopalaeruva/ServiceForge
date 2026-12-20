"""project detect: propose a project.yaml from the build files of a repository (a draft for a person to review, never written over project.yaml).

The proposal names discovery roots, folders to exclude, test folders for the tester agent and validation commands. Commands are run by the
framework (`discovery run-commands`), so nothing here is applied on its own: the output goes to stdout or to a new file, a person edits it,
commits it as project.yaml, and `migration check-config` validates it.
"""
import json
import re
import subprocess
from pathlib import Path

from . import discovery as dc

SKIP_TOP = {"ai-sdlc", "sdlc-docs", ".git", ".github", ".githooks", ".kiro", ".claude", "node_modules"}
OUTPUT_DIRS = ("node_modules", "dist", "build", "target", ".venv", "venv", "test-results", "playwright-report", ".angular")
TEST_FILE = re.compile(r"(\.(spec|test)\.[jt]sx?$)|((^|/)test_[^/]*\.py$)|(_test\.py$)|(Test\.java$)|(_test\.go$)")
TEST_DIR = {"test", "tests", "__tests__", "e2e", "spec", "specs"}
# `count` needs the named groups tests, failures and skipped (discovery.COUNT_GROUPS), or no counts are recorded. Only the Maven
# surefire summary line has a fixed shape with all three, so it is the only pattern proposed.
MAVEN_COUNT = r"Tests run: (?P<tests>\d+), Failures: (?P<failures>\d+), Errors: \d+, Skipped: (?P<skipped>\d+)$"


def _files(root):
    p = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return sorted(f for f in p.stdout.splitlines() if f and not f.split("/")[0] in SKIP_TOP)


def _read(root, rel):
    try:
        return (Path(root) / rel).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _q(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')


def _node_commands(root, d, label):
    try:
        pkg = json.loads(_read(root, (d + "/" if d else "") + "package.json") or "{}")
    except ValueError:
        return []
    scripts = pkg.get("scripts") or {}
    deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
    out = []
    pw = "@playwright/test" in deps or "playwright" in deps
    if pw:
        out.append({"name": label + "-playwright", "cwd": d, "run": ["npx", "playwright", "test"], "timeout": 900, "count": None})
    elif "test" in scripts:
        out.append({"name": label + "-tests", "cwd": d, "run": ["npm", "test"], "timeout": 600, "count": None})
    if "build" in scripts and not pw:
        out.append({"name": label + "-build", "cwd": d, "run": ["npm", "run", "build"], "timeout": 600})
    return out


def _python_commands(root, d, label, files):
    pre = (d + "/") if d else ""
    text = _read(root, pre + "pyproject.toml") + _read(root, pre + "requirements.txt")
    has_tests = any(f.startswith(pre) and TEST_FILE.search(f) for f in files)
    if "pytest" not in text and not has_tests:
        return []
    if (Path(root) / pre / "uv.lock").exists() or "[tool.uv" in text:
        run = ["uv", "run", "pytest"]
    elif (Path(root) / pre / "poetry.lock").exists() or "[tool.poetry" in text:
        run = ["poetry", "run", "pytest"]
    else:
        run = ["python", "-m", "pytest"]
    return [{"name": label + "-tests", "cwd": d, "run": run, "timeout": 600, "count": None}]


def detect(root):
    """Return (yaml_text, notes). Notes are plain sentences about what was found or could not be decided."""
    root = Path(root)
    files = _files(root)
    notes = []
    dirs = {}
    for f in files:
        base = f.rsplit("/", 1)[-1]
        d = f.rsplit("/", 1)[0] if "/" in f else ""
        if base in ("pom.xml", "package.json", "pyproject.toml", "requirements.txt", "build.gradle", "build.gradle.kts", "go.mod", "Cargo.toml") \
                or base.endswith((".csproj", ".sln")):
            dirs.setdefault(d, set()).add(base)
    cmds = []
    for d, bases in sorted(dirs.items()):
        label = (d.replace("/", "-") or "app")
        if "pom.xml" in bases:
            cmds.append({"name": label + "-tests", "cwd": d, "run": ["mvn", "-B", "test"], "timeout": 1200, "count": MAVEN_COUNT})
        if bases & {"build.gradle", "build.gradle.kts"}:
            cmds.append({"name": label + "-tests", "cwd": d, "run": ["gradle", "test"], "timeout": 1200, "count": None})
        if "package.json" in bases:
            cmds += _node_commands(root, d, label)
        if bases & {"pyproject.toml", "requirements.txt"}:
            cmds += _python_commands(root, d, label, files)
        if "go.mod" in bases:
            cmds.append({"name": label + "-tests", "cwd": d, "run": ["go", "test", "./..."], "timeout": 900, "count": None})
        if "Cargo.toml" in bases:
            cmds.append({"name": label + "-tests", "cwd": d, "run": ["cargo", "test"], "timeout": 900, "count": None})
        if any(b.endswith((".csproj", ".sln")) for b in bases):
            cmds.append({"name": label + "-tests", "cwd": d, "run": ["dotnet", "test"], "timeout": 900, "count": None})
    names = [c["name"] for c in cmds]
    for c in cmds:  # unique names
        if names.count(c["name"]) > 1:
            c["name"] += "-" + c["run"][0]
    tops = sorted({f.split("/")[0] for f in files if "/" in f and not f.split("/")[0].startswith(".")})
    roots = [t for t in tops if any(d == t or d.startswith(t + "/") for d in dirs)] or tops
    if "" in dirs:
        notes.append("A build file sits in the repository root; discovery_roots lists folders only, so add the root files you want read.")
    if (root / "README.md").exists():
        roots.append("README.md")
    excl = set()
    for r in roots:
        base = root / r
        if not base.is_dir():
            continue
        excl |= {"%s/%s" % (r, o) for o in OUTPUT_DIRS if (base / o).is_dir()}
        for sub in sorted(p for p in base.iterdir() if p.is_dir() and p.name not in OUTPUT_DIRS and not p.name.startswith(".")):
            excl |= {"%s/%s/%s" % (r, sub.name, o) for o in OUTPUT_DIRS if (sub / o).is_dir()}
    excl = sorted(excl)
    tpaths = set()
    for f in files:
        if not TEST_FILE.search(f):
            continue
        parts = f.split("/")[:-1]
        for i, seg in enumerate(parts):
            if seg in TEST_DIR:
                tpaths.add("/".join(parts[:i + 1]))
                break
        else:
            tpaths.add("/".join(parts[:2]) if len(parts) > 1 else (parts[0] if parts else ""))
    tpaths.discard("")
    if not cmds:
        notes.append("No build file was recognised, so validation_commands is empty: write the commands by hand.")
    allowed = set(dc.ALLOWED_EXE)
    extra = sorted({c["run"][0] for c in cmds} - allowed)
    out = ["# PROPOSED by `python ai-sdlc/scripts/aisdlc.py project detect`. A draft: read every line, edit, then save it as",
           "# sdlc-docs/knowledge/development/project.yaml, commit it, and run `aisdlc.py migration check-config`.",
           "# The framework runs validation_commands itself (no shell). Remove any command you do not want it to run.",
           "# Backend commands that call `python` need the project's virtual environment active in the session; `uv run` and `poetry run` do not.",
           "", "# tester_write_paths: folders the tester-agent may write to besides sdlc-docs/state/workflows.", "tester_write_paths:"]
    out += ["  - " + p for p in sorted(tpaths)] or ["  - tests"]
    out += ["", "discovery_roots:"] + ["  - " + r for r in roots]
    if excl:
        out += ["discovery_exclude:"] + ["  - " + e for e in excl]
    if extra:
        out += ["", "# These tools are not on the default list, so they are named here (shells are never allowed)."]
        out += ["validation_executables:"] + ["  - " + e for e in extra]
    out += ["", "# A command may carry `count`: a regex with the named groups (?P<tests>..), (?P<failures>..) and (?P<skipped>..) that matches the tool's",
            "# summary line, so the test totals are recorded. None is proposed here unless the tool's line has a fixed shape (Maven)."]
    out += ["validation_commands:"]
    for c in cmds:
        out.append("  - name: " + c["name"])
        if c["cwd"]:
            out.append("    cwd: " + c["cwd"])
        out.append("    run: [" + ", ".join(_q(w) for w in c["run"]) + "]")
        out.append("    timeout: %d" % c["timeout"])
        if c.get("count"):
            out.append("    count: '" + c["count"] + "'")
    if not cmds:
        out[-1] = "validation_commands: []"
    return "\n".join(out) + "\n", notes
