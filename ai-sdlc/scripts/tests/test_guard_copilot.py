"""ADR-010: guard output for Copilot CLI (--format copilot) and unchanged Kiro output."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools.common import to_copilot  # noqa: E402

PIPELINE_PY = Path(__file__).resolve().parents[1] / "pipeline.py"
os.environ["AISDLC_TRACE"] = "0"  # group G: the guard tests never write into a real workflow's trace


def _run(command, fmt, cmd):
    args = [sys.executable, str(PIPELINE_PY), command] + (["--format", fmt] if fmt else [])
    payload = {"tool_name": "powershell", "tool_input": {"command": cmd}}
    p = subprocess.run(args, input=json.dumps(payload).encode(), capture_output=True, timeout=30)
    return p.returncode, p.stdout.decode(), p.stderr.decode()


class ToCopilot(unittest.TestCase):
    def test_deny_becomes_json_with_exit_0(self):
        code, out, err = to_copilot(2, "", "Blocked by guard rule IR-1 (ADR-008): push\n")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn("IR-1", data["permissionDecisionReason"])

    def test_ask_is_flattened(self):
        kiro = json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                  "permissionDecisionReason": "IR-6: commit"}})
        code, out, _ = to_copilot(0, kiro + "\n", "")
        self.assertEqual(json.loads(out), {"permissionDecision": "ask", "permissionDecisionReason": "IR-6: commit"})

    def test_ask_for_protected_file_or_accepted_adr_becomes_deny(self):
        for reason in ("IR-8 (ADR-008): AGENTS.md is a protected hook, guard or steering file: confirm.",
                       "ADR-009-x.md is accepted and immutable. Confirm this edit."):
            kiro = json.dumps({"hookSpecificOutput": {"permissionDecision": "ask", "permissionDecisionReason": reason}})
            code, out, _ = to_copilot(0, kiro + "\n", "")
            data = json.loads(out)
            self.assertEqual((code, data["permissionDecision"]), (0, "deny"), reason)
            self.assertIn(reason, data["permissionDecisionReason"])

    def test_allow_is_unchanged(self):
        self.assertEqual(to_copilot(0, "", ""), (0, "", ""))


class CliFormat(unittest.TestCase):
    def test_copilot_format_denies_push_with_exit_0(self):
        code, out, _ = _run("guard-shell", "copilot", "git push origin main")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["permissionDecision"], "deny")

    def test_copilot_format_asks_for_commit(self):
        code, out, _ = _run("guard-shell", "copilot", "git commit -m x")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["permissionDecision"], "ask")

    def test_default_format_is_unchanged_for_kiro(self):
        code, _, err = _run("guard-shell", None, "git push origin main")
        self.assertEqual(code, 2)
        self.assertIn("IR-1", err)


if __name__ == "__main__":
    unittest.main()
