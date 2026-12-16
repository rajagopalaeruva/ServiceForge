"""Final pass step 5: `pipeline.py memory-brief` (`pipeline_tools/memory_brief.py`). The node query is replaced by a fake runner."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pipeline_tools import memory_brief as mb  # noqa: E402

SPEC = """# Feature 4 - SLA Tracking

| Field | Value |
|---|---|
| **Status** | Approved |
| **One-line intent** | SLA tracking: a job shows its SLA deadline and a breached flag. |
| **Depends on** | Feature 1 model facts; Feature 3 status change lock. |
| **In scope** | Two read-only values on every job response. |
| **Out of scope** | Any screen change. |
| **Definition of Done** | not used in the query |
"""
BLOCK = "Memory (brief; detail: cli.mjs show --id <id>)\n- [mem-x-adr-016] Read the time from an injected clock.\n- [mem-x-adr-017] Job subclass.\n"


def fake(block=BLOCK, ids=("mem-x-adr-016", "mem-x-adr-017"), code=0, out=None, calls=None):
    def runner(cmd, env, cwd):
        if calls is not None:
            calls.append((cmd, env, cwd))
        text = out if out is not None else json.dumps({"block": block, "items": [{"id": i} for i in ids], "tokens": 120})
        return subprocess.CompletedProcess(cmd, code, text, "boom" if code else "")
    return runner


class BuildQuery(unittest.TestCase):
    def test_title_and_chosen_rows_only(self):
        q = mb.build_query(SPEC)
        self.assertTrue(q.startswith("Feature 4 - SLA Tracking SLA tracking"))
        for want in ("breached flag", "status change lock", "read-only values", "Any screen change"):
            self.assertIn(want, q)
        self.assertNotIn("not used in the query", q)
        self.assertNotIn("Approved", q)

    def test_same_text_same_query_and_cut(self):
        self.assertEqual(mb.build_query(SPEC), mb.build_query(SPEC))
        long = SPEC.replace("Two read-only values on every job response.", "x" * 5000)
        self.assertLessEqual(len(mb.build_query(long)), mb.MAX_QUERY_CHARS)

    def test_no_title_no_rows(self):
        self.assertEqual(mb.build_query("plain text only"), "")


class Run(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        wf = self.root / "sdlc-docs" / "state" / "workflows"
        for n in (1, 3, 4, 5):
            (wf / f"feature-{n:03d}").mkdir(parents=True)
        (wf / "feature-004" / "spec.md").write_text(SPEC, encoding="utf-8")
        (self.root / "ai-sdlc" / "config").mkdir(parents=True)
        shutil.copy(HERE.parents[1] / "config" / "paths.json", self.root / "ai-sdlc" / "config" / "paths.json")
        self.wf = wf

    def test_filter_leaves_out_the_feature_itself(self):
        self.assertEqual(mb.feature_filter(self.wf, 4), "1,3,5,all")
        self.assertEqual(mb.feature_filter(self.root / "none", 4), "all")

    def test_block_printed_saved_and_hashed(self):
        calls = []
        code, msg = mb.run(self.root, "architect", 4, "2026-12-11", runner=fake(calls=calls))
        self.assertEqual(code, 0, msg)
        saved = (self.wf / "feature-004" / "memory-block.md").read_bytes()
        self.assertEqual(saved, BLOCK.encode("utf-8"))
        self.assertTrue(msg.startswith(BLOCK.rstrip("\n")))
        digest = hashlib.sha256(BLOCK.encode("utf-8")).hexdigest()[:16]
        self.assertIn(f"sha256={digest}", msg)
        self.assertIn("as-of=2026-12-11 features=1,3,5,all records=2", msg)
        cmd, env, _cwd = calls[0]
        self.assertEqual(cmd[0], "node")
        for flag in ("query", "--extracted", "--brief", "--json"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--as-of") + 1], "2026-12-11")
        self.assertEqual(cmd[cmd.index("--features") + 1], "1,3,5,all")
        self.assertEqual(env["MEMORY_CALLER"], "arm-on")

    def test_two_runs_give_the_same_text(self):
        a = mb.run(self.root, "Architect", 4, "2026-12-11", runner=fake())
        b = mb.run(self.root, "Architect", 4, "2026-12-11", runner=fake())
        self.assertEqual(a, b)

    def test_features_override(self):
        calls = []
        mb.run(self.root, "Architect", 4, "2026-12-11", features="1,all", runner=fake(calls=calls))
        self.assertEqual(calls[0][0][calls[0][0].index("--features") + 1], "1,all")

    def test_empty_block_is_a_stop(self):
        code, msg = mb.run(self.root, "Architect", 4, "2026-12-11", runner=fake(block="", ids=()))
        self.assertEqual(code, 3)
        self.assertIn("empty", msg)
        self.assertFalse((self.wf / "feature-004" / "memory-block.md").exists())

    def test_bad_input_and_failures(self):
        self.assertEqual(mb.run(self.root, "Developer", 4, "2026-12-11", runner=fake())[0], 2)
        self.assertEqual(mb.run(self.root, "Architect", 4, "12/11/2026", runner=fake())[0], 2)
        self.assertEqual(mb.run(self.root, "Architect", 9, "2026-12-11", runner=fake())[0], 1)
        self.assertEqual(mb.run(self.root, "Architect", 4, "2026-12-11", runner=fake(code=1))[0], 2)
        self.assertEqual(mb.run(self.root, "Architect", 4, "2026-12-11", runner=fake(out="not json"))[0], 2)

        def missing(cmd, env, cwd):
            raise FileNotFoundError("node")
        self.assertEqual(mb.run(self.root, "Architect", 4, "2026-12-11", runner=missing)[0], 2)


if __name__ == "__main__":
    unittest.main()
