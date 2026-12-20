import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402
from aisdlc_lib.miniyaml import loads  # noqa: E402
from test_s1b import run  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
REPO = HERE.parents[2]
GUARD = ".github/hooks/guard.json"


class InitNew(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def new(self, *extra):
        return run("init", "--new", "--root", str(self.root), *extra)

    def test_empty_repo_gets_the_three_files_and_the_install(self):
        code, out = self.new()
        self.assertEqual(code, 0, out)
        for rel in (aisdlc.PROJECT_FILE, "AGENTS.md", aisdlc.ADR_INDEX_FILE, ".kiro/agents/ba-agent.json", ".claude/agents/ba-agent.md"):
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertIn("init --new: created", out)

    def test_project_yaml_is_minimal_and_feeds_the_tester_agent(self):
        self.new()
        doc = loads((self.root / aisdlc.PROJECT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(doc["tester_write_paths"], ["src", "tests"])
        self.assertNotIn("discovery_roots", doc)  # the examples are comments (P-2)
        self.assertNotIn("validation_commands", doc)
        tester = json.loads((self.root / ".kiro/agents/tester-agent.json").read_text(encoding="utf-8"))
        allowed = tester["toolsSettings"]["fs_write"]["allowedPaths"]
        self.assertIn("src/**", allowed)
        self.assertIn("tests/**", allowed)

    def test_uncommented_examples_are_valid_values(self):
        keys = ("# discovery_roots:", "# discovery_exclude:", "# validation_commands:")
        lines = [l[2:] if l.rstrip() in keys or l.startswith("#   ") else l for l in aisdlc.NEW_PROJECT_YAML.split("\n")]
        doc = loads("\n".join(lines))
        self.assertEqual(doc["discovery_roots"], ["src", "tests", "README.md"])
        self.assertEqual(doc["discovery_exclude"], ["node_modules", "dist"])
        cmds = doc["validation_commands"]
        self.assertEqual([c["name"] for c in cmds], ["unit-tests", "frontend-tests"])
        self.assertEqual(cmds[0]["run"], ["python", "-m", "unittest"])
        self.assertEqual(cmds[0]["timeout"], 600)
        self.assertEqual(cmds[1]["cwd"], "frontend")

    def test_agents_md_has_the_markers_and_the_framework_block(self):
        self.new()
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        m = aisdlc.BLOCK.search(text)
        self.assertIsNotNone(m)
        self.assertIn("## AI SDLC pipeline", m.group(2))

    def test_adr_index_is_an_empty_table_and_names_adr_016(self):
        self.new()
        text = (self.root / aisdlc.ADR_INDEX_FILE).read_text(encoding="utf-8")
        self.assertIn("| ADR | Title |", text)
        self.assertIn("ADR-016", text)
        self.assertNotRegex(text, r"\| \[ADR-\d+\]")

    def test_existing_files_are_never_overwritten(self):
        (self.root / "sdlc-docs/knowledge/development").mkdir(parents=True)
        mine = "tester_write_paths:\n  - app\n"
        (self.root / aisdlc.PROJECT_FILE).write_bytes(mine.encode())
        agents = "# Mine\n<!-- ai-sdlc:begin x -->\nold\n<!-- ai-sdlc:end -->\ntail\n"
        (self.root / "AGENTS.md").write_bytes(agents.encode())
        code, out = self.new()
        self.assertEqual(code, 0, out)
        self.assertEqual((self.root / aisdlc.PROJECT_FILE).read_bytes(), mine.encode())
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Mine\n") and text.endswith("tail\n"))  # only the block between the markers changes
        self.assertIn("kept existing", out)
        self.assertIn(aisdlc.PROJECT_FILE, out)

    def test_second_run_creates_nothing_and_writes_nothing(self):
        self.new()
        code, out = self.new()
        self.assertEqual(code, 0)
        self.assertIn("created nothing", out)
        self.assertIn("0 written", out)

    def test_starter_pushscan_allow_is_written_and_valid(self):  # R-9
        from pipeline_tools import push
        code, out = self.new()
        self.assertEqual(code, 0, out)
        data = (self.root / ".pushscan-allow").read_bytes()
        self.assertEqual(data, aisdlc.NEW_PUSHSCAN_ALLOW.encode("utf-8"))
        entries, globs = push.parse_allow(data)
        self.assertEqual(entries, {})
        self.assertEqual(len(globs), 5)
        self.assertIn("ai-sdlc/tools/memory_pipeline/test/*", globs)

    def test_starter_pushscan_allow_lines_are_in_the_home_repository_file(self):  # R-9: one list, not two
        home = (REPO / ".pushscan-allow").read_text(encoding="utf-8").split("\n") if (REPO / ".pushscan-allow").is_file() else None
        if home is None:
            self.skipTest("no .pushscan-allow in this checkout")
        for line in aisdlc.NEW_PUSHSCAN_ALLOW.split("\n"):
            if line and not line.startswith("#"):
                self.assertIn(line, [h.strip() for h in home], line)

    def test_existing_pushscan_allow_is_kept(self):  # R-9
        (self.root / ".pushscan-allow").write_bytes(b"# mine\n")
        code, out = self.new()
        self.assertEqual(code, 0, out)
        self.assertEqual((self.root / ".pushscan-allow").read_bytes(), b"# mine\n")
        self.assertIn(".pushscan-allow", out.split("kept existing")[1])

    def test_init_check_passes_after_new(self):
        self.new()
        code, out = run("init", "--check", "--root", str(self.root))
        self.assertEqual(code, 0, out)

    def test_new_with_check_is_refused_and_writes_nothing(self):
        code, out = self.new("--check")
        self.assertEqual(code, 2)
        self.assertIn("cannot be combined", out)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_plain_init_does_not_create_the_starting_files(self):
        (self.root / "sdlc-docs/knowledge/development").mkdir(parents=True)
        (self.root / aisdlc.PROJECT_FILE).write_text(aisdlc.NEW_PROJECT_YAML, encoding="utf-8")
        self.assertEqual(run("init", "--root", str(self.root))[0], 0)
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertFalse((self.root / aisdlc.ADR_INDEX_FILE).exists())


class CopilotHookFile(unittest.TestCase):
    def test_source_equals_the_tracked_file_and_points_at_a_script_that_exists(self):
        src = (KIT / "hooks/copilot/guard.json").read_bytes()
        self.assertEqual(src, (REPO / GUARD).read_bytes())
        for e in json.loads(src.decode("utf-8"))["hooks"]["PreToolUse"]:
            script = e["command"].split()[1]
            self.assertTrue((REPO / script).is_file(), script)

    def test_init_installs_it_and_check_reports_missing_and_drift(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        (root / "sdlc-docs/knowledge/development").mkdir(parents=True)
        (root / aisdlc.PROJECT_FILE).write_text(aisdlc.NEW_PROJECT_YAML, encoding="utf-8")
        code, out = run("init", "--check", "--root", str(root))
        self.assertEqual(code, 1)
        self.assertIn("missing " + GUARD, out)
        self.assertEqual(run("init", "--root", str(root))[0], 0)
        self.assertEqual((root / GUARD).read_bytes(), (KIT / "hooks/copilot/guard.json").read_bytes())
        self.assertEqual(run("init", "--check", "--root", str(root))[0], 0)
        (root / GUARD).write_text("{}", encoding="utf-8")
        self.assertIn("differs " + GUARD, run("init", "--check", "--root", str(root))[1])


if __name__ == "__main__":
    unittest.main()
