"""S4c-fix: generated Kiro agents carry toolsSettings.fs_write.allowedPaths (non-interactive writes), exact write_files."""
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
ROOT = KIT.parent
AGENTS = ROOT / ".kiro" / "agents"


def installed(name):
    return json.loads((AGENTS / ("%s.json" % name)).read_text(encoding="utf-8"))


def fs_write_rules(doc):
    return [r["match"][0][2:] for r in doc["permissions"]["rules"] if r["capability"] == "fs_write"]


class AllowedPaths(unittest.TestCase):
    def test_every_agent_with_write_rules_has_the_same_allowed_paths(self):
        for f in sorted(AGENTS.glob("*.json")):
            doc = json.loads(f.read_text(encoding="utf-8"))
            rules = fs_write_rules(doc)
            got = ((doc.get("toolsSettings") or {}).get("fs_write") or {}).get("allowedPaths")
            self.assertEqual(got, rules or None, f.name)

    def test_validator_writes_only_verdicts(self):
        self.assertEqual(installed("validator-agent")["toolsSettings"]["fs_write"]["allowedPaths"],
                         ["sdlc-docs/knowledge/discovery/verdicts/**"])

    def test_architect_lists_exact_files_and_never_the_checker_or_human_files(self):
        paths = installed("architect-agent")["toolsSettings"]["fs_write"]["allowedPaths"]
        self.assertIn("sdlc-docs/knowledge/discovery/facts.jsonl", paths)
        self.assertIn("sdlc-docs/knowledge/project-overview.md", paths)
        patterns = ["sdlc-docs/knowledge/architecture/decisions/ADR-*.md", "sdlc-docs/state/workflows/feature-*/planning/workflow-plan.md",
                    "sdlc-docs/state/workflows/feature-*/plan.md", "sdlc-docs/state/workflows/feature-*/decisions.md"]
        self.assertEqual([p for p in paths if "*" in p], patterns)  # S4f: the only wildcards, for ADR and feature plan outputs
        exact = [p for p in paths if p not in patterns]
        for p in exact:
            self.assertFalse(set("*?[") & set(p), p)
            self.assertTrue(p.startswith("sdlc-docs/knowledge/"), p)
        for banned in ("verdicts", "approvals.jsonl", "history", "discovery-version.json", "project.yaml"):
            self.assertFalse([p for p in paths if banned in p], banned)
        self.assertEqual([p for p in exact if "decisions" in p], ["sdlc-docs/knowledge/architecture/decisions/_index.md"])
        for never in ("spec.md", "state.json", "state.md", "audit.md", "metrics.md", "review"):  # the BA, reviewer and state script own these
            self.assertFalse([p for p in paths if never in p], never)

    def test_orchestrator_keeps_its_subagent_settings_and_writes_nothing(self):
        doc = installed("orchestrator-agent")
        self.assertIn("use_subagent", doc["toolsSettings"])
        self.assertNotIn("fs_write", doc["toolsSettings"])

    def test_tester_paths_include_the_project_folders(self):
        project = aisdlc.read_yaml(ROOT / "sdlc-docs/knowledge/development/project.yaml")["tester_write_paths"]
        paths = installed("tester-agent")["toolsSettings"]["fs_write"]["allowedPaths"]
        self.assertEqual(paths, ["sdlc-docs/state/workflows/**"] + ["%s/**" % p.strip("/") for p in project])


class WriteFilesCheck(unittest.TestCase):
    def test_bad_entries_are_rejected(self):
        base = aisdlc.load_agents(KIT)["architect-agent"]
        self.assertEqual([e for e in aisdlc.check_agents({"architect-agent": base}) if "write_files" in e], [])
        for bad in (["sdlc-docs/*.md"], ["../x.md"], ["/abs.md"], ["C:/x.md"], ["a\\b.md"], ["a//b.md"], ["a/"], ["a?.md"], ["a[1].md"], "one.md", [3]):
            a = copy.deepcopy(base)
            a["write_files"] = bad
            errs = aisdlc.check_agents({"architect-agent": a})
            self.assertTrue([e for e in errs if "write_files" in e], bad)


class WritePatternsCheck(unittest.TestCase):
    def test_bad_patterns_are_rejected(self):
        base = aisdlc.load_agents(KIT)["architect-agent"]
        self.assertEqual([e for e in aisdlc.check_agents({"architect-agent": base}) if "write_patterns" in e], [])
        for bad in (["sdlc-docs/plan.md"], ["*/plan.md"], ["sdlc-docs/**"], ["sdlc-docs/a/**/b.md"], ["../x/*.md"], ["/abs/*.md"], ["a\\b/*.md"],
                    ["a//b/*.md"], ["a/?.md"], ["a/[1].md"], "a/*.md", [3]):
            a = copy.deepcopy(base)
            a["write_patterns"] = bad
            errs = aisdlc.check_agents({"architect-agent": a})
            self.assertTrue([e for e in errs if "write_patterns" in e], bad)
if __name__ == "__main__":
    unittest.main()
