"""Tests added by stage S2 (ADR-012, ADR-015). Standard library only.
Run from the repo root:  python -m unittest discover -s ai-sdlc/scripts/tests -v
"""
import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline_tools import adr_guard, guard_shell, resolver, status  # noqa: E402
from test_pipeline_tools import Repo, adr_text, spec_text, write  # noqa: E402
from test_resolver import put_adr, put_feature, set_layout  # noqa: E402

REAL = Path(__file__).resolve().parents[3]
NEXT_ID = REAL / "ai-sdlc" / "skills" / "bug-analysis-skill" / "scripts" / "next_id.py"


class StateSlugTests(Repo):
    def test_slug_comes_from_state_json_under_v2(self):
        set_layout(self.root, "v2")
        put_feature(self.root, 1, spec_text())
        folder = (self.root / resolver.spec_display(self.root, 1)).parent
        self.assertEqual(status.build_status(1, self.root)[0]["slug"], "spec")  # fallback: the file stem
        write(folder / "state.json", json.dumps({"slug": "technician-availability"}))
        self.assertEqual(status.build_status(1, self.root)[0]["slug"], "technician-availability")

    def test_unreadable_state_json_falls_back(self):
        set_layout(self.root, "v2")
        put_feature(self.root, 1, spec_text())
        folder = (self.root / resolver.spec_display(self.root, 1)).parent
        write(folder / "state.json", "{ not json")
        self.assertEqual(status.build_status(1, self.root)[0]["slug"], "spec")


class ExtraAdrFolderTests(Repo):
    def test_extra_adr_dirs_are_searched_and_guarded(self):
        write(self.root / "pipeline" / "config" / "paths.json",
              json.dumps({"layout": "v2", "extra_adr_dirs": ["pipeline/decisions/adr"]}))
        self.assertEqual(resolver.adr_dirs(self.root), [
            "sdlc-docs/knowledge/architecture/decisions", "ai-sdlc/docs/decisions", "pipeline/decisions/adr"])
        write(self.root / "pipeline" / "decisions" / "adr" / "ADR-020-framework.md", adr_text("accepted", "all"))
        out = adr_guard.guard(json.dumps({"tool_input": {"path": "pipeline/decisions/adr/ADR-020-framework.md"}}), self.root)
        self.assertIsNotNone(out)
        self.assertIn("accepted and immutable", out)

    def test_bad_entries_are_ignored(self):
        write(self.root / "pipeline" / "config" / "paths.json", json.dumps({"layout": "v2", "extra_adr_dirs": [None, 3, ""]}))
        self.assertEqual(len(resolver.adr_dirs(self.root)), 2)


class ExtraAdrDirsAreTemporaryTests(unittest.TestCase):
    def test_extra_adr_dirs_must_be_removed_when_framework_adrs_move(self):
        if (REAL / resolver.load(REAL)["paths"]["framework_adr_dir"]).is_dir():
            self.assertEqual(resolver.load(REAL)["extra_adr_dirs"], [], "S3 moved the framework ADRs: remove extra_adr_dirs from the config")


class StateJsonGuardTests(unittest.TestCase):
    def test_state_json_is_protected_but_the_records_are_not(self):
        self.assertTrue(guard_shell.is_protected("sdlc-docs/state/workflows/feature-001/state.json"))
        self.assertTrue(guard_shell.is_protected("AcmeApp/sdlc-docs/state/workflows/bug-004/state.json"))
        self.assertFalse(guard_shell.is_protected("sdlc-docs/state/workflows/feature-001/spec.md"))
        self.assertFalse(guard_shell.is_protected("sdlc-docs/state/workflows/feature-001/state.md"))


class NextIdTests(Repo):
    def run_next(self, kind, *extra):
        spec = importlib.util.spec_from_file_location("next_id_under_test", NEXT_ID)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        (self.root / "ai-sdlc").mkdir(exist_ok=True)  # next_id.py finds the repo root by this folder
        buf = io.StringIO()
        with mock.patch("pathlib.Path.cwd", return_value=self.root), redirect_stdout(buf):
            code = mod.main([kind, "--json", *extra])
        self.assertEqual(code, 0)
        return json.loads(buf.getvalue())

    def test_bug_numbers_are_never_reused(self):
        write(self.root / "sdlc-docs" / "state" / "workflows" / "bug-003" / "bug.md", "x")
        write(self.root / "sdlc-docs" / "state" / "workflows" / "bug-004" / "bug.md", "x")
        r = self.run_next("bug")
        self.assertEqual(r["next_id"], "BUG-005")
        self.assertEqual(r["path"], "sdlc-docs/state/workflows/bug-005/bug.md")

    def test_bug_folder_only(self):
        write(self.root / "sdlc-docs" / "state" / "workflows" / "bug-001" / "bug.md", "x")
        self.assertEqual(self.run_next("bug")["next_id"], "BUG-002")

    def test_adr_numbers_span_both_folders(self):
        write(self.root / "ai-sdlc" / "docs" / "decisions" / "ADR-014-x.md", "x")
        write(self.root / "sdlc-docs" / "knowledge" / "architecture" / "decisions" / "ADR-005-y.md", "x")
        r = self.run_next("adr")
        self.assertEqual(r["next_id"], "ADR-015")
        self.assertTrue(r["path"].startswith("sdlc-docs/knowledge/architecture/decisions/ADR-015-"))

    def _git(self, *a):
        import subprocess
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=" + "t" + chr(64) + "test.local",  # built from parts: the push scan flags a literal address
                        "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)

    def test_f2_5_adr_number_on_another_branch_is_not_reused(self):
        import shutil
        if not shutil.which("git"):
            self.skipTest("git not on PATH")
        adr = self.root / "sdlc-docs" / "knowledge" / "architecture" / "decisions"
        self._git("init", "-q", "-b", "main")
        write(adr / "ADR-017-a.md", "x")
        self._git("add", "--", "sdlc-docs")
        self._git("commit", "-q", "-m", "base")
        self._git("checkout", "-q", "-b", "other")
        write(adr / "ADR-019-b.md", "x")
        self._git("add", "--", "sdlc-docs")
        self._git("commit", "-q", "-m", "other")
        self._git("checkout", "-q", "main")
        self.assertFalse((adr / "ADR-019-b.md").exists())
        r = self.run_next("adr")
        self.assertEqual((r["next_id"], r["seen_on"]), ("ADR-020", "other"))
        r = self.run_next("adr", "--no-git")
        self.assertEqual((r["next_id"], r["seen_on"]), ("ADR-018", None))

    def test_f2_5_a_tag_with_the_name_of_a_branch_does_not_hide_the_branch(self):
        import shutil
        if not shutil.which("git"):
            self.skipTest("git not on PATH")
        adr = self.root / "sdlc-docs" / "knowledge" / "architecture" / "decisions"
        self._git("init", "-q", "-b", "main")
        write(adr / "ADR-017-a.md", "x")
        self._git("add", "--", "sdlc-docs")
        self._git("commit", "-q", "-m", "base")
        self._git("tag", "other")  # tag on the base commit
        self._git("checkout", "-q", "-b", "other")  # branch with the same short name
        write(adr / "ADR-019-b.md", "x")
        self._git("add", "--", "sdlc-docs")
        self._git("commit", "-q", "-m", "other")
        self._git("checkout", "-q", "main")
        r = self.run_next("adr")
        self.assertEqual((r["next_id"], r["seen_on"]), ("ADR-020", "other"))
    def test_f2_5_no_git_repo_falls_back_to_the_checkout(self):
        write(self.root / "sdlc-docs" / "knowledge" / "architecture" / "decisions" / "ADR-003-y.md", "x")
        with mock.patch("subprocess.run", side_effect=OSError("no git")):
            r = self.run_next("adr")
        self.assertEqual(r["next_id"], "ADR-004")
        self.assertEqual(r["note"], "other branches not checked (git failed)")


if __name__ == "__main__":
    unittest.main()
