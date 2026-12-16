"""Memory store warning at `state check` of a done workflow (PLAN 3b): `aisdlc._memory_warning`. Never a failure."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import aisdlc  # noqa: E402

TOOL = Path("ai-sdlc/tools/memory_pipeline/src/cli.mjs")
STORE = Path("sdlc-docs/memory/memory_store.extracted.json")


class Result:
    def __init__(self, code, out=""):
        self.returncode, self.stdout = code, out


def make(tool=True, store=True):
    d = tempfile.TemporaryDirectory()
    root = Path(d.name)
    if tool:
        (root / TOOL).parent.mkdir(parents=True)
        (root / TOOL).write_text("", encoding="utf-8")
    if store:
        (root / STORE).parent.mkdir(parents=True)
        (root / STORE).write_text("{}", encoding="utf-8")
    return d, root


class MemoryWarning(unittest.TestCase):
    def test_done_and_drift_warns_with_the_first_line_and_the_guide_pointer(self):
        d, root = make()
        with d:
            calls = []

            def run(cmd, **kw):
                calls.append((cmd, kw))
                return Result(3, "stale: added 0, changed 0, removed from source 38; unchanged 94\n  - mem-x-a (source section gone)\n")

            w = aisdlc._memory_warning(root, {"status": "done"}, run)
        self.assertTrue(w.startswith("WARNING: the memory store differs from the sources (stale: added 0, changed 0, removed from source 38; unchanged 94)"))
        self.assertIn("cutover.md", w)
        self.assertEqual(calls[0][0][-1], "stale")
        self.assertEqual(calls[0][1]["timeout"], 30)

    def test_in_sync_is_silent(self):
        d, root = make()
        with d:
            self.assertIsNone(aisdlc._memory_warning(root, {"status": "done"}, lambda *a, **k: Result(0, "stale: no change; unchanged 94")))

    def test_other_exit_codes_are_silent(self):
        d, root = make()
        with d:
            for code in (1, 2, 4):
                self.assertIsNone(aisdlc._memory_warning(root, {"status": "done"}, lambda *a, **k: Result(code, "x")), code)

    def test_not_done_never_runs_the_tool(self):
        d, root = make()
        with d:
            def run(*a, **k):
                raise AssertionError("must not run")
            for status in ("in_progress", "not_started", "abandoned", "blocked"):
                self.assertIsNone(aisdlc._memory_warning(root, {"status": status}, run), status)

    def test_missing_tool_or_missing_store_is_silent_and_does_not_run(self):
        def run(*a, **k):
            raise AssertionError("must not run")
        for tool, store in ((False, True), (True, False), (False, False)):
            d, root = make(tool, store)
            with d:
                self.assertIsNone(aisdlc._memory_warning(root, {"status": "done"}, run), (tool, store))

    def test_node_missing_or_timeout_is_silent(self):
        d, root = make()
        with d:
            def no_node(*a, **k):
                raise FileNotFoundError("node")

            def slow(*a, **k):
                raise subprocess.TimeoutExpired("node", 30)
            self.assertIsNone(aisdlc._memory_warning(root, {"status": "done"}, no_node))
            self.assertIsNone(aisdlc._memory_warning(root, {"status": "done"}, slow))

    def test_empty_output_still_warns(self):
        d, root = make()
        with d:
            w = aisdlc._memory_warning(root, {"status": "done"}, lambda *a, **k: Result(3, ""))
        self.assertIn("(stale exit 3)", w)


if __name__ == "__main__":
    unittest.main()
