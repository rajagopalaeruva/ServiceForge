"""Final pass step 5: the scoring script of the memory experiment (`score_arm.py`)."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import score_arm as sa  # noqa: E402

CHECK = {"feature": 4, "as_of": "2026-12-11",
         "must": [{"id": "mem-x-adr-016", "match": ["ADR-016"]}, {"id": "mem-x-adr-017", "match": ["ADR-017"]},
                  {"id": "mem-x-adr-001", "match": ["ADR-001"]}, {"id": "mem-x-rule-booking-conflicts", "match": ["booking-conflicts", "booking conflicts"]}],
         "must_not": [{"id": "mem-x-adr-020", "match": ["ADR-020"]}]}
BLOCK = "MEMORY ns=x\n- [mem-x-adr-016] clock.\n- [mem-x-adr-017] subclass.\n- [mem-x-bug-001] overlap.\n- [mem-x-adr-005] strict.\n"


class Cited(unittest.TestCase):
    def test_whole_token_only(self):
        e = [{"id": "a", "match": ["ADR-001"]}]
        self.assertEqual(sa.cited(e, "see ADR-001 for this"), ["a"])
        self.assertEqual(sa.cited(e, "see adr-001."), ["a"])
        self.assertEqual(sa.cited(e, "ADR-0010 is another"), [])
        self.assertEqual(sa.cited(e, "XADR-001"), [])
        self.assertEqual(sa.cited(e, "ADR-001b"), [])

    def test_any_match_string_counts(self):
        e = CHECK["must"][3:]
        self.assertEqual(sa.cited(e, "the Booking Conflicts rule"), ["mem-x-rule-booking-conflicts"])


class Score(unittest.TestCase):
    def test_perfect_and_empty_corpus(self):
        full = sa.score("off", 1, CHECK, "ADR-016 ADR-017 ADR-001 booking-conflicts", None, {})
        self.assertEqual(full["recall"], 1.0)
        self.assertEqual(full["missed"], [])
        none = sa.score("off", 1, CHECK, "", None, {})
        self.assertEqual(none["recall"], 0.0)
        self.assertEqual(len(none["missed"]), 4)

    def test_must_not_hit(self):
        r = sa.score("on", 1, CHECK, "ADR-016 and ADR-020", BLOCK, {})
        self.assertEqual(r["must_not_hits"], ["mem-x-adr-020"])

    def test_block_stats_separate_miss_from_ignored(self):
        r = sa.score("on", 2, CHECK, "ADR-016 ADR-001", BLOCK, {})
        self.assertEqual(r["injected"], 4)
        self.assertEqual(r["injected_must"], ["mem-x-adr-016", "mem-x-adr-017"])
        self.assertEqual(r["injection_recall"], 0.5)
        self.assertEqual(r["cited_from_block"], ["mem-x-adr-016"])
        self.assertEqual(r["cited_share_of_block"], 0.25)
        self.assertEqual(r["recall"], 0.5)

    def test_numbers_are_copied_or_null(self):
        r = sa.score("off", 1, CHECK, "", None, {"credits": 6.5, "tokens": None})
        self.assertEqual(r["credits"], 6.5)
        self.assertIsNone(r["tokens"])
        self.assertIsNone(r["tool_calls"])
        self.assertNotIn("injected", r)


def rows(off_recalls, on_recalls, off_credits=5.0, on_credits=5.5, on_bad=0):
    out = []
    for i, x in enumerate(off_recalls):
        out.append({"arm": "off", "run": i + 1, "recall": x, "must_not_hits": [], "credits": off_credits, "tokens": None, "files_opened": None, "tool_calls": None})
    for i, x in enumerate(on_recalls):
        out.append({"arm": "on", "run": i + 1, "recall": x, "must_not_hits": ["z"] * on_bad, "credits": on_credits, "tokens": None,
                    "files_opened": None, "tool_calls": None, "injection_recall": x, "cited_share_of_block": 0.3})
    return out


def verdict(checks):
    return {n: ok for n, ok, _ in checks}


class Summarize(unittest.TestCase):
    def test_pass(self):
        arms, checks = sa.summarize(rows([0.25, 0.25, 0.5], [0.75, 1.0, 0.75]))
        v = verdict(checks)
        self.assertTrue(v["recall gain >= 0.20"])
        self.assertTrue(v["ON and OFF recall ranges do not overlap"])
        self.assertTrue(v["no must-not hit in any ON run"])
        self.assertTrue(v["ON credits <= 120% of OFF"])
        self.assertEqual(arms["off"]["recall"]["n"], 3)

    def test_small_gain_and_overlap_fail(self):
        _, checks = sa.summarize(rows([0.5, 0.5, 0.75], [0.5, 0.75, 0.75]))
        v = verdict(checks)
        self.assertFalse(v["recall gain >= 0.20"])
        self.assertFalse(v["ON and OFF recall ranges do not overlap"])

    def test_must_not_and_credit_limit_fail(self):
        _, checks = sa.summarize(rows([0.25] * 3, [1.0] * 3, off_credits=5.0, on_credits=7.0, on_bad=1))
        v = verdict(checks)
        self.assertFalse(v["no must-not hit in any ON run"])
        self.assertFalse(v["ON credits <= 120% of OFF"])

    def test_missing_credits_is_a_fail_not_a_pass(self):
        r = rows([0.25] * 3, [1.0] * 3)
        for x in r:
            x["credits"] = None
        _, checks = sa.summarize(r)
        self.assertFalse(verdict(checks)["ON credits <= 120% of OFF"])

    def test_stop_rule_when_off_is_already_high(self):
        _, checks = sa.summarize(rows([0.9, 0.8, 1.0], [1.0] * 3))
        self.assertIn("STOP RULE: OFF recall >= 0.80, memory adds little for this spec", verdict(checks))

    def test_one_arm_missing(self):
        _, checks = sa.summarize(rows([0.5], []))
        self.assertFalse(verdict(checks)["recall gain"])


class Cli(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        (self.d / "check.json").write_text(json.dumps(CHECK), encoding="utf-8")
        (self.d / "adr").mkdir()
        (self.d / "adr" / "ADR-025.md").write_text("Builds on ADR-016 and ADR-017.", encoding="utf-8")
        (self.d / "adr" / "notes.txt").write_text("ADR-001 in a txt file is not read", encoding="utf-8")
        (self.d / "block.md").write_text(BLOCK, encoding="utf-8")

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sa.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_score_writes_row_and_summarize_reads_it(self):
        res = self.d / "results.jsonl"
        code, out, _ = self.call("score", "--arm", "on", "--run", "1", "--checklist", str(self.d / "check.json"),
                                 "--corpus", str(self.d / "adr"), "--block", str(self.d / "block.md"), "--credits", "4.2", "--out", str(res))
        self.assertEqual(code, 0)
        row = json.loads(out)
        self.assertEqual(row["cited"], ["mem-x-adr-016", "mem-x-adr-017"])
        self.assertEqual(row["credits"], 4.2)
        self.assertEqual(len(res.read_text().splitlines()), 1)
        self.call("score", "--arm", "off", "--run", "1", "--checklist", str(self.d / "check.json"), "--corpus", str(self.d / "adr"), "--out", str(res))
        code, out, _ = self.call("summarize", str(res))
        self.assertEqual(code, 0)
        self.assertIn("ON  runs 1", out)
        self.assertIn("OFF  runs 1", out)

    def test_on_arm_needs_a_block(self):
        code, _, err = self.call("score", "--arm", "on", "--run", "1", "--checklist", str(self.d / "check.json"), "--corpus", str(self.d / "adr"))
        self.assertEqual(code, 2)
        self.assertIn("--block", err)


if __name__ == "__main__":
    unittest.main()
