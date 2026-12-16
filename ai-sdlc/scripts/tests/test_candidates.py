"""Final pass step 3: candidate finder (`pipeline_tools/candidates.py`, `pipeline.py candidates`)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pipeline_tools import candidates as c  # noqa: E402
SECRET = "SECRET-NOTE-Q9 do not copy"
def stage(sid, status="done", attempts=1, rework=0, approval="approved", note="", started=None, completed=None):
    return {"id": sid, "status": status, "attempts": attempts, "rework_cycles": rework, "approval": {"state": approval},
            "note": note, "started": started, "completed": completed}
def state(stages, status="done"):
    return json.dumps({"id": "feature-009", "status": status, "created": "2026-12-01T00:00:00Z", "updated": "2026-12-02T00:00:00Z",
                       "stages": stages})
def ev(span, name, **attrs):
    return json.dumps({"ts": "2026-12-01T10:00:00Z", "trace_id": "feature-009", "span": span, "name": name, "attrs": attrs})
def card(result="READY", review="0 run(s), limit 1 (advisory)", blockers=0, majors=0, waivers="none"):
    return (f"GATE CARD  feature-009  stage x  attempt 1  version v1 (abcd1234)\nResult: {result}\n"
            f"Review of this version: {review}\nOpen Blockers ({blockers}):\nOpen Majors ({majors}):\n"
            f"Waivers needing owner sign-off: {waivers}\n")
def sigs(files):
    return [r["signal"] for r in c.build(files)]
class Signals(unittest.TestCase):
    def test_s1_rework_attempts_rejected(self):
        rows = [r for r in c.build({"state.json": state([stage("a", attempts=3, rework=2), stage("b"), stage("d", approval="rejected")])})
                if r["signal"] == "S1"]
        self.assertEqual([(r["signal"], r["stage"]) for r in rows], [("S1", "a"), ("S1", "d")])   # b: attempts 1; e below: attempts alone
        self.assertEqual([r for r in c.build({"state.json": state([stage("e", attempts=4)])}) if r["signal"] == "S1"], [])
        self.assertIn("rework_cycles 2, attempts 3", rows[0]["numbers"])
        self.assertIn("approval rejected", rows[1]["numbers"])
    def test_s2_guard_per_rule_and_failure(self):
        log = "\n".join([ev("build", "guard-decision", tier="deny", rule="IR-2", tool="shell"),
                         ev("build", "guard-decision", tier="deny", rule="IR-2", tool="shell"),
                         ev("build", "guard-decision", tier="ask", rule="IR-5", tool="write"),
                         ev("build", "guard-decision", tier="allow", rule="", tool="read"),
                         ev("test", "guard-failure", tier="deny", rule="guard-failure", tool="shell")])
        rows = [r for r in c.build({"trace.log": log}) if r["signal"] == "S2"]
        self.assertEqual(len(rows), 3)
        self.assertTrue(any("IR-2, 2 time(s)" in r["numbers"] and r["evidence"] == "trace.log lines 1,2" for r in rows))
    def test_s3_nonzero_commands_only(self):
        log = "\n".join([ev("validation", "run-commands", command="backend-tests", exit=0),
                         ev("validation", "run-commands", command="frontend-build", exit=-4058)])
        rows = c.build({"trace.log": log})
        self.assertEqual([(r["signal"], r["numbers"]) for r in rows], [("S3", "command frontend-build, exit -4058, 1 time(s)")])
    def test_s4_slow_stage(self):
        def st(i, hours):
            return stage(f"s{i}", started="2026-12-01T00:00:00Z", completed=f"2026-12-01T{hours:02d}:00:00Z")
        rows = c.build({"state.json": state([st(1, 1), st(2, 1), st(3, 2), st(4, 20)])})
        self.assertEqual([(r["signal"], r["stage"]) for r in rows if r["signal"] == "S4"], [("S4", "s4")])
        self.assertEqual([r for r in c.build({"state.json": state([st(1, 1), st(2, 1)])}) if r["signal"] == "S4"], [])
    def test_s5_sub_agent_share(self):
        log = "\n".join([ev("build", "sub-agent", agent="reviewer", delegated_credits=6.0),
                         ev("build", "sub-agent", agent="tester", delegated_credits=1.0),
                         ev("build", "sub-agent", agent="other-agent", delegated_credits=0.5)])
        rows = [r for r in c.build({"trace.log": log}) if r["signal"] == "S5"]
        self.assertEqual(len(rows), 1)
        self.assertIn("agent reviewer", rows[0]["numbers"])
        self.assertIn("share 0.80", rows[0]["numbers"])
    def test_s6_missing_block_and_unavailable_elapsed(self):
        files = {"state.json": state([stage("a"), stage("b"), stage("s", status="skipped")]),
                 "metrics.md": "# Metrics\n## a\n- Elapsed: unavailable\n"}
        rows = [r for r in c.build(files) if r["signal"] == "S6"]
        self.assertEqual(sorted((r["stage"], r["what"][:12]) for r in rows), [("a", "metrics bloc"), ("b", "done stage h")])
    def test_s7_cards(self):
        files = {"gates/ledger.json": "{}", "gates/a-1.card.md": card(), "gates/b-1.card.md": card("NOT CHECKED (no review table found)"),
                 "gates/c-a1.card.md": card("NOT READY", "STALE, the artifact changed", blockers=1, majors=2, waivers="1 listed"),
                 "gates/d-2.card.md": card(review="3 run(s), limit 1 (advisory)")}
        rows = {r["stage"]: r["numbers"] for r in c.build(files) if r["signal"] == "S7"}
        self.assertEqual(sorted(rows), ["b", "c", "d"])
        self.assertEqual(rows["b"], "NOT CHECKED")
        self.assertEqual(rows["c"], "NOT READY; STALE; open blockers 1; open majors 2; waivers listed")
        self.assertEqual(rows["d"], "reviews 3 over limit 1")
    def test_s8_audit_metrics_note_commit(self):
        files = {"state.json": state([stage("a", note=SECRET), stage("b", status="skipped", note="skip reason")]),
                 "audit.md": "## other\n", "trace.log": ev("a", "stage-done", attempt=1)}
        rows = [r for r in c.build(files) if r["signal"] == "S8"]
        whats = sorted(r["what"][:20] for r in rows)
        self.assertEqual(whats, ["a note is set on the", "done stage has no au", "stage-done event has", "workflow is done but"])
    def test_s9_memory_queries(self):
        log = "\n".join([json.dumps({"at": "2026-12-01T05:00:00Z", "ids": [], "tokens": 10, "budget": 500}),
                         json.dumps({"at": "2026-12-01T06:00:00Z", "ids": ["x"], "tokens": 900, "budget": 500}),
                         json.dumps({"at": "2027-01-01T06:00:00Z", "ids": [], "tokens": 1, "budget": 500})])
        rows = [r for r in c.build({"state.json": state([]), "retrieval.log": log}) if r["signal"] == "S9"]
        self.assertEqual(sorted(r["numbers"] for r in rows), ["1 query(ies)", "1 query(ies)"])
        self.assertEqual(sorted(r["evidence"] for r in rows), ["retrieval.log lines 1", "retrieval.log lines 2"])
class Behaviour(unittest.TestCase):
    FILES = {"state.json": state([stage("a", attempts=2, note=SECRET)]), "audit.md": "## a\nUser Input: " + SECRET + "\n",
             "metrics.md": "## a\n- Elapsed: unavailable\n", "gates/a-1.card.md": card("NOT READY") + SECRET + "\n",
             "trace.log": ev("a", "guard-decision", tier="deny", rule="IR-2", tool="shell")}
    def test_same_input_same_text(self):
        self.assertEqual(c.render("feature-009", self.FILES), c.render("feature-009", dict(reversed(list(self.FILES.items())))))
    def test_no_text_leakage(self):
        text = c.render("feature-009", self.FILES)
        self.assertNotIn("SECRET", text)
        self.assertIn("| C-1 |", text)
    def test_unsafe_names_are_replaced(self):
        log = ev("build", "guard-decision", tier="deny", rule="C:\\Users\\someone\\x y", tool="shell")
        self.assertIn("rule other", c.render("feature-009", {"trace.log": log}))
    def test_missing_sources_give_no_rows(self):
        text = c.render("feature-009", {"state.json": state([stage("a", status="pending")], status="in_progress")})
        self.assertIn("No signal fired.", text)
        self.assertIn("Sources read: state.json", text)
    def test_bad_json_and_empty_input(self):
        self.assertEqual(c.build({}), [])
        self.assertEqual(c.build({"state.json": "{not json", "trace.log": "x\n{bad"}), [])
    def test_signal_ids_documented(self):
        truth = json.loads((HERE.parents[3] / "ai-sdlc-kit" / "handoff" / "replay-truth.json").read_text(encoding="utf-8")) \
            if (HERE.parents[3] / "ai-sdlc-kit" / "handoff" / "replay-truth.json").is_file() else None
        if truth:
            self.assertEqual(tuple(truth["signals"]), c.SIGNALS)
class Command(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.wf = self.root / "sdlc-docs" / "state" / "workflows" / "feature-009"
        (self.wf / "gates").mkdir(parents=True)
        (self.wf / "state.json").write_text(state([stage("a", rework=1)]), encoding="utf-8")
        (self.wf / "gates" / "a-1.card.md").write_text(card("NOT READY"), encoding="utf-8")
    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
    def run_cmd(self, wid):
        """`run` against the temp repo (the command itself always uses the repo of the script)."""
        code, msg = c.run(self.root, wid)
        return subprocess.CompletedProcess([], code, "", msg)
    def test_cli_rejects_bad_and_missing_ids(self):
        for wid, code in (("..\\x", 2), ("feature-777", 1)):
            r = subprocess.run([sys.executable, str(HERE.parent / "pipeline.py"), "candidates", wid], capture_output=True, text=True)
            self.assertEqual(r.returncode, code, r.stderr)
            self.assertIn("candidates:", r.stderr)
    def test_writes_file(self):
        r = self.run_cmd("feature-009")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.wf / "candidates.md").read_text(encoding="utf-8")
        self.assertIn("| C-1 | S1 | a |", text)
        self.assertIn("| C-2 | S7 | a |", text)
        first = text
        self.assertEqual(self.run_cmd("feature-009").returncode, 0)
        self.assertEqual((self.wf / "candidates.md").read_text(encoding="utf-8"), first)
    def test_bad_and_missing_ids(self):
        self.assertEqual(self.run_cmd("..\\x").returncode, 2)
        self.assertEqual(self.run_cmd("feature-777").returncode, 1)
if __name__ == "__main__":
    unittest.main()
