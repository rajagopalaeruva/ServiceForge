"""S1c tests: the resolver file is protected; bad config patterns are ignored (stage S1c)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline_tools import guard_shell, resolver  # noqa: E402


class GuardFixTests(unittest.TestCase):
    def test_resolver_file_is_protected(self):
        self.assertTrue(guard_shell.is_protected("scripts/pipeline_tools/resolver.py"))
        self.assertTrue(guard_shell.is_protected("ServiceForge/scripts/pipeline_tools/resolver.py"))
        self.assertFalse(guard_shell.is_protected("scripts/pipeline_tools/status.py"))

    def _root_with(self, protected):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        cfg = Path(d.name) / "pipeline" / "config"
        cfg.mkdir(parents=True)
        (cfg / "paths.json").write_text(json.dumps({"layout": "legacy", "protected": protected}), encoding="utf-8")
        return Path(d.name)

    def test_invalid_regex_and_non_strings_are_ignored(self):
        root = self._root_with(["(unclosed", 5, None, "", "^ok/"])
        self.assertEqual(resolver.protected_patterns(root), resolver.DEFAULT_PROTECTED + ["^ok/"])

    def test_defaults_survive_all_bad_entries(self):
        root = self._root_with(["[", "*bad"])
        self.assertEqual(resolver.protected_patterns(root), resolver.DEFAULT_PROTECTED)

    def test_every_returned_pattern_compiles(self):
        import re
        for p in resolver.protected_patterns(self._root_with(["(x", "^fine$"])):
            re.compile(p, re.I)


if __name__ == "__main__":
    unittest.main()
