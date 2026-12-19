"""Entry point for the Python pipeline tools.

  python ai-sdlc/scripts/pipeline.py status        --feature N [--json]
  python ai-sdlc/scripts/pipeline.py gate          --role ROLE --feature N [--json]
  python ai-sdlc/scripts/pipeline.py plan          --feature N [--json]
  python ai-sdlc/scripts/pipeline.py traceability  --feature N [--strict] [--waive AC-1,AC-2] [--json]
  python ai-sdlc/scripts/pipeline.py push          [--range RANGE] [--strict] [--json]
  python ai-sdlc/scripts/pipeline.py guard-adr     (hook helper, reads JSON on stdin)
  python ai-sdlc/scripts/pipeline.py paths --check [--force] [--json]
  python ai-sdlc/scripts/pipeline.py usage-log     [--session ID|latest] [--hook]
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline_tools import adr_guard, candidates, gates, guard_protected, guard_selftest, guard_shell, memory_brief, paths_check, plan, push, resolver, run_summary, status, trace, traceability, usage_log  # noqa: E402
from pipeline_tools.common import repo_root, to_copilot  # noqa: E402


def role_arg(value: str) -> str:
    if value.lower() in [r.lower() for r in gates.ROLES]:
        return value  # the .ps1 prints the role as typed
    choices = ", ".join(gates.ROLES)
    raise argparse.ArgumentTypeError(f"invalid role {value!r} (choose from {choices})")


def trace_after(kind: str, raw: str, code: int, out: str, err: str, decision_code=None) -> int:
    """Group G: record a guard decision AFTER its stdout, stderr and exit code are written and flushed, so a stalled or
    failing trace write cannot change or delay it. The write gets a 0.2 s budget in a daemon thread; when it is still
    running the process leaves at once with the decision's exit code. Returns the exit code."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass
    try:
        if trace.after_decision(repo_root(), kind, raw, code if decision_code is None else decision_code, out, err):
            os._exit(code)
    except Exception:
        pass
    return code
def emit(obj, text: str, as_json: bool) -> None:
    print(json.dumps(obj, indent=2) if as_json else text)


def main() -> int:
    # Console code pages (cp1252) cannot print every file name; never crash on output.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name: str, help_: str, feature: bool = True, json_flag: bool = True):
        sp = sub.add_parser(name, help=help_)
        if feature:
            sp.add_argument("--feature", type=int, required=True)
        if json_flag:
            sp.add_argument("--json", action="store_true", help="Print JSON instead of text")
        return sp

    add("status", "Show phase, owner, gate and task progress")
    add("gate", "Check the entry gate for a role").add_argument("--role", required=True, type=role_arg)
    add("plan", "Check work plan coverage")
    tr = add("traceability", "List AC/EC IDs with no tagged test")
    tr.add_argument("--strict", action="store_true")
    tr.add_argument("--waive", nargs="*", default=[], help="IDs expected to have no test, e.g. AC-18,AC-19")
    pu = add("push", "Scan outgoing commits for secrets", feature=False)
    pu.add_argument("--range", default="")
    pu.add_argument("--strict", action="store_true")
    add("guard-adr", "Hook helper: ask before editing an accepted ADR", feature=False, json_flag=False).add_argument("--format", choices=["kiro", "copilot"], default="kiro")
    for _n, _h in (("guard-shell", "Hook helper (ADR-008): guard irreversible shell commands"),
                   ("guard-protected", "Hook helper (ADR-008): ask before editing hook, guard or steering files")):
        add(_n, _h, feature=False, json_flag=False).add_argument("--format", choices=["kiro", "copilot"], default="kiro")
    add("guard-selftest", "Check that the ADR-008 guard runs and its hook files are enabled", feature=False)
    pc = add("paths", "Check old-root paths and product names (ADR-012 D4)", feature=False)
    pc.add_argument("--check", action="store_true", required=True)
    pc.add_argument("--force", action="store_true", help="run the old-root check even when the layout is legacy")
    rs = add("run-summary", "Summarise an agent run from Kiro's session files (ADR-009)", feature=False)
    rs.add_argument("--session", default="latest", help="session id or 'latest'")
    rs.add_argument("--from", dest="start", default=None, help="ISO time, inclusive")
    rs.add_argument("--to", dest="end", default=None, help="ISO time, inclusive")
    rs.add_argument("--label", default=None, help="A-Z a-z 0-9 and hyphen, 1 to 40 characters; needed with --write")
    rs.add_argument("--write", action="store_true", help="write sdlc-docs/state/runs/summaries/<date>-<label>.md")
    rs.add_argument("--force", action="store_true", help="report structural problems as warnings, exit 0")

    add("candidates", "Write candidates.md in a workflow folder: signals from state, audit, metrics, gates and trace (recommend-only input)",
        feature=False, json_flag=False).add_argument("workflow", help="workflow id, for example feature-004")

    mb = add("memory-brief", "Print the memory block for a stage (query built from the spec, brief format) and write memory-block.md; the orchestrator pastes it into the architect prompt", json_flag=False)
    mb.add_argument("--role", default="Architect", help="only Architect is supported")
    mb.add_argument("--as-of", required=True, help="YYYY-MM-DD: records after this date are left out (the spec approval date)")
    mb.add_argument("--features", default=None, help="feature filter for the query; default: every other feature folder, plus all")
    ul = add("usage-log", "Write sdlc-docs/usage-log.md: credits per turn and per stage from Kiro's session files", feature=False, json_flag=False)
    ul.add_argument("--session", default="latest", help="session id, or 'latest' (the newest session of this folder, which may not be the one running the command)")
    ul.add_argument("--hook", action="store_true", help="Stop hook mode: read the hook JSON on stdin, print nothing, always exit 0")

    try:
        a = p.parse_args()
    except SystemExit:
        if "--hook" in sys.argv[1:]:
            return 0  # a Stop hook must never fail, even on a bad flag
        raise

    if a.command == "candidates":
        code, msg = candidates.run(repo_root(), a.workflow)
        (sys.stdout if code == 0 else sys.stderr).write(msg + "\n")
        return code
    if a.command == "memory-brief":
        code, msg = memory_brief.run(repo_root(), a.role, a.feature, a.as_of, a.features)
        (sys.stdout if code == 0 else sys.stderr).write(msg + "\n")
        return code
    if a.command == "usage-log":
        text = ""
        if a.hook:
            try:
                if sys.stdin is not None and not sys.stdin.isatty():
                    text = sys.stdin.buffer.read(65536).decode("utf-8-sig", errors="replace")
            except Exception:
                text = ""
        code, msg = usage_log.run(session=a.session, hook=a.hook, stdin_text=text)
        if not a.hook:
            (sys.stdout if code == 0 else sys.stderr).write(msg + "\n")
        return code
    if a.command == "status":
        r, code = status.build_status(a.feature)
        emit(r, status.format_text(r), a.json)
        return code
    if a.command == "gate":
        r = gates.check_gate(a.role, a.feature)
        emit(r, gates.format_text(r), a.json)
        return 0 if r["passed"] else 1
    if a.command == "plan":
        r = plan.check_plan(a.feature)
        emit(r, plan.format_text(r), a.json)
        return 0 if r["passed"] else 1
    if a.command == "traceability":
        r = traceability.check_traceability(a.feature, a.strict, a.waive)
        emit(r, traceability.format_text(r), a.json)
        return 0 if r["passed"] else 1
    if a.command == "push":
        r = push.scan_push(a.range, a.strict)
        emit(r, push.format_text(r), a.json)
        return push.exit_code(r)
    if a.command == "guard-adr":
        # Hook helper: never fail. Decode stdin as UTF-8 regardless of the console code page.
        raw, kiro_out = "", ""
        try:
            raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
            out = adr_guard.guard(raw)
            if out:
                kiro_out = out
                if a.format == "copilot":
                    out = to_copilot(0, out + "\n", "")[1].strip()
                sys.stdout.write(out + "\n")
        except Exception:
            pass
        return trace_after("guard-adr", raw, 0, kiro_out, "")
    if a.command == "run-summary":
        try:
            if a.write and not a.label:
                raise run_summary.SummaryError("--write needs --label")
            if a.label is not None and not run_summary.LABEL_RE.match(a.label):
                raise run_summary.SummaryError("label must be 1 to 40 characters from A-Z, a-z, 0-9 and the hyphen")
            folder = run_summary.find_session(a.session)
            r = run_summary.summarize(folder, start=a.start, end=a.end, force=a.force)
            if a.write and r["exit_code"] == 0:
                path = run_summary.write_summary(r, a.label, resolver.summaries_dir(repo_root()))
                sys.stderr.write(f"written: {path.name}\n")
        except run_summary.SummaryError as e:
            sys.stderr.write(f"run-summary: {e}\n")
            return 2
        emit(r, run_summary.format_text(r), a.json)
        return r["exit_code"]
    if a.command == "paths":
        r = paths_check.check_paths(force=a.force)
        emit(r, paths_check.format_text(r), a.json)
        return 0 if r["passed"] else 1
    if a.command == "guard-selftest":
        r = guard_selftest.run_selftest()
        emit(r, guard_selftest.format_text(r), a.json)
        return 0 if r["passed"] else 1
    if a.command in ("guard-shell", "guard-protected"):
        # ADR-008 hook helpers. Exit 2 denies; JSON on stdout asks. Decode stdin as UTF-8.
        mod = guard_shell if a.command == "guard-shell" else guard_protected
        raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
        code, out, err = mod.run(raw)
        kiro = (code, out, err)  # the decision in the Kiro format, for the trace
        if a.format == "copilot":
            code, out, err = to_copilot(code, out, err)
        if out:
            sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return trace_after(a.command, raw, code, *kiro[1:], decision_code=kiro[0])
    return 2


if __name__ == "__main__":
    sys.exit(main())
