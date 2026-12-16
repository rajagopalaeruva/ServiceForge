"""Tests for .githooks/pre-push (ADR-013 stage S0, ADR-014): with no usable `python` the hook blocks the push
with a message; with one it runs the scanner. Runs the hook with `sh` (Git for Windows on Windows)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HOOK = Path(os.environ.get("PRE_PUSH_HOOK") or REPO / ".githooks" / "pre-push")
ZERO = "0" * 40
PUSH_LINE = "refs/heads/x " + "1" * 40 + " refs/heads/x " + ZERO + "\n"
DELETE_LINE = "(delete) " + ZERO + " refs/heads/x " + "1" * 40 + "\n"


def find_sh():
    found = shutil.which("sh")
    if found:
        return found
    for var in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(var)
        if base and (Path(base) / "Git" / "bin" / "sh.exe").exists():
            return str(Path(base) / "Git" / "bin" / "sh.exe")
    return None


SH = find_sh()


@unittest.skipUnless(SH, "sh not available")
class PrePushHookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.stubs = self.cwd / "stubs"
        self.stubs.mkdir()

    def run_hook(self, stdin, path_dirs):
        env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "TEMP", "TMP", "HOME")}
        env["PATH"] = os.pathsep.join([*map(str, path_dirs), str(Path(SH).parent)])
        p = subprocess.run([SH, HOOK.as_posix(), "origin", "https://example.invalid/r.git"], input=stdin.encode(),
                           capture_output=True, cwd=self.cwd, env=env, timeout=60)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

    def python_stub(self, body):
        stub = self.stubs / "python"
        stub.write_bytes(("#!/bin/sh\n" + body + "\n").encode())
        stub.chmod(0o755)

    def test_no_python_blocks_with_message(self):
        code, _, err = self.run_hook(PUSH_LINE, [self.stubs])
        self.assertNotEqual(code, 0)
        self.assertIn("no usable 'python'", err)

    def test_failing_python_stub_blocks_with_message(self):
        self.python_stub("exit 1")  # the Windows Store alias behaves so
        code, _, err = self.run_hook(PUSH_LINE, [self.stubs])
        self.assertNotEqual(code, 0)
        self.assertIn("no usable 'python'", err)

    def test_scanner_exit_2_blocks_with_exit_1_and_the_message(self):
        # KADR-006: a scan that fails closed (exit 2) is folded into one blocked status by the hook.
        if not shutil.which("python"):
            self.skipTest("python not on PATH")
        pydir = Path(shutil.which("python")).parent
        (self.cwd / "ai-sdlc" / "scripts").mkdir(parents=True)
        (self.cwd / "ai-sdlc" / "scripts" / "pipeline.py").write_text("import sys\nsys.exit(2)\n")
        code, _, err = self.run_hook(PUSH_LINE, [pydir])
        self.assertEqual(code, 1)
        self.assertIn("blocked by the push scan", err)
        self.assertIn(".pushscan-allow", err)

    def test_delete_ref_and_empty_input_skip_the_scan(self):
        for stdin in (DELETE_LINE, ""):
            with self.subTest(stdin=stdin):
                code, _, err = self.run_hook(stdin, [self.stubs])
                self.assertEqual(code, 0)
                self.assertEqual(err, "")

    def test_working_python_runs_the_scanner(self):
        pydir = Path(shutil.which("python") or "").parent
        if not shutil.which("python"):
            self.skipTest("python not on PATH")
        (self.cwd / "ai-sdlc" / "scripts").mkdir(parents=True)
        (self.cwd / "ai-sdlc" / "scripts" / "pipeline.py").write_text("import sys\nprint('SCANNED', *sys.argv[1:])\n")
        code, out, _ = self.run_hook(PUSH_LINE, [pydir])
        self.assertEqual(code, 0)
        self.assertIn("SCANNED push --range", out)


if __name__ == "__main__":
    unittest.main()