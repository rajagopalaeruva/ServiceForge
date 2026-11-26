"""Extra run-summary tests for gaps a mutation check found in test_run_summary.py (ADR-009).

Written by the Developer after the independent tests; the main suite is test_run_summary.py.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from test_run_summary import T, TempCase, call, happy_events  # noqa: E402
from pipeline_tools import run_summary  # noqa: E402


class WindowEnd(TempCase):
    def test_event_exactly_at_end_is_included(self):
        events = happy_events() + [call(55, "cx1", "grep_search", "t9", pattern="a")]
        at = self.summarize(events, end=T(55))
        before = self.summarize(events, end=T(54), sid="sess_aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
        self.assertEqual(at["tools"]["calls"].get("grep_search"), 1)
        self.assertNotIn("grep_search", before["tools"]["calls"])


class RepeatedReads(TempCase):
    def test_only_repo_paths_read_two_or_more_times_are_listed(self):
        events = happy_events() + [
            call(50, "r1", "read_file", "t9", path="docs/once.md"),
            call(51, "r2", "read_file", "t9", path="docs/twice.md"),
            call(52, "r3", "read_file", "t9", path="docs/twice.md"),
            call(53, "r4", "read_file", "t9", path="/usr/" + "x" * 90 + "/outside.txt"),
            call(54, "r5", "read_file", "t9", path="/usr/" + "x" * 90 + "/outside.txt"),
            call(55, "r6", "read_file", "t9", path="C:\\Windows\\" + "y" * 90 + "\\outside.txt"),
            call(56, "r7", "read_file", "t9", path="C:\\Windows\\" + "y" * 90 + "\\outside.txt"),
        ]
        reads = self.summarize(events)["tools"]["repeated_reads"]
        self.assertEqual(reads.get("docs/twice.md"), 2)
        self.assertNotIn("docs/once.md", reads)
        for key in reads:
            self.assertNotIn("usr", key)
            self.assertNotIn("Windows", key)
            self.assertNotIn("outside", key)
            self.assertNotIn("xxxx", key)
            self.assertNotIn("yyyy", key)


if __name__ == "__main__":
    unittest.main()
