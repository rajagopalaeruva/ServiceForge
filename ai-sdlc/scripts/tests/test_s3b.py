"""Tests added by stage S3b (ADR-012): neutral framework text, project values in sdlc-docs, generated blocks. Standard library only.
Run from the repo root:  python -m unittest discover -s ai-sdlc/scripts/tests -v
"""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import aisdlc  # noqa: E402

REAL = HERE.parents[1]  # ai-sdlc/
REPO = HERE.parents[2]
DEV = "sdlc-docs/knowledge/development"
BEGIN = "<!-- ai-sdlc:begin (test) -->"
END = "<!-- ai-sdlc:end -->"


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


class Root(unittest.TestCase):
    """A scratch repo: a copy of the shipped definitions, the project values file, an AGENTS.md with markers."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.kit = self.tmp / "ai-sdlc"
        shutil.copytree(REAL, self.kit, ignore=shutil.ignore_patterns("tools", "docs", "scripts", "node_modules", "__pycache__"))
        (self.tmp / DEV).mkdir(parents=True)
        (self.tmp / DEV / "project.yaml").write_text("tester_write_paths:\n  - \"app/tests\"\n  - \"web/src\"\n", encoding="utf-8")
        (self.tmp / "AGENTS.md").write_text("# Project\nkeep me\n%s\n%s\ntail\n" % (BEGIN, END), encoding="utf-8", newline="\n")

    def init(self, *extra):
        return run("--kit", str(self.kit), "init", "--root", str(self.tmp), *extra)


class GeneratedBlocks(Root):
    def test_block_is_written_between_the_markers_only(self):
        self.assertEqual(self.init()[0], 0)
        text = (self.tmp / "AGENTS.md").read_text(encoding="utf-8")
        block = (self.kit / "steering/blocks/agents-md.md").read_text(encoding="utf-8")
        self.assertIn(block.strip(), text)
        self.assertTrue(text.startswith("# Project\nkeep me\n"))
        self.assertTrue(text.endswith("tail\n"))
        self.assertEqual(self.init("--check")[0], 0)

    def test_hand_edit_inside_the_block_is_drift_and_outside_is_not(self):
        self.init()
        p = self.tmp / "AGENTS.md"
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace("keep me", "changed outside"), encoding="utf-8", newline="\n")
        self.assertEqual(self.init("--check")[0], 0)
        p.write_text(t.replace("standing instruction", "edited"), encoding="utf-8", newline="\n")
        code, out = self.init("--check")
        self.assertEqual(code, 1)
        self.assertIn("differs AGENTS.md", out)

    def test_crlf_file_stays_crlf(self):
        p = self.tmp / "AGENTS.md"
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.init()
        data = p.read_bytes()
        self.assertNotIn(b"\r\r", data)
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertEqual(self.init("--check")[0], 0)

    def test_markers_missing_is_an_error(self):
        (self.tmp / "AGENTS.md").write_text("# Project\n", encoding="utf-8")
        code, out = self.init("--check")
        self.assertNotEqual(code, 0)
        self.assertIn("markers", out)

    def test_no_agents_file_means_no_block(self):
        (self.tmp / "AGENTS.md").unlink()
        self.assertEqual(self.init()[0], 0)
        self.assertFalse((self.tmp / "AGENTS.md").exists())


class Roster(Root):
    def test_roster_lists_every_agent_and_skill(self):
        self.init()
        text = (self.tmp / ".claude/sdlc-roster.md").read_text(encoding="utf-8")
        for f in (self.kit / "agents").glob("*.md"):
            self.assertIn("`%s`" % f.stem, text)
        for d in (self.kit / "skills").iterdir():
            self.assertIn("`%s`" % d.name, text)
        self.assertIn("main session", text)


class ProjectValues(Root):
    def test_tester_write_rules_come_from_the_project_file(self):
        self.init()
        doc = json.loads((self.tmp / ".kiro/agents/tester-agent.json").read_text(encoding="utf-8"))
        writes = [r["match"][0] for r in doc["permissions"]["rules"] if r["capability"] == "fs_write"]
        project = aisdlc.read_yaml(self.tmp / DEV / "project.yaml")["tester_write_paths"]
        self.assertTrue(project)
        self.assertEqual(writes, ["./sdlc-docs/state/workflows/**"] + ["./%s/**" % p for p in project])

    def test_missing_list_is_an_error(self):
        (self.tmp / DEV / "project.yaml").write_text("other: 1\n", encoding="utf-8")
        code, out = self.init()
        self.assertNotEqual(code, 0)
        self.assertIn("tester_write_paths", out)

    def test_folders_that_open_everything_are_refused(self):
        for bad in (".", "/", "../x", "a/../b", "C:/x"):
            (self.tmp / DEV / "project.yaml").write_text("tester_write_paths:\n  - \"%s\"\n" % bad, encoding="utf-8")
            code, out = self.init()
            self.assertNotEqual(code, 0, bad)
            self.assertIn("project-relative", out)

    def test_trusted_is_only_for_checker_agents(self):
        p = self.kit / "agents/ba-agent.md"
        p.write_text(p.read_text(encoding="utf-8").replace("scope: framework\n", "scope: framework\ntrusted: true\n", 1), encoding="utf-8")
        code, out = self.init()
        self.assertNotEqual(code, 0)
        self.assertIn("trusted", out)

    def test_only_the_checkers_are_trusted_by_the_orchestrator(self):
        self.init()
        doc = json.loads((self.tmp / ".kiro/agents/orchestrator-agent.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["toolsSettings"]["use_subagent"]["trustedAgents"], ["reviewer-agent", "validator-agent"])
        self.assertIn("tester-agent", doc["toolsSettings"]["use_subagent"]["availableAgents"])


@unittest.skipUnless((REPO / DEV / "stack-conventions.md").is_file(), "needs the repo project files")
class MovedText(unittest.TestCase):
    """The project files hold the stack facts that left the framework skills."""
    PHRASES = {
        "stack-conventions.md": ["package by layer", "No `@Autowired` on fields", "ApiExceptionHandler", ("environment.apiBaseUrl", "VITE_API_BASE_URL"),
                                 "mvn -B test", "MockDataStore", "Never use port 8080"],
        "data-model-conventions.md": ["MockDataStore", "no database", "priority"],
    }

    def test_phrases_are_in_the_project_files(self):
        for name, phrases in self.PHRASES.items():
            text = (REPO / DEV / name).read_text(encoding="utf-8")
            for ph in phrases:
                alts = (ph,) if isinstance(ph, str) else ph  # a tuple lists the wordings of different stacks (Angular, React): one must be present
                self.assertTrue(any(a in text for a in alts), "%s: none of %s" % (name, alts))

    def test_framework_skills_do_not_carry_them(self):
        for rel in ("skills/build-code-skill/SKILL.md", "skills/migration-safety-skill/SKILL.md"):
            text = (REAL / rel).read_text(encoding="utf-8")
            for bad in ("@Autowired", "MockDataStore", "mvn ", "Spring", "Angular", "8080"):
                self.assertNotIn(bad, text, rel)
            self.assertIn("stack-conventions.md" if "build" in rel else "data-model-conventions.md", text)


class FindConsumers(unittest.TestCase):
    SCRIPT = REAL / "skills/migration-safety-skill/scripts/find_consumers.py"

    def go(self, cwd, *args):
        p = subprocess.run([sys.executable, str(self.SCRIPT), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
        return p.returncode, p.stdout

    def test_roots_come_from_the_project_file(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / DEV).mkdir(parents=True)
            (d / DEV / "consumer-roots.txt").write_text("# c\nsrc\nskip: build\next: .txt\n", encoding="utf-8")
            (d / "src").mkdir()
            (d / "src/a.txt").write_text("uses Order here\nOrders no\n", encoding="utf-8")
            (d / "src/build").mkdir()
            (d / "src/build/b.txt").write_text("Order", encoding="utf-8")
            (d / "other").mkdir()
            (d / "other/c.txt").write_text("Order", encoding="utf-8")
            code, out = self.go(d, "Order", "--json")
            self.assertEqual(code, 0)
            hits = json.loads(out)["Order"]
            self.assertEqual([(h["file"], h["line"]) for h in hits], [("src/a.txt", 1)])
            code, out = self.go(d, "Order", "--root", "other")
            self.assertIn("1 references in 1 files", out)
            self.assertIn("other/c.txt", out)

    def test_no_roots_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "sdlc-docs").mkdir()
            code, out = self.go(d, "Order")
            self.assertEqual(code, 2)
            self.assertIn("consumer-roots.txt", out)

    @unittest.skipUnless((REPO / DEV / "consumer-roots.txt").is_file() and (REPO / "backend").is_dir(), "needs the repo project files")
    def test_shipped_project_file_finds_the_known_models(self):
        code, out = self.go(REPO, "Technician", "--json")
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["Technician"])


if __name__ == "__main__":
    unittest.main()
