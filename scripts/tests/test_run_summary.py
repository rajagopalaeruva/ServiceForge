"""Tests for `run-summary` (ADR-009), written from the ADR and the agreed interface only.

All fixtures are synthetic and built in a temp folder; no real Kiro session file is read.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools import run_summary  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402

MARKER = "SECRETMARKER-1234"
SID = "sess_0f1e2d3c-4b5a-6978-8a9b-0c1d2e3f4a5b"
SID2 = "sess_aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
FORMAT_MSG = "Kiro session format changed; summary may be wrong"
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,40}$")
PIPELINE = Path(__file__).resolve().parents[1] / "pipeline.py"


def T(sec):
    return "2026-11-25T10:00:%02d.000Z" % sec


def ev(sec, **payload):
    return (T(sec), payload)


def call(sec, cid, tool, turn, **args):
    return ev(sec, type="tool_call", toolCallId=cid, toolName=tool, args=args, turnId=turn)


def result(sec, cid, turn, success=True, status="completed", content="ok"):
    return ev(sec, type="tool_result", toolCallId=cid, success=success, status=status, content=content, turnId=turn)


def usage(sec, turn, credits, elapsed):
    return ev(sec, type="usage_summary", turnId=turn, elapsedTime=elapsed,
              promptTurnSummaries=[{"unit": "credit", "unitPlural": "credits", "usage": credits,
                                    "usedTools": ["read_file"]}])


def ctx(sec, pct):
    return ev(sec, type="session_metadata", key="contextUsage", value={"usagePercentage": pct})


def split(sec, main, delegated, auxiliary):
    return ev(sec, type="session_metadata", key="creditSplit",
              value={"main": main, "delegated": delegated, "auxiliary": auxiliary})


BRIEF = "b" * 120


def happy_events():
    """Three turns. Credits per turn 0.5, 1.0, 1.5; creditSplit totals 0.5, 1.75, 3.75."""
    return [
        ev(1, type="session_start"),
        ev(1, type="user", content="hello"),
        ev(2, type="turn_start", turnId="t1"),
        ev(3, type="assistant", reasoningModelId="model-a", content="hi"),
        call(3, "c1", "read_file", "t1", path="AGENTS.md"),
        result(3, "c1", "t1"),
        call(4, "c2", "read_file", "t1", path="AGENTS.md"),
        result(4, "c2", "t1"),
        call(4, "c3", "execute_pwsh", "t1", command="git status"),
        result(4, "c3", "t1", success=False, status="failed", content="boom"),
        usage(5, "t1", 0.5, 1000),
        ctx(5, 10.0),
        split(5, 0.5, 0.0, 0.0),
        ev(5, type="turn_end", turnId="t1"),
        # turn 2 starts exactly on the window start used below
        ev(10, type="user", content="next"),
        ev(10, type="turn_start", turnId="t2"),
        call(11, "c4", "execute_bash", "t2", command="ls -la"),
        result(11, "c4", "t2", success=False, status="denied", content="user refused"),
        call(11, "c5", "execute_pwsh", "t2", command="py scripts/x.py"),
        result(11, "c5", "t2", success=False, status="denied",
               content="Blocked by guard rule IR-1 (ADR-008): not allowed"),
        ev(12, type="sub_agent_start", subAgentName="general-task-execution", subSessionId="s1", prompt=BRIEF),
        ev(13, type="sub_agent_complete", subSessionId="s1", status="success"),
        ev(13, type="ContextualHookInvoked", name="guard-shell", status="completed"),
        ev(13, type="ContextualHookInvoked", name="guard-shell", status="completed"),
        usage(14, "t2", 1.0, 2000),
        ctx(14, 20.0),
        split(14, 1.5, 0.25, 0.0),
        ev(14, type="turn_end", turnId="t2"),
        ev(20, type="user", content="last"),
        ev(20, type="turn_start", turnId="t3"),
        call(21, "c6", "str_replace", "t3", path="a.txt"),
        result(21, "c6", "t3"),
        usage(22, "t3", 1.5, 3000),
        ctx(22, 15.0),
        split(22, 3.0, 0.25, 0.5),
        ev(22, type="turn_end", turnId="t3"),
    ]


def make_session(kiro_home, workspace_paths, events, sid=SID, ws="ws-1", schema="1.0.0",
                 data_version=1, raw_after=(), trailing=None, mtime=None):
    folder = Path(kiro_home) / "sessions" / ws / sid
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"schemaVersion": schema, "dataModelVersion": data_version, "id": sid,
            "workspacePaths": list(workspace_paths), "modelId": "model-a", "status": "idle"}
    (folder / "session.json").write_text(json.dumps(meta), encoding="utf-8")
    lines = [json.dumps({"id": "e%d" % i, "timestamp": ts, "payload": p}) for i, (ts, p) in enumerate(events)]
    lines.extend(raw_after)
    text = "\n".join(lines) + "\n"
    if trailing:
        text += trailing
    msgs = folder / "messages.jsonl"
    msgs.write_bytes(text.encode("utf-8"))
    if mtime is not None:
        os.utime(msgs, (mtime, mtime))
    return folder


def privacy_events():
    evs = happy_events()
    evs += [
        ev(30, type="user", content=MARKER, text=MARKER, message=MARKER),
        ev(30, type="assistant", reasoningModelId="model-a", content=MARKER, text=MARKER),
        call(31, "p1", "fs_write", "t3", path="notes.txt", content=MARKER, text=MARKER),
        result(31, "p1", "t3", content=MARKER),
        call(31, "p2", "execute_pwsh", "t3", command="NAME=%s rm x" % MARKER),
        result(31, "p2", "t3", content=MARKER),
        call(31, "p3", "execute_pwsh", "t3", command="C:\\tools\\%s\\run.exe arg" % MARKER),
        result(31, "p3", "t3", content=MARKER),
        call(31, "p4", "execute_bash", "t3", command="/usr/%s/bin/x --flag" % MARKER),
        result(31, "p4", "t3", success=False, status="failed", content=MARKER),
        call(32, "p5", "read_file", "t3", path="C:\\Users\\other\\%s\\f.txt" % MARKER),
        result(32, "p5", "t3", content=MARKER),
        call(32, "p6", "read_file", "t3", path="C:\\Users\\other\\%s\\f.txt" % MARKER),
        result(32, "p6", "t3", content=MARKER),
        call(32, "p7", "tool %s" % MARKER, "t3", path="AGENTS.md", query=MARKER),
        result(32, "p7", "t3", success=False, status="failed", content=MARKER),
        call(33, "p8", "execute_pwsh", "t3", command="py x.py"),
        result(33, "p8", "t3", success=False, status="denied",
               content="Blocked by guard rule IR-1 (ADR-008): %s" % MARKER),
        ev(34, type="sub_agent_start", subAgentName="bad name %s" % MARKER, subSessionId="s9", prompt=MARKER),
        ev(35, type="sub_agent_complete", subSessionId="s9", status="success"),
        ev(35, type="ContextualHookInvoked", name="Hook %s!" % MARKER, status="completed"),
    ]
    return evs


def collect_names(result_dict):
    t = result_dict["tools"]
    names = []
    for k in ("calls", "failed", "denied", "shell_commands"):
        names += list(t[k].keys())
    return names


class TempCase(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self.home = self.tmp / "kiro"
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.out = self.tmp / "summaries"

    def session(self, events=None, **kw):
        return make_session(self.home, [str(self.root)], happy_events() if events is None else events, **kw)

    def summarize(self, events=None, **kw):
        sk = {k: kw.pop(k) for k in list(kw) if k in ("schema", "data_version", "raw_after", "trailing", "sid")}
        folder = self.session(events, **sk)
        return run_summary.summarize(folder, root=self.root, **kw)


class HappyPath(TempCase):
    def test_numbers(self):
        r = self.summarize()
        self.assertEqual(r["session"], SID)
        self.assertEqual(r["window"], {"start": None, "end": None})
        self.assertEqual(r["models"], ["model-a"])
        self.assertEqual(r["lines"], {"total": len(happy_events()), "skipped": 0, "unknown": 0})
        self.assertEqual(r["turns"], 3)
        self.assertEqual(r["human_messages"], 3)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["warnings"], [])
        self.assertEqual(r["exit_code"], 0)

    def test_cost(self):
        c = self.summarize()["cost"]
        self.assertAlmostEqual(c["main"], 3.0)
        self.assertAlmostEqual(c["delegated"], 0.25)
        self.assertAlmostEqual(c["auxiliary"], 0.5)
        self.assertAlmostEqual(c["total"], 3.75)
        pt = c["per_turn"]
        self.assertEqual(pt["count"], 3)
        self.assertAlmostEqual(pt["min"], 0.5)
        self.assertAlmostEqual(pt["median"], 1.0)
        self.assertAlmostEqual(pt["max"], 1.5)
        self.assertAlmostEqual(pt["first_third_mean"], 0.5)
        self.assertAlmostEqual(pt["last_third_mean"], 1.5)
        self.assertAlmostEqual(c["context_pct_end"], 15.0)
        self.assertAlmostEqual(c["context_pct_peak"], 20.0)
        self.assertIn("elapsed_ms", c)

    def test_tools_and_join(self):
        t = self.summarize()["tools"]
        self.assertEqual(t["calls"], {"read_file": 2, "execute_pwsh": 2, "execute_bash": 1, "str_replace": 1})
        self.assertEqual(t["failed"], {"execute_pwsh": 1})
        self.assertEqual(t["denied"], {"execute_bash": 1, "execute_pwsh": 1})
        self.assertEqual(t["shell_commands"], {"git": 1, "ls": 1, "py": 1})
        self.assertEqual(t["repeated_reads"], {"AGENTS.md": 2})

    def test_sub_agents_hooks_guard(self):
        r = self.summarize()
        self.assertEqual(r["sub_agents"]["count"], 1)
        self.assertEqual(r["sub_agents"]["brief_chars"], {"min": 120, "median": 120, "max": 120})
        self.assertEqual(r["sub_agents"]["statuses"], {"success": 1})
        self.assertEqual(r["hooks"]["invocations"], {"guard-shell": 2})
        self.assertEqual(r["hooks"]["guard_denials"], {"IR-1": 1})

    def test_session_other_when_folder_name_is_not_a_session_id(self):
        r = self.summarize(sid="not-a-session")
        self.assertEqual(r["session"], "<other>")

    def test_absolute_path_inside_repo_is_repo_relative(self):
        inside = str(self.root / "docs" / "a.md")
        evs = happy_events() + [
            call(30, "r1", "read_file", "t3", path=inside), result(30, "r1", "t3"),
            call(30, "r2", "read_file", "t3", path=inside), result(30, "r2", "t3"),
        ]
        r = self.summarize(evs)
        norm = {k.replace("\\", "/"): v for k, v in r["tools"]["repeated_reads"].items()}
        self.assertEqual(norm.get("docs/a.md"), 2)
        self.assertNotIn(str(self.root), json.dumps(r))

    def test_no_data_gives_zero_numbers(self):
        r = self.summarize([])
        self.assertEqual(r["turns"], 0)
        self.assertEqual(r["human_messages"], 0)
        self.assertEqual(r["cost"]["total"], 0)
        self.assertEqual(r["cost"]["per_turn"]["count"], 0)
        self.assertEqual(r["sub_agents"]["count"], 0)
        self.assertEqual(r["tools"]["calls"], {})


class TimeWindows(TempCase):
    def test_start_and_end_exclude_lines_inclusive_bounds(self):
        r = self.summarize(start=T(10), end=T(15))
        self.assertEqual(r["window"], {"start": T(10), "end": T(15)})
        self.assertEqual(r["turns"], 1)
        self.assertEqual(r["human_messages"], 1)
        self.assertEqual(r["tools"]["calls"], {"execute_bash": 1, "execute_pwsh": 1})
        self.assertEqual(r["tools"]["repeated_reads"], {})
        self.assertEqual(r["tools"]["failed"], {})
        self.assertEqual(r["tools"]["denied"], {"execute_bash": 1, "execute_pwsh": 1})
        self.assertEqual(r["sub_agents"]["count"], 1)
        self.assertEqual(r["hooks"]["invocations"], {"guard-shell": 2})
        self.assertEqual(r["cost"]["per_turn"]["count"], 1)
        self.assertAlmostEqual(r["cost"]["per_turn"]["max"], 1.0)
        self.assertEqual(r["exit_code"], 0)

    def test_credit_split_is_difference_of_snapshots(self):
        c = self.summarize(start=T(10), end=T(15))["cost"]
        self.assertAlmostEqual(c["main"], 1.0)
        self.assertAlmostEqual(c["delegated"], 0.25)
        self.assertAlmostEqual(c["auxiliary"], 0.0)
        self.assertAlmostEqual(c["total"], 1.25)

    def test_end_only_window_starts_from_zero(self):
        r = self.summarize(end=T(15))
        self.assertEqual(r["turns"], 2)
        c = r["cost"]
        self.assertAlmostEqual(c["main"], 1.5)
        self.assertAlmostEqual(c["delegated"], 0.25)
        self.assertAlmostEqual(c["total"], 1.75)

    def test_start_only_window(self):
        r = self.summarize(start=T(20))
        self.assertEqual(r["turns"], 1)
        c = r["cost"]
        self.assertAlmostEqual(c["main"], 1.5)
        self.assertAlmostEqual(c["delegated"], 0.0)
        self.assertAlmostEqual(c["auxiliary"], 0.5)
        self.assertAlmostEqual(c["total"], 2.0)


class FormatAndStructure(TempCase):
    def test_wrong_schema_version_is_an_error(self):
        r = self.summarize(schema="2.0.0")
        self.assertIn(FORMAT_MSG, r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_wrong_data_model_version_is_an_error(self):
        r = self.summarize(data_version=2)
        self.assertIn(FORMAT_MSG, r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_force_turns_error_into_warning(self):
        r = self.summarize(schema="2.0.0", force=True)
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["errors"], [])
        self.assertIn(FORMAT_MSG, r["warnings"])
        self.assertIn(FORMAT_MSG, run_summary.format_text(r))

    def test_truncated_last_line_is_skipped_and_counted(self):
        r = self.summarize(trailing='{"id":"zz","timestamp":"2026-11-25T10:00:40.000Z","payload":{"type":"tu')
        self.assertEqual(r["lines"]["skipped"], 1)
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["turns"], 3)

    def test_unknown_event_type_is_counted(self):
        evs = happy_events()
        evs.insert(6, ev(4, type="mystery_event", foo="bar"))
        r = self.summarize(evs)
        self.assertEqual(r["lines"]["unknown"], 1)
        self.assertEqual(r["exit_code"], 0)

    def test_known_but_unused_types_are_not_unknown(self):
        evs = happy_events() + [
            ev(30, type="session_event"), ev(30, type="steering_inclusion"), ev(30, type="agent_note"),
            ev(30, type="pending_interaction"), ev(30, type="interaction_resolved"),
        ]
        r = self.summarize(evs)
        self.assertEqual(r["lines"]["unknown"], 0)

    def test_no_usage_summary_is_an_error(self):
        evs = [e for e in happy_events() if e[1]["type"] != "usage_summary"]
        r = self.summarize(evs)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_renamed_usage_summary_is_an_error(self):
        evs = []
        for ts, p in happy_events():
            if p["type"] == "usage_summary":
                p = dict(p, type="usage_summary_renamed")
            evs.append((ts, p))
        r = self.summarize(evs)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_turns_but_zero_credits_is_an_error(self):
        evs = []
        for ts, p in happy_events():
            if p["type"] == "usage_summary":
                p = dict(p, promptTurnSummaries=[{"unit": "credit", "usage": 0, "usedTools": []}])
            if p["type"] == "session_metadata" and p["key"] == "creditSplit":
                p = dict(p, value={"main": 0, "delegated": 0, "auxiliary": 0})
            evs.append((ts, p))
        r = self.summarize(evs)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_no_tool_call_is_an_error(self):
        evs = [e for e in happy_events() if e[1]["type"] not in ("tool_call", "tool_result")]
        r = self.summarize(evs)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_no_turn_start_is_an_error(self):
        evs = [e for e in happy_events() if e[1]["type"] != "turn_start"]
        r = self.summarize(evs)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_more_than_ten_percent_unknown_is_an_error(self):
        evs = happy_events() + [ev(30, type="mystery_event") for _ in range(10)]
        r = self.summarize(evs)
        self.assertEqual(r["lines"]["unknown"], 10)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)

    def test_more_than_ten_percent_unreadable_is_an_error(self):
        r = self.summarize(raw_after=["this is not json"] * 10)
        self.assertEqual(r["lines"]["skipped"], 10)
        self.assertTrue(r["errors"])
        self.assertEqual(r["exit_code"], 3)


class FindSession(TempCase):
    def test_by_id_and_case_and_slash_insensitive_match(self):
        weird = str(self.root).upper().replace("\\", "/")
        folder = make_session(self.home, [weird], happy_events())
        found = run_summary.find_session(SID, kiro_home=self.home, root=self.root)
        self.assertEqual(Path(found).resolve(), folder.resolve())

    def test_latest_picks_most_recent_matching_session(self):
        old = make_session(self.home, [str(self.root)], happy_events(), sid=SID, mtime=1_700_000_000)
        new = make_session(self.home, [str(self.root)], happy_events(), sid=SID2, ws="ws-2", mtime=1_700_100_000)
        make_session(self.home, [str(self.tmp / "other-repo")], happy_events(),
                     sid="sess_11111111-2222-3333-4444-555555555555", ws="ws-3", mtime=1_700_900_000)
        found = run_summary.find_session("latest", kiro_home=self.home, root=self.root)
        self.assertEqual(Path(found).resolve(), new.resolve())
        self.assertNotEqual(Path(found).resolve(), old.resolve())

    def test_no_match_raises(self):
        make_session(self.home, [str(self.tmp / "other-repo")], happy_events())
        with self.assertRaises(run_summary.SummaryError):
            run_summary.find_session("latest", kiro_home=self.home, root=self.root)
        with self.assertRaises(run_summary.SummaryError):
            run_summary.find_session(SID, kiro_home=self.home, root=self.root)

    def test_unknown_id_raises_without_echoing_it(self):
        self.session()
        with self.assertRaises(run_summary.SummaryError) as cm:
            run_summary.find_session("sess_%s" % MARKER, kiro_home=self.home, root=self.root)
        self.assertNotIn(MARKER, str(cm.exception))

    def test_missing_kiro_home_raises(self):
        with self.assertRaises(run_summary.SummaryError):
            run_summary.find_session("latest", kiro_home=self.tmp / "nope", root=self.root)


class Determinism(TempCase):
    def test_same_input_same_output(self):
        folder = self.session()
        a = run_summary.summarize(folder, root=self.root)
        b = run_summary.summarize(folder, root=self.root)
        self.assertEqual(a, b)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertEqual(run_summary.format_text(a), run_summary.format_text(b))

    def test_text_is_a_string_with_key_numbers(self):
        text = run_summary.format_text(self.summarize())
        self.assertIsInstance(text, str)
        self.assertIn("3.75", text)


class WriteSummary(TempCase):
    def test_writes_dated_file_with_text(self):
        r = self.summarize()
        path = run_summary.write_summary(r, "baseline-1", self.out)
        self.assertTrue(path.is_file())
        self.assertEqual(path.parent.resolve(), self.out.resolve())
        self.assertRegex(path.name, r"^\d{4}-\d{2}-\d{2}-baseline-1\.md$")
        body = path.read_text(encoding="utf-8")
        self.assertIn(run_summary.format_text(r), body)
        self.assertIn("#", body)

    def test_label_validation(self):
        r = self.summarize()
        for bad in ("", "bad label", "a/b", "..\\x", "a_b", "x" * 41, "bad %s!" % MARKER):
            with self.subTest(bad):
                with self.assertRaises(run_summary.SummaryError) as cm:
                    run_summary.write_summary(r, bad, self.out)
                self.assertNotIn(MARKER, str(cm.exception))
        self.assertTrue(run_summary.write_summary(r, "x" * 40, self.out).is_file())

    def test_existing_file_is_not_overwritten(self):
        r = self.summarize()
        path = run_summary.write_summary(r, "once", self.out)
        path.write_text("keep me", encoding="utf-8")
        with self.assertRaises(run_summary.SummaryError):
            run_summary.write_summary(r, "once", self.out)
        self.assertEqual(path.read_text(encoding="utf-8"), "keep me")


class Privacy(TempCase):
    def assert_clean(self, text, where):
        self.assertNotIn(MARKER, text, where)

    def test_marker_absent_from_module_outputs(self):
        folder = make_session(self.home, [str(self.root)], privacy_events(),
                              raw_after=['{"id": "x", %s not json' % MARKER])
        r = run_summary.summarize(folder, root=self.root)
        self.assertEqual(r["lines"]["skipped"], 1)
        self.assertEqual(r["exit_code"], 0, r["errors"])
        self.assert_clean(run_summary.format_text(r), "format_text")
        self.assert_clean(json.dumps(r), "json")
        path = run_summary.write_summary(r, "privacy", self.out)
        self.assert_clean(path.read_text(encoding="utf-8"), "written file")

    def test_names_follow_the_allowlist(self):
        folder = make_session(self.home, [str(self.root)], privacy_events())
        r = run_summary.summarize(folder, root=self.root)
        for name in collect_names(r):
            self.assertTrue(name == "<other>" or NAME_RE.match(name), name)
        # NAME=marker rm x, a path with the marker, and /usr/<marker>/bin/x
        self.assertEqual(r["tools"]["shell_commands"].get("<other>"), 3)
        self.assertEqual(r["tools"]["shell_commands"].get("git"), 1)
        for key in r["tools"]["repeated_reads"]:
            self.assertNotIn(":", key)
            self.assertNotIn("Users", key)

    def test_guard_denial_text_is_counted_by_rule_only(self):
        folder = make_session(self.home, [str(self.root)], privacy_events())
        r = run_summary.summarize(folder, root=self.root)
        self.assertEqual(r["hooks"]["guard_denials"], {"IR-1": 2})

    def test_marker_in_schema_version_is_not_echoed(self):
        for force in (False, True):
            with self.subTest(force=force):
                folder = make_session(self.home, [str(self.root)], happy_events(), schema=MARKER)
                r = run_summary.summarize(folder, root=self.root, force=force)
                self.assertIn(FORMAT_MSG, r["errors"] + r["warnings"])
                self.assert_clean(json.dumps(r), "json")
                self.assert_clean(run_summary.format_text(r), "text")

    def test_marker_in_invalid_label_is_not_echoed_by_write_summary(self):
        r = self.summarize()
        with self.assertRaises(run_summary.SummaryError) as cm:
            run_summary.write_summary(r, "bad %s!" % MARKER, self.out)
        self.assert_clean(str(cm.exception), "exception")
        if self.out.exists():
            for p in self.out.iterdir():
                self.assert_clean(p.name, "file name")


class Cli(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.home = Path(td.name) / "kiro"
        self.root = repo_root()

    def run_cli(self, *args):
        env = dict(os.environ, KIRO_HOME=str(self.home), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, str(PIPELINE), "run-summary", *args], env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)

    def make(self, events, **kw):
        return make_session(self.home, [str(self.root)], events, **kw)

    def test_json_output_and_exit_zero(self):
        self.make(happy_events())
        p = self.run_cli("--session", SID, "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["turns"], 3)
        self.assertAlmostEqual(data["cost"]["total"], 3.75)
        self.assertEqual(data["exit_code"], 0)

    def test_latest_text_output(self):
        self.make(happy_events())
        p = self.run_cli("--session", "latest")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("3.75", p.stdout)

    def test_text_output_is_deterministic(self):
        self.make(happy_events())
        a = self.run_cli("--session", SID)
        b = self.run_cli("--session", SID)
        self.assertEqual(a.stdout, b.stdout)

    def test_unknown_session_exits_2_without_traceback(self):
        self.make(happy_events())
        p = self.run_cli("--session", "sess_%s" % MARKER)
        self.assertEqual(p.returncode, 2)
        self.assertTrue(p.stderr.strip())
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotIn(MARKER, p.stdout + p.stderr)

    def test_format_change_exits_3_and_force_exits_0(self):
        self.make(happy_events(), schema="2.0.0")
        p = self.run_cli("--session", SID)
        self.assertEqual(p.returncode, 3)
        self.assertIn(FORMAT_MSG, p.stdout + p.stderr)
        f = self.run_cli("--session", SID, "--force")
        self.assertEqual(f.returncode, 0, f.stderr)
        self.assertIn(FORMAT_MSG, f.stdout + f.stderr)

    def test_marker_absent_from_cli_output(self):
        self.make(privacy_events(), raw_after=['{"id": "x", %s not json' % MARKER])
        for args in (("--session", SID), ("--session", SID, "--json"), ("--session", "latest", "--json")):
            with self.subTest(args):
                p = self.run_cli(*args)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertNotIn(MARKER, p.stdout)
                self.assertNotIn(MARKER, p.stderr)

    def test_marker_in_schema_version_and_label_not_echoed(self):
        self.make(happy_events(), schema=MARKER)
        for args in (("--session", SID), ("--session", SID, "--json"), ("--session", SID, "--force")):
            with self.subTest(args):
                p = self.run_cli(*args)
                self.assertNotIn(MARKER, p.stdout)
                self.assertNotIn(MARKER, p.stderr)
        for extra in ((), ("--json",)):
            p = self.run_cli("--session", SID, "--label", "bad %s!" % MARKER, *extra)
            self.assertNotIn(MARKER, p.stdout)
            self.assertNotIn(MARKER, p.stderr)
            self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
