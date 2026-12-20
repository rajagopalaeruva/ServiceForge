import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402
from aisdlc_lib.miniyaml import YamlError, loads  # noqa: E402

REAL = HERE.parents[1]  # ai-sdlc/
REPO = HERE.parents[2]


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


class KitCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.kit = Path(self.tmp) / "ai-sdlc"
        shutil.copytree(REAL, self.kit, ignore=shutil.ignore_patterns("tools", "docs", "scripts", "node_modules", "__pycache__"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def edit(self, rel, old, new):
        p = self.kit / rel
        t = p.read_text(encoding="utf-8")
        self.assertIn(old, t)
        p.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")

    def policy(self):
        return run("--kit", str(self.kit), "policy", "--validate")


class MiniYaml(unittest.TestCase):
    def test_subset(self):
        d = loads("a: 1\nb:\n  - x\n  - y: true\n    z: [1, 2]\nc: null # c\n")
        self.assertEqual(d, {"a": 1, "b": ["x", {"y": True, "z": [1, 2]}], "c": None})

    def test_rejects(self):
        for bad in ("a: 1\na: 2\n", "a: {b: 1}\n", "a: |\n", "\ta: 1\n", "a: [1, 2\n"):
            with self.assertRaises(YamlError, msg=bad):
                loads(bad)


class Shipped(KitCase):
    def test_policy_validates(self):
        self.assertEqual(self.policy()[0], 0)

    def test_agents_in_sync_and_ten(self):
        code, out = run("init", "--check", "--root", str(REPO))  # D7: installed copies equal their sources
        self.assertEqual(code, 0, out)
        self.assertEqual(len(list((REAL / "agents").glob("*.md"))), 10)

    def test_every_workflow_present(self):
        self.assertEqual({f.stem for f in (REAL / "workflows").glob("*.yaml")},
                         {"feature", "bug", "migration", "discovery", "tech-debt"})


class PolicyFails(KitCase):
    def assert_fails(self, text):
        code, out = self.policy()
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)

    def test_negative_retries(self):
        self.edit("config/policies.yaml", "max_retries: 2", "max_retries: -1")
        self.assert_fails("max_retries")

    def test_bad_on_limit(self):
        self.edit("config/policies.yaml", "on_limit: escalate", "on_limit: shrug")
        self.assert_fails("on_limit")

    def test_unknown_stage(self):
        self.edit("config/policies.yaml", "stage: build", "stage: nope")
        self.assert_fails("no stage 'nope'")

    def test_unknown_workflow(self):
        self.edit("config/policies.yaml", "workflow: feature\n    stage: build", "workflow: zzz\n    stage: build")
        self.assert_fails("unknown workflow 'zzz'")

    def test_malformed_yaml_exits_2(self):
        (self.kit / "config" / "policies.yaml").write_text("version: 1\nversion: 1\n", encoding="utf-8")
        code, out = self.policy()
        self.assertEqual(code, 2, out)

    def test_maker_equals_checker(self):
        self.edit("workflows/feature.yaml", "maker: ba-agent\n    checker: reviewer-agent",
                  "maker: reviewer-agent\n    checker: reviewer-agent")
        self.assert_fails("same agent")

    def test_unknown_agent(self):
        self.edit("workflows/feature.yaml", "maker: ba-agent", "maker: ghost-agent")
        self.assert_fails("unknown maker")

    def test_checker_must_be_checker_kind(self):
        self.edit("workflows/feature.yaml", "maker: ba-agent\n    checker: reviewer-agent",
                  "maker: ba-agent\n    checker: developer-agent")
        self.assert_fails("not a checker agent")

    def test_checker_without_resources(self):
        self.edit("agents/code-review-agent.md", '    - "code-review-skill"', "")
        self.edit("agents/code-review-agent.md", '    - "AGENTS.md"', "")
        self.edit("agents/code-review-agent.md", "  files:\n\n  skills:", "  files: []\n  skills: []")
        self.assert_fails("narrow resources")

    def test_agent_id_mismatch(self):
        self.edit("agents/ba-agent.md", "id: ba-agent", "id: other")
        self.assert_fails("does not match file name")


class Drift(KitCase):
    """init --check: an installed copy must equal what the sources generate (ADR-012 D7)."""
    def setUp(self):
        super().setUp()
        self.root = Path(self.tmp)
        (self.root / 'sdlc-docs/knowledge/development').mkdir(parents=True)  # S3b: the generator reads project values from here
        shutil.copy(REPO / 'sdlc-docs/knowledge/development/project.yaml', self.root / 'sdlc-docs/knowledge/development/project.yaml')
        self.assertEqual(run("--kit", str(self.kit), "init", "--root", str(self.root))[0], 0)
    def check(self):
        return run("--kit", str(self.kit), "init", "--check", "--root", str(self.root))
    def test_install_then_check(self):
        self.assertEqual(self.check()[0], 0)
        self.assertTrue((self.root / ".kiro/agents/ba-agent.json").is_file())
        self.assertTrue((self.root / ".claude/agents/ba-agent.md").is_file())
    def test_changed_definition_is_drift(self):
        self.edit("agents/ba-agent.md", '  - "write"', '  - "write"\n  - "shell"')
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("differs .kiro/agents/ba-agent.json", out)
        self.assertIn("differs .claude/agents/ba-agent.md", out)
    def test_edited_installed_file_is_drift(self):
        p = self.root / ".kiro/agents/ba-agent.json"
        p.write_text(p.read_text(encoding="utf-8").replace("ba-agent", "ba-agentX", 1), encoding="utf-8")
        self.assertIn("differs .kiro/agents/ba-agent.json", self.check()[1])
    def test_crlf_is_not_drift(self):
        p = self.root / ".claude/agents/ba-agent.md"
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.check()[0], 0)
    def test_missing_and_orphan(self):
        (self.root / ".kiro/agents/bug-agent.json").unlink()
        (self.root / ".kiro/agents/old.json").write_text("{}", encoding="utf-8")
        out = self.check()[1]
        self.assertIn("missing .kiro/agents/bug-agent.json", out)
        self.assertIn("orphan .kiro/agents/old.json", out)
    def test_skill_and_hook_copies_are_checked(self):
        (self.kit / "hooks/kiro").mkdir(parents=True, exist_ok=True)
        (self.kit / "hooks/kiro/h.json").write_text("{}", encoding="utf-8")
        self.assertIn("missing .kiro/hooks/h.json", self.check()[1])
        self.assertEqual(run("--kit", str(self.kit), "init", "--root", str(self.root))[0], 0)
        self.assertEqual(self.check()[0], 0)
        (self.root / ".kiro/hooks/h.json").write_text("{ }", encoding="utf-8")
        self.assertIn("differs .kiro/hooks/h.json", self.check()[1])
    def test_shell_hook_must_be_lf(self):
        (self.kit / "hooks/githooks").mkdir(parents=True, exist_ok=True)
        (self.kit / "hooks/githooks/pre-push").write_bytes(b"#!/bin/sh\r\necho x\r\n")  # a CRLF source is installed as LF
        self.assertEqual(run("--kit", str(self.kit), "init", "--root", str(self.root))[0], 0)
        hook = self.root / ".githooks/pre-push"
        self.assertEqual(hook.read_bytes(), b"#!/bin/sh\necho x\n")
        self.assertEqual(self.check()[0], 0)
        hook.write_bytes(b"#!/bin/sh\r\necho x\r\n")
        self.assertIn("differs .githooks/pre-push", self.check()[1])
    def test_kiro_file_is_v3_and_checker_agents_are_delegates_of_the_orchestrator(self):
        import json
        doc = json.loads((self.root / ".kiro/agents/orchestrator-agent.json").read_text(encoding="utf-8"))
        self.assertIn("use_subagent", doc["tools"])
        self.assertIn("subagent/reviewer-agent", doc["tools"])
        self.assertNotIn("kiroUpgrade", doc)
        self.assertEqual(doc["permissions"]["rules"][-1], {"capability": "fs_read", "match": ["./**"], "effect": "allow"})
        rev = json.loads((self.root / ".kiro/agents/reviewer-agent.json").read_text(encoding="utf-8"))
        self.assertEqual([r["match"] for r in rev["permissions"]["rules"] if r["capability"] == "fs_write"][0], ["./sdlc-docs/state/workflows/**"])
    def test_kiro_search_maps_to_grep_search_and_file_search_and_only_for_agents_with_search(self):
        import json
        rev = json.loads((self.root / ".kiro/agents/reviewer-agent.json").read_text(encoding="utf-8"))
        for t in ("read", "grep_search", "file_search"):
            self.assertIn(t, rev["tools"])
            self.assertIn(t, rev["allowedTools"])
        self.assertNotIn("grep", rev["tools"])
        self.assertNotIn("glob", rev["tools"])
        base = {"id": "x-agent", "description": "d", "resources": {}}
        out = Path(self.tmp)
        def gen(tools):
            return json.loads(aisdlc.kiro_agent(dict(base, tools=tools), out, out))
        no_search = gen(["read", "write"])
        self.assertEqual(no_search["tools"], ["read", "write"])
        self.assertEqual(no_search["allowedTools"], ["read"])
        self.assertEqual(gen(["search"])["tools"], ["read", "grep_search", "file_search"])
        self.assertEqual(gen(["shell"])["tools"], ["shell"])
        self.assertEqual(gen(["shell"])["allowedTools"], [])
    def test_claude_files_match_the_files_of_before_the_move(self):
        text = (self.root / ".claude/agents/reviewer-agent.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: reviewer-agent\ndescription: "))
        self.assertIn("\ntools: Read, Grep, Glob, Edit\nmodel: inherit\n---\n", text)
class Scopes(KitCase):
    def repo(self, skills=(), rules=()):
        r = Path(self.tmp) / "repo"
        for s in skills:
            (r / "ai-sdlc/skills" / s).mkdir(parents=True)
            (r / "ai-sdlc/skills" / s / "SKILL.md").write_text("x", encoding="utf-8")
        (r / "sdlc-docs/knowledge/development").mkdir(parents=True)
        (r / "ai-sdlc/config").mkdir(parents=True, exist_ok=True)
        for n in rules:
            where = r / "ai-sdlc/config" if n == "security-baseline" else r / "sdlc-docs/knowledge/development"
            (where / f"{n}.md").write_text("x", encoding="utf-8")
        return r

    def test_unmarked_and_stale(self):
        marks = aisdlc.read_yaml(self.kit / "config/scope-marks.yaml")
        r = self.repo(skills=list(marks["skills"])[:-1] + ["new-skill"], rules=list(marks["rules"]))
        code, out = run("--kit", str(self.kit), "scopes", "--check", "--repo", str(r))
        self.assertEqual(code, 1)
        self.assertIn("'new-skill' has no scope mark", out)
        self.assertIn("but no such file", out)

    def test_missing_project_rule_file_is_not_an_error(self):
        # P-1: a project mark whose rule file is absent (another project) passes; a framework mark still fails
        marks = aisdlc.read_yaml(self.kit / "config/scope-marks.yaml")
        r = self.repo(skills=list(marks["skills"]), rules=["security-baseline"])
        code, out = run("--kit", str(self.kit), "scopes", "--check", "--repo", str(r))
        self.assertEqual((code, out.strip()), (0, "SCOPES OK"))
        shutil.rmtree(r / "ai-sdlc/skills" / list(marks["skills"])[0])
        code, out = run("--kit", str(self.kit), "scopes", "--check", "--repo", str(r))
        self.assertEqual(code, 1)
        self.assertIn("but no such file", out)

    def test_invalid_scope(self):
        self.edit("config/scope-marks.yaml", "review-skill: framework", "review-skill: both")
        marks = aisdlc.read_yaml(self.kit / "config/scope-marks.yaml")
        r = self.repo(skills=list(marks["skills"]), rules=list(marks["rules"]))
        self.assertIn("invalid scope 'both'", run("--kit", str(self.kit), "scopes", "--check", "--repo", str(r))[1])


if __name__ == "__main__":
    unittest.main()
