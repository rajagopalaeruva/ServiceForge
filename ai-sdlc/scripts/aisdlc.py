"""AI SDLC framework tools. Run from the repository root.

  python ai-sdlc/scripts/aisdlc.py init [--check] [--root DIR]    install ai-sdlc/ into .kiro/, .claude/, .githooks/; --check = drift test
  python ai-sdlc/scripts/aisdlc.py policy --validate
  python ai-sdlc/scripts/aisdlc.py scopes --check [--repo DIR]
  python ai-sdlc/scripts/aisdlc.py workflows --check | --record
  python ai-sdlc/scripts/aisdlc.py stages --check
  python ai-sdlc/scripts/aisdlc.py discovery check|status|scan|approve|baseline|impact|run-commands [--root DIR]   (KADR-002)
       python ai-sdlc/scripts/aisdlc.py migration check-config [--root DIR]   (F5-9, F5-18, F5-23)
  python ai-sdlc/scripts/aisdlc.py project detect [--root DIR] [--out FILE]   propose a project.yaml from the build files (a draft, never written over project.yaml)
  python ai-sdlc/scripts/aisdlc.py state <command> [id] --root DIR   (ADR-015; commands in the ADR, D-6)

Optional --kit DIR points at another ai-sdlc folder (used by the tests).
Exit codes: 0 ok, 1 findings, 2 usage or unreadable input.
"""
import argparse
import contextlib
import copy
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aisdlc_lib import state as st  # noqa: E402
from aisdlc_lib import discovery as dc  # noqa: E402
from aisdlc_lib import card as cd  # noqa: E402
from aisdlc_lib import config_check as cc  # noqa: E402
from aisdlc_lib import detect as dt  # noqa: E402
from aisdlc_lib.miniyaml import YamlError, loads  # noqa: E402
from pipeline_tools import trace as tr  # noqa: E402  (trace of a run, fix loop 2 group G; standard library only)

KIT = Path(__file__).resolve().parents[1]  # ai-sdlc/
ROOT = Path(__file__).resolve().parents[2]  # repository root
KINDS = {"orchestrator", "maker", "checker"}
SCOPES = {"framework", "project"}
TOOLS = {"read", "search", "write", "edit", "shell", "delegate"}
OUT_KINDS = {"file", "section", "adr", "product"}
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PROJECT_FILE = "sdlc-docs/knowledge/development/project.yaml"  # project values the generator reads (S3b)
BLOCK_TARGETS = {"agents-md.md": "AGENTS.md"}  # steering/blocks/<file> is written between the ai-sdlc markers of the target
BLOCK = re.compile(r"(?s)(<!-- ai-sdlc:begin[^\n]*-->\n)(.*?)(<!-- ai-sdlc:end -->)")


def read_yaml(path):
    try:
        return loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, YamlError) as e:
        raise SystemExit(f"cannot read {path}: {e}") from None


def load_agents(kit):
    agents = {}
    for f in sorted((kit / "agents").glob("*.md")):
        m = re.match(r"^---\n(.*?)\n---\n", f.read_text(encoding="utf-8-sig"), re.S)
        if not m:
            raise SystemExit(f"{f.name}: no frontmatter")
        try:
            agents[f.stem] = loads(m.group(1))
        except YamlError as e:
            raise SystemExit(f"{f.name}: {e}") from None
    return agents


def check_agents(agents):
    errs = []
    for name, a in agents.items():
        def bad(msg):
            errs.append(f"agent {name}: {msg}")
        if a.get("id") != name:
            bad(f"id '{a.get('id')}' does not match file name")
        if not SEMVER.match(str(a.get("version", ""))):
            bad("version must be x.y.z")
        if a.get("kind") not in KINDS:
            bad(f"kind must be one of {sorted(KINDS)}")
        if a.get("scope") not in SCOPES:
            bad(f"scope must be one of {sorted(SCOPES)}")
        if not a.get("description"):
            bad("description missing")
        tools = a.get("tools") or []
        for t in tools:
            if t not in TOOLS:
                bad(f"unknown tool '{t}'")
        res = a.get("resources") or {}
        c = a.get("contract") or {}
        for k in ("inputs", "outputs", "refuses"):
            if not c.get(k):
                bad(f"contract.{k} missing or empty")
        if a.get("trusted") is not None and (a.get("kind") != "checker" or not isinstance(a.get("trusted"), bool)):
            bad("trusted must be true or false and only checker agents may have it")
        if a.get("kind") == "checker":
            if not (res.get("files") or res.get("skills")):
                bad("checker needs a narrow resources list (files or skills)")
            if "edit" in tools and not (a.get("write_paths") or a.get("write_paths_project")):
                bad("checker with edit needs write_paths")
        wf = a.get("write_files")
        if wf is not None and (not isinstance(wf, list) or any(
                not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*", x) or ".." in x.split("/") for x in wf)):
            bad("write_files must be a list of project-relative file paths without wildcards")
        wp = a.get("write_patterns")
        if wp is not None and (not isinstance(wp, list) or any(
                not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.*-]+)*", x) or ".." in x.split("/") or "**" in x
                or "*" not in x or "*" in x.split("/")[0] for x in wp)):
            bad("write_patterns must be a list of project-relative paths, each with a '*' (but not in the first folder and not '**')")
    return errs


CLAUDE_TOOL = {"read": ["Read"], "search": ["Grep", "Glob"], "write": ["Write"], "edit": ["Edit"], "shell": ["Bash"],
               "delegate": ["Task"]}


def split_agent(text):
    m = re.match(r"(?s)^---\n(.*?)\n---\n(.*)$", text.replace("\r\n", "\n"))
    if not m:
        raise SystemExit("agent definition without frontmatter")
    return m.group(1), m.group(2)


def claude_agent(a, body):
    """The Claude Code subagent file for a definition (installed to .claude/agents/)."""
    tools = []
    for t in a.get("tools") or []:
        tools += [c for c in CLAUDE_TOOL[t] if c not in tools]
    return (f"---\nname: {a['id']}\ndescription: {a['description']}\ntools: {', '.join(tools)}\nmodel: inherit\n---\n" + body)


KIRO_SEARCH_TOOLS = ("grep_search", "file_search")  # read-only; file_search matches a path substring, not a glob


def kiro_agent(a, out_dir, kit, checkers=(), project=None, trusted=()):
    """Kiro V3 agent file (installed to .kiro/agents/). Written in the V3 format so kiro-cli does not rewrite it
    (spike, Wave 1.5; re-checked at S3: a V3 file without `kiroUpgrade` loads and stays unchanged)."""
    tools, rules = [], []

    def add(x):
        if x not in tools:
            tools.append(x)
    for t in a.get("tools") or []:
        if t == "read":
            add("read")
        elif t == "search":
            add("read")
            for s in KIRO_SEARCH_TOOLS:  # live check 2026-12-13 (kiro-cli v2): `grep`/`glob` are ignored, these load and run
                add(s)
        elif t in ("write", "edit"):
            add("write")
        elif t == "shell":
            add("shell")
        elif t == "delegate":
            add("use_subagent")
    res = a.get("resources") or {}
    resources = [f"file://{p}" for p in res.get("files") or []]
    resources += [f"skill://.kiro/skills/{s}/SKILL.md" for s in res.get("skills") or []]
    rel = os.path.relpath(kit / "agents" / f"{a['id']}.md", out_dir).replace("\\", "/")
    doc = {"name": a["id"], "description": a["description"], "prompt": f"file://{rel}", "tools": tools,
           "allowedTools": [t for t in tools if t == "read" or t in KIRO_SEARCH_TOOLS], "resources": resources}
    if "use_subagent" in tools:
        names = [c for c in checkers if c != a["id"]]
        tools += [f"subagent/{c}" for c in names]
        doc["toolsSettings"] = {"use_subagent": {"availableAgents": names, "trustedAgents": [c for c in names if c in trusted]}}
        rules += [{"capability": "subagent", "match": [c], "effect": "allow"} for c in names]
    paths = list(a.get("write_paths") or [])
    key = a.get("write_paths_project")
    if key:  # folders that belong to the project (S3b): the list is in sdlc-docs/knowledge/development/project.yaml
        extra = (project or {}).get(key)
        if not isinstance(extra, list) or not extra:
            raise SystemExit(f"agent {a['id']}: {PROJECT_FILE} needs a non-empty list '{key}'")
        odd = [x for x in extra if not isinstance(x, str) or x.strip("/ ") in ("", ".") or x.startswith("/") or ":" in x or ".." in x.split("/")]
        if odd:  # a folder like "." or "/" would make the checker agent writable everywhere
            raise SystemExit(f"agent {a['id']}: {PROJECT_FILE} '{key}' has entries that are not project-relative folders: {odd}")
        paths += extra
    allowed = [p.strip("/") + "/**" for p in paths] + list(a.get("write_files") or []) + list(a.get("write_patterns") or [])
    for p in allowed:
        rules.append({"capability": "fs_write", "match": ["./" + p], "effect": "allow"})
    rules.append({"capability": "fs_read", "match": ["./**"], "effect": "allow"})
    doc["permissions"] = {"rules": rules}
    if allowed:  # S4c: kiro-cli --no-interactive auto-approves writes only through fs_write.allowedPaths (the rules alone are
        # refused); writes outside the list are refused. In allowedPaths '*' also matches '/', so write_files are exact paths and write_patterns
        # (S4f, for numbered folders and files such as feature-*/plan.md) name the fixed part of the path.
        doc.setdefault("toolsSettings", {})["fs_write"] = {"allowedPaths": allowed}
    return json.dumps(doc, indent=2) + "\n"


def norm(b):
    return b.replace(b"\r\n", b"\n")


def fill_block(path, block):
    """The target file with the text between its ai-sdlc markers replaced by `block`; line endings of the file are kept."""
    raw = Path(path).read_bytes().decode("utf-8-sig")
    text = raw.replace("\r\n", "\n")
    m = BLOCK.search(text)
    if not m:
        raise SystemExit(f"{Path(path).name}: the markers are missing: add a line starting with <!-- ai-sdlc:begin and a line <!-- ai-sdlc:end --> where the framework block goes")
    text = text[:m.start(2)] + block.replace("\r\n", "\n").strip("\n") + "\n" + text[m.end(2):]
    return text.replace("\n", "\r\n") if "\r\n" in raw else text
def roster(kit, agents):
    """The Claude Code roster of installed subagents and skills, imported by CLAUDE.md."""
    out = ["# AI SDLC roster for Claude Code", "",
           "Generated by `python ai-sdlc/scripts/aisdlc.py init` from `ai-sdlc/agents/` and `ai-sdlc/skills/`. Do not edit by hand.", "",
           "## Subagents (`.claude/agents/`)"]
    out += [f"- `{n}` - {a['description']}" for n, a in agents.items()]
    out += ["", "## Skills (`.claude/skills/<name>/SKILL.md`, loaded when relevant)"]
    sk = Path(kit) / "skills"
    for d in sorted(p for p in sk.iterdir() if p.is_dir()) if sk.is_dir() else []:
        f = d / "SKILL.md"
        m = re.search(r"(?m)^description:\s*(.+)$", f.read_text(encoding="utf-8-sig")) if f.is_file() else None
        out.append(f"- `{d.name}` - {m.group(1).strip().strip(chr(34))}" if m else f"- `{d.name}`")
    out += ["", "## Running the pipeline in Claude Code", "",
            "\"Develop this feature\" is routed by `orchestrator-agent`: it finds the phase with `python ai-sdlc/scripts/pipeline.py status`, "
            "runs the next gate, dispatches the owning agent and stops at every human gate. In Claude Code, subagents may not be able to "
            "call other subagents, so the main session follows the `orchestrator-agent` instructions and dispatches the other agents itself. "
            "Bug fixing is an additional capability: follow the bug-fix route in `ai-sdlc/docs/orchestration.md`."]
    return "\n".join(out) + "\n"
def install_targets(kit, root):
    """Every installed file for this framework: {path relative to root: bytes}. Pure, so --check and --apply agree."""
    kit, root = Path(kit), Path(root)
    out = {}
    agents = load_agents(kit)
    errs = check_agents(agents)
    if errs:
        raise SystemExit("\n".join(errs))
    checkers = [n for n, a in agents.items() if a.get("kind") == "checker"]
    trusted = [n for n, a in agents.items() if a.get("trusted") is True]  # the orchestrator may call these without asking
    project = read_yaml(root / PROJECT_FILE) if (root / PROJECT_FILE).is_file() else {}
    for n, a in agents.items():
        _, body = split_agent((kit / "agents" / f"{n}.md").read_text(encoding="utf-8-sig"))
        out[f".claude/agents/{n}.md"] = claude_agent(a, body).encode("utf-8")
        out[f".kiro/agents/{n}.json"] = kiro_agent(a, root / ".kiro" / "agents", kit, checkers, project, trusted).encode("utf-8")
    for f in sorted((kit / "skills").rglob("*")) if (kit / "skills").is_dir() else []:
        if f.is_file() and "__pycache__" not in f.parts:
            rel = f.relative_to(kit / "skills").as_posix()
            out[f".claude/skills/{rel}"] = out[f".kiro/skills/{rel}"] = f.read_bytes()
    for sub, dest in (("hooks/kiro", ".kiro/hooks"), ("hooks/githooks", ".githooks"), ("hooks/copilot", ".github/hooks"), ("steering", ".kiro/steering/sdlc")):
        d = kit / sub
        for f in sorted(d.glob("*")) if d.is_dir() else []:
            if f.is_file():
                out[f"{dest}/{f.name}"] = norm(f.read_bytes()) if dest == ".githooks" else f.read_bytes()
    out[".claude/sdlc-roster.md"] = roster(kit, agents).encode("utf-8")
    blocks = kit / "steering" / "blocks"
    for f in sorted(blocks.glob("*.md")) if blocks.is_dir() else []:
        target = BLOCK_TARGETS.get(f.name)
        if target is None:
            raise SystemExit(f"steering/blocks/{f.name}: no target file is registered for it")
        if (root / target).is_file():
            out[target] = fill_block(root / target, f.read_text(encoding="utf-8-sig")).encode("utf-8")
    return out


NEW_PROJECT_YAML = ("# Project values the framework reads when it generates installed files (ai-sdlc/scripts/aisdlc.py init).\n"
                    "# tester_write_paths: folders the tester-agent may write to besides sdlc-docs/state/workflows.\n"
                    "tester_write_paths:\n  - src\n  - tests\n"
                    "\n# Discovery (needed by `discovery scan` and `migration check-config`; see ai-sdlc/docs/ARCHITECTURE.md). Uncomment and edit.\n"
                    "# discovery_roots: folders and files discovery reads (each must exist).\n"
                    "# discovery_roots:\n#   - src\n#   - tests\n#   - README.md\n"
                    "# discovery_exclude: folders discovery skips.\n"
                    "# discovery_exclude:\n#   - node_modules\n#   - dist\n"
                    "# validation_commands: commands the orchestrator may run (name, run as a list of words, no shell; optional cwd and timeout in seconds).\n"
                    "# The first word must be a common tool (mvn gradle npm npx node python pytest uv poetry pip pnpm yarn dotnet go cargo make ...);\n"
                    "# add others with `validation_executables: [name]`. `aisdlc.py project detect` proposes this whole file from your build files.\n"
                    "# Optional `count`: a regex with the named groups (?P<tests>..), (?P<failures>..) and (?P<skipped>..) that matches the tool's\n"
                    "# summary line; without all three groups no test totals are recorded.\n"
                    "# validation_commands:\n"
                    "#   - name: unit-tests\n#     run: [\"python\", \"-m\", \"unittest\"]\n#     timeout: 600\n"
                    "#   - name: frontend-tests\n#     cwd: frontend\n#     run: [\"npm\", \"test\"]\n")
NEW_AGENTS_MD = ("# AGENTS.md\n\nProject facts for any coding agent: what this repo is, how to run it, coding conventions.\n\n"
                 "<!-- ai-sdlc:begin (generated by `python ai-sdlc/scripts/aisdlc.py init` from ai-sdlc/steering/blocks/agents-md.md; do not edit by hand) -->\n"
                 "<!-- ai-sdlc:end -->\n")
ADR_INDEX_FILE = "sdlc-docs/knowledge/architecture/decisions/_index.md"
PUSHSCAN_ALLOW_FILE = ".pushscan-allow"
# R-9: the framework's own fixtures hold deliberate FAKE secrets, so the first push of any copy of ai-sdlc/ is blocked without these lines.
NEW_PUSHSCAN_ALLOW = ("# Paths that python ai-sdlc/scripts/pipeline.py push ignores. One glob per line; ** and * match any characters.\n"
                      "# Only for files that contain deliberate FAKE secrets. Never list a path to hide a real one.\n\n"
                      "# Framework files (copied with ai-sdlc/): the memory pipeline tests and audit notes use sample secrets to prove the filter rejects them,\n"
                      "# and two framework tests use canary strings. Written by `aisdlc.py init --new`; check the list before you commit it.\n"
                      "ai-sdlc/tools/memory_pipeline/test/*\n"
                      "ai-sdlc/docs/evidence/memory/memory-audit-report.md\n"
                      "ai-sdlc/docs/evidence/memory/memory-audit-resolution.md\n"
                      "ai-sdlc/scripts/tests/test_trace.py\n"
                      "ai-sdlc/scripts/tests/test_candidates.py\n")


def init_new(kit, root):
    """init --new: create the starting files of a new project. A file that already exists is never touched. Returns (created, skipped)."""
    files = {PROJECT_FILE: NEW_PROJECT_YAML, "AGENTS.md": NEW_AGENTS_MD, PUSHSCAN_ALLOW_FILE: NEW_PUSHSCAN_ALLOW,
             ADR_INDEX_FILE: (Path(kit) / "templates" / "adr-index-template.md").read_text(encoding="utf-8-sig").replace("\r\n", "\n")}
    created, skipped = [], []
    for rel, text in files.items():
        p = Path(root) / rel
        if p.exists():
            skipped.append(rel)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        created.append(rel)
    return created, skipped


def cmd_init(args, kit):
    """Install the framework into .kiro/, .claude/, .githooks/ and .github/hooks/. --check reports drift and writes nothing.
    --new first creates the starting files of a new project (never overwriting)."""
    root = Path(args.root).resolve()
    if getattr(args, "new", False):
        if args.check:
            print("init --new cannot be combined with --check")
            return 2
        created, skipped = init_new(kit, root)
        print("init --new: created " + (", ".join(created) or "nothing") + ("; kept existing " + ", ".join(skipped) if skipped else ""))
    want = install_targets(kit, root)
    managed = (".claude/agents", ".kiro/agents")
    drift = []
    for rel, data in want.items():
        p = root / rel
        if not p.is_file():
            drift.append(f"missing {rel}")
        elif (p.read_bytes() != data) if rel.startswith(".githooks/") else (norm(p.read_bytes()) != norm(data)):
            drift.append(f"differs {rel}")  # shell hooks must be byte-equal (LF only, .gitattributes eol=lf)
    for d in managed:  # an installed agent file without a definition
        folder = root / d
        have = {f"{d}/{f.name}" for f in folder.glob("*") if f.is_file() and f.suffix in (".md", ".json")} if folder.is_dir() else set()
        drift += [f"orphan {rel}" for rel in sorted(have - set(want))]
    if args.check:
        print("\n".join(drift) if drift else f"INIT OK ({len(want)} installed files equal their source)")
        return 1 if drift else 0
    changed = 0
    for rel, data in want.items():
        p = root / rel
        if not p.is_file() or (p.read_bytes() != data if rel.startswith(".githooks/") else norm(p.read_bytes()) != norm(data)):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            changed += 1
    orphans = [d for d in drift if d.startswith("orphan ")]
    print(f"init: {len(want)} installed files, {changed} written" + (f"; not removed: {orphans}" if orphans else ""))
    return 0


def load_workflows(kit):
    return {f.stem: read_yaml(f) for f in sorted((kit / "workflows").glob("*.yaml"))}


def check_workflows(wfs, agents):
    errs = []
    for name, w in wfs.items():
        def bad(msg):
            errs.append(f"workflow {name}: {msg}")
        if w.get("id") != name:
            bad("id does not match file name")
        if not SEMVER.match(str(w.get("version", ""))):
            bad("version must be x.y.z")
        if w.get("status") not in ("active", "draft"):
            bad("status must be active or draft")
        seen = set()
        stages = w.get("stages") or []
        if not stages:
            bad("no stages")
        for s in stages:
            sid = s.get("id")
            def sbad(msg):
                bad(f"stage {sid}: {msg}")
            if not sid or sid in seen:
                sbad("missing or duplicate id")
            seen.add(sid)
            mk, ck = s.get("maker"), s.get("checker")
            if mk not in agents:
                sbad(f"unknown maker '{mk}'")
            if ck is not None and ck not in agents:
                sbad(f"unknown checker '{ck}'")
            if ck is not None and ck == mk:
                sbad("maker and checker are the same agent")
            if ck is not None and ck in agents and agents[ck].get("kind") != "checker":
                sbad(f"checker '{ck}' is not a checker agent")
            if ck is None and mk in agents and agents[mk].get("kind") in ("maker", "orchestrator") \
                    and not s.get("approval"):
                sbad("a maker stage with no checker needs a human approval")
            if not isinstance(s.get("approval"), bool):
                sbad("approval must be true or false")
            if not s.get("gate"):
                sbad("gate missing")
            if not s.get("outputs"):
                sbad("outputs missing")
            if w.get("status") == "active":
                if not s.get("phase"):
                    sbad("phase missing")
                for o in s.get("outputs") or []:
                    if not isinstance(o, dict) or not o.get("id"):
                        sbad("an output must be a map with an id")
                        continue
                    k = o.get("kind")
                    if k not in OUT_KINDS:
                        sbad(f"output {o.get('id')}: kind must be one of {sorted(OUT_KINDS)}")
                    elif k == "file" and not o.get("file"):
                        sbad(f"output {o['id']}: kind file needs file")
                    elif k == "section" and not o.get("in"):
                        sbad(f"output {o['id']}: kind section needs in")
    return errs


def check_history(kit, wfs):
    """Every active workflow version is recorded in workflows/history/ and the copy has the same stages."""
    errs = []
    hist = kit / "workflows" / "history"
    for f in sorted(hist.glob("*.yaml")) if hist.is_dir() else []:
        w = read_yaml(f)
        if f.stem != f"{w.get('id')}-{w.get('version')}":
            errs.append(f"history {f.name}: file name must be <id>-<version>.yaml")
    for name, w in wfs.items():
        if w.get("status") != "active":
            continue
        copy_ = hist / f"{name}-{w.get('version')}.yaml"
        if not copy_.is_file():
            errs.append(f"workflow {name}: version {w.get('version')} is not recorded; run workflows --record")
            continue
        a = [(s.get("id"), s.get("phase")) for s in w.get("stages") or []]
        b = [(s.get("id"), s.get("phase")) for s in read_yaml(copy_).get("stages") or []]
        if a != b:
            errs.append(f"workflow {name}: stages differ from the recorded copy of version {w.get('version')}; bump the version")
    return errs
STAGE_REQUIRED = ["README.md", "common/process-overview.md", "common/state-and-audit.md", "common/approval-gates.md",
                  "common/question-format.md", "common/content-validation.md", "common/depth-levels.md",
                  "common/tooling-and-integrations.md", "common/custom-code-indexing.md", "planning/workspace-detection.md",
                  "planning/requirements-analysis.md", "planning/user-stories.md", "planning/workflow-planning.md",
                  "design/solution-design.md", "design/technical-design.md", "development/code-generation.md",
                  "testing/build-and-test.md", "discovery/ledger-format.md", "discovery/repository-discovery.md", "discovery/code-analysis.md",
                  "discovery/architecture-runtime.md", "discovery/build-test-deploy.md", "discovery/debt-risk.md", "discovery/validation.md",
                  "discovery/baseline-approval.md", "migration/assessment.md", "migration/poc.md", "migration/transformation.md",
                  "migration/validation.md", "migration/cutover.md", "migration/rollback.md", "migration/targets/java-21.md",
                  "migration/targets/spring-boot-4.md", "migration/targets/react.md"]
TEMPLATE_LEFTOVERS = re.compile(r"#\[\[file:|^inclusion:|sdlc-state\.md|sdlc-docs/(requirements|design|implementation|testing|deployment|maintenance)/", re.M)
MD_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")

def check_stages(kit, wfs):
    """ai-sdlc/stages/ (KADR-001): required guides, no template leftovers, links resolve, workflow guides and criteria."""
    errs = []
    root = kit / "stages"
    if not root.is_dir():
        return ["stages/: folder missing"]
    for rel in STAGE_REQUIRED:
        if not (root / rel).is_file():
            errs.append(f"stages/{rel}: missing")
    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8-sig")
        for m in TEMPLATE_LEFTOVERS.finditer(text):
            errs.append(f"stages/{rel}: template construct left over: {m.group(0).strip()!r}")
        for m in MD_LINK.finditer(text):
            t = m.group(1)
            if "://" not in t and not t.startswith(("mailto:", "/")) and not (f.parent / t).exists():
                errs.append(f"stages/{rel}: broken link {t}")
    for name, w in wfs.items():
        for s in w.get("stages") or []:
            where = f"workflow {name}: stage {s.get('id')}"
            fnd = s.get("findings")  # loop 2 A1: files the gate card reads for review rows
            if fnd is not None and (not isinstance(fnd, list) or not all(isinstance(x, str) and x for x in fnd)):
                errs.append(f"{where}: findings must be a list of folder-relative paths or adr")
            for x in fnd if isinstance(fnd, list) else []:
                if x != "adr" and ("\\" in str(x) or ":" in str(x) or str(x).startswith("/") or ".." in str(x).split("/")):
                    errs.append(f"{where}: findings path {x} must be relative, inside the workflow folder")
            g = s.get("guides")
            if g is not None and (not isinstance(g, list) or not all(isinstance(x, str) for x in g)):
                errs.append(f"{where}: guides must be a list of paths")
                g = []
            for x in g or []:
                p = (root / x)
                if "\\" in x or ":" in x or x.startswith("/") or ".." in x.split("/") or not p.is_file():
                    errs.append(f"{where}: guide {x} not found under stages/")
            c = s.get("conditional")
            if c is not None and not isinstance(c, bool):
                errs.append(f"{where}: conditional must be true or false")
            if c is True and not str(s.get("criteria") or "").strip():
                errs.append(f"{where}: a conditional stage needs criteria")
            if s.get("criteria") and c is not True:
                errs.append(f"{where}: criteria without conditional: true")
    return errs

def cmd_stages(args, kit):
    errs = check_stages(kit, load_workflows(kit))
    print("\n".join(errs) if errs else "STAGES OK")
    return 1 if errs else 0

def cmd_workflows(args, kit):
    agents = load_agents(kit)
    wfs = load_workflows(kit)
    if args.record:
        hist = kit / "workflows" / "history"
        hist.mkdir(exist_ok=True)
        n = 0
        for name, w in wfs.items():
            if w.get("status") == "active" and not (hist / f"{name}-{w.get('version')}.yaml").is_file():
                (hist / f"{name}-{w.get('version')}.yaml").write_text(
                    (kit / "workflows" / f"{name}.yaml").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
                n += 1
        print(f"recorded {n} workflow versions")
        return 0
    errs = check_workflows(wfs, agents) + check_history(kit, wfs) + check_stages(kit, wfs)
    print("\n".join(errs) if errs else "WORKFLOWS OK")
    return 1 if errs else 0
def _git_head(root):
    import subprocess
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None
def _trace_summary(root, folder, s):
    """G: append one `## Trace summary` block to metrics.md when the workflow turns done (caller holds the lock). Never raises;
    nothing is written when tracing is off, there is no trace.log, or the block is already there."""
    try:
        base = tr.state_dir(root)
        tr.fold_allow(base, folder.name, s)  # the allowed calls since the last fold (the approval wait)
        text = tr.trace_summary(base, folder.name)
        path = folder / "metrics.md"
        old = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
        if not text or f"## Trace summary ({folder.name})" in old:
            return
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            if not old:
                fh.write(st.METRICS_HEADER)
            elif not old.endswith("\n\n"):
                fh.write("\n" if old.endswith("\n") else "\n\n")
            fh.write(text)
    except Exception:
        pass
def _rework_cap(kit, workflow, stage):
    """KADR-007: the rework cap for a target stage. A stages: entry for (workflow, stage) wins, then defaults.max_rework,
    then 2 when the file or the key is missing or not an integer >= 0 (`policy --validate` reports that)."""
    try:
        pol = read_yaml(kit / "config" / "policies.yaml") or {}  # read_yaml exits on a missing or unreadable file
    except (SystemExit, OSError, ValueError):
        pol = {}
    def ok(v):
        return isinstance(v, int) and not isinstance(v, bool) and v >= 0
    for o in pol.get("stages") or []:
        if isinstance(o, dict) and o.get("workflow") == workflow and o.get("stage") == stage and ok(o.get("max_rework")):
            return o["max_rework"]
    v = (pol.get("defaults") or {}).get("max_rework") if isinstance(pol, dict) else None
    return v if ok(v) else st.DEFAULT_MAX_REWORK


def _touch_checkpoint(folder, defn, cmd, at):
    """F1-3 (loop 2): caller holds the workflow lock. An auto checkpoint records audit and metrics writes."""
    try:
        s = st.touch_checkpoint(st.load(folder), cmd, at)
        if s is not None:
            st.write(folder, s, defn)
    except (st.StateError, OSError) as e:  # the entry is already appended; the checkpoint is a convenience
        print(f"WARNING: {cmd} entry written, checkpoint not refreshed ({e})")


def _metrics_warning(folder, s, cmd, stage):
    """F3-19, F5-6: a warning (never a failure) when `metrics.md` has no `## <stage>` block. The gate order is audit, card,
    card-review, human choice, approve, audit, metrics, so the block follows `approve` and `approve` never warns.
    `stage-done` warns for a stage without a human gate (no approve follows it). `stage-start` warns about the stage
    immediately before the one started, when that stage is `done` (not `skipped`). `check` warns for a `done` stage once
    the workflow is `done` (the last stage has no next `stage-start`). Returns the text, or None."""
    stages = [x for x in s.get("stages", []) if isinstance(x, dict)]
    if cmd == "stage-start":  # `stage` is the stage that was started; look at the one before it
        i = next((n for n, x in enumerate(stages) if x.get("id") == stage), None)
        if not i:
            return None
        stage = stages[i - 1].get("id")
    sd = next((x for x in stages if x.get("id") == stage), None)
    if sd is None or cmd == "approve":
        return None
    if cmd == "stage-done" and (sd.get("approval") or {}).get("state") != "not_required":
        return None
    if cmd in ("stage-start", "check") and sd.get("status") != "done":
        return None
    if cmd == "check" and s.get("status") != "done":
        return None
    try:
        lines = (Path(folder) / "metrics.md").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        lines = []
    if any(ln.strip() == f"## {stage}" for ln in lines):
        return None
    wid = Path(folder).name
    if cmd == "stage-done":  # F6-4: no approval gate, so no card and no card-review for this stage
        return (f"WARNING: no metrics block for stage {stage} in {wid}/metrics.md. This stage has no approval gate "
                f"(no card, no card-review): run `python ai-sdlc/scripts/aisdlc.py state metrics {wid} --stage {stage}`.")
    return (f"WARNING: no metrics block for stage {stage} in {wid}/metrics.md. Run "
            f"`python ai-sdlc/scripts/aisdlc.py state metrics {wid} --stage {stage}` "
            f"(gate order: audit, card, card-review, human choice, approve, audit, metrics).")


def _audit_warning(folder, stage):
    """F5-16: a warning (never a failure) at `approve` when `audit.md` has no `## <stage>` entry (exact stage id)."""
    try:
        lines = (Path(folder) / "audit.md").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        lines = []
    if any(ln.strip() == f"## {stage}" for ln in lines):
        return None
    wid = Path(folder).name
    return (f"WARNING: no audit entry for stage {stage} in {wid}/audit.md. Run "
            f"`python ai-sdlc/scripts/aisdlc.py state audit {wid} --stage {stage} ...` before the approve "
            f"(the entry heading is the stage id).")


def _spec_status_warning(folder, stage):
    """F6-1: a warning (never a failure) after the approve of `requirements` or `plan` when the Status row of spec.md or
    plan.md is not yet an approved value; `state check` fails on it until a human sets it. Returns the text, or None."""
    spec = {"requirements": ("spec.md", st.SPEC_WORDS, st.SPEC_OK), "plan": ("plan.md", ("In Progress", "Approved", "Done", "Draft", "In Review"), st.PLAN_OK)}
    if stage not in spec:
        return None
    name, words, ok = spec[stage]
    cell = st._status_cell(Path(folder) / name)
    w = st._word(cell, words)
    if w in ok:
        return None
    return (f"WARNING: {stage} is approved but {name} Status is {w!r}. `state check` fails until the human sets it "
            f"(Status Approved and the sign-off row in {name}); the agent that made the file never sets it itself.")


def _not_ready_check(args, kit, root, adr_dir, folder, s):
    """F6-5: `approve` is refused when a fresh gate card for the stage says NOT READY FOR APPROVAL, unless the owner's reason
    is given with `--accept-not-ready` (at least 15 characters; it is written to audit.md). The card is built in memory
    (dry run, nothing written). A card that cannot be built does not block the approve. F7-5: a card that says NOT CHECKED
    (no review table found) does not block either; the third value is its warning text. Returns (refusal text, accepted
    Result line, warning text); at most one of them is set."""
    one = copy.copy(args)
    one.dry_run = True
    one.stage = args.stage or s.get("current_stage")
    try:
        text = cd.card(one, kit, root, adr_dir, folder, s)
    except Exception:  # noqa: BLE001
        return None, None, None
    lines = text.splitlines()
    line = next((x for x in lines if x.startswith("Result: NOT READY")), None)
    if line is None:
        unchecked = next((x for x in lines if x.startswith("Result: NOT CHECKED")), None)
        if unchecked is None:
            return None, None, None
        return None, None, (f"WARNING: the gate card of stage {one.stage} says {unchecked[len('Result: '):]}; the approve is recorded "
                            f"on the owner's word, nothing was counted from review rows.")
    if len((args.accept_not_ready or "").strip()) >= 15:
        return None, line, None
    return (f"the gate card of stage {one.stage} says NOT READY ({line[len('Result: '):]}). Fix the cause and run the card again, "
            f"or approve with --accept-not-ready \"<the owner's reason, at least 15 characters>\" (written to audit.md)."), None, None


def _memory_warning(root, s, run=None):
    """PLAN 3b: a warning (never a failure) at `check` of a `done` workflow when the memory store differs from the sources
    (`cli.mjs stale` exits 3). Silent when the workflow is not done, when node, the tool or the extracted store is missing,
    or when the call fails or takes over 30 s. `run` is injectable for tests. Returns the text, or None."""
    if s.get("status") != "done":
        return None
    base = Path(root)
    tool = base / "ai-sdlc" / "tools" / "memory_pipeline" / "src" / "cli.mjs"
    if not tool.is_file() or not (base / "sdlc-docs" / "memory" / "memory_store.extracted.json").is_file():
        return None
    import subprocess
    run = run or subprocess.run
    try:
        r = run(["node", str(tool), "stale"], cwd=str(base), capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 3:
        return None
    first = (r.stdout or "").strip().splitlines()[:1]
    return ("WARNING: the memory store differs from the sources (" + (first[0] if first else "stale exit 3") + "). "
            "If this is the right branch, run `node ai-sdlc/tools/memory_pipeline/src/cli.mjs sync`. If it lists records as "
            "'source section gone' that belong to a migration, read step 6 of `stages/migration/cutover.md` before syncing.")


def cmd_state(args, kit):
    root = Path(args.root)
    wdir = root / "sdlc-docs" / "state" / "workflows"
    adr_dir = root / "sdlc-docs" / "knowledge" / "architecture" / "decisions"
    c = args.command
    try:
        if c == "schema":
            doc = st.schema_doc()
            if args.write:
                p = kit / "schemas" / "state.schema.json"
                p.parent.mkdir(exist_ok=True)
                p.write_text(doc, encoding="utf-8", newline="\n")
                print(f"wrote {p}")
            else:
                print(doc, end="")
            return 0
        if c == "init":
            usage = "usage: state init <type> <number> --slug <slug> --title <title>  (for example: state init feature 1 --slug sla --title \"SLA tracking\")"
            if len(args.items) != 2 or not args.items[1].isdigit():
                raise st.StateError(usage)
            typ, num = args.items[0], int(args.items[1])
            s, defn = st.new_state(kit, typ, num, args.slug, args.title, args.at)
            if args.dry_run:
                print(json.dumps(s, indent=2))
                return 0
            folder = wdir / s["id"]
            if folder.exists():
                raise st.StateError(f"{s['id']} already exists (numbers are never reused)")
            bad = st.validate(s, defn, s["id"])
            if bad:
                raise st.StateError("; ".join(bad[:3]))
            folder.mkdir(parents=True)
            try:
                with st.Lock(folder):
                    st.write(folder, s, defn)
            except BaseException:
                shutil.rmtree(folder, ignore_errors=True)  # no half-made workflow folder
                raise
            print(f"created {folder}")
            return 0
        if not args.items:
            if c != "check":
                raise st.StateError(f"{c} needs a workflow id, for example feature-001")
            ids = sorted(p.name for p in wdir.iterdir() if (p / "state.json").exists()) if wdir.exists() else []
            if not ids:
                print("state check: no workflows found")
                return 0
            code = 0
            for i in ids:
                one = copy.copy(args)
                one.items = [i]
                code = max(code, cmd_state(one, kit))
            return code
        wid = args.items[0]
        folder = wdir / wid
        s = st.load(folder)
        defn = st.definition(kit, s["workflow"]["id"], s["workflow"]["version"])
        if c == "card":  # gate card (GATE-CARD-DESIGN.md): reads state, writes only under gates/
            text = cd.card(args, kit, root, adr_dir, folder, s)
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")  # F2-10: a diff with non-ASCII text must not crash the console codec
            print(text, end="")
            return 0
        if c == "card-review":
            print(cd.review_done(args, kit, root, adr_dir, folder, s))
            return 0
        if c == "task":  # A2: set the Status cell of one plan task; nothing else in plan.md changes
            if not args.task or not args.status:
                raise st.StateError("task needs --task <id> and --status Todo|Doing|Built")
            with st.Lock(folder):
                old, new = st.set_task_status(folder / "plan.md", args.task, args.status)
            print(f"task {args.task}: {old} -> {new} ({wid})")
            return 0
        if c == "check":
            errs = st.validate(s, defn, folder.name) + st.consistency(s, folder, adr_dir) + st.hash_findings(s, root)
            print("\n".join(errs) if errs else f"STATE OK ({wid})")
            mw = _memory_warning(root, s)  # memory store against the sources, once the workflow is done
            if mw:
                print(mw)
            for x in s.get("stages", []):  # F5-6: the last stage has no next stage-start, so `check` reports a missing block once the workflow is done
                w = _metrics_warning(folder, s, "check", x.get("id")) if isinstance(x, dict) else None
                if w:
                    print(w)
            return 1 if errs else 0
        if args.dry_run and c in ("audit", "render"):
            print(f"{c} dry run: nothing written ({wid})")
            return 0
        if c == "audit":
            text = args.user_input
            if args.user_input_file:  # safer than a shell argument for verbatim text: "-" reads stdin
                text = sys.stdin.read() if args.user_input_file == "-" else Path(args.user_input_file).read_text(encoding="utf-8-sig")
            if not text or not args.response:
                raise st.StateError("audit needs --user-input or --user-input-file, and --response (write \"(none)\" where there was no user input)")
            entry = st.audit_entry(args.stage, text, args.response, args.context, args.at)
            with st.Lock(folder), open(folder / "audit.md", "a", encoding="utf-8", newline="\n") as fh:
                fh.write(entry)
                _touch_checkpoint(folder, defn, "audit", args.at)
            print(f"audit entry appended ({wid})")
            return 0
        if c == "metrics":  # ST-6: append one block to metrics.md; unset values are written "unavailable"
            if not args.stage:
                raise st.StateError("metrics needs --stage")
            if (st._stage(s, args.stage) or {}).get("status") == "pending":  # F8-11: a stage that never started has no metrics
                raise st.StateError(f"stage {args.stage} has not started (status pending); run state stage-start first")
            vals = {"tokens_in": args.tokens_in, "tokens_out": args.tokens_out, "files_searched": args.files_searched,
                    "files_opened": args.files_opened, "files_changed": args.files_changed,
                    "index_status": args.index_status, "verify": args.verify}
            credits = st.credits_from_usage_log(folder.parent.parent.parent / "usage-log.md", wid, args.stage)  # sdlc-docs/usage-log.md
            path = folder / "metrics.md"

            def same_attempt(entry):  # F10-7: the latest block of this stage records the same attempt; refuse unless --replace
                old = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
                d = st.metrics_duplicate(old, args.stage, entry)
                if d and not args.replace:
                    what = "; ".join((x or "unavailable")[2:] for x in (d[2][0], d[2][2]))
                    raise st.StateError(f"metrics for stage {args.stage} are already recorded for this attempt ({what}) in {wid}/metrics.md; "
                                        "nothing written. To correct the values, run the same command with --replace")
                return old, d
            if args.dry_run:
                same_attempt(st.metrics_entry(s, args.stage, vals, args.at, credits))  # validates, writes nothing
                print(f"metrics dry run: nothing written ({wid})")
                return 0
            with st.Lock(folder):
                entry = st.metrics_entry(st.load(folder), args.stage, vals, args.at, credits)  # reload under the lock
                old, dup = same_attempt(entry)
                if dup:  # --replace: the latest block of this attempt is rewritten in place
                    with open(path, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(old[:dup[0]] + entry[1:] + ("\n" if dup[1] < len(old) else "") + old[dup[1]:])
                else:
                    with open(path, "a", encoding="utf-8", newline="\n") as fh:
                        if path.stat().st_size == 0:
                            fh.write(st.METRICS_HEADER)
                        fh.write(entry)
                _touch_checkpoint(folder, defn, "metrics", args.at)
            print(f"metrics entry {'replaced' if dup else 'appended'} ({wid})")
            return 0
        if c == "credits":  # F4-11: append a numbered "Credits (final, run N)" block to metrics.md from a fresh usage-log
            log = folder.parent.parent.parent / "usage-log.md"  # sdlc-docs/usage-log.md
            path = folder / "metrics.md"
            if args.dry_run:
                text, warn = st.credits_final_entry(s, log, 1, args.at)
                print(f"credits dry run: nothing written ({wid})")
                return 0
            with st.Lock(folder):
                s = st.load(folder)  # reload under the lock
                old = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
                n = len(re.findall(r"^## Credits \(final, run [0-9]+\)$", old, re.M)) + 1
                text, warn = st.credits_final_entry(s, log, n, args.at)
                with open(path, "a", encoding="utf-8", newline="\n") as fh:
                    if not old:
                        fh.write(st.METRICS_HEADER)
                    fh.write(text)
                _touch_checkpoint(folder, defn, "metrics", args.at)
            if warn:
                print(warn)
            print(f"credits block {n} appended ({wid})")
            return 0
        if c == "resume":
            print(st.resume_text(s, _rework_cap(kit, s["workflow"]["id"], s["current_stage"]) if s.get("current_stage") else None))
            return 0
        if c == "render":
            (folder / "state.md").write_text(st.render_md(s), encoding="utf-8", newline="\n")
            return 0
        was_done, head = s["status"] == "done", None  # G: for the trace events and the trace summary
        with (contextlib.nullcontext() if args.dry_run else st.Lock(folder)):
            if c == "migrate-workflow":
                before = {x["id"] for x in s["stages"]}
                s, defn = st.migrate_workflow(s, kit, args.at)
                for hint in st.migration_hints(s, before):
                    print(hint)
            elif c == "set-plan":
                units = None if args.units is None else [x.strip() for x in args.units.split(",") if x.strip()]
                s = st.set_plan(s, args.project_type, args.depth, units, args.at)
            elif c == "import":
                s = json.loads(Path(args.file).read_text(encoding="utf-8"))
            else:
                approved_stage = s["current_stage"]
                accepted_card = None
                unchecked_warning = None
                if c == "approve" and not args.dry_run:  # F6-5: a NOT READY gate card is refused unless the owner's reason is given
                    refusal, accepted_card, unchecked_warning = _not_ready_check(args, kit, root, adr_dir, folder, s)
                    if refusal:
                        raise st.StateError(refusal)
                accepted_open = None
                if c == "approve" and not args.dry_run:  # F11-17: tasks of the stage must be Built before the approve (Verified is set by it)
                    left = st.open_tasks(folder / "plan.md", args.stage or approved_stage)
                    if left:
                        if len((args.accept_open_tasks or "").strip()) < 15:
                            raise st.StateError(
                                f"tasks of stage {args.stage or approved_stage} are not Built: {', '.join(left)}. A task set Built after the approve is never "
                                f"Verified. Set them with `state task {wid} --task <id> --status Built` and approve again, or approve with "
                                f"--accept-open-tasks \"<the owner's reason, at least 15 characters>\" (written to audit.md).")
                        accepted_open = ", ".join(left)
                head = args.commit or (None if c == "delivery" else _git_head(root))
                s = st.apply(s, defn, c, at=args.at, stage=args.stage, by=args.by, note=args.note, step=args.step,
                             commit=head,
                             to=args.to,
                             delivery={"commit": args.commit, "branch": args.branch, "base": args.base,
                                       "pr_status": args.pr_status, "pr_url": args.pr_url},
                             cap=(_rework_cap(kit, s["workflow"]["id"], args.to if c == "rework" else "requirements")
                                  if c in ("rework", "spec-change") else None),
                             override=args.override,
                             spec={"version": args.version, "reason": args.reason, "requested_by": args.requested_by})

            if args.dry_run:
                bad = st.validate(s, defn, folder.name)
                if bad:
                    raise st.StateError("dry run: the result would be invalid: " + "; ".join(bad[:3]))
            else:
                st.write(folder, s, defn)
                if c in ("stage-done", "stage-start"):
                    warn = _metrics_warning(folder, s, c, args.stage or (approved_stage if c == "stage-done" else s["current_stage"]))
                    if warn:
                        print(warn)
                    tr.fold_allow(tr.state_dir(root), folder.name, s)  # G: count the allowed tool calls of the window (never raises)
                if c in tr.STAGE_CMDS:  # G item 3 (and the commit of item 5): stage event with gate card hash and approval time
                    tr.record_stage(tr.state_dir(root), folder.name, args.stage or (s["current_stage"] if c == "stage-start" else approved_stage),
                                    c, args.at, s, head)
                if c == "delivery":  # G item 5: commit, branch, base and PR status of the delivery record
                    tr.record_delivery(tr.state_dir(root), folder.name, s)
                if s["status"] == "done" and not was_done:  # G: trace summary, once, when the workflow turns done
                    _trace_summary(root, folder, s)
                if c == "approve":  # F5-16: the audit entry of the stage comes before the approve
                    warn = _audit_warning(folder, args.stage or approved_stage)
                    if warn:
                        print(warn)
                if c == "approve" and accepted_card:  # F6-5: the accepted NOT READY card is written to audit.md at once
                    appr = args.stage or approved_stage
                    entry = st.audit_entry(appr, args.accept_not_ready.strip(),
                                           f"approve recorded although the gate card said NOT READY (accepted by {args.by or 'the owner'})",
                                           accepted_card, args.at)
                    with open(folder / "audit.md", "a", encoding="utf-8", newline="\n") as fh:
                        fh.write(entry)
                    print(f"WARNING: approved with a NOT READY gate card; the reason is in {wid}/audit.md ({accepted_card})")
                if c == "approve" and accepted_open:  # F11-17: the accepted open tasks are written to audit.md at once
                    appr = args.stage or approved_stage
                    entry = st.audit_entry(appr, args.accept_open_tasks.strip(),
                                           f"approve recorded although tasks were not Built (accepted by {args.by or 'the owner'})",
                                           accepted_open, args.at)
                    with open(folder / "audit.md", "a", encoding="utf-8", newline="\n") as fh:
                        fh.write(entry)
                    print(f"WARNING: approved with tasks not Built ({accepted_open}); the reason is in {wid}/audit.md; they stay unverified")
                if c == "approve" and unchecked_warning:  # F7-5: a NOT CHECKED card is a warning, not a refusal
                    print(unchecked_warning)
                if c == "spec-change":  # F7-3: the command writes its own audit entry (after the state write, never on a dry run)
                    sc = s["spec_changes"][-1]
                    entry = st.audit_entry("spec-change", sc["reason"],
                                           f"spec change to version {sc['version']} recorded; stage requirements reopened (cycle {sc['cycle']})",
                                           f"requested by {sc['by']}; from stage {sc['from_stage']}", sc["at"])
                    with open(folder / "audit.md", "a", encoding="utf-8", newline="\n") as fh:
                        fh.write(entry)
                if c == "approve":  # F6-1: the approve of requirements does not set the spec Status; say so
                    sw = _spec_status_warning(folder, args.stage or approved_stage)
                    if sw:
                        print(sw)
                if c == "approve":  # A2: the owner's approval is the verification of that stage's built tasks
                    appr = args.stage or approved_stage
                    try:
                        done_ids, open_ids = st.verify_tasks(folder / "plan.md", appr)
                    except (st.StateError, OSError) as e:  # the approval is recorded; say so, do not report a failed approve
                        print(f"WARNING: the approval is recorded, but the plan tasks of {appr} were not marked "
                              f"Verified ({e}). Tell the owner; `state check` stays red until the Status cells are fixed.")
                        done_ids, open_ids = [], []
                    if done_ids:
                        print(f"tasks Verified by this approval: {', '.join(done_ids)}")
                    if open_ids:
                        print(f"tasks of {appr} not Built, left as they are: {', '.join(open_ids)}. `state check` fails while a task of "
                              f"a done stage is not Built or Verified: set it with `state task {wid} --task <id> --status Built` "
                              f"(it stays Built; only an approve sets Verified).")
        if c in ("rework", "spec-change"):
            tgt = args.to if c == "rework" else "requirements"
            n = next(x["rework_cycles"] for x in s["stages"] if x["id"] == tgt)
            print(f"cycle {n} of {_rework_cap(kit, s['workflow']['id'], tgt)} for stage {tgt}")
        print(f"{c} {'dry run ok, nothing written' if args.dry_run else 'ok'} ({wid}: {s['status']}, current stage {s['current_stage']})")
        return 0
    except (st.StateError, IndexError, ValueError, OSError, KeyError, TypeError) as e:
        print(f"state {c}: {e!r}" if isinstance(e, (KeyError, TypeError)) else f"state {c}: {e}")
        return 1
def cmd_discovery(args, kit):
    """Brownfield discovery (KADR-002): ledger check, status, scan, approve, baseline, impact, run-commands."""
    root = Path(args.root).resolve()
    c = args.command
    try:
        if c == "check":
            errs = dc.check(root, args.strict)
            print("\n".join(errs) if errs else "DISCOVERY OK")
            return 1 if errs else 0
        if c == "status":
            r = dc.status_report(root)
            if args.json:
                print(json.dumps(r, indent=2))
            else:
                print(f"facts: {r['facts']}; " + ", ".join(f"{k} {v}" for k, v in r["counts"].items()))
                for g in r["gaps"]:
                    print(f"gap {g['id']}: {g['reason']}: {g['claim'][:100]}" + (f" ({g['note']})" if g["note"] else ""))
                for e in r["ledger_errors"][:5]:
                    print("ledger error:", e)
            return 1 if r["ledger_errors"] else 0
        if c == "scan":
            rep = {}
            if args.since:
                print("scan: note: --since is ignored (scan reads the files at HEAD); use `discovery impact --since` for the files changed since a commit")  # F8-2 (G1)
            n, old = dc.scan_into_ledger(root, args.refresh, args.at, rep)
            if not old:
                print(f"scan: {n} facts written")
            else:
                pth = rep.get("paths") or {}
                ids = lambda k: " (%s)" % ", ".join(i + (" " + pth[i] if pth.get(i) not in (None, "", ".") else "") for i in rep[k]) if rep[k] else ""  # noqa: E731
                print(f"scan: kept {len(rep['kept'])}, changed {len(rep['changed'])}{ids('changed')}, added {len(rep['added'])}{ids('added')}, "
                      f"removed {len(rep['removed'])}{ids('removed')}" + ("; review derived facts:" + ids("review").replace(" (", " ", 1)[:-1] if rep["review"] else ""))
            return 0
        if c == "approve":
            n = dc.approve(root, args.items, args.by, args.note, args.at)
            print(f"approve: {n} approvals recorded")
            return 0
        if c == "baseline":
            if len(args.items) != 1:
                raise dc.DiscoveryError("baseline takes one workflow id, for example discovery-001")
            d = dc.baseline(root, args.items[0], args.by, args.at)
            print("baseline: version %d, commit %s, %d facts, written to %s" % (d["version"], d["commit"][:10], d["facts"], dc.VERSION))
            return 0
        if c == "impact":
            r = dc.impact(root, args.since, args.to or "HEAD", args.threshold)
            if args.brief:  # F8-3: the hand-off for the maker of a refresh
                text = dc.impact_brief(root, r)
                if args.out:
                    p = dc._out_path(root, args.out)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(text, encoding="utf-8", newline="\n")
                    print(f"refresh brief written to {args.out}: {len(r['stale_facts'])} stale facts, {len(r['carry'])} to carry, {r['changed']} changed files")
                else:
                    print(text, end="")
                return 0
            if args.json:
                print(json.dumps(r, indent=2))
            else:
                print(f"changed files in scope: {r['changed']}; stale facts: {len(r['stale_facts'])} (ratio {r['stale_ratio']}); advice: {r['advice']}")
                for k in ("docs_to_update", "full_triggers", "memory_records"):
                    print(f"{k}: {', '.join(r[k]) or 'none'}")
                print(f"advice reason: {r['advice_reason']}")
                print(f"files added with no fact: {r['unseen_total']}; facts with no source path: {len(r['unsourced'])}; stale through depends_on: {len(r['stale_via_depends'])}")
                print(f"fresh facts skipped (written after the range started): {r['fresh_skipped']}; commit not found: {r['unresolved_commit']}")
            return 0
        if c == "run-commands":
            doc = dc.run_commands(root, args.at, args.out)
            tr.record_run_commands(tr.state_dir(root), doc["results"])  # G: one event per command (never raises)
            for x in doc["results"]:
                cn = x.get("counts")
                print(f"{x['name']}: " + ("unavailable" if x["exit_code"] is None else f"exit {x['exit_code']}") + f" ({x['seconds']}s)"
                      + (f", tests {cn['tests']}, failures {cn['failures']}, skipped {cn['skipped']}" if cn else ""))
            try:  # F5-9: warn, never block
                for n in cc.quiet_without_count(dc.project_values(root).get("validation_commands")):
                    print(f"warning: command {n} uses -q and has no `count` pattern; its totals line is hidden (F5-9)")
            except dc.DiscoveryError:
                pass
            print(f"results written to {args.out or dc.RESULTS}")
            return 0
    except dc.DiscoveryError as e:
        print(f"discovery {c}: {e}")
        return 1
    return 2
def cmd_migration(args, kit):
    """Migration product-config check (F5-9, F5-18, F5-23): read-only; errors exit 1, warnings exit 0."""
    errs, warns = cc.check_config(Path(args.root).resolve())
    for e in errs:
        print("error: " + e)
    for w in warns:
        print("warning: " + w)
    if not errs:
        print("CONFIG OK" + (" (%d warning%s)" % (len(warns), "" if len(warns) == 1 else "s") if warns else ""))
    return 1 if errs else 0


def cmd_project(args, kit):
    """project detect: print a proposed project.yaml, or write it to --out (never to project.yaml, never over an existing file)."""
    root = Path(args.root).resolve()
    text, notes = dt.detect(root)
    if args.out:
        target = (root / args.out) if not Path(args.out).is_absolute() else Path(args.out)
        if target.resolve() == (root / dc.PROJECT_FILE).resolve():
            print("project detect: --out may not be project.yaml itself; write a draft, review it, then save it as project.yaml")
            return 1
        if target.exists():
            print(f"project detect: {target} exists; it is never overwritten")
            return 1
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        print(f"project detect: wrote {target}")
    else:
        print(text, end="")
    for n in notes:
        print("note: " + n, file=sys.stderr if not args.out else sys.stdout)
    return 0


def check_policy(pol, wfs):
    errs = []
    if not isinstance(pol, dict) or pol.get("version") != 1:
        return ["policies: version must be 1"]
    if not isinstance(pol.get("checker_independence"), bool):
        errs.append("policies: checker_independence must be true or false")
    d = pol.get("defaults") or {}
    def limits(where, o):
        for k in ("max_retries", "max_iterations", "max_rework"):
            if k in o and (not isinstance(o[k], int) or isinstance(o[k], bool) or o[k] < 0):
                errs.append(f"{where}: {k} must be an integer >= 0")
        if "on_limit" in o and o["on_limit"] not in ("escalate", "stop"):
            errs.append(f"{where}: on_limit must be escalate or stop")
    for k in ("max_retries", "max_iterations", "max_rework", "on_limit"):
        if k not in d:
            errs.append(f"policies defaults: {k} missing")
    limits("policies defaults", d)
    for i, o in enumerate(pol.get("stages") or []):
        w, s = o.get("workflow"), o.get("stage")
        if w not in wfs:
            errs.append(f"policies stages[{i}]: unknown workflow '{w}'")
        elif s not in [x.get("id") for x in wfs[w].get("stages") or []]:
            errs.append(f"policies stages[{i}]: workflow '{w}' has no stage '{s}'")
        limits(f"policies stages[{i}]", o)
    b = (pol.get("budgets") or {}).get("per_stage_tokens")
    if b is not None and (not isinstance(b, int) or isinstance(b, bool) or b < 0):
        errs.append("policies budgets: per_stage_tokens must be null or an integer >= 0")
    return errs


def cmd_policy(args, kit):
    agents = load_agents(kit)
    errs = check_agents(agents) + check_workflows(load_workflows(kit), agents)
    errs += check_policy(read_yaml(kit / "config" / "policies.yaml"), load_workflows(kit))
    print("\n".join(errs) if errs else "POLICY OK")
    return 1 if errs else 0


def cmd_scopes(args, kit):
    marks = read_yaml(kit / "config" / "scope-marks.yaml")
    repo = Path(args.repo)
    found = {"skills": {p.parent.name for p in repo.glob("ai-sdlc/skills/*/SKILL.md")},
             "rules": {p.stem for p in [*repo.glob("sdlc-docs/knowledge/development/*.md"),
                                        *repo.glob("ai-sdlc/config/security-baseline.md")]}}
    errs = []
    for kind, names in found.items():
        have = marks.get(kind) or {}
        errs += [f"{kind}: '{n}' has no scope mark" for n in sorted(names - set(have))]
        # a "project" mark names a rule that belongs to one project; another project has no such file (P-1)
        errs += [f"{kind}: mark for '{n}' but no such file" for n in sorted(set(have) - names) if have[n] != "project"]
        errs += [f"{kind}: '{n}' has invalid scope '{v}'" for n, v in sorted(have.items()) if v not in SCOPES]
    print("\n".join(errs) if errs else "SCOPES OK")
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aisdlc")
    ap.add_argument("--kit", default=str(KIT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("--check", action="store_true")
    a.add_argument("--new", action="store_true", help="first create project.yaml, AGENTS.md and the ADR index if missing (never overwrites)")
    a.add_argument("--root", default=str(ROOT))
    p = sub.add_parser("policy")
    p.add_argument("--validate", action="store_true", required=True)
    s = sub.add_parser("scopes")
    s.add_argument("--check", action="store_true", required=True)
    s.add_argument("--repo", default=str(ROOT))
    w = sub.add_parser("workflows")
    wg = w.add_mutually_exclusive_group(required=True)
    wg.add_argument("--check", action="store_true")
    wg.add_argument("--record", action="store_true")
    t = sub.add_parser("stages")
    t.add_argument("--check", action="store_true", required=True)
    z = sub.add_parser("state")
    z.add_argument("command", choices=["init", "stage-start", "stage-done", "approve", "reject", "skip", "fail",
                                       "block", "unblock", "rework", "defer", "undefer", "abandon", "checkpoint",
                                       "migrate-workflow", "import", "check", "render", "resume", "schema", "set-plan", "audit", "delivery", "spec-change", "metrics", "credits",
                                       "card", "card-review", "task"])
    z.add_argument("items", nargs="*")
    z.add_argument("--root", default=".")
    for o in ("slug", "title", "stage", "by", "note", "step", "commit", "to", "at", "file"):
        z.add_argument(f"--{o}")
    for o in ("branch", "base", "pr-status", "pr-url"):  # delivery (KADR-003)
        z.add_argument(f"--{o}")
    for o in ("version", "reason", "requested-by"):  # spec-change (KADR-007)
        z.add_argument(f"--{o}")
    for o in ("tokens-in", "tokens-out", "files-searched", "files-opened", "files-changed", "index-status"):  # metrics (ST-6)
        z.add_argument(f"--{o}")
    z.add_argument("--verify", action="append")  # metrics: "command = result", repeatable
    z.add_argument("--task", help="task: the plan task id, for example T-3 (a flag, not a positional: `state task <workflow> --task T-3 --status Built`)")
    z.add_argument("--status", help="task: Todo, Doing or Built (Verified is set only by `state approve`)")
    z.add_argument("--accept-open-tasks", dest="accept_open_tasks")  # approve: the owner's reason to approve while tasks of the stage are not Built (F11-17)
    z.add_argument("--accept-not-ready", dest="accept_not_ready")  # approve: the owner's reason to approve a NOT READY gate card (F6-5)
    z.add_argument("--waive", action="append")  # card: ids the owner waives (traceability), comma list, repeatable
    z.add_argument("--override", action="store_true")  # rework and spec-change at the cap (KADR-007)
    for o in ("project-type", "depth", "units", "user-input", "user-input-file", "response", "context"):  # set-plan and audit (KADR-001)
        z.add_argument(f"--{o}")
    z.add_argument("--dry-run", action="store_true")
    z.add_argument("--replace", action="store_true", help="metrics: rewrite the latest block of this stage when it records the same attempt (F10-7)")
    z.add_argument("--write", action="store_true")
    d = sub.add_parser("discovery")
    d.add_argument("command", choices=["check", "status", "scan", "approve", "baseline", "impact", "run-commands"])
    d.add_argument("items", nargs="*")
    d.add_argument("--root", default=".")
    for o in ("since", "to", "by", "note", "at", "out"):
        d.add_argument(f"--{o}")
    d.add_argument("--threshold", type=float, default=0.30)
    d.add_argument("--refresh", action="store_true")
    d.add_argument("--brief", action="store_true")  # impact: markdown hand-off for the maker (F8-3)
    d.add_argument("--json", action="store_true")
    d.add_argument("--strict", action="store_true")
    m = sub.add_parser("migration")
    m.add_argument("command", choices=["check-config"])
    m.add_argument("--root", default=".")
    j = sub.add_parser("project")
    j.add_argument("command", choices=["detect"])
    j.add_argument("--root", default=".")
    j.add_argument("--out")
    args = ap.parse_args(argv)
    kit = Path(args.kit)
    return {"init": cmd_init, "policy": cmd_policy, "scopes": cmd_scopes,
            "workflows": cmd_workflows, "state": cmd_state, "stages": cmd_stages,
            "discovery": cmd_discovery, "migration": cmd_migration, "project": cmd_project}[args.cmd](args, kit)


if __name__ == "__main__":
    sys.exit(main())
