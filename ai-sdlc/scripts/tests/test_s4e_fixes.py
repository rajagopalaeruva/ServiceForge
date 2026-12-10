"""S4e: framework fixes: dry-run writes nothing (1), `state check` without an id (2), `state init` leaves no folder on a bad slug (3),
future timestamps (4), devDependencies counted apart from dependencies (7)."""
import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from aisdlc_lib import discovery as D  # noqa: E402
from test_s4b import Repo, cli, commit, write  # noqa: E402

VERDICT = {"verdict": "validated", "method": "test", "evidence": "e", "by": "validator-agent"}


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


class TestStateFixes(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = str(self.tmp)

    def test_dry_run_writes_nothing(self):  # bug 1
        self.assertEqual(cli("state", "init", "discovery", "1", "--slug", "baseline", "--root", self.root)[0], 0)
        before = snapshot(self.tmp)
        for cmd in ("stage-start", "stage-done"):
            code, out = cli("state", cmd, "discovery-001", "--stage", "repository-discovery", "--dry-run", "--root", self.root)
            self.assertEqual(code, 0 if cmd == "stage-start" else 1, out)
            self.assertEqual(snapshot(self.tmp), before, cmd)
        self.assertIn("dry run", cli("state", "stage-start", "discovery-001", "--dry-run", "--root", self.root)[1])
        self.assertEqual(snapshot(self.tmp), before)
        code, _ = cli("state", "audit", "discovery-001", "--user-input", "x", "--response", "y", "--dry-run", "--root", self.root)
        self.assertEqual((code, snapshot(self.tmp)), (0, before))
        self.assertEqual(cli("state", "stage-start", "discovery-001", "--root", self.root)[0], 0)  # without the flag it writes
        self.assertNotEqual(snapshot(self.tmp), before)

    def test_check_without_id(self):  # bug 2
        code, out = cli("state", "check", "--root", self.root)
        self.assertEqual((code, "no workflows" in out), (0, True))
        cli("state", "init", "discovery", "1", "--slug", "baseline", "--root", self.root)
        cli("state", "init", "discovery", "2", "--slug", "second", "--root", self.root)
        code, out = cli("state", "check", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("STATE OK (discovery-001)", out)
        self.assertIn("STATE OK (discovery-002)", out)
        write(self.tmp, "sdlc-docs/state/workflows/discovery-002/state.json", "{}")
        self.assertEqual(cli("state", "check", "--root", self.root)[0], 1)
        code, out = cli("state", "stage-start", "--root", self.root)  # other commands still need an id
        self.assertEqual(code, 1)
        self.assertIn("needs a workflow id", out)

    def test_bad_slug_leaves_no_folder(self):  # bug 3
        code, out = cli("state", "init", "discovery", "1", "--slug", "Bad Slug!", "--root", self.root)
        self.assertEqual(code, 1, out)
        wf = self.tmp / "sdlc-docs/state/workflows"
        self.assertEqual(list(wf.iterdir()) if wf.exists() else [], [])
        self.assertEqual(cli("state", "init", "discovery", "1", "--slug", "good-slug", "--root", self.root)[0], 0)


class TestLedgerFixes(Repo):
    def test_future_helper(self):  # bug 4
        t = time.time()
        iso = lambda x: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(x))  # noqa: E731
        self.assertFalse(D.future(iso(t - 60)))
        self.assertFalse(D.future(iso(t + 60)))  # inside the 5 minute slack
        self.assertTrue(D.future(iso(t + 3600)))
        self.assertFalse(D.future(time.strftime("%Y-%m-%d", time.gmtime(t))))
        self.assertTrue(D.future(time.strftime("%Y-%m-%d", time.gmtime(t + 3 * 86400))))
        self.assertFalse(D.future("not a date"))

    def test_future_timestamps_are_findings(self):  # bug 4
        later = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 6 * 3600))  # local time written as UTC
        f = self.fact(1)
        f["source"]["timestamp"] = later
        self.ledger([f])
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/a.jsonl", [dict(VERDICT, fact="F-0001", at=later)])
        self.jsonl("sdlc-docs/knowledge/discovery/approvals.jsonl", [{"fact": "F-0001", "by": "Raja", "at": later}])
        errs = self.errs()
        self.assertEqual(errs.count("is in the future"), 3, errs)

    def test_package_json_counts(self):  # bug 7
        d = D._package_facts(json.dumps({"name": "ui", "dependencies": {"a": "1", "b": "2"}, "devDependencies": {"c": "3"},
                                         "scripts": {"build": "x"}}))
        self.assertEqual((d["dependencies"], d["devDependencies"]), (["a", "b"], ["c"]))
        write(self.root, "client/package.json", json.dumps({"name": "ui", "scripts": {"build": "x"}, "dependencies": {"@angular/core": "17.0.0"},
                                                            "devDependencies": {"typescript": "5", "@angular/cli": "17"}}))
        commit(self.root)
        claims = [x["claim"] for x in D.scan(self.root) if "client/package.json" in x["claim"] and "package" in x["claim"]]
        self.assertTrue(any("1 dependencies and 2 devDependencies" in c for c in claims), claims)


if __name__ == "__main__":
    unittest.main()
