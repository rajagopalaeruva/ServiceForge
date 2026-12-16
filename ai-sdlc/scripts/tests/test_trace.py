"""Fix loop 2, group G items 1 and 2: the trace of a run. The guard trace must never change a decision."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline_tools import common, trace  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[1]
PIPELINE_PY = SCRIPTS / "pipeline.py"
SECRET = "secret-branch-xyz-4711"


def env_for(tmp, on=True):
    return {**os.environ, "AISDLC_TRACE": "1" if on else "0", "AISDLC_TRACE_DIR": str(tmp)}


def shell(cmd):
    return {"hook_event_name": "PreToolUse", "tool_name": "execute_pwsh", "tool_input": {"command": cmd}}


def call(command, payload, env, *extra):
    t0 = time.time()
    p = subprocess.run([sys.executable, str(PIPELINE_PY), command, *extra], input=json.dumps(payload).encode(), capture_output=True,
                       timeout=30, env=env)
    return p.returncode, p.stdout.decode(), p.stderr.decode(), time.time() - t0


def lines(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()] if Path(path).is_file() else []


def open_workflow(tmp, wid="feature-001", stage="design"):
    d = Path(tmp) / "workflows" / wid
    d.mkdir(parents=True)
    (d / "state.json").write_text(json.dumps({"stages": [{"id": "requirements", "status": "done"}, {"id": stage, "status": "in_progress"}]}), encoding="utf-8")
    return d


class GuardTrace(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)
        self.addCleanup(self._t.cleanup)

    def all_text(self):
        return "".join(p.read_text(encoding="utf-8") for p in self.tmp.rglob("*.log"))

    def test_deny_writes_one_line_in_the_open_workflow_without_arguments(self):
        wf = open_workflow(self.tmp)
        code, out, err, _ = call("guard-shell", shell(f"git push origin {SECRET}"), env_for(self.tmp))
        self.assertEqual(code, 2)
        ev = lines(wf / "trace.log")
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["trace_id"], ev[0]["span"], ev[0]["name"]), ("feature-001", "design", "guard-decision"))
        self.assertEqual(ev[0]["attrs"], {"guard": "guard-shell", "tier": "deny", "rule": "IR-1", "tool": "execute_pwsh", "command": "git"})
        self.assertNotIn(SECRET, self.all_text())
        self.assertNotIn("origin", self.all_text())

    def test_ask_writes_one_line_and_no_open_stage_goes_to_the_unassigned_file(self):
        code, out, err, _ = call("guard-shell", shell("git commit -m x"), env_for(self.tmp))
        self.assertEqual(code, 0)
        self.assertIn('"permissionDecision":"ask"', out)
        ev = lines(self.tmp / "trace-unassigned.log")
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["attrs"]["tier"], ev[0]["attrs"]["rule"]), ("ask", "IR-7"))
        self.assertEqual(ev[0]["trace_id"], "-")

    def test_two_open_workflows_go_to_the_unassigned_file(self):
        open_workflow(self.tmp, "feature-001")
        open_workflow(self.tmp, "feature-002")
        call("guard-shell", shell("git push"), env_for(self.tmp))
        self.assertEqual(len(lines(self.tmp / "trace-unassigned.log")), 1)

    def test_a_path_in_the_command_word_is_cut_to_its_basename(self):
        self.assertEqual(trace.command_word(r'& "C:\Users\Jane Doe\tools\git.exe" push'), "git.exe")
        self.assertEqual(trace.command_word(r"C:\tools\git.exe push"), "git.exe")
        self.assertEqual(trace.command_word("/home/jane/bin/mvn -q"), "mvn")
        self.assertEqual(trace.command_word(""), "")
        self.assertEqual(trace.command_word("x" * 80), "other")

    def test_allow_is_counted_in_the_side_file_not_listed_in_the_trace(self):
        wf = open_workflow(self.tmp)
        code, out, err, _ = call("guard-shell", shell("git status"), env_for(self.tmp))
        self.assertEqual((code, out, err), (0, "", ""))
        rows = (self.tmp / "guard-allow.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 1)
        self.assertRegex(rows[0], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ execute_pwsh$")
        self.assertLess(len(rows[0]), 40)
        self.assertFalse((wf / "trace.log").exists())

    def test_the_switch_writes_nothing(self):
        call("guard-shell", shell("git push"), env_for(self.tmp, on=False))
        call("guard-shell", shell("git status"), env_for(self.tmp, on=False))
        self.assertEqual(list(self.tmp.rglob("*.log")), [])

    def test_copilot_format_and_the_adr_guard_produce_an_event(self):
        code, out, err, _ = call("guard-shell", shell("git push"), env_for(self.tmp), "--format", "copilot")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["permissionDecision"], "deny")  # the Copilot answer is unchanged
        ev = lines(self.tmp / "trace-unassigned.log")
        self.assertEqual((ev[0]["attrs"]["tier"], ev[0]["attrs"]["rule"]), ("deny", "IR-1"))  # the trace holds the Kiro-format tier
        accepted = [p for p in common.adr_files(repo_root()) if (common.adr_info(p) and (common.adr_info(p).status or "").startswith("accepted"))]
        if not accepted:
            self.skipTest("no accepted ADR in this repository")
        rel = accepted[0].relative_to(repo_root()).as_posix()
        payload = {"tool_name": "fs_write", "tool_input": {"path": rel, "text": "x"}}
        code, out, err, _ = call("guard-adr", payload, env_for(self.tmp))
        self.assertIn('"permissionDecision":"ask"', out)
        ev = lines(self.tmp / "trace-unassigned.log")
        self.assertEqual((ev[-1]["attrs"]["guard"], ev[-1]["attrs"]["tier"], ev[-1]["attrs"]["rule"], ev[-1]["attrs"]["tool"]),
                         ("guard-adr", "ask", "ADR-accepted", "fs_write"))
        self.assertNotIn(rel, self.all_text())

    def test_the_guard_failure_path_has_its_own_event(self):
        self.assertEqual(trace.classify(2, "", "Blocked by guard (ADR-008): the guard failed and the command contains a risky word. Ask the owner.\n"),
                         ("deny", "guard-failure", "guard-failure"))
        self.assertEqual(trace.classify(0, "", "")[0], "allow")

    def test_tool_name_is_read_from_both_payload_shapes(self):
        self.assertEqual(trace._payload(json.dumps({"tool_name": "execute_pwsh", "tool_input": {"command": "git x"}})), ("execute_pwsh", "git"))
        self.assertEqual(trace._payload(json.dumps({"toolName": "powershell", "toolArgs": {"command": "git x"}})), ("powershell", "git"))
        self.assertEqual(trace._payload("not json"), ("other", ""))


class NeverChangesADecision(unittest.TestCase):
    """A failing, blocked or slow trace write leaves the decision, stdout, stderr and exit code as they were."""
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)
        self.addCleanup(self._t.cleanup)

    def baseline(self, cmd):
        code, out, err, _ = call("guard-shell", shell(cmd), env_for(self.tmp, on=False))
        return code, out, err

    def test_a_write_that_fails_changes_nothing_and_finishes_within_2_s(self):
        (self.tmp / "trace-unassigned.log").mkdir()  # the trace file path is a directory
        for cmd in ("git push origin main", "git commit -m x", "git status"):
            code, out, err, dt = call("guard-shell", shell(cmd), env_for(self.tmp))
            self.assertEqual((code, out, err), self.baseline(cmd), cmd)
            self.assertLess(dt, 2.0, cmd)
        if (self.tmp / "guard-allow.log").exists():
            (self.tmp / "guard-allow.log").unlink()
        (self.tmp / "guard-allow.log").mkdir()  # the allow count cannot be written either
        code, out, err, dt = call("guard-shell", shell("git status"), env_for(self.tmp))
        self.assertEqual((code, out, err), (0, "", ""))

    def test_a_write_that_sleeps_past_the_budget_changes_nothing_and_finishes_within_2_s(self):
        prog = ("import sys, time; sys.path.insert(0, %r); from pipeline_tools import trace; "
                "trace._record = lambda *a: time.sleep(10); import pipeline; sys.argv = ['pipeline', 'guard-shell']; sys.exit(pipeline.main())" % str(SCRIPTS))
        for cmd in ("git push origin main", "git commit -m x", "git status"):
            t0 = time.time()
            p = subprocess.run([sys.executable, "-c", prog], input=json.dumps(shell(cmd)).encode(), capture_output=True, timeout=30,
                               env=env_for(self.tmp))
            dt = time.time() - t0
            self.assertEqual((p.returncode, p.stdout.decode(), p.stderr.decode()), self.baseline(cmd), cmd)
            self.assertLess(dt, 2.0, cmd)

    def test_after_decision_gives_a_slow_write_only_the_budget(self):
        with mock.patch.object(trace, "_record", lambda *a: time.sleep(3)), mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            t0 = time.time()
            running = trace.after_decision(self.tmp, "guard-shell", "{}", 2, "", "x")
            self.assertTrue(running)
            self.assertLess(time.time() - t0, 1.0)

    def test_an_error_in_the_write_is_swallowed(self):
        with mock.patch.object(trace, "_record", side_effect=RuntimeError("x")), mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.assertFalse(trace.after_decision(self.tmp, "guard-shell", "{}", 2, "", "x"))


class AllowCount(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)
        self.addCleanup(self._t.cleanup)
        p = mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"})
        p.start()
        self.addCleanup(p.stop)

    def test_two_processes_appending_at_once_lose_no_line(self):
        prog = ("import sys; sys.path.insert(0, %r); from pathlib import Path; from pipeline_tools import trace; b = Path(%r)\n"
                "for i in range(150): trace._count_allow(b, 'execute_pwsh')" % (str(SCRIPTS), str(self.tmp)))
        procs = [subprocess.Popen([sys.executable, "-c", prog]) for _ in range(4)]
        for pr in procs:
            self.assertEqual(pr.wait(timeout=60), 0)
        self.assertEqual(len((self.tmp / "guard-allow.log").read_text(encoding="utf-8").splitlines()), 600)

    def test_a_fold_during_appends_loses_no_line(self):
        n = 400
        done = threading.Event()

        def appender():
            for _ in range(n):
                trace._count_allow(self.tmp, "execute_pwsh")
            done.set()

        t = threading.Thread(target=appender)
        t.start()
        while not done.is_set():
            trace.fold_allow(self.tmp, "feature-001", {"stages": []})
        t.join()
        trace.fold_allow(self.tmp, "feature-001", {"stages": []})
        total = sum(e["attrs"]["allow"].get("execute_pwsh", 0) for e in lines(self.tmp / "trace-unassigned.log"))
        self.assertEqual(total, n)
        self.assertEqual(list(self.tmp.glob("guard-allow*.log")), [])  # nothing left behind

    def test_the_cap_stops_appending_and_the_fold_says_capped(self):
        with mock.patch.object(trace, "ALLOW_CAP", 100):
            for _ in range(20):
                trace._count_allow(self.tmp, "execute_pwsh")
            size = (self.tmp / "guard-allow.log").stat().st_size
            self.assertLess(size, 100 + 45)
            trace._count_allow(self.tmp, "execute_pwsh")
            self.assertEqual((self.tmp / "guard-allow.log").stat().st_size, size)
            trace.fold_allow(self.tmp, "feature-001", {"stages": []})
        ev = lines(self.tmp / "trace-unassigned.log")
        self.assertTrue(ev[0]["attrs"]["capped"])

    def test_the_fold_attributes_lines_by_time_to_the_stage_windows(self):
        wf = self.tmp / "workflows" / "feature-001"
        wf.mkdir(parents=True)
        state = {"stages": [
            {"id": "requirements", "first_started": "2026-12-14T10:00:00Z", "completed": "2026-12-14T10:10:00Z"},
            {"id": "design", "first_started": "2026-12-14T10:30:00Z", "completed": "2026-12-14T10:40:00Z"}]}
        (self.tmp / "guard-allow.log").write_text("\n".join([
            "2026-12-14T09:59:00Z execute_pwsh",   # before the first stage
            "2026-12-14T10:05:00Z execute_pwsh",   # requirements
            "2026-12-14T10:20:00Z fs_write",       # the wait after requirements completed: still requirements
            "2026-12-14T10:35:00Z execute_pwsh",   # design
            "2026-12-14T10:35:01Z execute_pwsh",   # design
            "2026-12-14T11:00:00Z execute_pwsh",   # after design completed
            "garbage line"]) + "\n", encoding="utf-8")
        trace.fold_allow(self.tmp, "feature-001", state)
        ev = {e["span"]: e["attrs"]["allow"] for e in lines(wf / "trace.log")}
        self.assertEqual(ev, {"requirements": {"execute_pwsh": 1, "fs_write": 1}, "design": {"execute_pwsh": 2}})
        self.assertEqual(lines(self.tmp / "trace-unassigned.log")[0]["attrs"]["allow"], {"execute_pwsh": 2})
        self.assertFalse((self.tmp / "guard-allow.log").exists())

    def test_no_side_file_means_no_event(self):
        trace.fold_allow(self.tmp, "feature-001", {"stages": []})
        self.assertEqual(list(self.tmp.rglob("*.log")), [])

    def test_the_switch_stops_the_fold_and_the_run_commands_event(self):
        (self.tmp / "guard-allow.log").write_text("2026-12-14T10:00:00Z execute_pwsh\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "0"}):
            trace.fold_allow(self.tmp, "feature-001", {"stages": []})
            trace.record_run_commands(self.tmp, [{"name": "t", "exit_code": 0, "seconds": 1.0}])
        self.assertEqual([p.name for p in self.tmp.rglob("*.log")], ["guard-allow.log"])


class RunCommandsEvent(unittest.TestCase):
    def test_one_event_per_command_with_name_exit_seconds_and_counts(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            wf = open_workflow(tmp)
            trace.record_run_commands(Path(tmp), [
                {"name": "backend tests", "command": ["mvn", "-pw", "secret"], "exit_code": 0, "seconds": 12.5, "tail": ["x"],
                 "counts": {"tests": 5, "failures": 0, "skipped": 1}},
                {"name": "build", "exit_code": None, "seconds": 0.1}])
            ev = lines(wf / "trace.log")
            self.assertEqual([e["name"] for e in ev], ["run-commands", "run-commands"])
            self.assertEqual(ev[0]["attrs"], {"command": "backend_tests", "exit": 0, "seconds": 12.5, "counts": {"tests": 5, "failures": 0, "skipped": 1}})
            self.assertEqual(ev[1]["attrs"], {"command": "build", "exit": None, "seconds": 0.1})
            self.assertNotIn("secret", (wf / "trace.log").read_text(encoding="utf-8"))


class GitIgnore(unittest.TestCase):
    def test_the_trace_files_are_ignored_by_git(self):
        root = repo_root()
        for rel in ("sdlc-docs/state/trace-unassigned.log", "sdlc-docs/state/guard-allow.log", "sdlc-docs/state/workflows/feature-001/trace.log",
                    "sdlc-docs/state/guard-allow.fold-1-2.log"):
            try:
                r = subprocess.run(["git", "check-ignore", "-q", "--no-index", rel], cwd=str(root), capture_output=True, timeout=30)
            except OSError:
                self.skipTest("git not available")
            if r.returncode == 128:
                self.skipTest("not a git work tree")
            self.assertEqual(r.returncode, 0, f"{rel} is not ignored: add *.log to .gitignore")


if __name__ == "__main__":
    unittest.main()
