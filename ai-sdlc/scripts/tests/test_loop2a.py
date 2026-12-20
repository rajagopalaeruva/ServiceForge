"""Fix loop 2, step A (LOOP2-DESIGN-A.md): A1 gate card layouts, A2 task status, A3 checkpoint."""
import io
import os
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
from aisdlc_lib import card as C  # noqa: E402
from aisdlc_lib import state as S  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
T0 = "2026-12-13T10:00:00Z"
T1 = "2026-12-13T11:00:00Z"
OT = "owner accepts the open test task for this fixture"  # F11-17: approve needs a reason while a task of the stage is not Built
NR = "fixture has no tests; the card is NOT READY and is not under test here"  # F6-5: approve needs a reason on a NOT READY card

PLAN_HEAD = ("| ID | Task | Covers | Depends on | Owner | Inputs | Output | Done check | Human gate | Status | Stage |\n"
             "|---|---|---|---|---|---|---|---|---|---|---|\n")


def cli(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        code, out = cli("state", "init", "feature", "1", "--slug", "demo", "--root", str(self.root), "--at", T0)
        self.assertEqual(code, 0, out)
        self.folder = self.root / "sdlc-docs" / "state" / "workflows" / "feature-001"

    def write(self, rel, text, newline="\n"):
        p = self.folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.replace("\n", newline).encode("utf-8"))
        return p

    def state(self, *a):
        return cli("state", a[0], "feature-001", *a[1:], "--root", str(self.root), "--at", T1)

    def card(self, stage):
        return self.state("card", "--stage", stage)

    def load(self):
        return S.load(self.folder)

    def advance_to(self, stage, status="awaiting_approval"):
        """Walk the state to `stage` (earlier stages done); no files are checked."""
        s = self.load()
        defn = S.definition(KIT, "feature", s["workflow"]["version"])
        for d in defn:
            if d["id"] == stage:
                break
            s = S.apply(s, defn, "stage-start", at=T1)
            if d["id"] == "commit":
                s = S.apply(s, defn, "delivery", at=T1, delivery={"commit": "abc1234", "branch": "b"})
            s = S.apply(s, defn, "stage-done", at=T1)
            if d["approval"]:
                s = S.apply(s, defn, "approve", at=T1, by="Owner")
        s = S.apply(s, defn, "stage-start", at=T1)
        if status == "awaiting_approval":
            s = S.apply(s, defn, "stage-done", at=T1)
        S.write(self.folder, s, defn)


class A1RealLayouts(Base):
    def test_four_cell_review_table_keeps_its_severities(self):
        self.write("design/design-review.md",
                   "| ID | Item | Severity | Comment |\n|---|---|---|---|\n"
                   "| DR-21 | Named types missing | Major | Open, carried to plan. No name. |\n"
                   "| DR-22 | Wording | Minor | Fix text. |\n")
        code, out = self.card("design-review")
        self.assertEqual(code, 0, out)
        self.assertIn("Open Majors (1):", out)
        self.assertIn("DR-21", out)
        self.assertIn("Minors: 1 open", out)
        self.assertNotIn("Parse problem", out)
        self.assertIn("Result: ready for the owner to review", out)

    def test_severity_before_item_is_read_by_header_name(self):
        self.write("planning/workflow-plan.md",
                   "| ID | Severity | Item | Comment | Status |\n|---|---|---|---|---|\n"
                   "| RV-1 | Blocker | Scope missing | Add it. | Open |\n"
                   "| RV-2 | Major | Vague driver | Say more. | Resolved |\n")
        _, out = self.card("workflow-planning")
        self.assertIn("Open Blockers (1):", out)
        self.assertIn("RV-1 Scope missing: Add it.", out)
        self.assertNotIn("Parse problem", out)

    def test_rv_rows_in_a_table_without_severity_are_ignored(self):
        self.write("spec.md", "| ID | Question | Answer |\n|---|---|---|\n| RV-1 | Who? | Owner |\n"
                              "\n| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n"
                              "| RV-2 | x | Major | y | Open |\n")
        _, out = self.card("requirements")
        self.assertNotIn("Parse problem", out)
        self.assertIn("Open Majors (1):", out)

    def test_carried_rows_are_closed_and_listed_on_their_own_line(self):
        self.write("spec.md", "| ID | Item | Severity | Comment | Raised by | Resolution | Status |\n|---|---|---|---|---|---|---|\n"
                              "| RV-1 | a | Major | b | r | | Carried to plan (owner, 2026-12-12) |\n"
                              "| RV-2 | a | Minor | b | r | | Carried |\n"
                              "| RV-3 | a | Major | b | r | | Open |\n")
        _, out = self.card("requirements")
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-3", out)
        self.assertNotIn("- RV-1", out)
        self.assertIn("Carried: 2 (accepted at an earlier gate, closed, not listed)", out)

    def test_withdrawn_closes_and_short_row_is_a_problem_and_tables_reset(self):
        self.write("spec.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n"
                              "| RV-1 | a | Major | b | Withdrawn |\n| RV-2 | a | Major |\n\ntext\n"
                              "| # | Severity | Item | Status |\n|---|---|---|---|\n| RV-3 | Blocker | c | Open |\n")
        _, out = self.card("requirements")
        self.assertIn("Open Majors (0):", out)
        self.assertIn("Open Blockers (1):", out)
        self.assertIn("RV-3 c", out)
        self.assertIn("row RV-2 has 3 cells", out)
        self.assertIn("NOT READY FOR APPROVAL (1 open Blocker(s); 1 parse problem(s))", out)

    def test_no_status_column_reads_the_status_from_the_comment(self):
        self.write("review/code-review.md", "| ID | Item | Severity | Comment |\n|---|---|---|---|\n"
                                            "| RV-1 | a | Major | Resolved in v2. |\n"
                                            "| RV-2 | b | Major | Carried to plan (owner). |\n"
                                            "| RV-3 | c | Major | Open, the cap is not tested. |\n"
                                            "| RV-4 | d | Blocker | Rejected: out of scope. |\n")
        _, out = self.card("review")
        self.assertIn("Open Blockers (0):", out)
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-3", out)
        self.assertIn("Carried: 1", out)
        self.assertIn("Note: no Status column in review/code-review.md: status read from the start of the Comment", out)
        self.assertIn("Result: ready for the owner to review", out)

    def test_a_0_4_0_workflow_reads_plan_md_at_review_until_migrated(self):
        s = self.load()
        s["workflow"]["version"] = "0.4.0"
        S.write(self.folder, s, S.definition(KIT, "feature", "0.4.0"))
        review = "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-{} | x | Major | y | Open |\n"
        self.write("plan.md", review.format(7))
        self.write("review/code-review.md", review.format(9))
        _, out = self.card("review")
        self.assertIn("RV-7", out)
        self.assertNotIn("RV-9", out)
        self.assertEqual(self.state("migrate-workflow")[0], 0)
        self.assertEqual(self.load()["workflow"]["version"], "0.5.0")
        _, out = self.card("review")
        self.assertIn("RV-9", out)
        self.assertIn("RV-7", out)  # F7-5: the review stage reads plan.md as well as review/code-review.md

    def test_review_stage_reads_the_rows_in_plan_md_section_6(self):
        """F7-2, F7-5: a plan made from the template, with the reviewer's rows added, gives the review card its counts."""
        tpl = (KIT / "templates" / "plan-template.md").read_text(encoding="utf-8")
        sec6 = tpl.split("## 6.", 1)[1].splitlines()
        head = next(ln for ln in sec6 if ln.startswith("| ID | Item |"))
        self.assertIn("Severity", head)  # the template table has the column the card needs
        sep = "|" + "---|" * (head.count("|") - 1)
        self.write("plan.md", f"{head}\n{sep}\n| RV-30 | x | Major | y | reviewer | | Open |\n| RV-31 | x | Minor | y | reviewer | | Open |\n")
        _, out = self.card("review")
        self.assertNotIn("NOT CHECKED", out)
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-30", out)
        self.assertIn("Minors: 1 open", out)

    def test_review_stage_with_no_table_anywhere_is_not_checked(self):
        self.write("plan.md", "| ID | Item | Comment | Raised by | Resolution | Status |\n|---|---|---|---|---|---|\n| RV-1 | x | y | r | | Open |\n")
        _, out = self.card("review")
        self.assertIn("Result: NOT CHECKED (no review table found)", out)

    def test_na_severity_counts_as_minor(self):
        self.write("review/code-review.md", "| ID | Item | Severity | Comment |\n|---|---|---|---|\n| RV-80 | Check 1 | n/a | Pass. |\n")
        _, out = self.card("review")
        self.assertIn("Minors: 1 open", out)
        self.assertNotIn("Parse problem", out)

    def test_unreadable_severity_is_not_readable_never_ready(self):
        self.write("spec.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-1 | a | Huge | b | Open |\n")
        _, out = self.card("requirements")
        self.assertIn("Result: NOT READABLE (1 parse problem(s)", out)
        self.assertNotIn("ready for the owner", out)

    def test_review_stage_reads_its_review_file_and_build_reads_plan(self):
        self.write("review/code-review.md", "| ID | Item | Severity | Comment |\n|---|---|---|---|\n| RV-9 | x | Major | y |\n")
        _, out = self.card("review")
        self.assertIn("Open Majors (1):", out)
        self.write("plan.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-7 | x | Blocker | y | Open |\n")
        _, out = self.card("build")
        self.assertIn("Open Blockers (1):", out)

    def test_design_review_reads_both_files_and_separates_equal_ids(self):
        row = "| ID | Item | Severity | Comment |\n|---|---|---|---|\n| DR-1 | {} | Major | y |\n"
        self.write("design/design-review.md", row.format("one"))
        self.write("design/adr-recheck.md", row.format("two"))
        _, out = self.card("design-review")
        self.assertIn("Open Majors (2):", out)
        self.assertIn("design-review/DR-1", out)
        self.assertIn("adr-recheck/DR-1", out)

    def test_missing_findings_file_is_silent_but_a_missing_output_is_reported(self):
        _, out = self.card("review")  # `findings:` file only: absent is fine
        self.assertNotIn("file missing", out)
        _, out = self.card("requirements")  # spec.md is a required output
        self.assertIn("spec.md: file missing", out)

    def test_optional_output_is_not_reported_missing(self):
        self.write("plan.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-1 | x | Minor | y | Open |\n")
        _, out = self.card("plan")
        self.assertNotIn("decisions.md", out)

    def test_resolve_reads_the_findings_key_and_refuses_unsafe_paths(self):
        wf = {"stages": [{"id": "s", "outputs": [{"id": "o", "kind": "product"}], "findings": ["adr", "a/b.md"]}]}
        tracked, findings, _, optional = C.resolve(wf, "s", self.folder, self.root / "none", 1)
        self.assertEqual(list(findings), ["a/b.md"])
        self.assertEqual(optional, {"a/b.md"})
        for bad in ("../x.md", "/x.md", "C:x.md"):
            wf["stages"][0]["findings"] = [bad]
            with self.assertRaises(S.StateError, msg=bad):
                C.resolve(wf, "s", self.folder, self.root / "none", 1)

    def test_workflow_check_rejects_a_bad_findings_key(self):
        kit = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, kit, True)
        shutil.copytree(KIT, kit / "ai-sdlc", ignore=shutil.ignore_patterns("scripts", "docs", "tools", "node_modules", "__pycache__"))
        wf = kit / "ai-sdlc" / "workflows" / "feature.yaml"
        wf.write_text(wf.read_text(encoding="utf-8").replace("      - spec.md\n", "      - ../spec.md\n", 1), encoding="utf-8")
        code, out = cli("--kit", str(kit / "ai-sdlc"), "stages", "--check")
        self.assertEqual(code, 1)
        self.assertIn("findings path ../spec.md", out)

    def test_card_prints_utf8_when_the_console_codec_cannot(self):
        self.write("spec.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-1 | a | Major | b | Open |\n")
        script = str(HERE.parent / "aisdlc.py")
        args = [sys.executable, script, "state", "card", "feature-001", "--root", str(self.root), "--stage", "requirements"]
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        subprocess.run(args, env=env, capture_output=True, check=True)
        self.write("spec.md", "| ID | Item | Severity | Comment | Status |\n|---|---|---|---|---|\n| RV-1 | a \u2192 b | Major | b | Open |\n")
        p = subprocess.run(args, env=env, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertIn("\u2192".encode("utf-8"), p.stdout)

    def test_review_line_says_who_counts_runs(self):
        self.write("spec.md", "x\n")
        _, out = self.card("requirements")
        self.assertIn("0 run(s), limit 1 (advisory); recorded only when the orchestrator calls `state card-review`", out)


class A2TaskStatus(Base):
    def plan(self, rows, head=PLAN_HEAD, newline="\n"):
        return self.write("plan.md", "# Plan\n\n" + head + rows + "\nTail text.\n", newline)

    ROWS = ("| T-1 | a | FR-1 | none | Dev | x | y | z | no | Todo | build |\n"
            "| T-2 | b | FR-2 | none | Dev | x | y | z | no | Doing | build |\n"
            "| T-7 | c | AC-1 | T-1 | Tester | x | y | z | no | Built | test |\n"
            "| T-8 | d | AC-2 | T-1 | Tester | x | y | z | no | Todo | test |\n"
            "| T-9 | e | AC-3 | T-1 | Tester | x | y | z | no | Withdrawn | test |\n")

    def test_task_sets_built_and_changes_only_that_cell(self):
        p = self.plan(self.ROWS, newline="\r\n")
        before = p.read_bytes()
        code, out = self.state("task", "--task", "T-1", "--status", "Built")
        self.assertEqual(code, 0, out)
        self.assertIn("T-1: Todo -> Built", out)
        after = p.read_bytes()
        self.assertEqual(after.replace(b"| Built | build |", b"| Todo | build |", 1), before)
        self.assertEqual(after.count(b"\r\n"), before.count(b"\r\n"))
        self.assertIn("T-1", [t[0] for t in S._tasks(p) if t[1] == "Built"])

    def test_task_handles_an_escaped_pipe_and_a_row_without_trailing_pipe(self):
        p = self.plan("| T-1 | a \\| b | FR-1 | none | Dev | x | y | `a \\| b` passes | no | Todo | build |\n"
                      "| T-2 | b | FR-2 | none | Dev | x | y | z | no | Todo | build\n")
        self.assertEqual(self.state("task", "--task", "T-1", "--status", "Built")[0], 0)
        self.assertEqual(self.state("task", "--task", "T-2", "--status", "Built")[0], 0)
        text = p.read_text(encoding="utf-8")
        self.assertIn("| T-1 | a \\| b | FR-1 | none | Dev | x | y | `a \\| b` passes | no | Built | build |\n", text)
        self.assertIn("| T-2 | b | FR-2 | none | Dev | x | y | z | no | Built | build\n", text)
        self.assertEqual({t[0]: t[1] for t in S._tasks(p)}, {"T-1": "Built", "T-2": "Built"})

    def test_approve_with_an_unwritable_plan_is_recorded_and_warns(self):
        self.plan(self.ROWS)
        self.advance_to("test")
        from unittest import mock
        with mock.patch.object(S, "verify_tasks", side_effect=OSError("locked")):
            code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR, "--accept-open-tasks", OT)
        self.assertEqual(code, 0, out)
        self.assertIn("WARNING: the approval is recorded", out)
        self.assertEqual(next(x for x in self.load()["stages"] if x["id"] == "test")["status"], "done")

    def test_task_allows_built_back_to_doing_and_refuses_verified_and_unknown(self):
        self.plan(self.ROWS)
        self.assertEqual(self.state("task", "--task", "T-7", "--status", "doing")[0], 0)
        code, out = self.state("task", "--task", "T-1", "--status", "Verified")
        self.assertEqual(code, 1)
        self.assertIn("Verified is set only when the owner approves", out)
        code, out = self.state("task", "--task", "T-99", "--status", "Built")
        self.assertEqual(code, 1)
        self.assertIn("no task T-99", out)
        code, out = self.state("task", "--task", "T-9", "--status", "Built")  # withdrawn
        self.assertEqual(code, 1)

    def test_task_refuses_a_verified_task_and_a_missing_plan(self):
        self.plan(self.ROWS.replace("| Built | test |", "| Verified | test |"))
        code, out = self.state("task", "--task", "T-7", "--status", "Doing")
        self.assertEqual(code, 1)
        self.assertIn("is Verified", out)
        os.remove(self.folder / "plan.md")
        self.assertEqual(self.state("task", "--task", "T-1", "--status", "Built")[0], 1)

    def test_approve_of_test_verifies_built_tasks_of_that_stage_only(self):
        p = self.plan(self.ROWS + "| T-3 | f | FR-3 | none | Dev | x | y | z | no | Built | build |\n")
        self.advance_to("test")
        code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR, "--accept-open-tasks", OT)
        self.assertEqual(code, 0, out)
        self.assertIn("tasks Verified by this approval: T-7", out)
        self.assertIn("not Built, left as they are: T-8", out)
        rows = {t[0]: t[1] for t in S._tasks(p)}
        self.assertEqual((rows["T-7"], rows["T-3"], rows["T-8"], rows["T-1"]), ("Verified", "Built", "Todo", "Todo"))

    def test_state_check_is_green_after_build_test_review_approvals(self):
        rows = ("| T-1 | a | FR-1 | none | Dev | x | y | z | no | Built | build |\n"
                "| T-2 | b | AC-1 | T-1 | Tester | x | y | z | no | Built | test |\n"
                "| T-3 | c | AC-2 | T-1 | Reviewer | x | y | z | no | Built | review |\n")
        self.plan(rows)
        self.write("spec.md", "x\n")
        self.advance_to("test")
        self.assertEqual(self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR)[0], 0)
        s = self.load()
        defn = S.definition(KIT, "feature", s["workflow"]["version"])
        s = S.apply(s, defn, "stage-start", at=T1)
        s = S.apply(s, defn, "stage-done", at=T1)
        S.write(self.folder, s, defn)
        self.assertEqual(self.state("approve", "--stage", "review", "--by", "Owner", "--accept-not-ready", NR)[0], 0)
        self.assertEqual({t[0]: t[1] for t in S._tasks(self.folder / "plan.md")},
                         {"T-1": "Built", "T-2": "Verified", "T-3": "Verified"})
        s = self.load()
        errs = [e for e in S.consistency(s, self.folder) if "plan task" in e]
        self.assertEqual(errs, [])

    def test_plan_without_a_stage_column_is_verified_at_test(self):
        head = "| ID | Task | Covers | Depends on | Owner | Inputs | Output | Done check | Human gate | Status |\n|---|---|---|---|---|---|---|---|---|---|\n"
        p = self.plan("| T-1 | a | FR-1 | none | Dev | x | y | z | no | Built |\n| T-2 | b | FR-2 | none | Dev | x | y | z | no | Todo |\n", head)
        self.advance_to("test")
        code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR, "--accept-open-tasks", OT)
        self.assertEqual(code, 0, out)
        self.assertEqual({t[0]: t[1] for t in S._tasks(p)}, {"T-1": "Verified", "T-2": "Todo"})

    def test_f11_17_approve_is_refused_while_a_task_of_the_stage_is_not_built(self):
        p = self.plan(self.ROWS)
        self.advance_to("test")
        before = p.read_bytes()
        code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR)
        self.assertEqual(code, 1, out)
        self.assertIn("tasks of stage test are not Built: T-8", out)
        self.assertNotIn("T-1", out.split("not Built:")[1].split(".")[0])  # T-1 is a build task: not this stage's
        self.assertEqual(p.read_bytes(), before)
        self.assertNotEqual(next(x for x in self.load()["stages"] if x["id"] == "test")["status"], "done")
        code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR, "--accept-open-tasks", "too short")
        self.assertEqual(code, 1, out)  # fewer than 15 characters

    def test_f11_17_with_a_reason_the_approve_is_recorded_in_audit_and_the_task_stays_open(self):
        p = self.plan(self.ROWS)
        self.advance_to("test")
        code, out = self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR, "--accept-open-tasks", OT)
        self.assertEqual(code, 0, out)
        self.assertIn("approved with tasks not Built (T-8)", out)
        audit = (self.folder / "audit.md").read_text(encoding="utf-8")
        self.assertIn(OT, audit)
        self.assertIn("tasks were not Built", audit)
        self.assertEqual({t[0]: t[1] for t in S._tasks(p)}["T-8"], "Todo")

    def test_f11_17_built_tasks_need_no_reason(self):
        p = self.plan(self.ROWS.replace("| Todo | test |", "| Built | test |"))
        self.advance_to("test")
        self.assertEqual(S.open_tasks(p, "test"), [])
        self.assertEqual(S.open_tasks(p, "review"), [])
        self.assertEqual(S.open_tasks(self.folder / "no-plan.md", "test"), [])
        self.assertEqual(self.state("approve", "--stage", "test", "--by", "Owner", "--accept-not-ready", NR)[0], 0)

    def test_approve_without_a_plan_still_works(self):
        self.advance_to("requirements")
        code, out = self.state("approve", "--stage", "requirements", "--by", "Owner")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Verified", out)


class A3Checkpoint(Base):
    def resume(self):
        return self.state("resume")[1]

    def test_resume_warns_when_the_checkpoint_names_another_stage(self):
        self.advance_to("requirements", status="in_progress")
        code, out = self.state("checkpoint", "--stage", "requirements", "--step", "manual", "--commit", "abc1234")
        self.assertEqual(code, 0, out)
        self.assertNotIn("WARNING", self.resume())
        self.state("stage-done", "--stage", "requirements")
        self.state("approve", "--stage", "requirements", "--by", "Owner")
        text = self.resume()
        self.assertIn("WARNING: the checkpoint names stage requirements, the current stage is user-stories", text)

    def test_audit_and_metrics_refresh_an_auto_checkpoint(self):
        self.state("stage-start", "--stage", "requirements")
        before = self.load()["checkpoint"]
        self.assertTrue(before["step"].startswith("auto:"))
        code, out = cli("state", "audit", "feature-001", "--root", str(self.root), "--stage", "requirements",
                        "--user-input", "go", "--response", "done", "--at", "2026-12-13T12:00:00Z")
        self.assertEqual(code, 0, out)
        cp = self.load()["checkpoint"]
        self.assertEqual((cp["step"], cp["at"], cp["stage"], cp["commit"]), ("auto: after audit", "2026-12-13T12:00:00Z", "requirements", before["commit"]))
        code, out = cli("state", "metrics", "feature-001", "--root", str(self.root), "--stage", "requirements", "--at", "2026-12-13T12:05:00Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load()["checkpoint"]["step"], "auto: after metrics")
        self.assertEqual(self.state("check")[0], 0)

    def test_audit_keeps_a_manual_checkpoint(self):
        self.state("stage-start", "--stage", "requirements")
        self.state("checkpoint", "--stage", "requirements", "--step", "manual", "--commit", "abc1234")
        cli("state", "audit", "feature-001", "--root", str(self.root), "--stage", "requirements",
            "--user-input", "go", "--response", "done")
        self.assertEqual(self.load()["checkpoint"]["step"], "manual")

    def test_touch_checkpoint_does_nothing_for_a_workflow_not_started(self):
        s, _ = S.new_state(KIT, "feature", 1, "demo", at=T0)
        self.assertIsNone(S.touch_checkpoint(s, "audit", T1))


if __name__ == "__main__":
    unittest.main()
