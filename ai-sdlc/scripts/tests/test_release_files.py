"""The release files of a copy: VERSION names the release, CHANGELOG.md has an entry for it at the top."""
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]


class ReleaseFiles(unittest.TestCase):
    def test_version_is_one_line_and_matches_the_first_changelog_entry(self):
        version = (KIT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^fw-[a-z0-9]+$")
        self.assertEqual((KIT / "VERSION").read_text(encoding="utf-8").count("\n"), 1)
        first = re.search(r"(?m)^## (\S+)", (KIT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIsNotNone(first)
        self.assertEqual(first.group(1), version)


if __name__ == "__main__":
    unittest.main()
