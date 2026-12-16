"""Final pass step 3: the replay script on a fake repo (the real replay of runs 1 to 5 is a command, not a unit test)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import replay_candidates as rp  # noqa: E402
STATE = {"id": "feature-001", "status": "pending", "stages": [
    {"id": "a", "status": "done", "attempts": 2, "rework_cycles": 1, "approval": {"state": "approved"}, "note": ""}]}
CARD = "Result: NOT CHECKED (no review table found)\nReview of this version: 0 run(s), limit 1\nWaivers needing owner sign-off: none\n"
class Replay(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        wf = self.root / rp.BASE / "feature-001"
        (wf / "gates").mkdir(parents=True)
        (wf / "state.json").write_text(json.dumps(STATE), encoding="utf-8")
        (wf / "gates" / "a-1.card.md").write_text(CARD, encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
                     ["branch", "-M", "demo/fake"]):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        (self.root / rp.BASE / "feature-001" / "state.json").write_text("{}", encoding="utf-8")  # the working tree must not be read
    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
    def truth(self):
        def f(i, vis, sig):
            return {"id": i, "visible": vis, "signal": sig}
        return {"findings": [f("F1-1", True, "S1"), f("F1-2", True, "S7"), f("F1-3", True, "S5"), f("F1-4", False, None)]}
    def test_recall_noise_and_lists(self):
        r = rp.replay(self.root, self.truth(), {"1": ("demo/fake", ["feature-001"])})
        self.assertEqual((r["visible"], r["recalled"], r["recall"]), (3, 2, 0.667))
        self.assertEqual(r["missed"], ["F1-3"])
        self.assertEqual(r["invisible"], ["F1-4"])
        self.assertEqual(r["runs"]["1"]["by_signal"], {"S1": 1, "S7": 1, "S8": 1})   # S8: the stage is done and there is no audit.md
        self.assertEqual((r["rows"], r["noise"]), (3, 1))
    def test_missing_ref_or_workflow_gives_no_rows(self):
        r = rp.replay(self.root, self.truth(), {"1": ("demo/none", ["feature-001"])})
        self.assertEqual((r["rows"], r["recalled"]), (0, 0))
    def test_does_not_change_branch_or_tree(self):
        before = subprocess.run(["git", "status", "--short"], cwd=self.root, capture_output=True, text=True).stdout
        rp.replay(self.root, self.truth(), {"1": ("demo/fake", ["feature-001"])})
        after = subprocess.run(["git", "status", "--short"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertEqual(before, after)
    def test_run_table_matches_the_truth_file(self):
        p = HERE.parents[3] / "ai-sdlc-kit" / "handoff" / "replay-truth.json"
        if p.is_file():
            truth = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(sorted(truth["runs"]), sorted(rp.RUNS))
            ids = {f["id"].split("-")[0][1:] for f in truth["findings"]}
            self.assertEqual(ids, set(rp.RUNS))
if __name__ == "__main__":
    unittest.main()
