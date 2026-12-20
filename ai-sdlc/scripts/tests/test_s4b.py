"""KADR-002 tests: discovery ledger, verdicts, approvals, scan, impact, run-commands, the discovery workflow and agent."""
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402
from aisdlc_lib import discovery as D  # noqa: E402
KIT = HERE.parents[1]  # ai-sdlc/

PROJECT = ("discovery_roots:\n  - server\n  - client\ndiscovery_exclude:\n  - server/target\n"
           "validation_commands:\n  - name: echo\n    run: [\"python\", \"-c\", \"print(1)\"]\n    cwd: server\n"
           "  - name: missing-tool\n    run: [\"mvnw\", \"--version\"]\n")
POM = "<project><parent><artifactId>spring-boot-starter-parent</artifactId><version>3.2.0</version></parent>" \
      "<properties><java.version>17</java.version></properties><dependencies><dependency><artifactId>web</artifactId></dependency>" \
      "<dependency><artifactId>test</artifactId></dependency></dependencies></project>\n"


def cli(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True).stdout.strip()


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def commit(root, msg="c"):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "app"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        write(self.root, "server/pom.xml", POM)
        write(self.root, "server/src/main/App.java", "class App {\n  void run() {}\n  int total() { return 1; }\n}\n")
        write(self.root, "server/src/test/AppTest.java", "class AppTest {}\n")
        write(self.root, "client/package.json", json.dumps({"name": "ui", "scripts": {"start": "ng serve", "build": "ng build"},
                                                               "dependencies": {"@angular/core": "17.0.0"}}))
        write(self.root, "client/src/app.ts", "export const a = 1;\n")
        write(self.root, "ai-sdlc/x.md", "framework\n")
        write(self.root, "sdlc-docs/knowledge/development/project.yaml", PROJECT)
        self.sha = commit(self.root)

    def fact(self, i, status="Discovered", path="server/src/main/App.java", **kw):
        f = {"id": "F-%04d" % i, "claim": "c%d" % i, "status": status, "confidence": "high",
             "source": {"repo": "app", "branch": "main", "commit": self.sha, "path": path, "timestamp": "2026-12-09"}}
        f.update(kw)
        return f

    def ledger(self, facts):
        write(self.root, D.LEDGER, "".join(json.dumps(f) + "\n" for f in facts))

    def jsonl(self, rel, rows):
        write(self.root, rel, "".join(json.dumps(r) + "\n" for r in rows))

    def errs(self):
        return "\n".join(D.check(self.root))


class TestCheck(Repo):
    def test_good_ledger(self):
        f1 = self.fact(1)
        f1["source"].update(symbol="total", lines="2-3")
        self.ledger([f1, self.fact(2, "Inferred", derived_from=["F-0001"]),
                     {"id": "F-0003", "claim": "no logging config", "status": "Unknown", "confidence": "low", "note": "no file found"}])
        write(self.root, "sdlc-docs/knowledge/project-overview.md", "<!-- discovery: discovery-001 -->\nThe app [F-0001] runs.\n")
        self.assertEqual(self.errs(), "")

    def test_each_rule(self):
        cases = {
            "does not exist": self.fact(1, path="server/missing.java"),
            "symbol 'nope' not found": {**self.fact(1), "source": {**self.fact(1)["source"], "symbol": "nope"}},
            "outside": {**self.fact(1), "source": {**self.fact(1)["source"], "lines": "2-99"}},
            "not allowed here": self.fact(1, "Validated"),
            "needs derived_from": self.fact(1, "Inferred"),
            "needs a source": {"id": "F-0001", "claim": "x", "status": "Discovered", "confidence": "high"},
            "needs a note": {"id": "F-0001", "claim": "x", "status": "Unknown", "confidence": "low"},
            "confidence must": self.fact(1, confidence="certain"),
            "not a project-relative": self.fact(1, path="../etc/passwd"),
            "hex commit": {**self.fact(1), "source": {**self.fact(1)["source"], "commit": "main"}},
            "derived_from is only": self.fact(1, derived_from=["F-0002"]),
        }
        for want, f in cases.items():
            self.ledger([f])
            self.assertIn(want, self.errs(), want)

    def test_duplicate_and_derived_unknown_id(self):
        self.ledger([self.fact(1), self.fact(1), self.fact(2, "Inferred", derived_from=["F-0099"])])
        e = self.errs()
        self.assertIn("duplicate id F-0001", e)
        self.assertIn("derived_from 'F-0099'", e)

    def test_depends_on_rules(self):
        """F10-2: depends_on is a non-empty list of project-relative paths, only on a fact with a source."""
        self.ledger([self.fact(1, depends_on=["client/src", "server/pom.xml"])])
        self.assertEqual(self.errs(), "")
        for bad in ("client", [], [1], ["."], ["../x"], [""]):
            self.ledger([self.fact(1, depends_on=bad)])
            self.assertIn("depends_on must be a non-empty list", self.errs(), repr(bad))
        self.ledger([{"id": "F-0001", "claim": "x", "status": "Unknown", "confidence": "low", "note": "n", "depends_on": ["server"]}])
        self.assertIn("depends_on needs a source", self.errs())

    def test_folder_source_and_root(self):
        self.ledger([self.fact(1, path="server"), self.fact(2, path=".")])
        self.assertEqual(self.errs(), "")
        f = self.fact(3, path="server")
        f["source"]["symbol"] = "x"
        self.ledger([f])
        self.assertIn("need a file", self.errs())

    def test_verdicts_and_approvals(self):
        self.ledger([self.fact(1), {"id": "F-0002", "claim": "u", "status": "Unknown", "confidence": "low", "note": "n"}])
        good = {"fact": "F-0001", "verdict": "validated", "method": "cross-check", "evidence": "read App.java", "by": "validator-agent", "at": "2026-12-09"}
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/run1.jsonl", [good])
        self.assertEqual(self.errs(), "")
        bad = [{**good, "by": "architect-agent"}, {**good, "fact": "F-0002"}, {**good, "method": "guess"}, {**good, "evidence": ""}, {**good, "fact": "F-0042"}]
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/run1.jsonl", bad)
        e = self.errs()
        for want in ("only validator-agent writes verdicts", "cannot be validated", "method must", "evidence is empty", "'F-0042' is not in the ledger"):
            self.assertIn(want, e)
        self.jsonl(D.APPROVALS, [{"fact": "F-0001", "by": "reviewer-agent", "at": "2026-12-09"}])
        self.assertIn("must name a person", self.errs())

    def test_documents(self):
        self.ledger([self.fact(1)])
        write(self.root, "sdlc-docs/knowledge/technology-stack.md", "<!-- discovery: x -->\nNo citation here.\n")
        write(self.root, "sdlc-docs/knowledge/architecture/a.md", "Claim [F-0007].\n")
        e = self.errs()
        self.assertIn("must cite at least one fact", e)
        self.assertIn("cites F-0007", e)

    def test_no_ledger_is_fine(self):
        self.assertEqual(self.errs(), "")


class TestStatus(Repo):
    def test_effective_status(self):
        self.ledger([self.fact(1), self.fact(2), self.fact(3), {"id": "F-0004", "claim": "u", "status": "Unknown", "confidence": "low", "note": "n"}])
        v = lambda f, k, at: {"fact": f, "verdict": k, "method": "test", "evidence": "e", "by": "validator-agent", "at": at}  # noqa: E731
        self.jsonl("sdlc-docs/knowledge/discovery/verdicts/a.jsonl",
                   [v("F-0001", "validated", "2026-12-09"), v("F-0002", "validated", "2026-12-08"), v("F-0002", "contradicted", "2026-12-09"),
                    v("F-0003", "validated", "2026-12-09")])
        self.assertEqual(D.approve(self.root, ["F-0001", "F-0002"], "Raja", at="2026-12-10"), 2)
        self.assertEqual(D.approve(self.root, ["F-0001"], "Raja"), 0)  # idempotent
        r = D.status_report(self.root)
        self.assertEqual(r["counts"]["Human Approved"], 1)  # F-0001
        self.assertEqual(r["counts"]["Validated"], 1)       # F-0003
        self.assertEqual(r["counts"]["Discovered"], 1)      # F-0002: contradicted, so the approval does not count and it stays Discovered
        self.assertEqual(r["counts"]["Unknown"], 1)
        reasons = {(g["id"], g["reason"]) for g in r["gaps"]}
        self.assertIn(("F-0002", "contradicted by the validator"), reasons)
        self.assertIn(("F-0004", "Unknown"), reasons)

    def test_approve_rules(self):
        self.ledger([self.fact(1)])
        for who in ("", "validator-agent", None):
            with self.assertRaises(D.DiscoveryError):
                D.approve(self.root, ["F-0001"], who)
        with self.assertRaises(D.DiscoveryError):
            D.approve(self.root, ["F-0009"], "Raja")


class TestStrict(Repo):
    def test_forged_status_is_not_counted(self):
        self.ledger([self.fact(1, "Validated"), self.fact(2, "Human Approved")])
        r = D.status_report(self.root)
        self.assertEqual(r["counts"]["Validated"], 0)
        self.assertEqual(r["counts"]["Human Approved"], 0)
        self.assertEqual(r["counts"]["Invalid"], 2)
        self.assertIn("not allowed here", self.errs())

    def test_strict_needs_a_verdict_and_accepts_supersession(self):
        self.ledger([self.fact(1), self.fact(2, superseded_by="F-0003"), self.fact(3)])
        v = {"fact": "F-0001", "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"}
        self.jsonl(D.VERDICTS + "/a.jsonl", [v])
        e = "\n".join(D.check(self.root, strict=True))
        self.assertIn("F-0003: no verdict yet", e)
        self.assertNotIn("F-0002", e)
        self.jsonl(D.VERDICTS + "/a.jsonl", [v, {**v, "fact": "F-0003", "verdict": "contradicted"}])
        self.assertIn("F-0003: contradicted", "\n".join(D.check(self.root, strict=True)))
        self.jsonl(D.VERDICTS + "/a.jsonl", [v, {**v, "fact": "F-0003"}])
        self.assertEqual(D.check(self.root, strict=True), [])
        self.assertEqual(D.status_report(self.root)["counts"]["Superseded"], 1)

    def test_superseded_by_must_exist(self):
        self.ledger([self.fact(1, superseded_by="F-0042")])
        self.assertIn("superseded_by 'F-0042'", self.errs())

    def test_verdict_order_date_then_file_number(self):
        self.ledger([self.fact(1)])
        v = lambda k, at, f: {"fact": "F-0001", "verdict": k, "method": "test", "evidence": "e", "by": "validator-agent", "at": at, "_file": f, "_line": 1}  # noqa: E731
        eff = D.effective([self.fact(1)], [v("contradicted", "2026-12-09", "a-2.jsonl"), v("validated", "2026-12-09", "a-10.jsonl")], [])
        self.assertEqual(eff["F-0001"]["status"], "Validated")  # -10 is newer than -2
        eff = D.effective([self.fact(1)], [v("validated", "2026-12-09T10:00:00Z", "a.jsonl"), v("contradicted", "2026-12-09", "b.jsonl")], [])
        self.assertEqual(eff["F-0001"]["verdict"], "validated")  # a bare date is the start of the day


class TestScan(Repo):
    def test_scan_and_refresh(self):
        n, old = D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        self.assertEqual(old, 0)
        facts = [json.loads(x) for x in (self.root / D.LEDGER).read_text(encoding="utf-8").splitlines()]
        claims = " ".join(f["claim"] for f in facts)
        self.assertIn("Maven build using Java 17", claims)
        self.assertIn("@angular/core 17.0.0", claims)
        self.assertNotIn("ai-sdlc", claims)  # outside the discovery roots
        self.assertTrue(all(f["origin"] == "scan" and f["status"] == "Discovered" for f in facts))
        self.assertEqual(self.errs(), "")
        with self.assertRaises(D.DiscoveryError):
            D.scan_into_ledger(self.root)
        before = (self.root / D.LEDGER).read_bytes()
        self.assertEqual(D.scan_into_ledger(self.root, refresh=True)[1], n)
        self.assertEqual((self.root / D.LEDGER).read_bytes(), before)  # unchanged tree: same ids, same records (F4-2)
        self.assertFalse((self.root / D.HISTORY).exists() and list((self.root / D.HISTORY).glob("scan-*.jsonl")))
    def refresh(self, **kw):
        rep = {}
        D.scan_into_ledger(self.root, refresh=True, at="2026-12-09T11:00:00Z", report=rep, **kw)
        return rep
    def rows(self):
        return [json.loads(x) for x in (self.root / D.LEDGER).read_text(encoding="utf-8").splitlines()]
    def test_refresh_changed_build_file_keeps_its_id(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        before = {r["source"]["path"]: r for r in self.rows()}
        pid = before["server/pom.xml"]["id"]
        self.jsonl(D.VERDICTS + "/a.jsonl", [{"fact": pid, "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"}])
        derived = self.fact(900, status="Inferred", origin="maker", derived_from=[pid])
        write(self.root, D.LEDGER, (self.root / D.LEDGER).read_text(encoding="utf-8") + json.dumps(derived) + "\n")
        write(self.root, "server/pom.xml", POM.replace("17", "21"))
        commit(self.root)
        rep = self.refresh()
        after = {r["source"]["path"]: r for r in self.rows() if "source" in r and r.get("origin") == "scan"}
        self.assertEqual(after["server/pom.xml"]["id"], pid)
        self.assertIn("Java 21", after["server/pom.xml"]["claim"])
        self.assertEqual(rep["changed"], sorted([pid, before["."]["id"]]))  # the pom fact, and the repository fact (it names the commit)
        self.assertEqual(rep["review"], ["F-0900"])
        self.assertEqual(rep["paths"][pid], "server/pom.xml")  # F8-2: the report names the file of each scan fact
        self.assertEqual(after["client/package.json"]["id"], before["client/package.json"]["id"])
        self.assertIn(before["client/package.json"]["id"], rep["kept"])
        self.assertEqual((self.root / D.VERDICTS / "a.jsonl").read_text(encoding="utf-8"), "")  # verdict archived
        hist = list((self.root / D.HISTORY).glob("scan-*.jsonl"))
        self.assertEqual(len(hist), 1)
        self.assertIn(pid, hist[0].read_text(encoding="utf-8"))
        self.assertEqual(self.errs(), "")
    def test_f8_5_dot_test_files_count_as_test_files(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        count = lambda: int(re.search(r"(\d+) of them are test files", next(r["claim"] for r in self.rows() if r["source"]["path"] == "client"))[1])  # noqa: E731
        n0 = count()
        write(self.root, "client/src/App.test.tsx", "it('x', () => {})")
        write(self.root, "client/src/util.test.ts", "it('y', () => {})")
        commit(self.root)
        self.refresh()
        self.assertEqual(count(), n0 + 2)
    def test_f4_5_refresh_rewrites_only_files_that_change_and_keeps_their_line_ending(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        rows = self.rows()
        pid = next(r["id"] for r in rows if r["source"]["path"] == "server/pom.xml")
        kid = next(r["id"] for r in rows if r["source"]["path"] == "client/package.json")
        v = lambda fid: json.dumps({"fact": fid, "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"})  # noqa: E731
        a, b, ap = self.root / D.VERDICTS / "a.jsonl", self.root / D.VERDICTS / "b.jsonl", self.root / D.APPROVALS
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_bytes((v(pid) + "\r\n" + v(kid) + "\r\n").encode("utf-8"))  # CRLF, loses the pom row
        b.write_bytes((v(kid) + "\r\n").encode("utf-8"))  # CRLF, loses nothing
        ap.write_bytes(b'{"fact": "' + kid.encode() + b'", "by": "Owner", "at": "2026-12-09"}\r\n')  # CRLF, loses nothing
        facts = self.root / D.LEDGER
        facts.write_bytes(facts.read_bytes().replace(b"\n", b"\r\n"))  # a CRLF working copy, like autocrlf=true
        commit(self.root)
        self.refresh()  # the repository fact names the commit, so the facts file changes once; the verdict files keep their rows
        keep = {p: p.read_bytes() for p in (a, b, ap, facts)}
        self.refresh()  # nothing changed in the tree: no file is touched
        self.assertEqual({p: p.read_bytes() for p in keep}, keep)
        write(self.root, "server/pom.xml", POM.replace("17", "21"))
        commit(self.root)
        self.refresh()  # the pom fact changes: only a.jsonl loses a row, and the facts file is rebuilt
        self.assertEqual(b.read_bytes(), keep[b])  # untouched
        self.assertEqual(ap.read_bytes(), keep[ap])  # untouched
        self.assertEqual(a.read_bytes(), (v(kid) + "\r\n").encode("utf-8"))  # CRLF kept
        new_facts = facts.read_bytes()
        self.assertIn(b"\r\n", new_facts)
        self.assertNotIn(b"\n", new_facts.replace(b"\r\n", b""))  # no bare LF mixed in
        self.assertEqual(self.errs(), "")

    def test_refresh_deleted_folder_with_derived_fact_refuses(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        cid = next(r["id"] for r in self.rows() if r["source"]["path"] == "client")
        derived = self.fact(900, status="Inferred", origin="maker", derived_from=[cid])
        write(self.root, D.LEDGER, (self.root / D.LEDGER).read_text(encoding="utf-8") + json.dumps(derived) + "\n")
        git(self.root, "rm", "-rq", "client")
        commit(self.root)
        with self.assertRaises(D.DiscoveryError):
            D.scan_into_ledger(self.root, refresh=True)
    def test_refresh_new_folder_gets_new_id_and_gone_folder_is_removed(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        top = max(int(r["id"][2:]) for r in self.rows())
        write(self.root, "server/build.gradle", "plugins {}\n")
        git(self.root, "rm", "-rq", "client")
        commit(self.root)
        rep = self.refresh()
        self.assertEqual(rep["added"], ["F-%04d" % (top + 1)])
        self.assertTrue(rep["removed"])
        self.assertEqual(self.errs(), "")
    def test_refresh_never_reuses_an_archived_id_and_keeps_live_rows_of_kept_facts(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        rows = self.rows()
        by = {r["source"]["path"]: r["id"] for r in rows}
        top_id = max(r["id"] for r in rows)
        top_path = next(r["source"]["path"] for r in rows if r["id"] == top_id)
        self.assertEqual(top_path, "server/pom.xml")  # the last build file, by ls-files order
        keep_id = by["client/package.json"]
        self.jsonl(D.VERDICTS + "/a.jsonl", [{"fact": top_id, "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"},
                                             {"fact": keep_id, "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"}])
        git(self.root, "rm", "-rq", top_path)  # the scan fact with the highest id disappears
        commit(self.root)
        rep = self.refresh()
        self.assertIn(top_id, rep["removed"])
        self.assertEqual(rep["added"], [])
        write(self.root, "server/build.gradle", "plugins {}\n")  # a new fact now: it must not take the archived id
        commit(self.root)
        rep = self.refresh()
        self.assertEqual(len(rep["added"]), 1)
        self.assertGreater(rep["added"][0], top_id)
        live = (self.root / D.VERDICTS / "a.jsonl").read_text(encoding="utf-8")
        self.assertNotIn(top_id, live)  # archived with its fact
        self.assertIn(keep_id, live)  # the kept fact keeps its verdict
        self.assertEqual(self.errs(), "")
    def test_refresh_when_derived_facts_hold_unchanged_scan_facts(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        ids = [r["id"] for r in self.rows()][:3]
        derived = self.fact(900, status="Inferred", origin="maker", derived_from=ids)
        write(self.root, D.LEDGER, (self.root / D.LEDGER).read_text(encoding="utf-8") + json.dumps(derived) + "\n")
        rep = self.refresh()  # the old code refused here
        self.assertEqual(rep["changed"], [])
        self.assertEqual(rep["review"], [])
        self.assertEqual(self.errs(), "")
    def test_refresh_cli_prints_one_summary_line(self):
        self.assertEqual(cli("discovery", "scan", "--root", str(self.root))[0], 0)
        code, out = cli("discovery", "scan", "--refresh", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("scan: kept ", out)
        self.assertIn("changed 0", out)
    def test_f8_2_cli_line_names_the_files(self):
        self.assertEqual(cli("discovery", "scan", "--root", str(self.root))[0], 0)
        before = {r["source"]["path"]: r["id"] for r in self.rows()}
        derived = self.fact(900, status="Inferred", origin="maker", derived_from=[before["server/pom.xml"]], path="server/pom.xml")
        write(self.root, D.LEDGER, (self.root / D.LEDGER).read_text(encoding="utf-8") + json.dumps(derived) + "\n")
        write(self.root, "server/pom.xml", POM.replace("17", "21"))
        commit(self.root)
        code, out = cli("discovery", "scan", "--refresh", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("%s server/pom.xml" % before["server/pom.xml"], out)  # changed: id and path
        self.assertIn("review derived facts: F-0900 server/pom.xml", out)  # review: id and its cited path
    def test_f8_2_cli_line_names_the_added_and_removed_files(self):
        self.assertEqual(cli("discovery", "scan", "--root", str(self.root))[0], 0)
        before = {r["source"]["path"]: r["id"] for r in self.rows()}
        git(self.root, "rm", "-rq", "client/package.json")
        write(self.root, "server/build.gradle", "plugins {}\n")
        commit(self.root)
        code, out = cli("discovery", "scan", "--refresh", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("%s client/package.json" % before["client/package.json"], out.split("removed", 1)[1])  # removed: the old path
        self.assertIn("server/build.gradle", out.split("added", 1)[1].split("removed", 1)[0])
    def test_f8_2_scan_says_it_ignores_since(self):
        code, out = cli("discovery", "scan", "--since", "HEAD", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("--since is ignored", out)
        code, out = cli("discovery", "scan", "--refresh", "--root", str(self.root))
        self.assertNotIn("--since", out)

    def test_repo_name_from_a_windows_path_remote(self):
        git(self.root, "remote", "add", "origin", "C:\\work\\Shop.git")
        D.scan_into_ledger(self.root)
        self.assertEqual(json.loads((self.root / D.LEDGER).read_text(encoding="utf-8").splitlines()[0])["source"]["repo"], "Shop")

    def test_refresh_archives_verdicts_and_approvals(self):
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        write(self.root, "client/src/new.ts", "export const n = 2;\n")  # F-0001 (commit) and F-0002 (client file count) change
        commit(self.root)
        self.jsonl(D.APPROVALS, [{"fact": "F-0001", "by": "Raja", "at": "2026-12-09"}])
        self.jsonl(D.VERDICTS + "/a.jsonl", [{"fact": "F-0002", "verdict": "validated", "method": "cross-check", "evidence": "e", "by": "validator-agent", "at": "2026-12-09"}])
        D.scan_into_ledger(self.root, refresh=True, at="2026-12-09T11:00:00Z")
        self.assertEqual((self.root / D.APPROVALS).read_text(encoding="utf-8"), "")
        self.assertEqual((self.root / D.VERDICTS / "a.jsonl").read_text(encoding="utf-8"), "")
        hist = list((self.root / D.HISTORY).glob("scan-*.jsonl"))
        self.assertEqual(len(hist), 1)
        kinds = {json.loads(x)["kind"] for x in hist[0].read_text(encoding="utf-8").splitlines()}
        self.assertEqual(kinds, {"fact", "verdict", "approval"})
        self.assertEqual(self.errs(), "")

    def test_non_ascii_file_names(self):
        write(self.root, "server/src/caf\u00e9.txt", "x\n")
        commit(self.root)
        D.scan_into_ledger(self.root)
        self.assertIn("(largest types:", (self.root / D.LEDGER).read_text(encoding="utf-8"))
        self.assertIn("server holds 4 files", (self.root / D.LEDGER).read_text(encoding="utf-8"))

    def test_empty_scope(self):
        write(self.root, "sdlc-docs/knowledge/development/project.yaml", "discovery_roots:\n  - nothing\n")
        with self.assertRaises(D.DiscoveryError):
            D.scan_into_ledger(self.root)


REQS = ("# web\nflask==2.3.1  # app server\nrequests>=2.0,<3\n\n-r other.txt\n--index-url https://example.org/simple\n"
        "git+https://github.com/x/y.git#egg=y\nSQLAlchemy[asyncio]~=2.0 ; python_version >= '3.9'\nmylib @ https://example.org/mylib.whl\nflask==2.3.1\n")
PYPROJECT = ('[build-system]\nrequires = ["setuptools>=61"]\n\n[project]\nname = "demo-api"\nrequires-python = ">=3.9"\n'
             'dependencies = [\n  "fastapi>=0.100",  # web\n  "uvicorn[standard]>=0.23",\n  \'pydantic\',\n]\n\n'
             '[project.optional-dependencies]\ndev = ["pytest>=7", "ruff"]\n\n[tool.ruff]\nline-length = 100\n')
POETRY = ('[tool.poetry]\nname = "poet"\n\n[tool.poetry.dependencies]\npython = "^3.9"\ndjango = "^4.2"\ncelery = {version = "^5", extras = ["redis"]}\n\n'
          '[tool.poetry.group.dev.dependencies]\nblack = "*"\n')


class TestPythonDeps(Repo):
    def test_requirements_names(self):
        self.assertEqual(D._requirements_names(REQS), ["flask", "requests", "SQLAlchemy", "mylib"])
        self.assertEqual(D._requirements_names("# only a comment\n\n"), [])

    def test_pyproject_project_layout(self):
        d = D._pyproject_facts(PYPROJECT)
        self.assertEqual((d["name"], d["python"]), ("demo-api", ">=3.9"))
        self.assertEqual(d["dependencies"], ["fastapi", "uvicorn", "pydantic"])
        self.assertEqual(d["optional"], ["pytest", "ruff"])

    def test_pyproject_poetry_layout(self):
        d = D._pyproject_facts(POETRY)
        self.assertEqual((d["name"], d["dependencies"], d["optional"]), ("poet", ["django", "celery"], ["black"]))

    def test_pyproject_without_dependencies_is_empty(self):
        self.assertEqual(D._pyproject_facts("[tool.ruff]\nline-length = 1\n")["dependencies"], [])

    def test_scan_reads_python_dependencies_and_keeps_ids_on_refresh(self):
        write(self.root, "server/requirements.txt", REQS)
        write(self.root, "client/pyproject.toml", PYPROJECT)
        commit(self.root)
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        by = {r["source"]["path"]: r for r in (json.loads(x) for x in (self.root / D.LEDGER).read_text(encoding="utf-8").splitlines()) if "source" in r}
        req, pyp = by["server/requirements.txt"]["claim"], by["client/pyproject.toml"]["claim"]
        self.assertIn("lists 4 Python dependencies: flask, requests, SQLAlchemy, mylib", req)
        self.assertIn("named demo-api requiring Python >=3.9; it declares 3 dependencies: fastapi, uvicorn, pydantic; 2 more in optional or dev groups", pyp)
        self.assertNotIn("\n", req + pyp)
        write(self.root, "server/requirements.txt", REQS + "rich\n")
        commit(self.root)
        rep = {}
        D.scan_into_ledger(self.root, refresh=True, at="2026-12-09T11:00:00Z", report=rep)
        self.assertIn(by["server/requirements.txt"]["id"], rep["changed"])
        self.assertIn(by["client/pyproject.toml"]["id"], rep["kept"])
        self.assertEqual(self.errs(), "")

    def test_empty_requirements_keeps_the_plain_fact(self):
        write(self.root, "server/requirements.txt", "# nothing yet\n")
        commit(self.root)
        D.scan_into_ledger(self.root, at="2026-12-09T10:00:00Z")
        claims = " ".join(json.loads(x)["claim"] for x in (self.root / D.LEDGER).read_text(encoding="utf-8").splitlines())
        self.assertIn("server/requirements.txt exists (1 lines).", claims)


class TestImpact(Repo):
    def test_cases(self):
        self.ledger([self.fact(1), self.fact(2, path="server/src/test/AppTest.java"), self.fact(3, path="client/src/app.ts"),
                     self.fact(4, path="client"), self.fact(5, path="server/pom.xml")])
        write(self.root, "sdlc-docs/knowledge/architecture/current-architecture.md", "x [F-0001] y\n")
        write(self.root, D.MEMORY, json.dumps({"records": [{"id": "mem-1", "status": "current", "source_path": "server/src/main/App.java#a"}]}))
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App { void run() {} }\n")                    # modified
        git(self.root, "rm", "-q", "server/src/test/AppTest.java")                                          # deleted
        git(self.root, "mv", "client/src/app.ts", "client/src/main.ts")                                  # renamed
        write(self.root, "client/src/new.ts", "export const n = 2;\n")                                      # added under a folder fact
        write(self.root, "server/src/main/Other.java", "class Other {}\n")                                  # added, no fact
        write(self.root, "ai-sdlc/y.md", "out of scope\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001", "F-0002", "F-0003", "F-0004"])
        self.assertNotIn("F-0005", r["stale_facts"])
        self.assertEqual(r["docs_to_update"], ["sdlc-docs/knowledge/architecture/current-architecture.md"])
        self.assertIn("server/src/main/Other.java", r["unseen_additions"])
        self.assertEqual(r["memory_records"], ["mem-1"])
        self.assertEqual(r["advice"], "full rediscovery")  # 4 of 5 facts stale, above 30%
        self.assertEqual(r["changed"], 6)

    def test_full_trigger_and_selective(self):
        self.ledger([self.fact(i, path="server/src/main/App.java") for i in range(1, 2)] + [self.fact(i, path="client/src/app.ts") for i in range(2, 8)])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        self.assertEqual(D.impact(self.root, base)["advice"], "selective rediscovery")
        write(self.root, "server/pom.xml", POM + "<!-- changed -->\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(r["advice"], "full rediscovery")
        self.assertIn("server/pom.xml", r["full_triggers"])

    def test_repository_wide_fact_does_not_count(self):
        self.ledger([self.fact(1, path="."), self.fact(2, path="server/src/main/App.java")])
        base = commit(self.root)
        write(self.root, "client/src/app.ts", "export const a = 3;\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(r["stale_facts"], {})
        self.assertEqual(r["stale_ratio"], 0.0)

    def test_cli_without_to_defaults_to_head(self):
        self.ledger([self.fact(1)])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        a = cli("discovery", "impact", "--since", base, "--json", "--root", str(self.root))
        b = cli("discovery", "impact", "--since", base, "--to", "HEAD", "--json", "--root", str(self.root))
        self.assertEqual(a[0], 0, a[1])
        self.assertEqual(a, b)
        self.assertIn("F-0001", json.loads(a[1])["stale_facts"])

    def _range_with_fresh_facts(self):
        """F8-7: base, c1 (App.java and app.ts changed), c2 (App.java changed again). Facts written at c1 sit inside the range."""
        self.ledger([self.fact(1)])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App { int v1; }\n")
        write(self.root, "client/src/app.ts", "export const a = 2;\n")
        c1 = commit(self.root)
        f2, f3 = self.fact(2, path="client/src/app.ts"), self.fact(3)
        f2["source"]["commit"] = f3["source"]["commit"] = c1
        self.ledger([self.fact(1), f2, f3])
        write(self.root, "server/src/main/App.java", "class App { int v2; }\n")
        c2 = commit(self.root)
        return base, c1, c2

    def test_fact_written_at_the_end_of_the_range_is_not_stale(self):
        base, c1, _ = self._range_with_fresh_facts()
        r = D.impact(self.root, base, c1)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001"])
        self.assertEqual(r["fresh_skipped"], 2)
        self.assertEqual(sorted(r["carry"]), ["F-0002", "F-0003"])

    def test_fact_written_inside_the_range_counts_only_later_changes(self):
        base, c1, c2 = self._range_with_fresh_facts()
        r = D.impact(self.root, base, c2)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001", "F-0003"])  # F-0003 cites App.java, changed again after c1
        self.assertEqual(r["fresh_skipped"], 1)  # F-0002 cites app.ts, changed before c1
        self.assertEqual(r["carry"], ["F-0002"])
        self.assertEqual(r["unresolved_commit"], 0)

    def test_fact_at_or_before_the_start_uses_the_whole_range(self):
        self.ledger([self.fact(1)])  # its commit is the first commit, before the range
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        head = commit(self.root)
        r = D.impact(self.root, base, head)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001"])
        self.assertEqual(r["fresh_skipped"], 0)

    def test_commit_not_in_the_repository_falls_back_to_the_old_rule(self):
        f = self.fact(1)
        f["source"]["commit"] = "deadbeefdeadbeef"
        self.ledger([f])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001"])
        self.assertEqual(r["unresolved_commit"], 1)

    def test_brief_lists_stale_facts_by_file_and_a_carry_list(self):
        base, c1, c2 = self._range_with_fresh_facts()
        r = D.impact(self.root, base, c2)
        text = D.impact_brief(self.root, r)
        self.assertTrue(text.startswith("# Refresh brief"))
        self.assertIn("Never carry by id range", text)
        stale_part, carry_part = text.split("## Carry list")
        self.assertIn("### server/src/main/App.java", stale_part)
        self.assertIn("F-0001", stale_part)
        self.assertIn("F-0003", stale_part)
        self.assertNotIn("F-0002", stale_part.split("## Stale facts")[1])
        self.assertIn("F-0002  client/src/app.ts", carry_part)
        self.assertNotIn("F-0001", carry_part.split("## Facts about")[0])
        self.assertIn("M server/src/main/App.java", text)

    def test_cli_brief_prints_or_writes_a_file(self):
        base, c1, c2 = self._range_with_fresh_facts()
        a = cli("discovery", "impact", "--since", base, "--to", c2, "--brief", "--root", str(self.root))
        self.assertEqual(a[0], 0, a[1])
        self.assertTrue(a[1].startswith("# Refresh brief"))
        b = cli("discovery", "impact", "--since", base, "--to", c2, "--brief", "--out", "sdlc-docs/refresh-brief.md", "--root", str(self.root))
        self.assertEqual(b[0], 0, b[1])
        self.assertIn("2 stale facts, 1 to carry", b[1])
        self.assertEqual((self.root / "sdlc-docs/refresh-brief.md").read_text(encoding="utf-8"), a[1])
        bad = cli("discovery", "impact", "--since", base, "--brief", "--out", "../x.md", "--root", str(self.root))
        self.assertEqual(bad[0], 1, bad[1])

    def test_facts_with_no_source_path_are_listed_not_counted(self):
        """F10-1: an Unknown fact is in neither list today; it gets its own section. A superseded one does not."""
        unk = lambda i, **kw: {"id": "F-%04d" % i, "claim": "u%d" % i, "status": "Unknown", "confidence": "low", "note": "n%d" % i, **kw}  # noqa: E731
        self.ledger([self.fact(1), unk(2), unk(3, superseded_by="F-0002")])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(r["unsourced"], ["F-0002"])
        self.assertEqual(r["stale_ratio"], 1.0)  # one cited fact, one stale; the Unknown fact is not in the ratio
        self.assertEqual(r["carry"], [])
        text = D.impact_brief(self.root, r)
        self.assertIn("## Facts with no source path (1)", text)
        self.assertIn("F-0002 (Unknown) u2  note: n2", text)
        self.assertNotIn("F-0003", text)

    def test_change_outside_the_roots_makes_the_citing_fact_stale(self):
        """F10-2 (b): ai-sdlc/x.md is outside discovery_roots (server, client)."""
        self.ledger([self.fact(1, path="ai-sdlc/x.md"), self.fact(2)])
        base = commit(self.root)
        write(self.root, "ai-sdlc/x.md", "framework, changed\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001"])
        self.assertEqual(r["changed"], 0)  # the count and the file list stay limited to the roots
        self.assertEqual(r["changed_outside_roots"], ["ai-sdlc/x.md"])
        self.assertIn("M ai-sdlc/x.md (outside the discovery roots)", D.impact_brief(self.root, r))

    def test_excluded_paths_still_do_not_count(self):
        self.ledger([self.fact(1, path="server")])
        write(self.root, "server/target/a.txt", "built\n")
        base = commit(self.root)
        write(self.root, "server/target/a.txt", "built again\n")
        commit(self.root)
        self.assertEqual(D.impact(self.root, base)["stale_facts"], {})

    def test_depends_on_makes_a_fact_stale(self):
        """F10-2 (a): the claim counts test files, but cites App.java."""
        self.ledger([self.fact(1, depends_on=["server/src/test"]), self.fact(2)])
        base = commit(self.root)
        write(self.root, "server/src/test/AppTest.java", "class AppTest { int x; }\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(sorted(r["stale_facts"]), ["F-0001"])
        self.assertEqual(r["stale_via_depends"], {"F-0001": ["server/src/test/AppTest.java"]})
        self.assertEqual(r["carry"], ["F-0002"])
        self.assertIn("[stale through depends_on: server/src/test/AppTest.java]", D.impact_brief(self.root, r))

    def test_depends_on_folder_counts_an_added_file(self):
        self.ledger([self.fact(1, depends_on=["server/src/test"])])
        base = commit(self.root)
        write(self.root, "server/src/test/OtherTest.java", "class OtherTest {}\n")
        commit(self.root)
        self.assertEqual(sorted(D.impact(self.root, base)["stale_facts"]), ["F-0001"])

    def test_facts_without_depends_on_are_unchanged(self):
        self.ledger([self.fact(1)])
        base = commit(self.root)
        write(self.root, "server/src/test/AppTest.java", "class AppTest { int x; }\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual((r["stale_facts"], r["stale_via_depends"], r["carry"]), ({}, {}, ["F-0001"]))

    def test_folder_fact_does_not_cover_a_file_added_after_it(self):
        """F10-3: a fact on `client` written before client/src/new.ts existed cannot have covered it."""
        self.ledger([self.fact(1, path="client")])
        base = commit(self.root)
        write(self.root, "client/src/new.ts", "export const n = 2;\n")
        write(self.root, "client/src/more.ts", "export const m = 3;\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(r["unseen_additions"], ["client/src/more.ts", "client/src/new.ts"])
        self.assertEqual(r["unseen_groups"], {"client/src": {"count": 2, "names": ["more.ts", "new.ts"]}})
        self.assertIn("- client/src/ (2): more.ts, new.ts", D.impact_brief(self.root, r))

    def test_folder_fact_written_after_the_file_covers_it(self):
        self.ledger([self.fact(1, path="client")])
        base = commit(self.root)
        write(self.root, "client/src/new.ts", "export const n = 2;\n")
        c1 = commit(self.root)
        write(self.root, "client/src/later.ts", "export const l = 4;\n")
        c2 = commit(self.root)
        f = self.fact(1, path="client")
        f["source"]["commit"] = c1  # written inside the range, after new.ts existed and before later.ts
        self.ledger([f])
        self.assertEqual(D.impact(self.root, base, c1)["unseen_additions"], [])  # fact at the end of the range
        self.assertEqual(D.impact(self.root, base, c2)["unseen_additions"], ["client/src/later.ts"])

    def test_advice_reason(self):
        self.ledger([self.fact(i, path="client/src/app.ts") for i in range(1, 8)] + [self.fact(8)])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        self.assertEqual(D.impact(self.root, base)["advice_reason"], "stale ratio 0.125 is below the threshold 0.3 and no build or dependency file changed")
        write(self.root, "server/pom.xml", POM + "<!-- changed -->\n")
        commit(self.root)
        r = D.impact(self.root, base)
        self.assertEqual(r["advice"], "full rediscovery")
        self.assertEqual(r["advice_reason"], "build or dependency files changed in the range: server/pom.xml")
        self.assertIn("Reason: build or dependency files changed", D.impact_brief(self.root, r))

    def test_brief_carry_list_prints_the_claim(self):
        base, c1, c2 = self._range_with_fresh_facts()
        text = D.impact_brief(self.root, D.impact(self.root, base, c2))
        self.assertIn("- F-0002  client/src/app.ts  (Discovered) c2", text)
        self.assertIn("Read each claim", text)

    def test_cli_plain_output_shows_the_new_counts(self):
        self.ledger([self.fact(1), {"id": "F-0002", "claim": "u", "status": "Unknown", "confidence": "low", "note": "n"}])
        base = commit(self.root)
        write(self.root, "server/src/main/App.java", "class App {}\n")
        commit(self.root)
        a = cli("discovery", "impact", "--since", base, "--root", str(self.root))
        self.assertEqual(a[0], 0, a[1])
        self.assertIn("advice reason: ", a[1])
        self.assertIn("facts with no source path: 1; stale through depends_on: 0", a[1])

    def test_bad_ref(self):
        for bad in ("--output=x", "a b", ""):
            with self.assertRaises(D.DiscoveryError):
                D.impact(self.root, bad)


class TestRunCommands(Repo):
    def test_run(self):
        doc = D.run_commands(self.root, at="2026-12-09T10:00:00Z")
        by = {r["name"]: r for r in doc["results"]}
        self.assertEqual(by["echo"]["exit_code"], 0)
        self.assertEqual(by["echo"]["tail"], ["1"])
        self.assertTrue(by["missing-tool"].get("unavailable"))
        self.assertIsNone(by["missing-tool"]["exit_code"])
        self.assertTrue((self.root / D.RESULTS).is_file())

    def test_dirty_tree_and_bad_config(self):
        write(self.root, "server/dirty.txt", "x")
        with self.assertRaises(D.DiscoveryError):
            D.run_commands(self.root)
        (self.root / "server/dirty.txt").unlink()
        for text, why in (("validation_commands:\n  - name: bad\n    run: \"mvn test\"\n", "run must be a list"),
                          ("validation_commands:\n  - name: bad\n    run: [\"x\"]\n    cwd: ../up\n", "cwd"),
                          ("validation_commands:\n  - name: bad\n    run: [\"powershell\", \"-c\", \"x\"]\n", "not an allowed executable")):
            write(self.root, D.PROJECT_FILE, text)
            commit(self.root)
            with self.assertRaises(D.DiscoveryError, msg=why):
                D.run_commands(self.root)

    def test_project_extension_is_read_from_the_committed_file(self):
        text = "validation_commands:\n  - name: tool\n    run: [\"zz-not-installed\"]\n"
        write(self.root, D.PROJECT_FILE, text)
        commit(self.root)
        with self.assertRaises(D.DiscoveryError):  # not on the list
            D.run_commands(self.root)
        write(self.root, D.PROJECT_FILE, "validation_executables:\n  - zz-not-installed\n" + text)
        commit(self.root)
        row = D.run_commands(self.root, at="2026-12-09T10:00:00Z")["results"][0]
        self.assertTrue(row.get("unavailable"))  # accepted, then not found on PATH
        write(self.root, D.PROJECT_FILE, "validation_executables:\n  - bash\n" + text.replace("zz-not-installed", "bash"))
        commit(self.root)
        with self.assertRaises(D.DiscoveryError):
            D.run_commands(self.root)

    def test_uncommitted_project_file_is_refused(self):
        write(self.root, D.PROJECT_FILE, PROJECT + "# edited\n")
        with self.assertRaises(D.DiscoveryError) as cm:
            D.run_commands(self.root)
        self.assertIn("not clean", str(cm.exception))


MAVEN_PATTERN = r"'Tests run: (?P<tests>\d+), Failures: (?P<failures>\d+), Errors: \d+, Skipped: (?P<skipped>\d+)$'"
FAKE_MAVEN = ("print('Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1 s')\n"
              "print('Tests run: 5, Failures: 1, Errors: 0, Skipped: 2')\n")


class TestRunCommandsCounts(Repo):
    """Loop 2 group A: `count` pattern and `--out` (F5-1, F5-3, F5-9)."""
    def project(self, count=None, extra=""):
        text = ("discovery_roots:\n  - server\ndiscovery_exclude:\n  - server/target\nvalidation_commands:\n"
                "  - name: backend-tests\n    run: [\"python\", \"fake_maven.py\"]\n    cwd: server\n")
        if count:
            text += "    count: %s\n" % count
        write(self.root, "server/fake_maven.py", FAKE_MAVEN)
        write(self.root, D.PROJECT_FILE, text + extra)
        commit(self.root)

    def test_counts_use_the_last_match_from_a_real_maven_pattern(self):
        self.project(MAVEN_PATTERN)
        doc = D.run_commands(self.root)
        self.assertEqual(doc["results"][0]["counts"], {"tests": 5, "failures": 1, "skipped": 2})

    def test_commands_run_with_no_color_so_the_tail_has_no_escape_codes(self):
        self.project()
        write(self.root, "server/fake_maven.py", "import os\nprint(os.environ.get('NO_COLOR'), os.environ.get('FORCE_COLOR'))\n")
        commit(self.root)
        self.assertEqual(D.run_commands(self.root)["results"][0]["tail"], ["1 None"])

    def test_no_pattern_no_counts_key(self):
        self.project()
        self.assertNotIn("counts", D.run_commands(self.root)["results"][0])

    def test_no_match_or_a_missing_group_gives_no_counts_never_zeros(self):
        self.project("'nothing like this'")
        self.assertNotIn("counts", D.run_commands(self.root)["results"][0])
        self.project(r"'Tests run: (?P<tests>\d+)'")
        self.assertNotIn("counts", D.run_commands(self.root)["results"][0])

    def test_invalid_pattern_names_the_command_and_runs_nothing(self):
        self.project("'(unclosed'")
        with self.assertRaises(D.DiscoveryError) as cm:
            D.run_commands(self.root)
        self.assertIn("backend-tests", str(cm.exception))
        self.assertFalse((self.root / D.RESULTS).exists())

    def test_out_writes_there_and_leaves_the_default_file_alone(self):
        self.project(MAVEN_PATTERN)
        doc = D.run_commands(self.root, out="sdlc-docs/state/workflows/migration-001/commands.json")
        p = self.root / "sdlc-docs/state/workflows/migration-001/commands.json"
        self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["results"][0]["counts"]["tests"], 5)
        self.assertFalse((self.root / D.RESULTS).exists())
        self.assertEqual(doc["results"][0]["exit_code"], 0)

    def test_out_path_rules(self):
        self.project()
        for bad in ("../x.json", "sdlc-docs/../x.json", "/abs/x.json", "C:/x.json", "C:\\x.json", "server/x.json", "x.json",
                    "sdlc-docs", "sdlc-docs//x.json", "sdlc-docs/./x.json"):
            with self.assertRaises(D.DiscoveryError, msg=bad):
                D.run_commands(self.root, out=bad)
        (self.root / "sdlc-docs/state/d").mkdir(parents=True)
        with self.assertRaises(D.DiscoveryError):
            D.run_commands(self.root, out="sdlc-docs/state/d")
        self.assertFalse((self.root / D.RESULTS).exists())

    def test_cli_out_option(self):
        self.project(MAVEN_PATTERN)
        code, text = cli("discovery", "run-commands", "--out", "sdlc-docs/state/commands.json", "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("tests 5, failures 1, skipped 2", text)
        self.assertIn("sdlc-docs/state/commands.json", text)


class TestFramework(unittest.TestCase):
    def test_workflow_agent_guides(self):
        self.assertEqual(cli("workflows", "--check")[0], 0, cli("workflows", "--check")[1])
        self.assertEqual(cli("stages", "--check")[0], 0, cli("stages", "--check")[1])
        w = aisdlc.load_workflows(KIT)["discovery"]
        self.assertEqual(w["status"], "active")
        ids = [s["id"] for s in w["stages"]]
        self.assertEqual(ids, ["repository-discovery", "code-analysis", "architecture-runtime", "build-test-deploy", "debt-risk", "validation", "baseline-approval", "commit", "push-review"])  # KADR-003 added the last two
        agents = aisdlc.load_agents(KIT)
        self.assertEqual(agents["validator-agent"]["kind"], "checker")
        self.assertEqual(w["stages"][5]["checker"], "validator-agent")
        self.assertTrue(w["stages"][6]["approval"])
        self.assertNotIn("shell", agents["validator-agent"]["tools"])  # commands run through `discovery run-commands`, not by the validator

    def test_state_for_discovery(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(cli("state", "init", "discovery", "1", "--slug", "baseline", "--root", str(tmp))[0], 0)
        code, out = cli("state", "check", "discovery-001", "--root", str(tmp))
        self.assertEqual(code, 0, out)

    def test_cli_commands(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        git(tmp, "init", "-q", "-b", "main")
        write(tmp, "server/pom.xml", POM)
        write(tmp, D.PROJECT_FILE, "discovery_roots:\n  - server\n")
        commit(tmp)
        self.assertEqual(cli("discovery", "scan", "--root", str(tmp))[0], 0)
        self.assertEqual(cli("discovery", "scan", "--root", str(tmp))[0], 1)  # second scan needs --refresh
        self.assertEqual(cli("discovery", "scan", "--refresh", "--root", str(tmp))[0], 0)
        self.assertEqual(cli("discovery", "check", "--root", str(tmp))[0], 0)
        self.assertEqual(cli("discovery", "approve", "F-0003", "--by", "Raja", "--root", str(tmp))[0], 0)
        self.assertEqual(cli("discovery", "approve", "F-0003", "--by", "x-agent", "--root", str(tmp))[0], 1)
        code, out = cli("discovery", "status", "--json", "--root", str(tmp))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["counts"]["Human Approved"], 1)
        (tmp / D.LEDGER).write_text('{"id": "F-0001"}\n', encoding="utf-8")
        self.assertEqual(cli("discovery", "check", "--root", str(tmp))[0], 1)


if __name__ == "__main__":
    unittest.main()
