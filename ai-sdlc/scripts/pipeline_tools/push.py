"""Port of the retired scripts/check-push script (tag pre-S0). Read-only scan of outgoing commits for secrets and sensitive details.

Secret values are never returned in full: at most 4 leading characters, then ****.

`.pushscan-allow` (KADR-006): reviewed entries for two file-name rules, legacy globs for fake-secret fixtures.
"""
from __future__ import annotations

import datetime
import fnmatch
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from typing import Any

from .common import split_lines

PLACEHOLDER = re.compile(
    r"(?i)(changeme|change_me|example|placeholder|your[_-]?|<[^>]+>|xxxx|\*\*\*\*|dummy|sample"
    r"|test(ing)?[_-]?(key|token|secret|password)?$|\$\{|%[A-Z_]+%|process\.env|System\.getenv)")

# (name, severity, regex, group, check_placeholder). Case-sensitive unless the regex says (?i).
CONTENT_RULES = [
    ("Private key block", "BLOCK", r"-----BEGIN ((RSA|EC|DSA|OPENSSH|PGP|ENCRYPTED) )?PRIVATE KEY", 0, False),
    ("AWS access key id", "BLOCK", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b", 0, False),
    ("GitHub token", "BLOCK", r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b", 0, False),
    ("Slack token", "BLOCK", r"\bxox[abprs]-[A-Za-z0-9-]{10,}", 0, False),
    ("Google API key", "BLOCK", r"\bAIza[0-9A-Za-z_\-]{35}\b", 0, False),
    ("Stripe live key", "BLOCK", r"\b(sk|rk)_live_[0-9A-Za-z]{16,}\b", 0, False),
    ("JSON Web Token", "BLOCK", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", 0, False),
    ("URL with embedded credentials", "BLOCK",
     r"""\b[a-zA-Z][a-zA-Z0-9+.\-]*://[^/\s:@"']+:[^/\s:@"']{3,}@[^/\s"']+""", 0, False),
    ("Hard-coded credential", "BLOCK",
     r"""(?i)\b[\w.\-]*(password|passwd|pwd|secret|api[_-]?key|access[_-]?key|auth[_-]?token"""
     r"""|client[_-]?secret|private[_-]?key)\b["']?\s*[:=]\s*["']?([^\s"',;]{8,})""", 2, True),
    ("Local user path", "WARN",
     r"(?i)\b[A-Z]:\\Users\\[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/", 0, False),
    ("Email address", "WARN",
     r"\b[A-Za-z0-9._%+-]+@(?!example\.(com|org)\b|users\.noreply\.github\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
     0, False),
    ("Private IP address", "WARN",
     r"\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b",
     0, False),
]
CONTENT_RULES = [(n, s, re.compile(rx), g, c) for n, s, rx, g, c in CONTENT_RULES]

# (name, regex, allow regex). File-name rules are case-insensitive, like PowerShell -match.
FILE_RULES = [
    ("Environment file", r"(^|/)\.env(\.[^/]+)?$", r"\.(example|sample|template)$"),
    ("Key or certificate file", r"\.(pem|key|pfx|p12|jks|keystore|ppk)$", None),
    ("SSH private key", r"(^|/)id_(rsa|dsa|ecdsa|ed25519)$", None),
    ("Credentials file",
     r"(^|/)(credentials|secrets?)\.(json|ya?ml|properties|xml|txt)$|(^|/)\.(npmrc|pypirc|netrc)$", None),
    ("Terraform state", r"\.tfstate(\.backup)?$", None),
    # `aisdlc.py init` installs the framework steering into .kiro/steering/sdlc/ and the repo commits it (GD-2, wave 9).
    ("Personal steering (git-ignored by design)", r"(^|/)\.kiro/steering/", r"(^|/)\.kiro/steering/sdlc/"),
]
FILE_RULES = [(n, re.compile(rx, re.I), re.compile(a, re.I) if a else None) for n, rx, a in FILE_RULES]

# KADR-006: the only rules a reviewed entry may override. Keys are the rule names without case.
OVERRIDABLE = {"personal steering (git-ignored by design)": "Personal steering (git-ignored by design)",
               "key or certificate file": "Key or certificate file"}
ALLOW_FILE = ".pushscan-allow"
_ENTRY = re.compile(r"^allow\s*(\||$)", re.I)
_BLOB = re.compile(r"^([0-9a-f]{40}|[0-9a-f]{64})$", re.I)
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NOT_A_FILE_MODE = ("120000", "160000")   # symlink and submodule: an entry never matches


def mask(v: str) -> str:
    if not v:
        return ""
    return "****" if len(v) <= 4 else v[:4] + "****"


class _Out:
    def __init__(self, returncode: int, stdout: str) -> None:
        self.returncode = returncode
        self.stdout = stdout


def _git(args: list[str], cwd: Path | None) -> _Out:
    """Run git and return its output decoded as UTF-8. The bytes are not newline-translated, so a lone
    CR inside an added line stays in that line and is scanned (the retired check-push script lost the text after it)."""
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    return _Out(p.returncode, p.stdout.decode("utf-8", errors="replace"))


def _git_bytes(args: list[str], cwd: Path | None) -> tuple[int, bytes]:
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    return p.returncode, p.stdout


def _lines(text: str) -> list[str]:
    """Split git output on LF only and drop one trailing CR, so CRLF files give clean lines."""
    return [ln[:-1] if ln.endswith("\r") else ln for ln in text.split("\n")]


# ---------- .pushscan-allow (KADR-006) ----------

class AllowFileError(Exception):
    """The allow file cannot be used. The scan fails closed (exit code 2)."""


def _decode_allow(data: bytes) -> str:
    """Like common.read_text (UTF-32 or UTF-16 by BOM, else UTF-8, a UTF-8 BOM dropped), but strict."""
    try:
        if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):   # UTF-32 before UTF-16: same first bytes
            return data.decode("utf-32")
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            return data.decode("utf-16")
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise AllowFileError(f"{ALLOW_FILE} is not valid text ({e.reason})") from None


def _valid_entry_path(path: str) -> bool:
    if not path or any(ch in path for ch in "*?[]\\") or path.startswith("/") or re.match(r"^[A-Za-z]:", path):
        return False
    return all(seg not in ("", ".", "..") for seg in path.split("/"))


def parse_allow(data: bytes) -> tuple[dict[tuple[str, str, str], dict[str, str]], list[str]]:
    """Return (entries, globs). Entries are keyed by (rule without case, exact path, blob id), first one wins.
    Globs are legacy lines: lower-cased, ** read as *. Any line that cannot be used raises AllowFileError."""
    entries: dict[tuple[str, str, str], dict[str, str]] = {}
    globs: list[str] = []
    for no, raw in enumerate(_decode_allow(data).split("\n"), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        def bad(why: str) -> AllowFileError:
            return AllowFileError(f"{ALLOW_FILE} line {no}: {why}")
        if _ENTRY.match(line):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) != 7:
                raise bad("an entry has exactly seven fields: allow | rule | path | blob | reason | reviewer | date")
            _, rule, path, blob, reason, reviewer, date = parts
            if not all(parts):
                raise bad("an entry field is empty")
            canonical = OVERRIDABLE.get(rule.casefold())
            if canonical is None:
                raise bad(f"rule '{rule}' cannot be overridden (only: {'; '.join(OVERRIDABLE.values())})")
            if not _valid_entry_path(path):
                raise bad("the path must be one exact repository-relative path with / separators")
            if canonical == "Key or certificate file" and not path.lower().endswith((".pem", ".key")):
                raise bad("this rule can be overridden for .pem and .key files only")
            if not _BLOB.match(blob):
                raise bad("the blob id must be the full object id (40 or 64 hex characters)")
            try:
                if not _DATE.match(date):
                    raise ValueError
                datetime.date.fromisoformat(date)
            except ValueError:
                raise bad("the date must be a real date as YYYY-MM-DD") from None
            entries.setdefault((canonical.casefold(), path, blob.lower()),
                               {"rule": canonical, "file": path, "blob": blob.lower(), "reason": reason,
                                "reviewer": reviewer, "date": date})
            continue
        if "|" in line:
            raise bad("a line with '|' that does not start with 'allow' is not understood")
        if re.match(r"^allow\s", line, re.I):
            raise bad("an entry separates its fields with '|'")
        first = line.split("/")[0]
        if "/" not in line or line.startswith("/") or any(ch in first for ch in "*?[]") \
                or not line.strip("*?/."):
            raise bad("a glob needs a '/' and no wildcard in its first path segment (for example docs/*)")
        globs.append(line.replace("**", "*").lower())
    return entries, globs


def _range_tip(rev_args: list[str]) -> str:
    """The positive revision of a range: B for A..B, X for 'X --not ...', else the first plain argument."""
    for a in rev_args:
        if a == "--not":
            break
        if ".." in a:
            tip = a.split("..")[-1].strip(".")
            return tip or "HEAD"
        if not a.startswith(("-", "^")):
            return a
    return "HEAD"


def _allow_file_changes(rev_args: list[str], cwd: Path | None, top: str, tip: str) -> list[str]:
    """Lines added or removed in .pushscan-allow by any commit of the range, and 'uncommitted' if the
    working-tree file differs from the file at the tip. Empty when nothing changed."""
    log = _lines(_git(["log", "-p", "-m", "--full-history", "-U0", "--no-color", "--no-ext-diff", "--format=@@commit:%H",
                       *rev_args, "--", ALLOW_FILE], cwd).stdout)
    out: list[str] = []
    in_hunk = False   # header lines (---, +++) come before the first @@ of each file diff; content lines after it
    for raw in log:
        if raw.startswith(("@@commit:", "diff ")):
            in_hunk = False
            continue
        if raw.startswith("@@ "):
            in_hunk = True
            continue
        if in_hunk and raw[:1] in ("+", "-") and raw[1:].strip():
            out.append(raw[0] + raw[1:].strip()[:60])
    notes: list[str] = []
    if out:
        notes.append(f"{sum(x[0] == '+' for x in out)} line(s) added, {sum(x[0] == '-' for x in out)} removed: "
                     + "; ".join(out[:5]) + (" ..." if len(out) > 5 else ""))
    work = Path(top) / ALLOW_FILE if top else None
    rc, committed = _git_bytes(["show", f"{tip}:{ALLOW_FILE}"], cwd)
    here = work.read_bytes() if work and work.is_file() else b""
    if (rc != 0 and here) or (rc == 0 and committed.replace(b"\r\n", b"\n") != here.replace(b"\r\n", b"\n")):
        notes.append("the working-tree file differs from the file at the pushed tip (uncommitted changes)")
    return notes


def _parse_raw(out: str) -> list[tuple[str, str, str]]:
    """Parse `diff-tree -z --raw --no-abbrev --no-renames --no-commit-id`: records of ':src dst srcsha dstsha status'
    NUL path NUL, read as strict pairs (a path may start with ':')."""
    tokens = out.split("\0")
    recs = []
    for i in range(0, len(tokens) - 1, 2):
        meta = tokens[i].lstrip(":").split()
        if len(meta) >= 5 and tokens[i + 1]:
            recs.append((meta[1], meta[3], tokens[i + 1]))   # destination mode, destination blob, path
    return recs


# ---------- scan ----------

def scan_push(range_: str = "", strict: bool = False, cwd: Path | None = None) -> dict[str, Any]:
    if shutil.which("git") is None:
        return {"range": range_, "commits": 0, "findings": [], "allowed": [], "blocks": 0, "warns": 0,
                "strict": strict, "passed": False, "error": "git was not found on PATH"}
    if range_:
        rev_args = [a for a in range_.split() if a]
    else:
        up = _git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], cwd)
        rev_args = [f"{up.stdout.strip()}..HEAD"] if up.returncode == 0 and up.stdout.strip() \
            else ["HEAD", "--not", "--remotes"]
    rng = " ".join(rev_args)

    base = {"range": rng, "commits": 0, "findings": [], "allowed": [], "blocks": 0, "warns": 0,
            "strict": strict, "passed": True, "error": None}
    rl = _git(["rev-list", *rev_args], cwd)
    if rl.returncode != 0:
        return {**base, "passed": False, "error": f"could not resolve range '{rng}'"}
    commits = rl.stdout.split()
    if not commits:
        return {**base}

    top = _git(["rev-parse", "--show-toplevel"], cwd).stdout.strip()
    entries: dict[tuple[str, str, str], dict[str, str]] = {}
    globs: list[str] = []
    allow_file = Path(top) / ALLOW_FILE if top else None
    if allow_file and allow_file.exists():
        try:
            entries, globs = parse_allow(allow_file.read_bytes())
        except AllowFileError as e:
            return {**base, "passed": False, "error": str(e)}
        except OSError as e:   # a directory or an unreadable file: fail closed (exit 2), never a traceback
            return {**base, "passed": False, "error": f"{ALLOW_FILE} cannot be read ({e.strerror or e})"}

    findings: list[dict[str, Any]] = []
    allowed: list[dict[str, Any]] = []

    def glob_hidden(file: str) -> bool:
        # A legacy glob never hides a finding in the allow file itself.
        return file != ALLOW_FILE and any(fnmatch.fnmatchcase(file.lower(), g) for g in globs)

    def add(sev: str, rule: str, commit: str, file: str, line: int, detail: str, blob: str | None = None) -> None:
        f = {"severity": sev, "rule": rule, "commit": commit[:8], "file": file, "line": line, "detail": detail}
        if blob:
            f["blob"] = blob
        findings.append(f)

    for c in commits:
        # -z: names are NUL-separated and never quoted, so any path (tab, newline, quote, backslash,
        # non-ASCII) reaches the file-name rules unchanged. --raw gives the mode and blob id of each file.
        raw = _git(["diff-tree", "-z", "--raw", "--no-abbrev", "--no-renames", "--no-commit-id",
                    "--diff-filter=AMR", "-r", "--root", c], cwd).stdout
        for mode, blob, n in _parse_raw(raw):
            for name, rx, allow in FILE_RULES:
                if rx.search(n) and not (allow and allow.search(n)):
                    entry = entries.get((name.casefold(), n, blob.lower()))
                    if entry and name.casefold() in OVERRIDABLE and mode not in _NOT_A_FILE_MODE:
                        allowed.append({"kind": "reviewed", "rule": name, "file": n, "commit": c[:8],
                                        "reason": entry["reason"], "reviewer": entry["reviewer"],
                                        "date": entry["date"]})
                        continue
                    # A legacy glob never hides a file-name rule.
                    add("BLOCK", name, c, n, 0, "file name matches a sensitive pattern", blob)

    # --no-renames: a renamed file is scanned in full, so a pure rename into a reviewed path still has its content checked.
    log = _lines(_git(["-c", "core.quotepath=off", "log", "-p", "-U0", "--no-color", "--no-ext-diff", "--no-renames",
                "--diff-filter=AMR", "--format=@@commit:%H", *rev_args], cwd).stdout)
    commit = file = ""
    line_no = 0
    in_hunk = False  # GD-8: `+++ ` and `--- ` are headers only before the first @@ of a file diff; after it they are content
    for raw in log:
        if raw.startswith("@@commit:"):
            commit = raw[9:]
            in_hunk = False
            continue
        if raw.startswith("diff "):
            in_hunk = False
            continue
        if not in_hunk:
            if raw.startswith("+++ b/"):
                file = raw[6:]
                continue
            if raw.startswith("+++ "):
                file = ""
                continue
            if raw.startswith("--- "):
                continue
        h = re.match(r"^@@ -\d+(,\d+)? \+(\d+)(,\d+)? @@", raw)
        if h:
            line_no = int(h.group(2))
            in_hunk = True
            continue
        if raw.startswith("+"):
            text = raw[1:]
            cur = line_no
            line_no += 1
            if glob_hidden(file):
                continue
            marked = "pushscan:allow" in text.lower()
            text = text[:4000]
            for name, sev, rx, group, check_ph in CONTENT_RULES:
                m = rx.search(text)
                if not m:
                    continue
                val = m.group(group)
                if check_ph and PLACEHOLDER.search(val):
                    continue
                if not marked or name == "Private key block":
                    add(sev, name, commit, file, cur, "value starts: " + mask(val))
                elif sev == "BLOCK":
                    # KADR-006: the inline marker still skips a BLOCK rule, but the use is a WARN, so it stays visible.
                    add("WARN", f"Inline allow used: {name}", commit, file, cur, "pushscan:allow on this line")
                else:
                    allowed.append({"kind": "inline", "rule": name, "file": file, "line": cur,
                                    "commit": commit[:8]})

    notes = _allow_file_changes(rev_args, cwd, top, _range_tip(rev_args)) if top else []
    if notes:
        add("WARN", "Allow file changed", commits[0], ALLOW_FILE, 0, "; ".join(notes))

    findings.sort(key=lambda f: (f["severity"], f["commit"], f["file"], f["line"]))
    blocks = sum(f["severity"] == "BLOCK" for f in findings)
    warns = sum(f["severity"] == "WARN" for f in findings)
    return {**base, "commits": len(commits), "findings": findings, "allowed": allowed, "blocks": blocks,
            "warns": warns, "passed": not (blocks or (strict and warns))}


_NAMED = {"\n": "\\n", "\r": "\\r", "\t": "\\t", "\\": "\\\\"}


def _safe(value: Any) -> str:
    """Text-report form of a value. Control characters (category Cc), format characters such as
    U+202E, U+200B and U+FEFF (Cf), and line or paragraph separators (Zl, Zp) are shown as escapes,
    and a backslash is doubled, so the form is unambiguous: one finding is always one line, a crafted
    name cannot imitate a report line, reorder the text or send terminal escape sequences. Letters in
    any script stay readable. --json keeps the exact names. A non-ASCII path character is also escaped,
    so a look-alike character in an allow-file entry can be seen."""
    out = []
    for ch in str(value):
        if ch in _NAMED:
            out.append(_NAMED[ch])
        elif unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp"):
            n = ord(ch)
            out.append(f"\\x{n:02x}" if n < 0x100 else f"\\u{n:04x}" if n < 0x10000 else f"\\U{n:08x}")
        else:
            out.append(ch)
    return "".join(out)


def _safe_path(value: Any) -> str:
    """_safe, and every non-ASCII character shown as an escape (used for the paths of allowed findings)."""
    return "".join(ch if ord(ch) < 0x80 else (f"\\u{ord(ch):04x}" if ord(ch) < 0x10000 else f"\\U{ord(ch):08x}")
                   for ch in _safe(value))


def format_text(r: dict[str, Any]) -> str:
    if r["error"]:
        return f"check-push: {_safe(r['error'])}"
    if r["commits"] == 0:
        return f"check-push: PASS (no outgoing commits in '{_safe(r['range'])}')"
    out = [f"check-push: scanned {r['commits']} commit(s) in '{_safe(r['range'])}'"]
    for f in r["findings"]:
        out.append(f"  {f['severity']:5} {f['rule']} | {f['commit']} {_safe(f['file'])}:{f['line']} | "
                   f"{_safe(f['detail'])}")
    for a in r.get("allowed", []):
        if a["kind"] == "reviewed":
            out.append(f"  allowed (reviewed): {_safe(a['rule'])}, {_safe_path(a['file'])}, {_safe(a['reason'])}, "
                       f"{_safe(a['reviewer'])}, {_safe(a['date'])}")
        else:
            out.append(f"  allowed (inline): {_safe(a['rule'])}, {_safe_path(a['file'])}:{a['line']}")
    out.append(f"BLOCK: {r['blocks']}   WARN: {r['warns']}   Strict: {r['strict']}")
    if not r["passed"]:
        out.append("check-push: BLOCK. Do not push.")
        out.append("If a secret was found: rotate it first, then ask the owner before cleaning history.")
    else:
        out.append("check-push: PASS")
    return "\n".join(out)


def exit_code(r: dict[str, Any]) -> int:
    if r["error"]:
        return 2
    return 0 if r["passed"] else 1
