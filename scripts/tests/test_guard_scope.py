"""AGENTS.md and CLAUDE.md are protected at the repo root only (ADR-008, IR-8).

Written by the Developer for this small narrowing; the main guard tests are in test_guard_shell.py.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools import guard_protected, guard_shell  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402

ROOT = str(repo_root()).replace("\\", "/")


class RootOnlyProtection(unittest.TestCase):
    def test_root_files_ask(self):
        for p in ("AGENTS.md", "./AGENTS.md", "CLAUDE.md", ROOT + "/AGENTS.md", ROOT.replace("/", "\\") + "\\CLAUDE.md"):
            with self.subTest(p):
                self.assertEqual(guard_protected.evaluate_path(p).tier, "ask")

    def test_nested_files_allowed(self):
        for p in ("docs/AGENTS.md", "tools/mcp-server/CLAUDE.md", ROOT + "/docs/AGENTS.md"):
            with self.subTest(p):
                self.assertEqual(guard_protected.evaluate_path(p).tier, "allow")

    def test_shell_write_follows_the_same_scope(self):
        self.assertEqual(guard_shell.evaluate_command("echo hi > AGENTS.md").tier, "ask")
        self.assertEqual(guard_shell.evaluate_command("echo hi > docs/AGENTS.md").tier, "allow")
        self.assertEqual(guard_shell.evaluate_command("Get-Content AGENTS.md").tier, "allow")

    def test_other_protected_paths_still_ask(self):
        for p in (".kiro/hooks/x.json", ".github/hooks/guard.json", ".githooks/pre-push", "scripts/pipeline_tools/guard_shell.py", ".kiro/steering/a.md"):
            with self.subTest(p):
                self.assertEqual(guard_protected.evaluate_path(p).tier, "ask")


if __name__ == "__main__":
    unittest.main()
