"""project detect: a proposed project.yaml from the build files, and the `validation_executables` extension is tested in test_config_check and test_s4b."""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aisdlc  # noqa: E402
from aisdlc_lib import config_check as cc  # noqa: E402
from aisdlc_lib import detect as dt  # noqa: E402
from aisdlc_lib import discovery as dc  # noqa: E402
from aisdlc_lib.miniyaml import loads  # noqa: E402

PYPROJECT_UV = '[project]\nname = "api"\nrequires-python = ">=3.9"\ndependencies = ["fastapi"]\n\n[dependency-groups]\ndev = ["pytest"]\n'
NODE_VITEST = '{"name": "ui", "scripts": {"dev": "vite", "build": "vite build", "test": "vitest run"}, "devDependencies": {"vitest": "2.0.5"}}'
NODE_PW = '{"name": "e2e", "scripts": {"test": "playwright test"}, "devDependencies": {"@playwright/test": "1.46.1"}}'


def make(files):
    d = tempfile.TemporaryDirectory()
    root = Path(d.name)
    subprocess.run(["git", "init", "-q"], cwd=d.name, check=True)
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return d, root


def cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = aisdlc.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Detect(unittest.TestCase):
    def test_python_uv_react_playwright(self):
        d, root = make({"backend/pyproject.toml": PYPROJECT_UV, "backend/uv.lock": "version = 1\n", "backend/app/main.py": "x = 1\n",
                        "backend/tests/test_x.py": "def test_a():\n    pass\n", "frontend/package.json": NODE_VITEST,
                        "frontend/src/App.test.jsx": "test('a', () => {})\n", "e2e/package.json": NODE_PW, "e2e/tests/a.spec.js": "x\n",
                        "README.md": "# x\n"})
        with d:
            text, notes = dt.detect(root)
            doc = loads(text)
            self.assertEqual(doc["discovery_roots"], ["backend", "e2e", "frontend", "README.md"])
            by = {c["name"]: c for c in doc["validation_commands"]}
            self.assertEqual(by["backend-tests"]["run"], ["uv", "run", "pytest"])
            self.assertEqual(by["backend-tests"]["cwd"], "backend")
            self.assertNotIn("count", by["backend-tests"])  # no pattern with the three named groups can be proposed for pytest
            self.assertEqual(by["frontend-tests"]["run"], ["npm", "test"])
            self.assertNotIn("count", by["frontend-tests"])
            self.assertEqual(by["frontend-build"]["run"], ["npm", "run", "build"])
            self.assertEqual(by["e2e-playwright"]["run"], ["npx", "playwright", "test"])
            self.assertEqual(sorted(doc["tester_write_paths"]), ["backend/tests", "e2e", "frontend/src"])
            self.assertNotIn("validation_executables", doc)  # uv is on the default list
            # the draft, saved as project.yaml, passes the config check
            (root / dc.PROJECT_FILE).parent.mkdir(parents=True, exist_ok=True)
            (root / dc.PROJECT_FILE).write_text(text, encoding="utf-8")
            errs, _ = cc.check_config(root)
            self.assertEqual(errs, [])

    def test_python_without_uv_uses_python_m_pytest_and_poetry_is_detected(self):
        d, root = make({"requirements.txt": "flask\npytest\n", "tests/test_a.py": "x\n"})
        with d:
            doc = loads(dt.detect(root)[0])
            cmd = doc["validation_commands"][0]
            self.assertEqual(cmd["run"], ["python", "-m", "pytest"])
            self.assertNotIn("cwd", cmd)
        d, root = make({"svc/pyproject.toml": '[tool.poetry]\nname = "svc"\n[tool.poetry.dependencies]\npython = "^3.9"\npytest = "*"\n'})
        with d:
            self.assertEqual(loads(dt.detect(root)[0])["validation_commands"][0]["run"], ["poetry", "run", "pytest"])

    def test_maven_and_node(self):
        d, root = make({"backend/pom.xml": "<project/>", "backend/src/test/java/AppTest.java": "class AppTest {}\n",
                        "frontend/package.json": '{"scripts": {"test": "jest", "build": "x"}, "devDependencies": {"jest": "29"}}'})
        with d:
            doc = loads(dt.detect(root)[0])
            by = {c["name"]: c for c in doc["validation_commands"]}
            self.assertEqual(by["backend-tests"]["run"], ["mvn", "-B", "test"])
            self.assertNotIn("count", by["frontend-tests"])
            count = by["backend-tests"]["count"]  # Maven: the surefire summary line, all three named groups
            self.assertEqual(sorted(re.compile(count).groupindex), ["failures", "skipped", "tests"])
            self.assertEqual(re.search(count, "Tests run: 5, Failures: 1, Errors: 0, Skipped: 2", re.M).groupdict(), {"tests": "5", "failures": "1", "skipped": "2"})
            self.assertIn("backend/src/test", doc["tester_write_paths"])

    def test_output_folders_are_excluded_and_framework_folders_skipped(self):
        d, root = make({"app/package.json": NODE_VITEST, "ai-sdlc/x.md": "x\n", "sdlc-docs/y.md": "y\n"})
        with d:
            (root / "app" / "node_modules").mkdir()
            (root / "app" / "dist").mkdir()
            doc = loads(dt.detect(root)[0])
            self.assertEqual(doc["discovery_roots"], ["app"])
            self.assertEqual(doc["discovery_exclude"], ["app/dist", "app/node_modules"])

    def test_nothing_recognised_says_so(self):
        d, root = make({"docs/readme.txt": "x\n"})
        with d:
            text, notes = dt.detect(root)
            self.assertIn("validation_commands: []", text)
            self.assertTrue(any("No build file" in n for n in notes))


class Cli(unittest.TestCase):
    def test_prints_and_writes_a_draft_but_never_project_yaml_or_an_existing_file(self):
        d, root = make({"app/package.json": NODE_VITEST})
        with d:
            code, out, _ = cli("project", "detect", "--root", str(root))
            self.assertEqual(code, 0)
            self.assertIn("validation_commands:", out)
            code, out, _ = cli("project", "detect", "--root", str(root), "--out", "draft.yaml")
            self.assertEqual(code, 0)
            self.assertTrue((root / "draft.yaml").is_file())
            self.assertEqual(cli("project", "detect", "--root", str(root), "--out", "draft.yaml")[0], 1)  # exists
            self.assertEqual(cli("project", "detect", "--root", str(root), "--out", dc.PROJECT_FILE)[0], 1)  # the real file
            self.assertFalse((root / dc.PROJECT_FILE).exists())


if __name__ == "__main__":
    unittest.main()
