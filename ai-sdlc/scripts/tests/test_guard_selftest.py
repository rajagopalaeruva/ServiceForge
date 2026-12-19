"""guard-selftest (ADR-008 follow-up): passes on the repo, fails when a hook file is wrong or off."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools import guard_selftest  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402


def _copy_hooks(dst: Path) -> Path:
    hooks = dst / ".kiro" / "hooks"
    hooks.mkdir(parents=True)
    for name in guard_selftest.EXPECTED_HOOKS:
        shutil.copy(repo_root() / ".kiro" / "hooks" / name, hooks / name)
    copilot = dst / ".github" / "hooks"
    copilot.mkdir(parents=True)
    shutil.copy(repo_root() / ".github" / "hooks" / "guard.json", copilot / "guard.json")
    return hooks


class GuardSelftest(unittest.TestCase):
    def test_passes_on_this_repo(self):
        r = guard_selftest.run_selftest()
        self.assertTrue(r["passed"], guard_selftest.format_text(r))
        self.assertEqual(len(r["checks"]), 12)

    def test_fails_when_a_hook_is_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks = _copy_hooks(Path(tmp))
            f = hooks / "guard-shell.json"
            data = json.loads(f.read_text(encoding="utf-8"))
            data["hooks"][0]["enabled"] = False
            f.write_text(json.dumps(data), encoding="utf-8")
            r = guard_selftest.run_selftest(Path(tmp))
        self.assertFalse(r["passed"])
        bad = [c["name"] for c in r["checks"] if not c["ok"]]
        self.assertEqual(bad, ["hook file guard-shell.json is enabled and correct"])

    def test_fails_when_a_hook_file_is_missing_or_command_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks = _copy_hooks(Path(tmp))
            (hooks / "guard-protected.json").unlink()
            f = hooks / "guard-shell.json"
            data = json.loads(f.read_text(encoding="utf-8"))
            data["hooks"][0]["action"]["command"] = "py scripts/missing.py guard-shell"
            f.write_text(json.dumps(data), encoding="utf-8")
            r = guard_selftest.run_selftest(Path(tmp))
        self.assertFalse(r["passed"])
        self.assertEqual(sum(1 for c in r["checks"] if not c["ok"]), 2)
    def test_fails_when_the_copilot_hook_file_loses_a_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_hooks(Path(tmp))
            f = Path(tmp) / ".github" / "hooks" / "guard.json"
            data = json.loads(f.read_text(encoding="utf-8"))
            data["hooks"]["PreToolUse"] = data["hooks"]["PreToolUse"][:2]
            f.write_text(json.dumps(data), encoding="utf-8")
            r = guard_selftest.run_selftest(Path(tmp))
        self.assertEqual([c["name"] for c in r["checks"] if not c["ok"]],
                         ["Copilot hook file .github/hooks/guard.json lists the three guard commands"])

    def test_missing_copilot_hook_file_names_the_file_and_the_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_hooks(Path(tmp))
            (Path(tmp) / ".github" / "hooks" / "guard.json").unlink()
            r = guard_selftest.run_selftest(Path(tmp))
        bad = [c for c in r["checks"] if not c["ok"]]
        self.assertEqual([c["name"] for c in bad], ["Copilot hook file .github/hooks/guard.json lists the three guard commands"])
        self.assertIn(".github/hooks/guard.json is missing", bad[0]["detail"])
        self.assertIn("git checkout -- .github/hooks/guard.json", bad[0]["detail"])
        self.assertIn("aisdlc.py init", bad[0]["detail"])
        self.assertIn("(.github/hooks/guard.json is missing", guard_selftest.format_text(r))
        self.assertFalse(r["passed"])


if __name__ == "__main__":
    unittest.main()
