"""Gate card tests (GATE-CARD-DESIGN.md): findings by severity, versions, snapshots and diff, review count,
script checks, waivers, untracked stages, state.json untouched."""
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # ai-sdlc/scripts
import aisdlc  # noqa: E402
from aisdlc_lib import card as C  # noqa: E402
from aisdlc_lib.miniyaml import loads  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
T0 = "2026-12-12T10:00:00Z"
HEAD = "| ID | Item | Severity | Comment | Raised by | Resolution | Status |\n|---|---|---|---|---|---|---|\n"


def cli(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            code = aisdlc.main(list(argv))
        except SystemExit as e:
            code = 2
            buf.write(str(e.code))
    return code, buf.getvalue()


def row(i, sev, status, item="Scope", comment="Say more."):
    return f"| {i} | {item} | {sev} | {comment} | reviewer-agent | | {status} |\n"


def ok(ok_pass=True, **extra):
    return {"passed": ok_pass, "skipped": False, "waived": [], **extra}


class CardBase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        code, out = cli("state", "init", "feature", "1", "--slug", "demo", "--root", str(self.root), "--at", T0)
        self.assertEqual(code, 0, out)
        self.folder = self.root / "sdlc-docs" / "state" / "workflows" / "feature-001"
        self.adr_dir = self.root / "sdlc-docs" / "knowledge" / "architecture" / "decisions"

    def spec(self, text, newline="\n"):
        (self.folder / "spec.md").write_bytes(text.replace("\n", newline).encode("utf-8"))

    def card(self, stage=None, *more):
        a = ["state", "card", "feature-001", "--root", str(self.root), "--at", T0]
        if stage:
            a += ["--stage", stage]
        return cli(*a, *more)

    def review(self, stage=None):
        a = ["state", "card-review", "feature-001", "--root", str(self.root), "--at", T0]
        if stage:
            a += ["--stage", stage]
        return cli(*a)

    def ledger(self):
        import json
        return json.loads((self.folder / "gates" / "ledger.json").read_text(encoding="utf-8"))


class FindingsAndVersions(CardBase):
    def test_counts_by_severity_open_only_and_minors_as_a_count(self):
        self.spec("# Spec\n" + HEAD + row("RV-1", "Blocker", "Open", "Missing AC") + row("RV-2", "Major", "Resolved")
                  + row("RV-3", "Minor", "Open") + row("RV-4", "Minor", "Resolved") + row("RV-5", "Question", "Open", "Who owns it?")
                  + row("RV-6", "Major", "Rejected") + row("RV-7", "Major", "Open", "Vague driver"))
        code, out = self.card("requirements")
        self.assertEqual(code, 0, out)
        self.assertIn("Open Blockers (1):", out)
        self.assertIn("RV-1", out)
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-7", out)
        self.assertNotIn("RV-2", out)
        self.assertNotIn("RV-6", out)
        self.assertIn("Open Questions (1):", out)
        self.assertIn("Minors: 1 open, 1 resolved (not listed)", out)
        self.assertNotIn("RV-3", out)
        self.assertIn("NOT READY FOR APPROVAL (1 open Blocker(s))", out)

    def test_closed_is_closed_and_resolved_to_verify_stays_open(self):
        self.spec(HEAD + row("RV-1", "Blocker", "Closed") + row("RV-2", "Major", "Resolved, to verify")
                  + row("RV-3", "Major", "Resolved"))
        _, out = self.card("requirements")
        self.assertIn("Open Blockers (0):", out)
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-2", out)
        self.assertNotIn("RV-3", out)

    def test_resolved_awaiting_owner_answer_stays_open_f5_12(self):
        self.spec(HEAD + row("RV-1", "Major", "Resolved, awaiting owner answer") + row("RV-2", "Major", "Resolved"))
        _, out = self.card("requirements")
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-1", out)
        self.assertNotIn("RV-2", out)

    def test_no_review_table_is_not_checked_and_never_zero_findings(self):
        self.spec("# Spec\nNo table here.\n")
        _, out = self.card("requirements")
        self.assertIn("Findings: not checked", out)
        self.assertIn("Result: NOT CHECKED (no review table found)", out)

    def test_missing_artifact_is_reported_not_crashed(self):
        code, out = self.card("requirements")
        self.assertEqual(code, 0, out)
        self.assertIn("spec.md: file missing", out)

    def test_unknown_severity_is_a_parse_problem(self):
        self.spec(HEAD + row("RV-1", "Huge", "Open"))
        _, out = self.card("requirements")
        self.assertIn("Parse problem", out)

    def test_pipe_inside_comment_does_not_shift_the_columns(self):
        self.spec(HEAD + row("RV-1", "Blocker", "Open", comment="use a \\| b here"))
        _, out = self.card("requirements")
        self.assertIn("Open Blockers (1):", out)
        self.assertIn("a | b", out)

    def test_version_rises_on_change_and_stays_on_no_change(self):
        self.spec(HEAD + row("RV-1", "Major", "Open"))
        self.card("requirements")
        self.card("requirements")
        self.assertEqual([e["k"] for e in self.ledger()["entries"]], [1])
        self.spec(HEAD + row("RV-1", "Major", "Resolved"))
        _, out = self.card("requirements")
        self.assertEqual([e["k"] for e in self.ledger()["entries"]], [1, 2])
        self.assertIn("version v2", out)
        self.assertTrue((self.folder / "gates" / "requirements-1.snapshot" / "spec.md").is_file())
        self.assertTrue((self.folder / "gates" / "requirements-2.card.md").is_file())

    def test_line_ending_change_alone_keeps_the_version(self):
        text = HEAD + row("RV-1", "Major", "Open")
        self.spec(text, "\n")
        self.card("requirements")
        self.spec(text, "\r\n")
        self.card("requirements")
        self.assertEqual(len(self.ledger()["entries"]), 1)

    def test_diff_since_last_card_with_cap_and_full_diff_file(self):
        self.spec("line\n" * 5)
        self.card("requirements")
        self.spec("line\n" * 5 + "".join(f"new {i}\n" for i in range(60)))
        _, out = self.card("requirements")
        self.assertIn("Changed since last gate (v1): spec.md +60 -0", out)
        self.assertIn("full diff: gates/requirements-2.diff", out)
        self.assertLess(len([x for x in out.splitlines() if x.startswith("    ")]), 40)
        self.assertIn("+new 59", (self.folder / "gates" / "requirements-2.diff").read_text(encoding="utf-8"))

    def test_first_card_says_no_earlier_version(self):
        self.spec("x\n")
        _, out = self.card("requirements")
        self.assertIn("first card for this stage", out)


class ReviewCount(CardBase):
    def test_review_done_counts_and_warns_over_the_limit(self):
        self.spec("x\n")
        self.card("requirements")
        code, out = self.review("requirements")
        self.assertEqual(code, 0, out)
        self.assertIn("1 review run(s), limit 1", out)
        code, out = self.review("requirements")
        self.assertIn("2 review run(s)", out)
        self.assertIn("over the limit", out)
        _, card = self.card("requirements")
        self.assertIn("2 run(s), limit 1 (advisory): over the limit", card)

    def test_review_done_refused_without_a_card(self):
        self.spec("x\n")
        code, out = self.review("requirements")
        self.assertEqual(code, 1)
        self.assertIn("run 'state card' first", out)

    def test_review_done_refused_after_the_artifact_changed(self):
        self.spec("x\n")
        self.card("requirements")
        self.spec("y\n")
        code, out = self.review("requirements")
        self.assertEqual(code, 1)
        self.assertIn("changed since card v1", out)

    def test_new_version_after_a_review_is_marked_stale(self):
        self.spec("x\n")
        self.card("requirements")
        self.review("requirements")
        self.spec("y\n")
        _, out = self.card("requirements")
        self.assertIn("STALE", out)
        self.assertIn("after v1 was reviewed", out)
        self.review("requirements")
        _, again = self.card("requirements")
        self.assertNotIn("STALE", again)
        self.assertIn("1 run(s)", again)

    def test_untracked_stage_has_nothing_to_count(self):
        code, out = self.review("build")
        self.assertEqual(code, 1)
        self.assertIn("no tracked artifact", out)


class Sources(CardBase):
    def adr(self, name, feature, rows):
        self.adr_dir.mkdir(parents=True, exist_ok=True)
        (self.adr_dir / name).write_text(f"---\nstatus: proposed\nfeature: {feature}\n---\n# ADR\n## Design review\n" + HEAD + rows,
                                         encoding="utf-8")

    def test_design_review_reads_every_adr_of_the_feature_with_prefixed_ids(self):
        self.adr("ADR-010-a.md", 1, row("DR-1", "Blocker", "Open", "No options"))
        self.adr("ADR-011-b.md", 1, row("DR-1", "Major", "Open", "Vague"))
        self.adr("ADR-012-c.md", 2, row("DR-1", "Blocker", "Open", "Other feature"))
        _, out = self.card("design-review")
        self.assertIn("ADR-010/DR-1", out)
        self.assertIn("ADR-011/DR-1", out)
        self.assertNotIn("ADR-012", out)
        self.assertIn("Open Blockers (1):", out)
        self.assertEqual(sorted(self.ledger()["entries"][0]["files"]), ["adr/ADR-010-a.md", "adr/ADR-011-b.md"])

    def test_section_in_a_file_reads_findings_but_has_no_snapshot(self):
        self.spec(HEAD + row("RV-1", "Major", "Open"))
        with mock.patch.object(C, "_call", return_value=ok()):
            _, out = self.card("test")
        self.assertIn("not tracked", out)
        self.assertIn("Open Majors (1):", out)
        # fw-final12: the test stage names spec.md in `findings:`, so the "lives in spec.md" note is no longer printed; no snapshot is the point
        self.assertFalse((self.folder / "gates" / "ledger.json").exists())

    def test_product_stage_is_not_tracked(self):
        with mock.patch.object(C, "_call", return_value=ok()):
            _, out = self.card("build")
        self.assertIn("not tracked (files outside the workflow folder)", out)

    def test_stage_without_a_human_gate_says_so(self):
        self.adr("ADR-010-a.md", 1, "")
        _, out = self.card("adr")
        self.assertIn("no human gate", out)

    def test_default_stage_is_the_current_stage(self):
        self.spec("x\n")
        _, out = self.card()
        self.assertIn("stage requirements", out)


class ScriptChecks(CardBase):
    def test_check_table_matches_the_workflow_gate_text(self):
        wf = loads((KIT / "workflows" / "feature.yaml").read_text(encoding="utf-8"))
        asked = {}

        def fake(mod, func, *a, **kw):
            asked.setdefault(self.stage, []).append((func, a[0] if func == "check_gate" else None))
            return ok()
        for sd in wf["stages"]:
            self.stage = sd["id"]
            with mock.patch.object(C, "_call", side_effect=fake):
                self.card(sd["id"])
            roles = re.findall(r"--role\s+(\w+)", str(sd.get("gate") or ""))
            self.assertEqual([r for f, r in asked.get(sd["id"], []) if f == "check_gate"], roles, sd["id"])
        self.assertTrue(any(f == "check_plan" for f, _ in asked["plan"]))
        self.assertTrue(any(f == "check_traceability" for f, _ in asked["test"]))
        self.assertNotIn("check_plan", [f for f, _ in asked.get("workflow-planning", [])])

    def test_fail_skipped_and_error_are_shown_and_never_pass(self):
        def fake(mod, func, *a, **kw):
            if func == "check_gate":
                return {"passed": False, "failures": ["ADR is not accepted"], "skipped": False}
            if func == "check_plan":
                raise RuntimeError("boom")
            return {"passed": True, "skipped": True, "message": "no AC ids"}
        self.spec("x\n")
        with mock.patch.object(C, "_call", side_effect=fake):
            _, plan = self.card("plan")
            _, test = self.card("test")
        self.assertIn("entry gate Planner: FAIL (ADR is not accepted)", plan)
        self.assertIn("plan coverage: NOT CHECKED (RuntimeError: boom)", plan)
        self.assertIn("NOT READY FOR APPROVAL", plan)
        self.assertIn("traceability: SKIPPED (no AC ids)", test)

    def test_import_failure_is_not_checked(self):
        with mock.patch.object(C.importlib, "import_module", side_effect=ImportError("nope")):
            _, out = self.card("plan")
        self.assertIn("plan coverage: NOT CHECKED (ImportError: nope)", out)

    def test_real_traceability_splits_the_waive_list_and_lists_the_ids(self):
        legacy = self.root / "pipeline" / "features"  # a temp root has no config, so the resolver uses its legacy layout
        legacy.mkdir(parents=True)
        (legacy / "feature-1-demo.md").write_text("| ID | Text | Priority |\n|---|---|---|\n| AC-1 | one | Must |\n| AC-2 | two | Must |\n",
                                                  encoding="utf-8")
        _, bare = self.card("test")
        self.assertIn("traceability: FAIL", bare)
        _, out = self.card("test", "--waive", "AC-1", "--waive", "ac-2")
        self.assertIn("traceability: PASS", out)
        self.assertIn("Waivers needing owner sign-off: AC-1, AC-2", out)

    def test_non_feature_workflow_says_the_other_checks_did_not_run(self):
        code, _ = cli("state", "init", "bug", "1", "--slug", "demo", "--root", str(self.root), "--at", T0)
        self.assertEqual(code, 0)
        code, out = cli("state", "card", "bug-001", "--root", str(self.root), "--at", T0)
        self.assertEqual(code, 0, out)
        self.assertIn("feature workflow only", out)

    def test_waived_ids_are_listed_for_sign_off_and_passed_to_traceability(self):
        seen = {}

        def fake(mod, func, *a, **kw):
            if func == "check_traceability":
                seen["waive"] = kw.get("waive")
                return ok(waived=["AC-12", "EC-10"])
            return ok()
        with mock.patch.object(C, "_call", side_effect=fake):
            _, out = self.card("test", "--waive", "AC-12,EC-10")
        self.assertEqual(seen["waive"], ["AC-12,EC-10"])
        self.assertIn("Waivers needing owner sign-off: AC-12, EC-10 (sign-off is recorded in audit.md", out)

    def test_no_waivers_says_none(self):
        self.spec("x\n")
        _, out = self.card("requirements")
        self.assertIn("Waivers needing owner sign-off: none", out)

    def test_state_check_failure_blocks_readiness(self):
        self.spec("x\n")
        import json
        p = self.folder / "state.json"
        s = json.loads(p.read_text(encoding="utf-8"))
        s["stages"][0]["status"] = "bogus"
        p.write_text(json.dumps(s), encoding="utf-8")
        _, out = self.card("requirements")
        self.assertIn("state check: FAIL", out)
        self.assertIn("NOT READY FOR APPROVAL", out)


class ForeignIds(CardBase):
    """F6-6: rows with ids other than RV-n or DR-n are not counted; the card says so instead of showing a silent 0."""

    def test_foreign_ids_get_a_note_and_are_not_counted(self):
        self.spec(HEAD + row("CR-1", "Major", "Open") + row("CR-2", "Minor", "Open") + row("RV-1", "Minor", "Resolved"))
        _, out = self.card("requirements")
        self.assertIn("Note: spec.md: 2 review row(s) with ids other than RV-n or DR-n (CR-1, CR-2) are NOT counted", out)
        self.assertIn("Open Majors (0):", out)

    def test_no_note_when_all_ids_are_rv_or_dr(self):
        self.spec(HEAD + row("RV-1", "Major", "Open") + row("DR-2", "Minor", "Open"))
        _, out = self.card("requirements")
        self.assertNotIn("other than RV-n or DR-n", out)

    def test_ids_in_a_table_without_id_and_severity_columns_are_ignored(self):
        self.spec("| Key | Text |\n|---|---|\n| CR-1 | a |\n" + HEAD + row("RV-1", "Minor", "Open"))
        _, out = self.card("requirements")
        self.assertNotIn("other than RV-n or DR-n", out)


class ApproveRefusesNotReady(CardBase):
    """F6-5: `state approve` is refused while the gate card says NOT READY, unless the owner's reason is given."""

    def approve(self, *more):
        return cli("state", "approve", "feature-001", "--root", str(self.root), "--by", "Owner", "--at", T0, *more)

    def prepare(self):
        self.spec(HEAD + row("RV-1", "Blocker", "Open", "Missing AC"))
        for c in ("stage-start", "stage-done"):
            code, out = cli("state", c, "feature-001", "--root", str(self.root), "--at", T0)
            self.assertEqual(code, 0, out)

    def status(self):
        import json
        return json.loads((self.folder / "state.json").read_text(encoding="utf-8"))["stages"][0]["status"]

    def test_not_ready_card_refuses_the_approve_and_changes_nothing(self):
        self.prepare()
        before = (self.folder / "state.json").read_bytes()
        code, out = self.approve()
        self.assertEqual(code, 1, out)
        self.assertIn("says NOT READY", out)
        self.assertIn("--accept-not-ready", out)
        self.assertEqual(before, (self.folder / "state.json").read_bytes())
        self.assertFalse((self.folder / "gates").exists(), "the check builds the card in memory only")

    def test_a_short_reason_is_not_enough(self):
        self.prepare()
        code, out = self.approve("--accept-not-ready", "ok")
        self.assertEqual(code, 1, out)
        self.assertNotEqual(self.status(), "done")

    def test_a_reason_approves_and_is_written_to_the_audit(self):
        self.prepare()
        code, out = self.approve("--accept-not-ready", "owner accepts the open blocker for this demo")
        self.assertEqual(code, 0, out)
        self.assertIn("approved with a NOT READY gate card", out)
        self.assertEqual(self.status(), "done")
        audit = (self.folder / "audit.md").read_text(encoding="utf-8")
        self.assertIn("owner accepts the open blocker for this demo", audit)
        self.assertIn("NOT READY", audit)

    def test_dry_run_does_not_run_the_check(self):
        self.prepare()
        code, out = self.approve("--dry-run")
        self.assertEqual(code, 0, out)


class ApproveWarnsNotChecked(CardBase):
    """F7-5: a gate card that says NOT CHECKED (no review table) gives a WARNING at `state approve`, not a refusal."""

    def approve(self, *more):
        return cli("state", "approve", "feature-001", "--root", str(self.root), "--by", "Owner", "--at", T0, *more)

    def prepare(self, spec_text):
        self.spec(spec_text)
        for c in ("stage-start", "stage-done"):
            code, out = cli("state", c, "feature-001", "--root", str(self.root), "--at", T0)
            self.assertEqual(code, 0, out)

    def test_not_checked_card_approves_with_a_warning(self):
        self.prepare("| **Status** | Approved |\n")
        code, out = self.approve()
        self.assertEqual(code, 0, out)
        self.assertIn("WARNING: the gate card of stage requirements says NOT CHECKED (no review table found)", out)

    def test_a_card_with_a_table_gives_no_not_checked_warning(self):
        self.prepare(HEAD + row("RV-1", "Minor", "Resolved"))
        code, out = self.approve()
        self.assertEqual(code, 0, out)
        self.assertNotIn("NOT CHECKED", out)

    def test_not_ready_is_still_refused(self):
        self.prepare(HEAD + row("RV-1", "Blocker", "Open", "Missing AC"))
        code, out = self.approve()
        self.assertEqual(code, 1, out)
        self.assertIn("says NOT READY", out)


class SpecStatusWarning(CardBase):
    """F6-1: approve of requirements says that the spec Status is still not an approved value."""

    def run_approve(self, spec_text):
        self.spec(spec_text)
        for c in ("stage-start", "stage-done"):
            cli("state", c, "feature-001", "--root", str(self.root), "--at", T0)
        return cli("state", "approve", "feature-001", "--root", str(self.root), "--by", "Owner", "--at", T0,
                   "--accept-not-ready", "test only, ignore the card here")

    def test_in_review_status_warns(self):
        _, out = self.run_approve("| **Status** | In Review |\n")
        self.assertIn("requirements is approved but spec.md Status is 'In Review'", out)

    def test_approved_status_is_silent(self):
        _, out = self.run_approve("| **Status** | Approved |\n")
        self.assertNotIn("Status is", out)


class Safety(CardBase):
    def tree(self):
        return {str(p.relative_to(self.folder)): p.read_bytes() for p in self.folder.rglob("*") if p.is_file()}

    def test_state_json_is_untouched_and_only_gates_is_written(self):
        self.spec(HEAD + row("RV-1", "Major", "Open"))
        before = self.tree()
        self.card("requirements")
        self.review("requirements")
        self.spec(HEAD + row("RV-1", "Major", "Resolved"))
        self.card("requirements")
        after = self.tree()
        self.assertEqual(before["state.json"], after["state.json"])
        new = set(after) - set(before)
        self.assertTrue(new and all(n.replace("\\", "/").startswith("gates/") for n in new), new)

    def test_dry_run_writes_nothing(self):
        self.spec("x\n")
        before = self.tree()
        code, out = self.card("requirements", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual(before, self.tree())

    def test_a_held_lock_refuses_the_write(self):
        self.spec("x\n")
        (self.folder / "state.json.lock").write_text(f"{os.getpid()} {int(__import__('time').time())}")
        code, out = self.card("requirements")
        self.assertEqual(code, 1)
        self.assertIn("held by another writer", out)

    def test_corrupt_ledger_is_reported(self):
        self.spec("x\n")
        (self.folder / "gates").mkdir()
        (self.folder / "gates" / "ledger.json").write_text("{not json", encoding="utf-8")
        code, out = self.card("requirements")
        self.assertEqual(code, 1)
        self.assertIn("unreadable", out)

    def test_unknown_stage_is_refused(self):
        code, out = self.card("nope")
        self.assertEqual(code, 1)
        self.assertIn("no stage 'nope'", out)

    def test_unsafe_labels_from_a_workflow_definition_are_refused(self):
        for bad in ("../x.md", "a/../b.md", "/x.md", "\\x.md", "C:x.md", "C:/x.md"):
            wf = {"stages": [{"id": "s", "outputs": [{"id": "o", "kind": "file", "file": bad}]}]}
            with self.assertRaises(C.st.StateError, msg=bad):
                C.resolve(wf, "s", self.folder, self.adr_dir, 1)

    def test_card_review_dry_run_counts_nothing(self):
        self.spec("x\n")
        self.card("requirements")
        code, out = cli("state", "card-review", "feature-001", "--root", str(self.root), "--stage", "requirements", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ledger()["entries"][0]["reviews"], 0)

    def test_dry_run_card_leaves_no_diff_file(self):
        self.spec("a\n")
        self.card("requirements")
        self.spec("a\nb\n")
        self.card("requirements", "--dry-run")
        self.assertFalse((self.folder / "gates" / "requirements-2.diff").exists())


class Fw12Cards(CardBase):
    def test_f11_2_requirements_card_lists_the_ac_and_ec_ids(self):
        self.spec("# Spec\n| ID | Criterion |\n|---|---|\n| AC-1 | a |\n| AC-2 | b |\n| AC-10 | c |\n| AC-2 | dup |\n| EC-1 | e |\n| FR-1 | not a criterion |\n")
        _, out = self.card("requirements")
        self.assertIn("Acceptance criteria in spec.md (3): AC-1, AC-2, AC-10", out)
        self.assertIn("Edge cases in spec.md (1): EC-1", out)

    def test_f11_2_ids_are_listed_only_at_requirements_and_a_spec_without_rows_says_so(self):
        self.spec("# Spec\n| AC-1 | a |\n")
        _, out = self.card("test")
        self.assertNotIn("Acceptance criteria in spec.md", out)
        self.spec("# Spec\nno rows\n")
        _, out = self.card("requirements")
        self.assertIn("Acceptance criteria in spec.md (0): none found", out)
        self.assertIn("Edge cases in spec.md (0): none found", out)

    def test_f11_15_test_card_reads_the_defect_table_in_test_report(self):
        (self.folder / "test-report.md").write_text("# Test report\n" + HEAD + row("RV-1", "Major", "Open", "Lock proof")
                                                    + row("RV-2", "Minor", "Resolved"), encoding="utf-8")
        _, out = self.card("test")
        self.assertIn("Open Majors (1):", out)
        self.assertIn("RV-1", out)
        self.assertNotIn("Result: NOT CHECKED", out)

    def test_f11_15_a_missing_test_report_is_not_checked_not_a_parse_problem(self):
        _, out = self.card("test")
        self.assertIn("Findings: not checked (no RV or DR review table found)", out)
        self.assertNotIn("file missing", out)
        self.assertNotIn("Parse problem", out)

    def test_f11_15_other_ids_in_test_report_are_named_as_not_counted(self):
        (self.folder / "test-report.md").write_text("# Test report\n" + HEAD + row("D-1", "Major", "Open"), encoding="utf-8")
        _, out = self.card("test")
        self.assertIn("NOT counted", out)
        self.assertIn("D-1", out)


if __name__ == "__main__":
    unittest.main()
