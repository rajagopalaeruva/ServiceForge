"""Hook helper for ADR-008: guard irreversible shell actions (PreToolUse, shell tool).

`run(raw)` reads the hook JSON and returns (exit_code, stdout, stderr):
  deny  -> (2, "", reason on stderr)      ask -> (0, one JSON line, "")      allow -> (0, "", "")
The command is parsed, not substring-matched: wrapper payloads first, then quote-aware splitting
into segments and tokens, then rules IR-1..IR-8 on each segment. A safety net, not a security
boundary: a command built at run time (py -c "shutil.rmtree(...)") is not seen.
"""
from __future__ import annotations

import json
import posixpath
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .common import repo_root

DENY, ASK, ALLOW = "deny", "ask", "allow"
_RANK = {ALLOW: 0, ASK: 1, DENY: 2}


@dataclass(frozen=True)
class Decision:
    tier: str
    rule: str
    reason: str


_ALLOWED = Decision(ALLOW, "IR-9", "No rule matched.")

DELETE_CMDS = {"remove-item", "rd", "ri", "rm", "rmdir", "del", "erase"}
WRITE_CMDS = {"set-content", "add-content", "out-file", "new-item", "copy-item", "move-item",
              "cp", "mv", "tee", "tee-object", "copy", "move", "ren", "rename-item", "mi", "ni", "sc", "ac"}
DOWNLOAD_CMDS = {"curl", "wget", "irm", "iwr", "invoke-restmethod", "invoke-webrequest"}
NETWORK_CMDS = DOWNLOAD_CMDS | {"py", "python", "python3", "node", "uv", "npx", "java", "ng", "test-netconnection"}
BUILD_DIRS = {"target", "node_modules", "__pycache__", "dist", ".angular"}
SHELL_EXEC = {"sh", "bash", "zsh"}
WRAPPER_PATTERNS = [
    re.compile(r"""(?:powershell|pwsh)(?:\.exe)?\s+(?:-\S+\s+)*?-(?:command|c)\s+(["'])(.*?)\1""", re.I | re.S),
    re.compile(r"""(?:bash|sh|zsh)(?:\.exe)?\s+-c\s+(["'])(.*?)\1""", re.I | re.S),
    re.compile(r"""cmd(?:\.exe)?\s+/c\s+(["'])(.*?)\1""", re.I | re.S),
    re.compile(r"""\b(?:iex|invoke-expression)\s+(["'])(.*?)\1""", re.I | re.S),
]
CMD_C_BARE = re.compile(r"""cmd(?:\.exe)?\s+/c\s+([^"'\n].*)""", re.I)
PROTECTED = [re.compile(p, re.I) for p in (
    r"(^|/)\.kiro/hooks(/|$)", r"(^|/)\.github/hooks(/|$)", r"(^|/)\.githooks(/|$)", r"(^|/)scripts/pipeline_tools/guard[^/]*$",
    r"^(AGENTS|CLAUDE)\.md$", r"(^|/)\.kiro/steering(/|$)")]


def is_protected(path: str) -> bool:
    """True for the protected files. AGENTS.md and CLAUDE.md count only at the repo root."""
    p = _norm(path or "")
    root = _norm(str(repo_root())).rstrip("/")
    if p.lower().startswith(root.lower() + "/"):
        p = p[len(root) + 1:]
    return any(rx.search(p) for rx in PROTECTED)
GIT_DIR = re.compile(r"(^|/)\.git(/|$)", re.I)
PORT_8080 = re.compile(r"(localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0):8080\b", re.I)
RISKY_WORDS = re.compile(
    r"\bgit\s+(?:-\S+\s+)*(push|reset|clean|rebase|commit|add|checkout|restore|stash|branch|reflog)\b"
    r"|\b(Remove-Item|rm|del|rd|ri|rmdir|erase|iex|Invoke-Expression)\b|8080", re.I)


@dataclass
class Segment:
    op: str            # operator that precedes it: "", ";", "|", "&&", "||", "&", "(", ...
    tokens: list[tuple[str, bool]]   # (text, quoted)

    @property
    def cmd(self) -> str:
        for text, quoted in self.tokens:
            if text.startswith("$") and "=" in text and not quoted:
                continue
            name = text.replace("\\", "/").rsplit("/", 1)[-1].lower()
            return name[:-4] if name.endswith(".exe") else name
        return ""

    @property
    def args(self) -> list[tuple[str, bool]]:
        seen = False
        out = []
        for text, quoted in self.tokens:
            if not seen:
                if text.startswith("$") and "=" in text and not quoted:
                    continue
                seen = True
                continue
            out.append((text, quoted))
        return out


def _wrapper_payloads(command: str) -> list[str]:
    out = []
    for pat in WRAPPER_PATTERNS:
        out += [m.group(2) for m in pat.finditer(command)]
    out += [m.group(1) for m in CMD_C_BARE.finditer(command)]
    return out


def _split(command: str) -> list[Segment]:
    """Quote-aware split into segments and tokens. Quoted text stays data inside one token."""
    segs: list[Segment] = []
    toks: list[tuple[str, bool]] = []
    cur, quoted, has = "", False, False
    op = ""
    i, n = 0, len(command)

    def end_token():
        nonlocal cur, quoted, has
        if has:
            toks.append((cur, quoted))
        cur, quoted, has = "", False, False

    def end_seg(next_op: str):
        nonlocal toks, op
        end_token()
        if toks:
            segs.append(Segment(op, toks))
        toks, op = [], next_op

    while i < n:
        c = command[i]
        if c in "\"'":
            j = i + 1
            while j < n and command[j] != c:
                j += 2 if (c == '"' and command[j] == "`") else 1
            cur += command[i + 1:j]
            quoted, has = True, True
            i = j + 1
            continue
        two = command[i:i + 2]
        if two in ("&&", "||"):
            end_seg(two); i += 2; continue
        if c in ";\n\r":
            end_seg(";"); i += 1; continue
        if c in "(){}":
            end_seg(c); i += 1; continue
        if c == "|":
            end_seg("|"); i += 1; continue
        if c == "&":
            prev = command[i - 1] if i else ""
            nxt = command[i + 1] if i + 1 < n else ""
            if prev == ">" or nxt == ">":
                cur += c; has = True; i += 1; continue
            if not toks and not has:      # call operator at the start of a segment
                i += 1; continue
            end_seg("&"); i += 1; continue
        if c in " \t":
            end_token(); i += 1; continue
        cur += c; has = True; i += 1
    end_seg("")
    return segs


def _norm(p: str) -> str:
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def _classify(path: str, root: str, cwd: str) -> str:
    """Return build | repo | temp | outside | unresolved for a delete target."""
    raw = path.strip()
    low = raw.lower()
    if low.startswith(("$env:temp", "$env:tmp", "%temp%", "%tmp%")):
        return "temp"
    if "$" in raw or "%" in raw or "`" in raw:
        return "unresolved"
    p = _norm(raw)
    if p.startswith("~"):
        return "outside"
    absolute = bool(re.match(r"^([A-Za-z]:)?/", p))
    full = posixpath.normpath(p if absolute else posixpath.join(cwd, p))
    fl, rl = full.lower(), root.lower().rstrip("/")
    tmp = _norm(tempfile.gettempdir()).lower().rstrip("/")
    if fl == rl or fl.startswith(rl + "/"):
        rel = full[len(rl):].lstrip("/")
        return "build" if set(rel.lower().split("/")) & BUILD_DIRS else "repo"
    if fl.startswith(tmp + "/") or fl == tmp or fl.startswith("/tmp/"):
        return "temp"
    return "outside"


def _targets(args: Iterable[tuple[str, bool]]) -> list[str]:
    out = []
    for text, quoted in args:
        if not quoted and (text.startswith("-") or (text.startswith("/") and len(text) <= 3)):
            continue
        out += [t for t in text.split(",") if t]
    return out


def _is_recursive(args: Iterable[tuple[str, bool]]) -> bool:
    for text, quoted in args:
        t = text.lower()
        if not quoted and (t in ("-r", "-rf", "-fr", "-recurse", "/s") or t.startswith("-recurse")):
            return True
    return False


def _redirect_targets(seg: Segment) -> list[str]:
    out, toks = [], [t for t, _ in seg.tokens]
    for i, t in enumerate(toks):
        if re.fullmatch(r"\d*>&\d?", t):
            continue
        if re.fullmatch(r"\d*>>?", t):
            if i + 1 < len(toks):
                out.append(toks[i + 1])
        elif re.match(r"\d*>>?[^&>]", t):
            out.append(re.sub(r"^\d*>>?", "", t))
    return out


def _write_targets(seg: Segment) -> list[str]:
    cmd = seg.cmd
    if cmd == "git":
        return []
    out = _redirect_targets(seg)
    if cmd in WRITE_CMDS or cmd in DELETE_CMDS or (cmd == "sed" and any(t == "-i" or t.startswith("-i") for t, _ in seg.args)):
        out += _targets(seg.args)
    return out


def _git_decision(seg: Segment) -> Decision | None:
    args = [t for t, _ in seg.args]
    i, sub = 0, ""
    while i < len(args):
        a = args[i]
        if a in ("-C", "-c"):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        sub = a.lower()
        break
    rest = args[i + 1:]
    low = [a.lower() for a in rest]
    has = lambda *names: any(a in names for a in low)  # noqa: E731
    if sub == "push":
        return Decision(DENY, "IR-1", "git push is blocked for agents. Ask the owner to push from his own terminal.")
    if sub == "reset" and "--hard" in low:
        return Decision(DENY, "IR-1", "git reset --hard discards work. Ask the owner.")
    if sub == "clean" and not has("-n", "--dry-run") and any(re.fullmatch(r"-[a-z]*f[a-z]*", a) or a == "--force" for a in low):
        return Decision(DENY, "IR-1", "git clean -f deletes untracked files. Use git clean -n to preview, then ask the owner.")
    if sub == "filter-branch":
        return Decision(DENY, "IR-1", "git filter-branch rewrites history. Ask the owner.")
    if sub == "rebase" and "--abort" not in low:
        return Decision(DENY, "IR-1", "git rebase rewrites history. Ask the owner.")
    if sub == "commit" and "--amend" in low:
        return Decision(DENY, "IR-1", "git commit --amend rewrites history. Make a new commit instead.")
    if sub == "checkout" and ("." in rest or ":/" in rest or "*" in rest):
        return Decision(DENY, "IR-1", "git checkout of the whole tree discards changes. Ask the owner.")
    if sub == "restore" and "." in rest and not (has("--staged", "-s") and not has("--worktree", "-w")):
        return Decision(DENY, "IR-1", "git restore . discards changes. Ask the owner.")
    if sub == "stash" and has("drop", "clear"):
        return Decision(DENY, "IR-1", "git stash drop or clear loses saved work. Ask the owner.")
    if sub == "branch" and ("-D" in rest or (has("--delete") and has("--force", "-f"))):
        return Decision(DENY, "IR-1", "Forced branch delete loses commits. Ask the owner.")
    if sub == "branch" and has("-f", "--force"):
        return Decision(DENY, "IR-1", "A forced branch move can lose commits. Ask the owner.")
    if sub == "reflog" and has("expire"):
        return Decision(DENY, "IR-1", "git reflog expire removes recovery points. Ask the owner.")
    if sub == "commit":
        return Decision(ASK, "IR-7", "git commit: confirm the owner asked for a commit.")
    if sub == "add" and (any(a in ("-A", "--all", ".", "-u", "--update") for a in rest)
                         or any(re.fullmatch(r"-[A-Za-z]*[Au][A-Za-z]*", a) for a in rest)):
        return Decision(ASK, "IR-7", "git add of everything: stage files by name instead, or confirm.")
    return None


def _delete_decision(seg: Segment, root: str, cwd: str) -> Decision | None:
    args = seg.args
    targets = _targets(args)
    recursive = _is_recursive(args)
    if not targets:
        return Decision(ASK, "IR-3", "Delete with no readable target: confirm.")
    kinds = [(t, _classify(t, root, cwd)) for t in targets]
    if all(k == "build" for _, k in kinds):
        return None
    wildcard = any(("*" in t or "?" in t) and k != "build" for t, k in kinds)
    if recursive or wildcard:
        what = "recursive" if recursive else "wildcard"
        return Decision(DENY, "IR-2", f"{what.capitalize()} delete is blocked. Delete named files one at a time, or ask the owner.")
    if any(k == "outside" for _, k in kinds):
        return Decision(DENY, "IR-2", "Delete outside the repo and the temp folder is blocked. Ask the owner.")
    if any(k in ("repo", "unresolved") for _, k in kinds):
        return Decision(ASK, "IR-3", "Delete inside the repo: confirm.")
    return None


def _network_decision(seg: Segment) -> Decision | None:
    cmd = seg.cmd
    texts = [t for t, _ in seg.args]
    if cmd in ("mvn", "mvnw", "mvn.cmd", "mvnw.cmd"):
        joined = " ".join(texts)
        if re.search(r"server\.port=8080\b", joined):
            return Decision(DENY, "IR-6", "Port 8080 may be the owner's server. Use port 8089 (see the build skill).")
        if "spring-boot:run" in joined and "server.port" not in joined:
            return Decision(DENY, "IR-6", "mvn spring-boot:run binds 8080 by default. Add \"-Dspring-boot.run.arguments=--server.port=8089\".")
        if "clean" in [t.lower() for t in texts]:
            return Decision(ASK, "IR-7", "mvn clean: confirm no dev server is running.")
        return None
    if cmd in NETWORK_CMDS and any(PORT_8080.search(t) or re.search(r"server\.port=8080\b", t) for t in texts):
        return Decision(DENY, "IR-6", "Port 8080 may be the owner's server. Use port 8089 for checks.")
    return None


def _analyse(command: str, root: str, cwd: str) -> Decision:
    commands = [command] + _wrapper_payloads(command)
    found: list[Decision] = []
    for text in commands:
        segs = _split(text)
        cmds = [s.cmd for s in segs]
        has_download = any(c in DOWNLOAD_CMDS for c in cmds)
        for idx, seg in enumerate(segs):
            cmd = seg.cmd
            if cmd == "git":
                d = _git_decision(seg)
                if d:
                    found.append(d)
            if cmd in ("iex", "invoke-expression") and has_download:
                found.append(Decision(DENY, "IR-4", "Download-and-run is blocked."))
            if cmd in SHELL_EXEC and seg.op == "|" and any(c in DOWNLOAD_CMDS for c in cmds[:idx]):
                found.append(Decision(DENY, "IR-4", "Download-and-run is blocked."))
            d = _network_decision(seg)
            if d:
                found.append(d)
            writes = _write_targets(seg)
            for w in writes:
                p = _norm(w)
                if GIT_DIR.search(p):
                    found.append(Decision(DENY, "IR-5", "Writing under .git/ is blocked. Use git commands."))
                if is_protected(w):
                    found.append(Decision(ASK, "IR-8", f"{w} is a protected hook, guard or steering file: confirm."))
            if cmd in DELETE_CMDS:
                d = _delete_decision(seg, root, cwd)
                if d:
                    found.append(d)
    if not found:
        return _ALLOWED
    return max(found, key=lambda d: _RANK[d.tier])


def evaluate_command(command: str, cwd: str | None = None) -> Decision:
    root = _norm(str(repo_root())).rstrip("/")
    here = _norm(cwd) if cwd else root
    if not command or not command.strip():
        return _ALLOWED
    return _analyse(command, root, here)


def _command_from(raw: str) -> tuple[str, str | None]:
    try:
        data = json.loads(raw)
        ti = data.get("tool_input") or {}
        return str(ti.get("command") or ""), data.get("cwd")
    except (ValueError, AttributeError):
        return raw, None


def format_result(d: Decision) -> tuple[int, str, str]:
    if d.tier == DENY:
        return 2, "", f"Blocked by guard rule {d.rule} (ADR-008): {d.reason}\n"
    if d.tier == ASK:
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                      "permissionDecisionReason": f"{d.rule} (ADR-008): {d.reason}"}}
        return 0, json.dumps(out, separators=(",", ":")) + "\n", ""
    return 0, "", ""


def run(raw: str) -> tuple[int, str, str]:
    command, cwd = _command_from(raw)
    try:
        return format_result(evaluate_command(command, cwd))
    except Exception:   # the guard must not wave through the listed actions when it breaks
        if RISKY_WORDS.search(command):
            return 2, "", "Blocked by guard (ADR-008): the guard failed and the command contains a risky word. Ask the owner.\n"
        return 0, "", ""
