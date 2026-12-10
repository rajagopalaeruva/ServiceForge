"""S4d: `discovery baseline` writes discovery-version.json (KADR-002), and `discovery check` validates it."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from aisdlc_lib import discovery as D  # noqa: E402
from test_s4b import Repo, cli, commit, git, write  # noqa: E402

VERDICT = {"verdict": "validated", "method": "test", "evidence": "e", "by": "validator-agent", "at": "2026-12-10"}
STATE = "sdlc-docs/state/workflows/discovery-001/state.json"


def state(status):
    return json.dumps({"stages": [{"id": "validation", "status": "done"}, {"id": "baseline-approval", "status": status}]})


class TestBaseline(Repo):
    def ready(self, status="done"):
        self.ledger([self.fact(1), self.fact(2)])
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/a.jsonl", [dict(VERDICT, fact="F-0001"), dict(VERDICT, fact="F-0002")])
        write(self.root, STATE, state(status))
        return commit(self.root)

    def test_first_baseline(self):
        head = self.ready()
        d = D.baseline(self.root, "discovery-001", "Raja", at="2026-12-10T08:00:00Z")
        self.assertEqual(d, {"version": 1, "commit": head, "date": "2026-12-10", "workflow": "discovery-001", "facts": 2, "by": "Raja"})
        self.assertEqual(json.loads((self.root / D.VERSION).read_text(encoding="utf-8")), d)
        self.assertEqual(D.check(self.root, strict=True), [])

    def test_awaiting_approval_is_enough(self):
        self.ready("awaiting_approval")
        self.assertEqual(D.baseline(self.root, "discovery-001", "Raja")["version"], 1)

    def test_refusals(self):
        self.ready("pending")
        for who in ("", None, "validator-agent"):
            with self.assertRaises(D.DiscoveryError):
                D.baseline(self.root, "discovery-001", who)
        with self.assertRaises(D.DiscoveryError):  # stage still pending
            D.baseline(self.root, "discovery-001", "Raja")
        with self.assertRaises(D.DiscoveryError):  # no such workflow
            D.baseline(self.root, "discovery-009", "Raja")
        with self.assertRaises(D.DiscoveryError):  # no workflow id
            D.baseline(self.root, "", "Raja")
        write(self.root, STATE, state("done"))
        commit(self.root)
        write(self.root, "sdlc-docs/knowledge/project-overview.md", "<!-- discovery: discovery-001 -->\n[F-0001]\n")
        with self.assertRaises(D.DiscoveryError):  # uncommitted knowledge file
            D.baseline(self.root, "discovery-001", "Raja")
        commit(self.root)
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/a.jsonl", [dict(VERDICT, fact="F-0001")])
        commit(self.root)
        with self.assertRaises(D.DiscoveryError):  # F-0002 has no verdict, strict fails
            D.baseline(self.root, "discovery-001", "Raja")
        self.assertFalse((self.root / D.VERSION).exists())

    def test_second_baseline_archives_first_ledger(self):
        self.ready()
        first = D.baseline(self.root, "discovery-001", "Raja")
        commit(self.root)
        self.ledger([self.fact(1), self.fact(2), self.fact(3)])
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/a.jsonl", [dict(VERDICT, fact="F-000%d" % i) for i in (1, 2, 3)])
        head = commit(self.root)
        second = D.baseline(self.root, "discovery-001", "Raja")
        self.assertEqual((second["version"], second["commit"], second["facts"]), (2, head, 3))
        old = (self.root / D.HISTORY / "1" / "facts.jsonl").read_text(encoding="utf-8")
        self.assertEqual(len([x for x in old.splitlines() if x.strip()]), first["facts"])

    def test_check_validates_the_file(self):
        self.ledger([self.fact(1)])
        good = {"version": 1, "commit": self.sha, "date": "2026-12-10", "workflow": "discovery-001", "facts": 1, "by": "Raja"}
        for bad in (dict(good, version=0), dict(good, version="1"), dict(good, commit="zz"), dict(good, date="yesterday"),
                    dict(good, facts=-1), dict(good, by=""), {k: v for k, v in good.items() if k != "by"}, dict(good, extra=1)):
            write(self.root, D.VERSION, json.dumps(bad))
            self.assertTrue(D.check(self.root), bad)
        write(self.root, D.VERSION, "{not json")
        self.assertTrue(D.check(self.root))
        write(self.root, D.VERSION, json.dumps(good))
        self.assertEqual(D.check(self.root), [])

    def test_cli(self):
        self.ready()
        self.assertEqual(cli("discovery", "baseline", "--by", "Raja", "--root", str(self.root))[0], 1)  # no workflow id
        self.assertEqual(cli("discovery", "baseline", "discovery-001", "--by", "x-agent", "--root", str(self.root))[0], 1)
        code, out = cli("discovery", "baseline", "discovery-001", "--by", "Raja", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("version 1", out)
        self.assertEqual(git(self.root, "status", "--porcelain", "--", D.VERSION), "?? " + D.VERSION)


if __name__ == "__main__":
    unittest.main()
