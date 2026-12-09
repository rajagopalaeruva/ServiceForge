"""KADR-001 tests: stage guides, stages --check, feature workflow 0.3.0, state set-plan and audit."""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402
from aisdlc_lib import state as S  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
T1 = "2026-12-09T11:00:00Z"


def cli(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


class KitCopy(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.kit = d / "ai-sdlc"
        shutil.copytree(KIT, self.kit, ignore=shutil.ignore_patterns("tools", "scripts", "node_modules", "__pycache__"))

    def check(self, *argv):
        return cli("--kit", str(self.kit), *argv)

    def edit(self, rel, old, new):
        f = self.kit / rel
        t = f.read_text(encoding="utf-8")
        self.assertIn(old, t)
        f.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")


class StagesCheck(KitCopy):
    def test_shipped_guides_pass(self):
        code, out = self.check("stages", "--check")
        self.assertEqual((code, out.strip()), (0, "STAGES OK"), out)

    def test_workflows_check_includes_stages(self):
        self.assertEqual(self.check("workflows", "--check")[0], 0)
        (self.kit / "stages" / "common" / "depth-levels.md").unlink()
        code, out = self.check("workflows", "--check")
        self.assertEqual(code, 1)
        self.assertIn("depth-levels.md", out)

    def test_template_leftover_fails(self):
        for bad in ("#[[file:common/x.md]]", "see sdlc-state.md", "sdlc-docs/requirements/spec.md"):
            with self.subTest(bad=bad):
                f = self.kit / "stages" / "planning" / "user-stories.md"
                f.write_text(f.read_text(encoding="utf-8") + "\n" + bad + "\n", encoding="utf-8")
                code, out = self.check("stages", "--check")
                self.assertEqual(code, 1)
                self.assertIn("template construct left over", out)
                shutil.copy(KIT / "stages" / "planning" / "user-stories.md", f)

    def test_front_matter_fails(self):
        f = self.kit / "stages" / "design" / "solution-design.md"
        f.write_text("---\ninclusion: manual\n---\n" + f.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(self.check("stages", "--check")[0], 1)

    def test_broken_link_fails(self):
        f = self.kit / "stages" / "README.md"
        f.write_text(f.read_text(encoding="utf-8") + "\n[x](nowhere.md)\n", encoding="utf-8")
        code, out = self.check("stages", "--check")
        self.assertEqual(code, 1)
        self.assertIn("broken link nowhere.md", out)

    def test_missing_guide_in_workflow_fails(self):
        self.edit("workflows/feature.yaml", "planning/requirements-analysis.md", "planning/nope.md")
        code, out = self.check("stages", "--check")
        self.assertEqual(code, 1)
        self.assertIn("guide planning/nope.md not found", out)

    def test_guide_path_may_not_leave_stages(self):
        for bad in ("../agents/ba-agent.md", "..\\\\agents\\\\ba-agent.md", "C:/Windows/win.ini", "/etc/hosts"):
            with self.subTest(bad=bad):
                shutil.copy(KIT / "workflows" / "feature.yaml", self.kit / "workflows" / "feature.yaml")
                self.edit("workflows/feature.yaml", "planning/requirements-analysis.md", bad)
                self.assertEqual(self.check("stages", "--check")[0], 1)

    def test_conditional_needs_criteria(self):
        wf = self.kit / "workflows" / "feature.yaml"
        t = wf.read_text(encoding="utf-8")
        lines = [ln for ln in t.split("\n") if not ln.lstrip().startswith("criteria:")]
        wf.write_text("\n".join(lines), encoding="utf-8")
        code, out = self.check("stages", "--check")
        self.assertEqual(code, 1)
        self.assertIn("needs criteria", out)

    def test_criteria_without_conditional_fails(self):
        self.edit("workflows/feature.yaml", "    conditional: true\n", "")
        code, out = self.check("stages", "--check")
        self.assertEqual(code, 1)
        self.assertIn("criteria without conditional", out)


class FeatureWorkflow(unittest.TestCase):
    def test_new_stages_in_order(self):
        ids = [d["id"] for d in S.definition(KIT, "feature", "0.3.0")]
        self.assertEqual(ids[:4], ["requirements", "user-stories", "workflow-planning", "adr"])
        self.assertEqual(ids[-3:], ["build", "test", "review"])

    def test_old_version_still_readable(self):
        ids = [d["id"] for d in S.definition(KIT, "feature", "0.2.0")]
        self.assertNotIn("user-stories", ids)
        self.assertNotIn("workflow-planning", ids)

    def test_workflow_planning_needs_approval_and_checker(self):
        w = aisdlc.load_workflows(KIT)["feature"]
        st = {s["id"]: s for s in w["stages"]}
        self.assertTrue(st["workflow-planning"]["approval"])
        self.assertEqual(st["workflow-planning"]["checker"], "reviewer-agent")
        self.assertIs(st["user-stories"]["conditional"], True)
        self.assertFalse(st["requirements"].get("conditional"))

    def test_new_workflow_uses_current_version(self):
        s, _ = S.new_state(KIT, "feature", 7, "demo", at=T1)
        self.assertEqual(s["workflow"]["version"], aisdlc.load_workflows(KIT)["feature"]["version"])
        self.assertIn("user-stories", [x["id"] for x in s["stages"]])


class PlanAndAudit(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.folder = self.root / "sdlc-docs" / "state" / "workflows" / "feature-099"

    def state(self, *a):
        return cli("state", *a, "--root", str(self.root), "--at", T1)

    def init(self):
        self.assertEqual(self.state("init", "feature", "99", "--slug", "demo")[0], 0)

    def load(self):
        return json.loads((self.folder / "state.json").read_text(encoding="utf-8"))

    def test_set_plan_writes_fields_and_check_passes(self):
        self.init()
        code, out = self.state("set-plan", "feature-099", "--project-type", "brownfield", "--depth", "standard", "--units", "api,ui:done")
        self.assertEqual(code, 0, out)
        s = self.load()
        self.assertEqual((s["project_type"], s["depth"]), ("brownfield", "standard"))
        self.assertEqual(s["units"], [{"name": "api", "status": "pending"}, {"name": "ui", "status": "done"}])
        self.assertEqual(self.state("check", "feature-099")[0], 0)
        md = (self.folder / "state.md").read_text(encoding="utf-8")
        self.assertIn("Plan: project type brownfield; depth standard; units api (pending), ui (done)", md)

    def test_set_plan_keeps_unit_status_when_renamed_list_repeats(self):
        self.init()
        self.state("set-plan", "feature-099", "--units", "a:in_progress,b")
        self.state("set-plan", "feature-099", "--units", "a,c")
        self.assertEqual(self.load()["units"], [{"name": "a", "status": "in_progress"}, {"name": "c", "status": "pending"}])

    def test_set_plan_rejects_bad_values(self):
        self.init()
        for args in (["--project-type", "legacy"], ["--depth", "huge"], ["--units", "Bad Name"], ["--units", "a,a"], ["--units", "a:later"], []):
            with self.subTest(args=args):
                code, _ = self.state("set-plan", "feature-099", *args)
                self.assertNotEqual(code, 0)
        self.assertNotIn("depth", self.load())

    def test_plain_state_has_no_plan_line(self):
        self.init()
        self.assertNotIn("Plan:", (self.folder / "state.md").read_text(encoding="utf-8"))

    def test_skip_conditional_stage_needs_a_reason(self):
        self.init()
        for c in ("stage-start", "stage-done"):
            self.assertEqual(self.state(c, "feature-099")[0], 0)
        self.assertEqual(self.state("approve", "feature-099", "--by", "Owner")[0], 0)
        self.assertNotEqual(self.state("skip", "feature-099")[0], 0)
        code, out = self.state("skip", "feature-099", "--note", "Internal refactor, no user impact")
        self.assertEqual(code, 0, out)
        s = self.load()
        self.assertEqual(s["current_stage"], "workflow-planning")
        self.assertEqual([x["status"] for x in s["stages"][:2]], ["done", "skipped"])
        self.assertEqual(S.validate(s, S.definition(KIT, "feature", s["workflow"]["version"]), "feature-099"), [])

    def test_audit_appends_and_never_rewrites(self):
        self.init()
        audit = self.folder / "audit.md"
        audit.write_text("# Audit: feature-099\nEarlier entry without a trailing newline", encoding="utf-8")
        for i in (1, 2):
            code, out = self.state("audit", "feature-099", "--stage", "requirements", "--user-input", 'say "hi" %d' % i,
                                   "--response", "done", "--context", "test")
            self.assertEqual(code, 0, out)
        text = audit.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Audit: feature-099\nEarlier entry without a trailing newline\n## requirements"))
        self.assertEqual(text.count("**Timestamp**: " + T1), 2)
        self.assertIn('**User Input**: "say "hi" 1"', text)
        self.assertTrue(text.rstrip().endswith("---"))

    def test_audit_quotes_multi_line_input(self):
        self.init()
        f = self.root / "reply.txt"
        f.write_text("line one\n---\n## Forged\n**Timestamp**: x\n", encoding="utf-8")
        code, out = self.state("audit", "feature-099", "--stage", "x\n## y", "--user-input-file", str(f), "--response", "ok")
        self.assertEqual(code, 0, out)
        text = (self.folder / "audit.md").read_text(encoding="utf-8")
        self.assertIn("\n> line one\n> ---\n> ## Forged\n> **Timestamp**: x\n", text)
        self.assertIn("\n## x ## y\n", text)
        self.assertEqual([ln for ln in text.split("\n") if ln.startswith("## ")], ["## x ## y"])

    def test_skip_of_a_stage_that_is_not_conditional_needs_by(self):
        s, defn = S.new_state(KIT, "feature", 5, "demo", at=T1)
        for sid in ("requirements", "user-stories", "workflow-planning"):
            st = next(x for x in s["stages"] if x["id"] == sid)
            st.update(status="done", completed=T1)
            if st["approval"]["state"] == "pending":
                st["approval"] = {"state": "approved", "by": "O", "at": T1}
        s["current_stage"], s["status"] = "adr", "in_progress"
        s["checkpoint"] = {"stage": "adr", "step": "x", "at": T1, "commit": "abc"}
        with self.assertRaises(S.StateError):
            S.apply(s, defn, "skip", at=T1, note="not needed")
        s2 = S.apply(s, defn, "skip", at=T1, note="not needed", by="Owner")
        self.assertIn("skip decided by Owner", next(x for x in s2["stages"] if x["id"] == "adr")["note"])

    def test_set_plan_rejects_an_empty_unit_list(self):
        self.init()
        self.assertNotEqual(self.state("set-plan", "feature-099", "--units", ",")[0], 0)

    def test_audit_needs_input_and_response(self):
        self.init()
        before = (self.folder / "audit.md").read_text(encoding="utf-8") if (self.folder / "audit.md").exists() else ""
        self.assertNotEqual(self.state("audit", "feature-099", "--response", "x")[0], 0)
        self.assertNotEqual(self.state("audit", "feature-099", "--user-input", "x")[0], 0)
        after = (self.folder / "audit.md").read_text(encoding="utf-8") if (self.folder / "audit.md").exists() else ""
        self.assertEqual(before, after)


class Schema(unittest.TestCase):
    def test_schema_file_matches_the_code(self):
        self.assertEqual((KIT / "schemas" / "state.schema.json").read_text(encoding="utf-8").replace("\r\n", "\n"), S.schema_doc())

    def test_schema_lists_the_planning_fields(self):
        props = json.loads(S.schema_doc())["properties"]
        self.assertEqual(props["depth"]["enum"], ["minimal", "standard", "comprehensive"])
        self.assertEqual(props["project_type"]["enum"], ["greenfield", "brownfield"])
        self.assertIn("units", props)


class Orchestrator(unittest.TestCase):
    def test_orchestrator_loads_the_common_rules(self):
        a = aisdlc.load_agents(KIT)["orchestrator-agent"]
        self.assertIn("ai-sdlc/stages/common/*.md", a["resources"]["files"])

    def test_every_common_rule_exists(self):
        self.assertGreaterEqual(len(list((KIT / "stages" / "common").glob("*.md"))), 8)


if __name__ == "__main__":
    unittest.main()
