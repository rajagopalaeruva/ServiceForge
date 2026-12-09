"""Tests added by stage S3a (ADR-012): the framework lives in ai-sdlc/, copies are installed by init. Standard library only.
Run from the repo root:  python -m unittest discover -s ai-sdlc/scripts/tests -v
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline_tools import guard_protected, resolver  # noqa: E402
from pipeline_tools.common import repo_root  # noqa: E402

REPO = Path(__file__).resolve().parents[3]


class Layout(unittest.TestCase):
    def test_repo_root_is_three_levels_above_the_tools(self):
        self.assertEqual(repo_root().resolve(), REPO)
        self.assertEqual(resolver._default_root().resolve(), REPO)
        self.assertTrue((REPO / "ai-sdlc" / "scripts" / "pipeline.py").is_file())

    def test_old_framework_folders_are_gone(self):
        for old in ("pipeline", "scripts", "tools/memory_pipeline"):
            tracked = subprocess.run(["git", "ls-files", old], cwd=REPO, capture_output=True, text=True).stdout.strip()
            self.assertEqual(tracked, "", old + " still has tracked files")

    def test_config_is_in_the_framework_and_has_no_extra_adr_dirs(self):
        cfg = json.loads((REPO / "ai-sdlc/config/paths.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(cfg["layout"], "v2")
        self.assertNotIn("extra_adr_dirs", cfg)
        self.assertEqual(resolver.adr_dirs(REPO), ["sdlc-docs/knowledge/architecture/decisions", "ai-sdlc/docs/decisions"])

    def test_framework_and_product_adrs_are_both_found(self):
        self.assertTrue(list((REPO / "ai-sdlc/docs/decisions").glob("ADR-012-*.md")))
        self.assertTrue(list((REPO / "sdlc-docs/knowledge/architecture/decisions").glob("ADR-001-*.md")))

    def test_memory_sources_point_at_the_framework_index(self):
        cfg = json.loads((REPO / "sdlc-docs/memory/config/extract-sources.json").read_text(encoding="utf-8"))
        paths = [s.get("path") for s in cfg["sources"] if s["kind"] == "adr-index"]
        self.assertIn("ai-sdlc/docs/decisions/_index.md", paths)
        for p in paths:
            self.assertTrue((REPO / p).is_file(), p)


class Protected(unittest.TestCase):
    CASES = [
        "ai-sdlc/hooks/kiro/guard-shell.json", "ai-sdlc/hooks/githooks/pre-push", "ai-sdlc/steering/sdlc-core.md",
        "ai-sdlc/scripts/pipeline_tools/guard_shell.py", "ai-sdlc/scripts/pipeline_tools/guard_protected.py",
        "ai-sdlc/scripts/pipeline_tools/resolver.py", "ai-sdlc/config/paths.json", ".kiro/hooks/guard-shell.json",
        ".githooks/pre-push", "AGENTS.md", "sdlc-docs/state/workflows/feature-001/state.json",
    ]

    def test_new_locations_are_protected(self):
        pats = [re.compile(p, re.I) for p in resolver.protected_patterns(REPO)]
        for rel in self.CASES:
            self.assertTrue(any(p.search(rel) for p in pats), rel)

    def test_ordinary_framework_files_are_not(self):
        pats = [re.compile(p, re.I) for p in resolver.protected_patterns(REPO)]
        for rel in ("ai-sdlc/agents/ba-agent.md", "ai-sdlc/scripts/pipeline_tools/status.py", "ai-sdlc/docs/ARCHITECTURE.md"):
            self.assertFalse(any(p.search(rel) for p in pats), rel)

    def test_config_list_matches_the_built_in_list(self):
        cfg = json.loads((REPO / "ai-sdlc/config/paths.json").read_text(encoding="utf-8-sig"))
        self.assertIn(r"(^|/)ai-sdlc/(hooks|steering)(/|$)", cfg["protected"])
        self.assertIn(r"(^|/)ai-sdlc/(hooks|steering)(/|$)", resolver.DEFAULT_PROTECTED)


class NextId(unittest.TestCase):
    def test_adr_numbers_count_framework_and_product_adrs(self):
        script = REPO / "ai-sdlc/skills/bug-analysis-skill/scripts/next_id.py"
        out = subprocess.run([sys.executable, str(script), "adr", "--json"], cwd=REPO, capture_output=True, text=True).stdout
        highest = json.loads(out)["highest"]
        framework = max(int(m.group(1)) for f in (REPO / "ai-sdlc/docs/decisions").glob("ADR-*.md")
                        if (m := re.match(r"ADR-(\d+)-", f.name)))
        self.assertGreaterEqual(highest, framework)


if __name__ == "__main__":
    unittest.main()
