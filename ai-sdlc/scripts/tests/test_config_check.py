"""Migration product-config check (F5-9, F5-18, F5-23): `aisdlc.py migration check-config` and the run-commands -q warning."""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import aisdlc  # noqa: E402
from aisdlc_lib import config_check as cc  # noqa: E402

PF = "sdlc-docs/knowledge/development/project.yaml"
GOOD = """tester_write_paths:
  - "e2e"
discovery_roots:
  - backend
validation_commands:
  - name: backend-tests
    cwd: backend
    run: ["mvn", "-B", "test"]
"""


def make(project, folders=("backend", "e2e"), gitignore=""):
    d = tempfile.TemporaryDirectory()
    root = Path(d.name)
    subprocess.run(["git", "init", "-q"], cwd=d.name, check=True)
    for f in folders:
        (root / f).mkdir(parents=True, exist_ok=True)
    (root / PF).parent.mkdir(parents=True, exist_ok=True)
    (root / PF).write_text(project, encoding="utf-8")
    (root / ".gitignore").write_text(gitignore, encoding="utf-8")
    return d, root


def run_cli(root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = aisdlc.main(["migration", "check-config", "--root", str(root)])
    return code, out.getvalue()


class QuietWithoutCount(unittest.TestCase):
    def test_flags_only_quiet_without_count(self):
        cmds = [{"name": "a", "run": ["mvn", "-q", "test"]},
                {"name": "b", "run": ["mvn", "-q", "test"], "count": "x"},
                {"name": "c", "run": ["npm", "run", "build"]},
                {"name": "d", "run": ["mvn", "--quiet", "test"]}]
        self.assertEqual(cc.quiet_without_count(cmds), ["a", "d"])

    def test_none_and_junk(self):
        self.assertEqual(cc.quiet_without_count(None), [])
        self.assertEqual(cc.quiet_without_count(["x", {"name": "z"}]), [])


class CheckConfig(unittest.TestCase):
    def test_good_config(self):
        d, root = make(GOOD)
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 0)
        self.assertIn("CONFIG OK", out)
        self.assertNotIn("warning", out)

    def test_stale_cwd_is_an_error(self):  # F5-23
        d, root = make(GOOD.replace("cwd: backend", "cwd: frontend"))
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 1)
        self.assertIn("cwd folder 'frontend' does not exist", out)

    def test_quiet_is_a_warning_not_an_error(self):  # F5-9
        d, root = make(GOOD.replace('"-B", "test"', '"-q", "-B", "test"'))
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 0)
        self.assertIn("warning: validation command backend-tests", out)
        self.assertIn("CONFIG OK (1 warning)", out)

    def test_count_pattern_silences_quiet_warning(self):
        d, root = make(GOOD.replace('"-B", "test"', '"-q", "-B", "test"') + "    count: '(?P<tests>\\d+) (?P<failures>\\d+) (?P<skipped>\\d+)'\n")
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 0)
        self.assertNotIn("warning", out)

    def test_disallowed_executable_and_missing_root(self):
        d, root = make(GOOD.replace('"mvn"', '"bash"').replace("- backend\n", "- nowhere\n"))
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 1)
        self.assertIn("not an allowed executable", out)
        self.assertIn("discovery_roots: 'nowhere' does not exist", out)

    def test_count_pattern_needs_the_three_named_groups(self):
        good = r"'Tests run: (?P<tests>\d+), Failures: (?P<failures>\d+), Errors: \d+, Skipped: (?P<skipped>\d+)$'"
        for count, expect in ((r"'(\d+) passed'", "no named group tests, failures, skipped"),
                              (r"'(?P<tests>\d+) passed'", "no named group failures, skipped"), (good, None)):
            d, root = make(GOOD + "    count: " + count + "\n")
            with d:
                code, out = run_cli(root)
            self.assertEqual(code, 0, out)
            if expect:
                self.assertIn(expect, out)
            else:
                self.assertNotIn("warning", out)
        d, root = make(GOOD + "    count: '(unclosed'\n")
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 1)
        self.assertIn("invalid count pattern", out)

    def test_uv_and_other_runners_are_allowed_by_default(self):
        for tool in ("uv", "poetry", "pnpm", "yarn"):
            d, root = make(GOOD.replace('"mvn"', '"%s"' % tool))
            with d:
                code, out = run_cli(root)
            self.assertEqual((code, "CONFIG OK" in out), (0, True), tool)

    def test_project_can_add_executables(self):
        d, root = make("validation_executables:\n  - mytool\n" + GOOD.replace('"mvn"', '"mytool"'))
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 0, out)
        d, root = make(GOOD.replace('"mvn"', '"mytool"'))  # not listed: refused
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 1)
        self.assertIn("'mytool' is not an allowed executable", out)

    def test_shells_and_paths_are_refused_in_the_extension(self):
        for bad, why in (("bash", "never allowed"), ("PowerShell.exe", "never allowed"), ("env", "never allowed"),
                         ("./run.sh", "plain executable name"), ("C:\\\\tools\\\\x", "plain executable name"), ("a b", "plain executable name")):
            d, root = make("validation_executables:\n  - '%s'\n" % bad + GOOD)
            with d:
                code, out = run_cli(root)
            self.assertEqual(code, 1, bad)
            self.assertIn(why, out, bad)

    def test_untracked_output_not_ignored_is_a_warning(self):  # F5-18
        d, root = make(GOOD)
        with d:
            (root / "e2e" / "node_modules" / "pkg").mkdir(parents=True)
            (root / "e2e" / "node_modules" / "pkg" / "a.js").write_text("x", encoding="utf-8")
            code, out = run_cli(root)
            self.assertEqual(code, 0)
            self.assertIn("warning: e2e/node_modules/ has untracked files", out)
            (root / ".gitignore").write_text("e2e/node_modules/\n", encoding="utf-8")
            code, out = run_cli(root)
        self.assertNotIn("node_modules", out)

    def test_missing_project_file(self):
        d = tempfile.TemporaryDirectory()
        with d:
            code, out = run_cli(d.name)
        self.assertEqual(code, 1)
        self.assertIn("missing or empty", out)

    def test_tester_path_missing_is_a_warning(self):
        d, root = make(GOOD, folders=("backend",))
        with d:
            code, out = run_cli(root)
        self.assertEqual(code, 0)
        self.assertIn("tester_write_paths: 'e2e' does not exist yet", out)


if __name__ == "__main__":
    unittest.main()
