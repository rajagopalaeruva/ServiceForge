"""Fix loop 2, group G items 3 to 5 and the trace summary: stage events, git facts, sub-agent events, metrics.md summary."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import aisdlc  # noqa: E402
from pipeline_tools import trace, usage_log  # noqa: E402
from test_loop2a import Base, T0, T1, cli  # noqa: E402
from test_run_summary import ev, split  # noqa: E402
from test_usage_log import Case, NOW, iso, stage  # noqa: E402

SUB1 = "4e6ce8cd-b9cb-47c0-99e4-bf1a66620776"
SUB2 = "11111111-2222-3333-4444-555555555555"
PROMPT = "SECRET-PROMPT-Z7 do the thing"


def lines(path):
    p = Path(path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


class StageEvents(Base):
    def trace_log(self):
        return lines(self.folder / "trace.log")

    def test_start_done_and_approve_write_one_event_each_with_time_and_commit(self):
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.state("stage-start", "--stage", "requirements", "--commit", "abc1234")
            self.state("stage-done", "--stage", "requirements", "--commit", "abc1234")
            self.state("approve", "--stage", "requirements", "--by", "Owner Name", "--commit", "abc1234")
        ev_ = [e for e in self.trace_log() if e["name"] in trace.STAGE_CMDS]
        self.assertEqual([e["name"] for e in ev_], ["stage-start", "stage-done", "approve"])
        self.assertTrue(all(e["span"] == "requirements" and e["trace_id"] == "feature-001" and e["ts"] == T1 for e in ev_))
        self.assertTrue(all(e["attrs"]["commit"] == "abc1234" for e in ev_))
        self.assertEqual(ev_[2]["attrs"]["approval_at"], T1)
        self.assertNotIn("Owner Name", (self.folder / "trace.log").read_text(encoding="utf-8"))

    def test_the_gate_card_version_and_hash_come_from_the_ledger(self):
        (self.folder / "gates").mkdir()
        files = {"spec.md": "abc"}
        (self.folder / "gates" / "ledger.json").write_text(json.dumps({"entries": [
            {"stage": "requirements", "k": 1, "files": {"spec.md": "old"}},
            {"stage": "requirements", "k": 2, "files": files}]}), encoding="utf-8")
        import hashlib
        want = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:8]
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.state("stage-start", "--stage", "requirements")
            self.state("stage-done", "--stage", "requirements")
        done = next(e for e in self.trace_log() if e["name"] == "stage-done")
        self.assertEqual((done["attrs"]["card_version"], done["attrs"]["card_hash"]), (2, want))
        start = next(e for e in self.trace_log() if e["name"] == "stage-start")
        self.assertNotIn("card_hash", start["attrs"])

    def test_the_switch_writes_nothing_and_the_command_still_works(self):
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "0"}):
            code, out = self.state("stage-start", "--stage", "requirements")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.trace_log(), [])

    def test_a_broken_trace_path_does_not_change_the_command(self):
        (self.folder / "trace.log").mkdir()  # a directory where the file should be
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            code, out = self.state("stage-start", "--stage", "requirements")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load()["stages"][0]["status"], "in_progress")

    def test_delivery_writes_a_git_fact_without_the_url(self):
        self.advance_to("commit", status="in_progress")
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            code, out = self.state("delivery", "--commit", "abc1234def", "--branch", "feature/sla-1", "--base", "main",
                                   "--pr-status", "opened", "--pr-url", "https://example.invalid/secret-token-9")
        self.assertEqual(code, 0, out)
        fact = next(e for e in self.trace_log() if e["name"] == "git-fact")
        self.assertEqual(fact["attrs"], {"commit": "abc1234def", "branch": "feature/sla-1", "base": "main", "pr_status": "opened"})
        self.assertNotIn("secret-token-9", (self.folder / "trace.log").read_text(encoding="utf-8"))

    def test_a_branch_name_with_a_path_is_not_stored(self):
        self.assertIsNone(trace._ref("C:\\Users\\Someone\\x"))
        self.assertIsNone(trace._ref("a/../b"))
        self.assertIsNone(trace._ref("has space"))
        self.assertEqual(trace._ref("framework/loop1-flow1"), "framework/loop1-flow1")
        self.assertIsNone(trace._hex("zzzzzzz"))


class TraceSummary(Base):
    def put(self, name, attrs):
        with open(self.folder / "trace.log", "a", encoding="utf-8", newline="\n") as fh:
            fh.write(trace._event("feature-001", "design", name, attrs))

    def test_counts_and_per_agent_lines(self):
        self.put("guard-decision", {"tier": "deny", "rule": "IR-1"})
        self.put("guard-decision", {"tier": "deny", "rule": "IR-2"})
        self.put("guard-decision", {"tier": "ask", "rule": "IR-3"})
        self.put("guard-failure", {})
        self.put("guard-allow-count", {"allow": {"read_file": 5, "fs_write": 2}})
        self.put("guard-allow-count", {"allow": {"read_file": 1}})
        self.put("run-commands", {"command": "t", "exit": 0})
        self.put("run-commands", {"command": "t", "exit": 1})
        self.put("sub-agent", {"agent": "reviewer-agent", "delegated_credits": 1.5})
        self.put("sub-agent", {"agent": "reviewer-agent", "delegated_credits": 0.5, "approximate": True})
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            text = trace.trace_summary(trace.state_dir(self.root), "feature-001")
        self.assertIn("deny 2, ask 1, allow 8 (counted, not listed), guard failures 1", text)
        self.assertIn("Command runs: 2 (1 with a non-zero exit)", text)
        self.assertIn("Sub-agents: 2, delegated credits 2.00 (approximate", text)
        self.assertIn("  - reviewer-agent: 2 run(s), 2.00 credits", text)

    def test_no_trace_file_or_switch_off_gives_nothing(self):
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.assertEqual(trace.trace_summary(trace.state_dir(self.root), "feature-001"), "")
        self.put("run-commands", {"command": "t", "exit": 0})
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "0"}):
            self.assertEqual(trace.trace_summary(trace.state_dir(self.root), "feature-001"), "")

    def test_the_block_is_appended_once_after_the_header(self):
        self.put("run-commands", {"command": "t", "exit": 0})
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            aisdlc._trace_summary(self.root, self.folder, self.load())
            aisdlc._trace_summary(self.root, self.folder, self.load())
        text = (self.folder / "metrics.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("## Trace summary (feature-001)"), 1)
        self.assertTrue(text.startswith("# "), text[:40])

    def test_the_block_is_written_when_the_workflow_turns_done(self):
        self.put("run-commands", {"command": "t", "exit": 0})
        s = self.load()
        defn = aisdlc.st.definition(HERE.parents[1], "feature", s["workflow"]["version"])
        self.advance_to(defn[-1]["id"], status="in_progress")
        self.state("delivery", "--base", "main")  # the last stage (pull-request) needs delivery.base
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.assertFalse((self.folder / "metrics.md").exists())
            code, out = self.state("stage-done", "--stage", defn[-1]["id"])
            if defn[-1]["approval"]:
                self.state("approve", "--stage", defn[-1]["id"], "--by", "Owner",
                           "--accept-not-ready", "fixture has no spec; the card is not under test here")  # F6-5
        self.assertEqual(self.load()["status"], "done", out)
        self.assertIn("## Trace summary (feature-001)", (self.folder / "metrics.md").read_text(encoding="utf-8"))


class SubAgentEvents(Case):
    def events(self, extra=None):
        return [ev(1, type="session_start"),
                split(1, 0.5, 0, 0.01),
                ev(10, type="sub_agent_start", subSessionId=SUB1, subAgentName="reviewer-agent", prompt=PROMPT),
                split(20, 0.5, 2.25, 0.01),
                ev(21, type="sub_agent_complete", subSessionId=SUB1, status="success", response=PROMPT),
                ] + (extra or [])

    def setup_run(self, events=None):
        self.workflow("feature-001", [stage("design", first=iso(5), completed=iso(50))])
        return self.session(events or self.events())

    def trace_events(self):
        return lines(self.root / "sdlc-docs" / "state" / "workflows" / "feature-001" / "trace.log")

    def test_credits_are_the_growth_of_the_delegated_split(self):
        self.setup_run()
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        subs = [e for e in self.trace_events() if e["name"] == "sub-agent"]
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0]["span"], "design")
        a = subs[0]["attrs"]
        self.assertEqual((a["agent"], a["status"], a["delegated_credits"], a["seconds"], a["sub"]), ("reviewer-agent", "success", 2.25, 11.0, SUB1))
        self.assertEqual((a["start"], a["end"]), (iso(10), iso(21)))
        self.assertNotIn("approximate", a)

    def test_no_prompt_or_response_text_reaches_a_file(self):
        self.setup_run()
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        for p in (self.root / "sdlc-docs").rglob("*"):
            if p.is_file():
                self.assertNotIn("SECRET-PROMPT-Z7", p.read_text(encoding="utf-8", errors="replace"), p.name)

    def test_a_second_run_adds_nothing(self):
        self.setup_run()
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
            self.run_log()
        self.assertEqual(len([e for e in self.trace_events() if e["name"] == "sub-agent"]), 1)

    def test_overlapping_runs_are_marked_approximate(self):
        extra = [ev(12, type="sub_agent_start", subSessionId=SUB2, subAgentName="semantic_reviewer", prompt="x"),
                 ev(25, type="sub_agent_complete", subSessionId=SUB2, status="success")]
        self.setup_run(self.events(extra))
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        subs = [e["attrs"] for e in self.trace_events() if e["name"] == "sub-agent"]
        self.assertEqual(len(subs), 2)
        self.assertTrue(all(a.get("approximate") for a in subs))

    def test_a_run_without_a_complete_event_is_skipped_until_it_finishes(self):
        events = [e for e in self.events() if e[1].get("type") != "sub_agent_complete"]
        self.setup_run(events)
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        self.assertEqual([e for e in self.trace_events() if e["name"] == "sub-agent"], [])

    def test_a_run_outside_every_stage_goes_to_the_unassigned_file(self):
        self.workflow("feature-001", [stage("design", first=iso(30), completed=iso(50))])
        self.session(self.events())
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        un = lines(self.root / "sdlc-docs" / "state" / "trace-unassigned.log")
        self.assertEqual([e["name"] for e in un], ["sub-agent"])

    def test_the_switch_writes_nothing_and_the_log_is_still_written(self):
        self.setup_run()
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "0"}):
            code, _ = self.run_log()
        self.assertEqual(code, 0)
        self.assertEqual(self.trace_events(), [])
        self.assertTrue((self.root / "sdlc-docs" / "usage-log.md").is_file())

    def test_a_broken_trace_file_does_not_stop_the_usage_log_in_hook_mode(self):
        self.setup_run()
        (self.root / "sdlc-docs" / "state" / "workflows" / "feature-001" / "trace.log").mkdir()
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            code, _ = self.run_log(hook=True)
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "sdlc-docs" / "usage-log.md").is_file())

    def test_a_bad_sub_session_id_is_ignored(self):
        events = [e if e[1].get("subSessionId") is None else (e[0], {**e[1], "subSessionId": "bad id!"}) for e in self.events()]
        self.setup_run(events)
        with mock.patch.dict(os.environ, {"AISDLC_TRACE": "1"}):
            self.run_log()
        self.assertEqual([e for e in self.trace_events() if e["name"] == "sub-agent"], [])


if __name__ == "__main__":
    unittest.main()
