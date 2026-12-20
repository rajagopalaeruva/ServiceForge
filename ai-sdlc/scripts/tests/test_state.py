"""ADR-015 tests: state validator, commands, consistency, hash, lock, atomic write, workflows check."""
import copy
import io
import json
import os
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
from aisdlc_lib import state as S  # noqa: E402

KIT = HERE.parents[1]  # ai-sdlc/
T0 = "2026-12-09T10:00:00Z"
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


def fresh(typ="feature", n=1):
    return S.new_state(KIT, typ, n, "demo", at=T0)


def run_all(s, defn, who="Owner"):
    """Walk every stage to done."""
    while s["current_stage"]:
        s = S.apply(s, defn, "stage-start", at=T1)
        if s["current_stage"] == "commit":  # KADR-003: the delivery record comes before the stage is done
            s = S.apply(s, defn, "delivery", at=T1, delivery={"commit": "abc1234", "branch": "feature/x"})
        if s["current_stage"] == "pull-request":
            s = S.apply(s, defn, "delivery", at=T1, delivery={"base": "main"})
        s = S.apply(s, defn, "stage-done", at=T1)
        if s["stages"][[x["id"] for x in s["stages"]].index(s["current_stage"])]["status"] == "awaiting_approval":
            s = S.apply(s, defn, "approve", at=T1, by=who)
    return s


def migrated(typ, n, statuses, wf="done", note="pre-baked", cur_cp=None):
    """Fixture for a D-7 row: statuses maps stage id to (status, approval-state)."""
    s, defn = S.new_state(KIT, typ, n, "old", at=T0)
    if typ in ("feature", "bug"):  # migrated records keep workflow 0.2.0 (KADR-001 added feature stages in 0.3.0; KADR-003 added delivery stages later)
        defn = S.definition(KIT, typ, "0.2.0")
        s["workflow"]["version"] = "0.2.0"
        s["schema_version"] = 1
        s["stages"] = [S._blank(d) for d in defn]
    s["migrated_from"] = {"paths": ["pipeline/old.md"], "commit": "3a3a01d", "note": note}
    for st in s["stages"]:
        status, ap = statuses.get(st["id"], ("pending", None))
        st["status"] = status
        if ap:
            st["approval"] = {"state": ap}
        if status == "skipped":
            st["note"] = "no pipeline records of this stage exist"
    s["status"] = wf
    open_ids = [x["id"] for x in s["stages"] if x["status"] not in ("done", "skipped")]
    s["current_stage"] = open_ids[0] if open_ids else None
    return s, defn


class Validator(unittest.TestCase):
    def setUp(self):
        self.s, self.defn = fresh()

    def bad(self, s, text, folder=None):
        errs = S.validate(s, self.defn, folder)
        self.assertTrue(any(text in e for e in errs), f"{text!r} not in {errs}")

    def test_fresh_state_is_valid(self):
        self.assertEqual(S.validate(self.s, self.defn, "feature-001"), [])

    def test_unknown_key(self):
        self.s["extra"] = 1
        self.bad(self.s, "unknown key 'extra'")

    def test_missing_key(self):
        del self.s["slug"]
        self.bad(self.s, "missing key 'slug'")

    def test_id_must_match_type_and_number(self):
        self.s["id"] = "feature-002"
        self.bad(self.s, "must equal 'feature-001'")

    def test_id_must_match_folder(self):
        self.bad(self.s, "differs from folder name", "feature-009")

    def test_slug_pattern(self):
        self.s["slug"] = "Bad Slug"
        self.bad(self.s, "slug must match")

    def test_number_limit(self):
        self.s["number"] = 1000
        self.bad(self.s, "number must be")

    def test_stage_list_differs_from_definition(self):
        self.s["stages"].pop()
        self.bad(self.s, "differs from the workflow definition")

    def test_two_active_stages(self):
        self.s["stages"][0]["status"] = "in_progress"
        self.s["stages"][1]["status"] = "in_progress"
        self.s["status"] = "in_progress"
        self.bad(self.s, "more than one stage")

    def test_done_after_pending(self):
        self.s["stages"][1].update(status="done", completed=T1)
        self.s["status"] = "in_progress"
        self.bad(self.s, "after a stage that is not done or skipped")

    def test_done_with_pending_approval(self):
        st = self.s["stages"][0]
        st.update(status="done", completed=T1)
        self.s["status"] = "in_progress"
        self.s["current_stage"] = "adr"
        self.bad(self.s, "done needs approval")

    def test_skipped_without_note(self):
        st = self.s["stages"][1]
        st["status"] = "skipped"
        self.bad(self.s, "skipped needs a note")

    def test_skipped_approval_stage_needs_approved_or_migrated(self):
        st = self.s["stages"][0]
        st.update(status="skipped", note="n")
        self.bad(self.s, "skipping an approval stage")

    def test_approved_needs_by_and_at(self):
        self.s["stages"][0]["approval"] = {"state": "approved"}
        self.bad(self.s, "approved needs 'by' and 'at'")

    def test_migrated_needs_migrated_from(self):
        self.s["stages"][0]["approval"] = {"state": "migrated"}
        self.bad(self.s, "needs migrated_from")

    def test_not_required_on_approval_stage(self):
        self.s["stages"][0]["approval"] = {"state": "not_required"}
        self.bad(self.s, "'not_required' on a stage that needs approval")

    def test_workflow_done_with_pending_stage(self):
        self.s["status"] = "done"
        self.bad(self.s, "status 'done' needs every stage")

    def test_all_closed_but_in_progress(self):
        s = run_all(*fresh())
        s["status"] = "in_progress"
        self.bad(s, "status must be 'done'")

    def test_not_started_with_started_stage(self):
        self.s["stages"][0]["status"] = "in_progress"
        self.bad(self.s, "'not_started' needs every stage pending")

    def test_failed_needs_blocked(self):
        self.s["stages"][0]["status"] = "failed"
        self.s["status"] = "in_progress"
        self.bad(self.s, "needs workflow status 'blocked'")

    def test_wrong_current_stage(self):
        self.s["current_stage"] = "plan"
        self.bad(self.s, "current_stage must be")

    def test_null_checkpoint_on_open_workflow(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        self.assertIsNotNone(s["checkpoint"], "commands set an automatic checkpoint")
        s["checkpoint"] = None
        self.bad(s, "checkpoint may be null only")

    def test_bad_timestamp(self):
        self.s["created"] = "yesterday"
        self.bad(self.s, "ISO 8601")

    def test_missing_definition(self):
        with self.assertRaises(S.StateError):
            S.definition(KIT, "feature", "9.9.9")


class Commands(unittest.TestCase):
    def setUp(self):
        self.s, self.defn = fresh()

    def stage(self, s, sid):
        return next(x for x in s["stages"] if x["id"] == sid)

    def test_stage_start_and_done_with_approval(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        self.assertEqual((s["status"], self.stage(s, "requirements")["status"]), ("in_progress", "in_progress"))
        self.assertEqual(self.stage(s, "requirements")["attempts"], 1)
        s = S.apply(s, self.defn, "stage-done", at=T1)
        self.assertEqual(self.stage(s, "requirements")["status"], "awaiting_approval")
        s = S.apply(s, self.defn, "approve", at=T1, by="Owner")
        r = self.stage(s, "requirements")
        self.assertEqual((r["status"], r["approval"]["state"], r["completed"]), ("done", "approved", T1))
        self.assertEqual(s["current_stage"], self.defn[1]["id"])

    def test_stage_done_without_approval(self):
        s = run_all(self.s, self.defn)
        self.assertEqual((s["status"], s["current_stage"]), ("done", None))
        self.assertEqual(S.validate(s, self.defn), [])

    def test_approve_needs_by(self):
        s = S.apply(S.apply(self.s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1)
        with self.assertRaises(S.StateError):
            S.apply(s, self.defn, "approve", at=T1)

    def test_reject_returns_to_in_progress(self):
        s = S.apply(S.apply(self.s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1)
        s = S.apply(s, self.defn, "reject", at=T1, note="needs ACs")
        r = self.stage(s, "requirements")
        self.assertEqual((r["status"], r["approval"]["state"], r["attempts"]), ("in_progress", "rejected", 1))
        s = S.apply(s, self.defn, "stage-done", at=T1)
        self.assertEqual(self.stage(s, "requirements")["approval"]["state"], "pending")

    def test_skip_needs_note_and_approver_on_approval_stage(self):
        with self.assertRaises(S.StateError):
            S.apply(self.s, self.defn, "skip", at=T1)
        with self.assertRaises(S.StateError):
            S.apply(self.s, self.defn, "skip", at=T1, note="n")
        s = S.apply(self.s, self.defn, "skip", at=T1, note="n", by="Owner")
        self.assertEqual(self.stage(s, "requirements")["status"], "skipped")
        self.assertEqual(s["current_stage"], self.defn[1]["id"])

    def test_fail_blocks_workflow_and_retry_counts_attempt(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        s = S.apply(s, self.defn, "fail", at=T1, note="gate failed")
        self.assertEqual((s["status"], self.stage(s, "requirements")["status"]), ("blocked", "failed"))
        s = S.apply(s, self.defn, "stage-start", at=T1)
        self.assertEqual((s["status"], self.stage(s, "requirements")["attempts"]), ("in_progress", 2))

    def test_block_and_unblock(self):
        s = S.apply(self.s, self.defn, "block", at=T1, note="waiting")
        self.assertEqual(s["status"], "blocked")
        s = S.apply(s, self.defn, "unblock", at=T1)
        self.assertEqual((s["status"], self.stage(s, "requirements")["status"]), ("in_progress", "pending"))

    def test_rework_resets_later_stages(self):
        s = run_all(self.s, self.defn)
        s = S.apply(s, self.defn, "rework", at=T1, to="plan")
        self.assertEqual(s["status"], "in_progress")
        p = self.stage(s, "plan")
        self.assertEqual((p["status"], p["rework_cycles"], p["completed"], p["approval"]["state"]),
                         ("in_progress", 1, None, "pending"))
        for sid in ("build", "test", "review"):
            self.assertEqual(self.stage(s, sid)["status"], "pending")
        self.assertEqual(self.stage(s, "requirements")["status"], "done")
        self.assertEqual(s["current_stage"], "plan")

    def test_defer_and_undefer(self):
        s = S.apply(self.s, self.defn, "defer", at=T1)
        self.assertEqual(s["status"], "deferred")
        with self.assertRaises(S.StateError):
            S.apply(s, self.defn, "stage-start", at=T1)
        self.assertEqual(S.apply(s, self.defn, "undefer", at=T1)["status"], "not_started")

    def test_abandon(self):
        self.assertEqual(S.apply(self.s, self.defn, "abandon", at=T1)["status"], "abandoned")

    def test_checkpoint_and_resume(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        s = S.apply(s, self.defn, "checkpoint", at=T1, step="task 3 of 7", commit="abc1234")
        self.assertEqual(S.validate(s, self.defn), [])
        text = S.resume_text(s)
        self.assertIn("requirements", text)
        self.assertIn("task 3 of 7", text)

    def test_stage_start_refuses_a_stage_before_the_earlier_ones_finish_f1_10(self):
        with self.assertRaises(S.StateError) as e:
            S.apply(self.s, self.defn, "stage-start", at=T1, stage="review")
        self.assertIn("earlier stage requirements is pending", str(e.exception))
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        with self.assertRaises(S.StateError):  # in_progress is not finished either
            S.apply(s, self.defn, "stage-start", at=T1, stage=self.defn[1]["id"])
        s = S.apply(s, self.defn, "fail", at=T1, note="gate failed")
        with self.assertRaises(S.StateError):  # failed is not finished
            S.apply(s, self.defn, "stage-start", at=T1, stage=self.defn[1]["id"])
        s = S.apply(s, self.defn, "stage-start", at=T1)  # the failed stage itself may be retried
        s = S.apply(S.apply(s, self.defn, "stage-done", at=T1), self.defn, "approve", at=T1, by="Owner")
        cond = next(d["id"] for d in self.defn if d.get("conditional"))
        s = S.apply(s, self.defn, "skip", at=T1, stage=cond, note="internal change")
        nxt = self.defn[[d["id"] for d in self.defn].index(cond) + 1]["id"]
        self.assertEqual(self.stage(S.apply(s, self.defn, "stage-start", at=T1, stage=nxt), nxt)["status"],
                         "in_progress")  # a skipped earlier stage counts as finished

    def test_migration_hint_for_a_stage_added_before_later_work_f1_10(self):
        s = run_all(self.s, self.defn)
        ids = [x["id"] for x in s["stages"]]
        added, later = ids[2], ids[3]
        st = self.stage(s, added)
        st.update(status="pending", completed=None, started=None, approval={"state": "pending"} if
                  self.defn[2]["approval"] else {"state": "not_required"})
        hints = S.migration_hints(s, set(ids) - {added})
        self.assertEqual(hints[0], f"added stage {added} (pending)")
        self.assertIn(f"was added before {later} (done)", hints[1])
        self.assertEqual(S.migration_hints(s, set(ids)), [])  # nothing added, nothing printed

    def test_auto_checkpoint_follows_the_workflow_f1_3(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T1)
        self.assertTrue(s["checkpoint"]["step"].startswith("auto:"))
        s = S.apply(S.apply(s, self.defn, "stage-done", at=T1), self.defn, "approve", at=T1, by="Owner")
        self.assertEqual(s["checkpoint"]["stage"], s["current_stage"])
        self.assertEqual(s["checkpoint"]["step"], "auto: after approve")
        s = S.apply(s, self.defn, "block", at=T1, note="waiting", commit="c0ffee1")
        s = S.apply(s, self.defn, "unblock", at=T1)
        self.assertEqual(s["checkpoint"]["commit"], "c0ffee1")  # a later command without --commit keeps it
        s = S.apply(s, self.defn, "checkpoint", at=T1, step="task 3 of 7", commit="abc1234")
        s = S.apply(s, self.defn, "stage-start", at=T1)
        self.assertEqual(s["checkpoint"]["step"], "task 3 of 7")  # a checkpoint set by hand is kept
        s = S.apply(run_all(self.s, self.defn), self.defn, "rework", at=T1, to="plan")
        self.assertEqual((s["checkpoint"]["stage"], s["checkpoint"]["step"]), ("plan", "auto: after rework"))

    def test_rework_clears_notes_of_the_reset_stages_f1_4_f1_5(self):
        s = run_all(self.s, self.defn)
        for st in s["stages"]:
            if st["id"] in ("plan", "build", "requirements"):
                st["note"] = "old note"
        s = S.apply(s, self.defn, "rework", at=T1, to="plan")
        self.assertEqual((self.stage(s, "plan")["note"], self.stage(s, "build")["note"]), ("", ""))
        self.assertEqual(self.stage(s, "requirements")["note"], "old note")  # a stage before the target keeps it
        self.assertEqual(S.validate(s, self.defn), [])

    def test_checkpoint_needs_step_and_commit(self):
        with self.assertRaises(S.StateError):
            S.apply(self.s, self.defn, "checkpoint", at=T1)

    def test_migrate_workflow_adds_stage_pending(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        kit = d / "ai-sdlc"
        shutil.copytree(KIT, kit, ignore=shutil.ignore_patterns("tools", "docs", "scripts", "node_modules", "__pycache__"))
        s, _ = S.new_state(kit, "feature", 1, "demo", at=T1)
        wf = kit / "workflows" / "feature.yaml"
        text = wf.read_text(encoding="utf-8").replace("version: 0.5.0", "version: 0.6.0")
        text += ("  - id: release\n    phase: review\n    maker: orchestrator-agent\n    checker: null\n"
                 "    gate: x\n    approval: true\n    outputs:\n      - id: notes\n        kind: product\n")
        wf.write_text(text, encoding="utf-8")
        s2, defn = S.migrate_workflow(s, kit, T1)
        self.assertEqual(s2["workflow"]["version"], "0.6.0")
        self.assertEqual(s2["stages"][-1]["id"], "release")
        self.assertEqual(S.validate(s2, defn), [])


class ReworkCap(unittest.TestCase):
    """KADR-007: the rework cap, the override and the spec-change record."""
    SPEC = {"version": "1.1", "reason": "Q-D answered", "requested_by": "Owner"}

    def setUp(self):
        self.s, self.defn = fresh()
        self.done = run_all(self.s, self.defn)

    def stage(self, s, sid):
        return next(x for x in s["stages"] if x["id"] == sid)

    def back(self, s, to, finish="stage-done", **kw):
        """rework to `to`, then walk the target stage to done again."""
        s = S.apply(s, self.defn, "rework", at=T1, to=to, **kw)
        s = S.apply(s, self.defn, "stage-done", at=T1)
        if self.stage(s, to)["status"] == "awaiting_approval":
            s = S.apply(s, self.defn, "approve", at=T1, by="Owner")
        return s

    def test_third_rework_of_one_stage_is_refused_and_state_is_unchanged(self):
        s = self.done
        for _ in range(2):
            s = self.back(s, "build", cap=2)
            s = run_all(s, self.defn)
        self.assertEqual(self.stage(s, "build")["rework_cycles"], 2)
        with self.assertRaises(S.StateError) as cm:
            S.apply(s, self.defn, "rework", at=T1, to="build", cap=2)
        self.assertIn("cap 2", str(cm.exception))
        self.assertEqual(self.stage(s, "build")["rework_cycles"], 2)

    def test_two_returns_to_build_share_one_count_and_other_stages_count_apart(self):
        s = self.back(self.done, "build", cap=2)  # the loop from test
        s = run_all(s, self.defn)
        s = self.back(s, "build", cap=2)  # the loop from review
        s = run_all(s, self.defn)
        with self.assertRaises(S.StateError):
            S.apply(s, self.defn, "rework", at=T1, to="build", cap=2)
        s = S.apply(s, self.defn, "rework", at=T1, to="plan", cap=2)  # another target stage has its own count
        self.assertEqual(self.stage(s, "plan")["rework_cycles"], 1)

    def test_no_cap_means_no_check(self):
        s = self.done
        for _ in range(3):
            s = run_all(self.back(s, "build"), self.defn)
        self.assertEqual(self.stage(s, "build")["rework_cycles"], 3)

    def test_override_needs_by_and_note_and_writes_the_note(self):
        s = self.done
        for _ in range(2):
            s = run_all(self.back(s, "build", cap=2), self.defn)
        for kw in ({"override": True}, {"override": True, "by": "Owner"}, {"override": True, "note": "n"}):
            with self.assertRaises(S.StateError):
                S.apply(s, self.defn, "rework", at=T1, to="build", cap=2, **kw)
        s = S.apply(s, self.defn, "rework", at=T1, to="build", cap=2, override=True, by="Owner", note="security fix")
        b = self.stage(s, "build")
        self.assertEqual((b["rework_cycles"], b["note"]), (3, "cap override by Owner: security fix"))
        self.assertEqual(S.validate(s, self.defn), [])

    def test_override_without_need_still_needs_by_and_note(self):
        with self.assertRaises(S.StateError):
            S.apply(self.done, self.defn, "rework", at=T1, to="build", cap=2, override=True)

    def test_rework_of_a_done_workflow_is_still_allowed(self):
        self.assertEqual(self.done["status"], "done")
        s = S.apply(self.done, self.defn, "rework", at=T1, to="build", cap=2)
        self.assertEqual(s["status"], "in_progress")

    def req_done(self, s):
        s = S.apply(S.apply(s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1)
        return S.apply(s, self.defn, "approve", at=T1, by="Owner")

    def req_redo(self, s):
        """requirements is back in progress after a spec change: finish and approve it."""
        return S.apply(S.apply(s, self.defn, "stage-done", at=T1), self.defn, "approve", at=T1, by="Owner")

    def mid(self):
        """requirements done, the workflow is at the next stage."""
        return self.req_done(self.s)

    def test_spec_change_writes_the_record_and_bumps_the_version(self):
        s = S.apply(self.mid(), self.defn, "stage-start", at=T1)
        s = S.apply(s, self.defn, "stage-done", at=T1)  # now in a later stage
        cur = s["current_stage"]
        self.assertEqual(self.s["schema_version"], 2)
        s = S.apply(s, self.defn, "spec-change", at=T1, cap=2, spec=self.SPEC)
        self.assertEqual(s["schema_version"], 3)
        self.assertEqual(s["spec_changes"], [{"version": "1.1", "reason": "Q-D answered", "by": "Owner", "at": T1,
                                              "from_stage": cur, "cycle": 1}])
        r = self.stage(s, "requirements")
        self.assertEqual((r["status"], r["rework_cycles"]), ("in_progress", 1))
        self.assertEqual(self.stage(s, self.defn[1]["id"])["status"], "pending")
        self.assertEqual(s["current_stage"], "requirements")
        self.assertEqual(S.validate(s, self.defn), [])

    def test_spec_change_counts_against_the_cap_and_appends(self):
        s = self.mid()
        for v in ("1.1", "1.2"):
            s = S.apply(s, self.defn, "spec-change", at=T1, cap=2, spec={**self.SPEC, "version": v})
            s = self.req_redo(s)
        self.assertEqual([e["version"] for e in s["spec_changes"]], ["1.1", "1.2"])
        self.assertEqual(s["spec_changes"][1]["cycle"], 2)
        with self.assertRaises(S.StateError):
            S.apply(s, self.defn, "spec-change", at=T1, cap=2, spec=self.SPEC)
        s = S.apply(s, self.defn, "spec-change", at=T1, cap=2, spec=self.SPEC, override=True, by="Owner", note="late")
        self.assertEqual(len(s["spec_changes"]), 3)

    def test_spec_change_refusals(self):
        with self.assertRaises(S.StateError):  # requirements is not done
            S.apply(self.s, self.defn, "spec-change", at=T1, spec=self.SPEC)
        s = S.apply(S.apply(S.apply(self.s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1),
                    self.defn, "approve", at=T1, by="Owner")
        for k in ("version", "reason", "requested_by"):
            with self.assertRaises(S.StateError):
                S.apply(s, self.defn, "spec-change", at=T1, spec={**self.SPEC, k: " "})
        with self.assertRaises(S.StateError):
            S.apply(s, self.defn, "spec-change", at=T1)
        for status in ("deferred", "abandoned"):
            with self.assertRaises(S.StateError):
                S.apply({**s, "status": status}, self.defn, "spec-change", at=T1, spec=self.SPEC)
        with self.assertRaises(S.StateError):  # a done workflow
            S.apply(self.done, self.defn, "spec-change", at=T1, spec=self.SPEC)

    def test_spec_change_is_feature_only(self):
        b, bdefn = fresh("bug", 1)
        with self.assertRaises(S.StateError) as cm:
            S.apply(b, bdefn, "spec-change", at=T1, spec=self.SPEC)
        self.assertIn("feature", str(cm.exception))

    def test_validator_spec_changes(self):
        s = S.apply(self.mid(), self.defn, "spec-change", at=T1, spec=self.SPEC)
        self.assertEqual(S.validate(s, self.defn), [])
        old = {**s, "schema_version": 2}
        self.assertTrue(any("spec_changes needs schema_version 3" in e for e in S.validate(old, self.defn)))
        for bad in ([], [{"version": "1"}], [{**s["spec_changes"][0], "cycle": 0}],
                    [{**s["spec_changes"][0], "from_stage": "nope"}], [{**s["spec_changes"][0], "by": ""}]):
            self.assertTrue(S.validate({**s, "spec_changes": bad}, self.defn), bad)

    def test_version_3_accepts_delivery_and_4_is_invalid(self):
        s = S.apply(self.mid(), self.defn, "spec-change", at=T1, spec=self.SPEC)
        s = run_all(self.req_redo(s), self.defn)
        self.assertEqual(S.validate(s, self.defn), [])
        self.assertTrue(S.validate({**s, "schema_version": 4}, self.defn))
        self.assertEqual(s["delivery"]["commit"], "abc1234")  # a version 3 state keeps its delivery record

    def test_schema_doc_lists_spec_changes(self):
        doc = json.loads(S.schema_doc())
        self.assertIn("spec_changes", doc["properties"])
        self.assertEqual(doc["properties"]["schema_version"]["enum"], [1, 2, 3])

    def test_resume_text_shows_the_cap(self):
        self.assertIn("rework: cycle 0 of cap 2", S.resume_text(self.s, 2))
        self.assertNotIn("rework:", S.resume_text(self.s))


class ReworkCapCli(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def state(self, *a):
        return cli("state", *a, "--root", str(self.root), "--at", T1)

    def kit_with(self, text):
        kit = self.root / "kit"
        (kit / "config").mkdir(parents=True)
        if text is not None:
            (kit / "config" / "policies.yaml").write_text(text, encoding="utf-8")
        return kit

    def test_rework_cap_lookup(self):
        head = "version: 1\nchecker_independence: true\ndefaults:\n  max_retries: 2\n  max_iterations: 3\n"
        tail = "  on_limit: escalate\n"
        k = self.kit_with(head + "  max_rework: 4\n" + tail + "stages:\n  - workflow: feature\n    stage: build\n    max_rework: 1\n")
        self.assertEqual(aisdlc._rework_cap(k, "feature", "build"), 1)  # a stage entry wins
        self.assertEqual(aisdlc._rework_cap(k, "feature", "plan"), 4)  # then the default
        self.assertEqual(aisdlc._rework_cap(k, "bug", "build"), 4)
        k2 = self.root / "kit2"
        (k2 / "config").mkdir(parents=True)
        self.assertEqual(aisdlc._rework_cap(k2, "feature", "build"), 2)  # no file
        (k2 / "config" / "policies.yaml").write_text(head + tail, encoding="utf-8")
        self.assertEqual(aisdlc._rework_cap(k2, "feature", "build"), 2)  # no key

    def test_check_policy_needs_a_valid_max_rework(self):
        pol = {"version": 1, "checker_independence": True,
               "defaults": {"max_retries": 2, "max_iterations": 3, "max_rework": 2, "on_limit": "escalate"}}
        self.assertEqual(aisdlc.check_policy(pol, {}), [])
        gone = {**pol, "defaults": {k: v for k, v in pol["defaults"].items() if k != "max_rework"}}
        self.assertTrue(any("max_rework missing" in e for e in aisdlc.check_policy(gone, {})))
        for bad in (-1, True, "2"):
            neg = {**pol, "defaults": {**pol["defaults"], "max_rework": bad}}
            self.assertTrue(any("max_rework must be an integer" in e for e in aisdlc.check_policy(neg, {})), bad)

    def test_spec_change_writes_its_own_audit_entry(self):
        """F7-3: the command appends one `## spec-change` entry; a dry run and a refused call write none."""
        self.state("init", "feature", "98", "--slug", "demo")
        audit = self.root / "sdlc-docs/state/workflows/feature-098/audit.md"
        text = lambda: audit.read_text(encoding="utf-8") if audit.is_file() else ""  # noqa: E731
        for c in (("stage-start",), ("stage-done",), ("approve", "--by", "O")):
            self.assertEqual(self.state(c[0], "feature-098", *c[1:])[0], 0)
        flags = ("--version", "1.1", "--reason", "P2 is now 6 business hours", "--requested-by", "Owner")
        self.assertEqual(self.state("spec-change", "feature-098", "--version", "1.1")[0], 1)  # refused
        self.assertEqual(self.state("spec-change", "feature-098", *flags, "--dry-run")[0], 0)
        self.assertNotIn("## spec-change", text())
        code, out = self.state("spec-change", "feature-098", *flags)
        self.assertEqual(code, 0, out)
        entry = text()
        self.assertEqual(entry.count("## spec-change\n"), 1)
        for word in ("P2 is now 6 business hours", "1.1", "Owner", "cycle 1", "from stage"):
            self.assertIn(word, entry)
        self.assertNotIn("## requirements\n", entry)

    def test_cli_spec_change_rework_cap_and_override(self):
        self.state("init", "feature", "99", "--slug", "demo")
        for c in (("stage-start",), ("stage-done",), ("approve", "--by", "O")):
            self.assertEqual(self.state(c[0], "feature-099", *c[1:])[0], 0)
        self.assertEqual(self.state("spec-change", "feature-099", "--version", "1.1")[0], 1)  # needs the other flags
        code, out = self.state("spec-change", "feature-099", "--version", "1.1", "--reason", "Q-D", "--requested-by", "O")
        self.assertEqual(code, 0, out)
        self.assertIn("cycle 1 of 2 for stage requirements", out)
        data = json.loads((self.root / "sdlc-docs/state/workflows/feature-099/state.json").read_text())
        self.assertEqual((data["schema_version"], len(data["spec_changes"])), (3, 1))
        self.assertEqual(self.state("check", "feature-099")[0], 0)
        for c in (("stage-start",), ("stage-done",), ("approve", "--by", "O")):
            self.state(c[0], "feature-099", *c[1:])
        self.assertEqual(self.state("rework", "feature-099", "--to", "requirements")[0], 0)
        for c in (("stage-start",), ("stage-done",), ("approve", "--by", "O")):
            self.state(c[0], "feature-099", *c[1:])
        before = (self.root / "sdlc-docs/state/workflows/feature-099/state.json").read_text()
        code, out = self.state("rework", "feature-099", "--to", "requirements")
        self.assertEqual(code, 1)
        self.assertIn("cap 2", out)
        self.assertEqual(before, (self.root / "sdlc-docs/state/workflows/feature-099/state.json").read_text())
        self.assertEqual(self.state("rework", "feature-099", "--to", "requirements", "--override", "--by", "O")[0], 1)
        code, out = self.state("rework", "feature-099", "--to", "requirements", "--override", "--by", "O", "--note", "fix")
        self.assertEqual(code, 0, out)
        self.assertIn("cycle 3 of 2", out)
        self.assertIn("cap 2", self.state("resume", "feature-099")[1])


class Delivery(unittest.TestCase):
    """KADR-003: delivery stages and the `delivery` record (schema version 2)."""

    def setUp(self):
        self.s, self.defn = fresh()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def bad(self, s, text):
        errs = S.validate(s, self.defn)
        self.assertTrue(any(text in e for e in errs), f"{text!r} not in {errs}")

    def upto(self, s, stage):
        """Walk stages (approving) until `stage` is the current one."""
        while s["current_stage"] != stage:
            s = S.apply(s, self.defn, "stage-start", at=T1)
            s = S.apply(s, self.defn, "stage-done", at=T1)
            if s["stages"][[x["id"] for x in s["stages"]].index(s["current_stage"])]["status"] == "awaiting_approval":
                s = S.apply(s, self.defn, "approve", at=T1, by="Owner")
        return s

    def dv(self, s, **kw):
        return S.apply(s, self.defn, "delivery", at=T1, delivery=kw)

    def test_new_state_is_version_2_with_delivery_stages(self):
        self.assertEqual(self.s["schema_version"], 2)
        self.assertEqual([x["id"] for x in self.s["stages"]][-3:], ["commit", "push-review", "pull-request"])
        self.assertEqual(S.validate(self.s, self.defn), [])

    def test_five_workflows_have_the_stages_in_the_agreed_places(self):
        def ids(w):
            return [d["id"] for d in S.definition(KIT, w)]
        for w in ("feature", "bug", "tech-debt"):
            self.assertEqual(ids(w)[-3:], ["commit", "push-review", "pull-request"], w)
        m = ids("migration")
        self.assertEqual(m[m.index("validation") + 1:], ["commit", "push-review", "pull-request", "cutover"])
        self.assertEqual(ids("discovery")[-3:], ["baseline-approval", "commit", "push-review"])
        self.assertNotIn("pull-request", ids("discovery"))

    def test_delivery_record_is_accepted_in_version_2(self):
        s = self.dv(self.s, commit="abc1234", branch="feature/x")
        s = self.dv(s, base="main", pr_status="opened", pr_url="https://example.test/pr/1")
        self.assertEqual(s["delivery"], {"commit": "abc1234", "branch": "feature/x", "base": "main",
                                         "pr": {"status": "opened", "url": "https://example.test/pr/1"}})
        self.assertEqual(S.validate(s, self.defn), [])
        self.assertIn("Delivery: commit abc1234; branch feature/x; base main; pull request opened https://example.test/pr/1",
                      S.render_md(s))

    def test_delivery_is_refused_in_version_1(self):
        s = copy.deepcopy(self.s)
        s["schema_version"] = 1
        s["delivery"] = {"commit": "abc1234"}
        self.bad(s, "delivery needs schema_version 2")
        with self.assertRaises(S.StateError):
            S.apply(self.s | {"schema_version": 1}, self.defn, "delivery", at=T1, delivery={"commit": "abc1234"})

    def test_version_1_state_without_delivery_stays_valid(self):
        s, defn = migrated("feature", 1, {"requirements": ("done", "migrated")}, wf="deferred")
        self.assertEqual(s["schema_version"], 1)
        self.assertEqual(S.validate(s, defn), [])

    def test_unknown_key_and_bad_values_are_refused(self):
        s = self.dv(self.s, commit="abc1234")
        s["delivery"]["extra"] = 1
        self.bad(s, "unknown key 'extra'")
        for field, value, text in (("commit", "XYZ", "delivery.commit"), ("commit", "abc12", "delivery.commit"),
                                   ("branch", "", "delivery.branch"), ("base", 5, "delivery.base")):
            t = self.dv(self.s, commit="abc1234")
            t["delivery"][field] = value
            self.bad(t, text)

    def test_pr_status_rules(self):
        s = self.dv(self.s, pr_status="prepared")
        self.assertEqual(S.validate(s, self.defn), [])
        self.assertEqual(self.dv(self.s, pr_status="not_configured")["delivery"]["pr"], {"status": "not_configured", "url": None})
        s["delivery"]["pr"]["status"] = "opened"
        self.bad(s, "'opened' needs a url")
        s["delivery"]["pr"]["status"] = "merged"
        self.bad(s, "delivery.pr.status must be one of")

    def test_command_needs_a_field_and_a_status_with_a_url(self):
        with self.assertRaises(S.StateError):
            self.dv(self.s)
        with self.assertRaises(S.StateError):
            self.dv(self.s, pr_url="https://example.test/pr/1")

    def test_command_refused_on_a_workflow_without_delivery_stages(self):
        s, _ = migrated("feature", 1, {"requirements": ("done", "migrated")})
        s["schema_version"] = 2
        with self.assertRaises(S.StateError):
            S.apply(s, S.definition(KIT, "feature", "0.2.0"), "delivery", at=T1, delivery={"commit": "abc1234"})

    def test_command_refused_on_an_abandoned_workflow(self):
        s = S.apply(self.s, self.defn, "abandon", at=T1)
        with self.assertRaises(S.StateError):
            self.dv(s, commit="abc1234")

    def test_commit_stage_cannot_be_done_without_commit_and_branch(self):
        s = self.upto(self.s, "commit")
        s = S.apply(S.apply(s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1)
        s = S.apply(s, self.defn, "approve", at=T1, by="Owner")
        self.bad(s, "stage commit: done needs delivery.commit")
        self.bad(s, "stage commit: done needs delivery.branch")

    def test_commit_stage_done_with_the_record_is_valid(self):
        s = self.upto(self.s, "commit")
        s = S.apply(s, self.defn, "stage-start", at=T1)
        s = self.dv(s, commit="abc1234", branch="feature/x")
        s = S.apply(S.apply(s, self.defn, "stage-done", at=T1), self.defn, "approve", at=T1, by="Owner")
        self.assertEqual(S.validate(s, self.defn), [])

    def test_pull_request_stage_needs_a_base_before_approval(self):
        s = self.upto(self.s, "pull-request")
        s = S.apply(S.apply(s, self.defn, "stage-start", at=T1), self.defn, "stage-done", at=T1)
        self.bad(s, "stage pull-request: awaiting_approval needs delivery.base")

    def test_whole_feature_workflow_ends_done_after_pull_request(self):
        s = run_all(self.s, self.defn)
        self.assertEqual((s["status"], s["current_stage"]), ("done", None))
        self.assertEqual(s["delivery"]["base"], "main")
        self.assertEqual(S.validate(s, self.defn), [])

    def test_a_done_workflow_still_accepts_a_delivery_correction(self):
        s = run_all(self.s, self.defn)
        s = self.dv(s, pr_status="opened", pr_url="https://example.test/pr/2")
        self.assertEqual(S.validate(s, self.defn), [])

    def test_migrate_workflow_moves_a_version_1_state_to_version_2(self):
        old = S.definition(KIT, "feature", "0.3.0")
        s = {**copy.deepcopy(self.s), "schema_version": 1, "workflow": {"id": "feature", "version": "0.3.0"},
             "stages": [S._blank(d) for d in old]}
        s2, defn = S.migrate_workflow(s, KIT, T1)
        self.assertEqual((s2["schema_version"], s2["workflow"]["version"]), (2, "0.5.0"))
        self.assertEqual([x["status"] for x in s2["stages"][-3:]], ["pending"] * 3)
        self.assertEqual(S.validate(s2, defn), [])

    def test_migrate_workflow_keeps_an_existing_delivery_key(self):
        s = self.dv(self.s, commit="abc1234")
        s2, _ = S.migrate_workflow(s, KIT, T1)
        self.assertEqual(s2["delivery"], {"commit": "abc1234"})

    def test_schema_document_names_version_2_and_delivery(self):
        doc = json.loads(S.schema_doc())
        self.assertIn("schema_version 2", doc["title"])
        self.assertIn("delivery", doc["properties"])
        self.assertEqual(doc["properties"]["delivery"]["properties"]["pr"]["properties"]["status"]["enum"],
                         ["not_configured", "prepared", "opened"])

    def test_cli_delivery_command(self):
        def state(*a):
            return cli("state", *a, "--root", str(self.root), "--at", T1)
        self.assertEqual(state("init", "feature", "7", "--slug", "demo")[0], 0)
        self.assertEqual(state("delivery", "feature-007")[0], 1)  # needs a field
        code, out = state("delivery", "feature-007", "--commit", "abc1234", "--branch", "feature/demo", "--base", "main",
                          "--pr-status", "opened", "--pr-url", "https://example.test/pr/3")
        self.assertEqual(code, 0, out)
        folder = self.root / "sdlc-docs" / "state" / "workflows" / "feature-007"
        data = json.loads((folder / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(data["delivery"]["pr"], {"status": "opened", "url": "https://example.test/pr/3"})
        self.assertEqual(data["schema_version"], 2)
        self.assertIn("Delivery: commit abc1234", (folder / "state.md").read_text(encoding="utf-8"))
        self.assertEqual(state("check", "feature-007")[0], 0)

    def test_cli_single_flags_unknown_id_and_empty_value(self):
        def state(*a):
            return cli("state", *a, "--root", str(self.root), "--at", T1)
        state("init", "feature", "7", "--slug", "demo")
        self.assertEqual(state("delivery", "feature-099", "--commit", "abc1234")[0], 1)  # no such workflow
        for flag, value in (("--commit", "abc1234"), ("--branch", "b"), ("--base", "main"), ("--pr-status", "prepared")):
            self.assertEqual(state("delivery", "feature-007", flag, value)[0], 0, flag)
        self.assertEqual(state("delivery", "feature-007", "--pr-url", "https://example.test/pr/4")[0], 0)  # status kept
        self.assertEqual(state("delivery", "feature-007", "--commit", "")[0], 1)  # empty value reaches the validator
        self.assertEqual(state("check", "feature-007")[0], 0)

    def test_pr_flags_do_not_apply_to_discovery(self):
        s, defn = S.new_state(KIT, "discovery", 1, "demo", at=T0)
        self.assertEqual(S.apply(s, defn, "delivery", at=T1, delivery={"commit": "abc1234", "branch": "main"})["delivery"]["branch"], "main")
        for kw in ({"base": "main"}, {"pr_status": "opened", "pr_url": "https://example.test/pr/1"}):
            with self.assertRaises(S.StateError):
                S.apply(s, defn, "delivery", at=T1, delivery=kw)

    def test_state_with_a_delivery_key_round_trips_through_write_and_check(self):
        s = self.dv(self.s, commit="abc1234", branch="b")
        folder = self.root / "sdlc-docs" / "state" / "workflows" / "feature-001"
        folder.mkdir(parents=True)
        S.write(folder, s, self.defn)
        self.assertEqual(S.load(folder)["delivery"], {"commit": "abc1234", "branch": "b"})
        self.assertEqual(cli("state", "check", "feature-001", "--root", str(self.root))[0], 0)

    def test_schema_version_must_be_1_or_2_and_not_a_bool(self):
        for v in (0, 4, True, "2"):  # KADR-007: 3 is valid now
            s = copy.deepcopy(self.s)
            s["schema_version"] = v
            self.bad(s, "schema_version must be one of")

    def test_pull_request_done_without_a_base_is_refused(self):
        s = run_all(self.s, self.defn)
        del s["delivery"]["base"]
        self.bad(s, "stage pull-request: done needs delivery.base")

    def test_old_workflow_version_in_a_version_2_state_validates(self):
        old = S.definition(KIT, "feature", "0.3.0")
        s = {**copy.deepcopy(self.s), "workflow": {"id": "feature", "version": "0.3.0"}, "stages": [S._blank(d) for d in old]}
        s["delivery"] = {"commit": "abc1234"}
        self.assertEqual(S.validate(s, old), [])


class Metrics(unittest.TestCase):
    """ST-6: `state metrics` appends one block per call to metrics.md. Unset values are `unavailable`."""
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.folder = self.root / "sdlc-docs/state/workflows/feature-099"
        self.path = self.folder / "metrics.md"
        self.run_cli("init", "feature", "99", "--slug", "demo")

    autostart = True  # F8-11: `state metrics` refuses a stage that has not started, so the helper starts it first (a test can switch this off)

    def run_cli(self, *a, at=T1):
        if self.autostart and a[:1] == ("metrics",):
            stages = json.loads((self.folder / "state.json").read_text(encoding="utf-8"))["stages"]
            if stages[0].get("status") == "pending":
                cli("state", "stage-start", "feature-099", "--root", str(self.root), "--at", T0)
        return cli("state", *a, "--root", str(self.root), "--at", at)

    def make_stage_done(self):
        self.run_cli("stage-start", "feature-099", at=T0)
        self.run_cli("stage-done", "feature-099", at=T1)
        self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)

    def test_f5_6_approve_never_warns_about_metrics_the_next_stage_start_does(self):
        self.run_cli("stage-start", "feature-099", at=T0)
        code, out = self.run_cli("stage-done", "feature-099", at=T1)
        self.assertEqual(code, 0, out)
        self.assertNotIn("no metrics block", out)  # a gated stage: the block is written after the approve
        code, out = self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)
        self.assertEqual(code, 0, out)
        self.assertNotIn("no metrics block", out)  # F5-6: approve comes before `state metrics` in the documented order
        code, out = self.run_cli("stage-start", "feature-099", at=T1)  # starts the stage after requirements
        self.assertEqual(code, 0, out)
        self.assertIn("WARNING: no metrics block for stage requirements in feature-099/metrics.md", out)
        self.assertIn("state metrics feature-099 --stage requirements", out)
        self.assertIn("audit, card, card-review, human choice, approve, audit, metrics", out)

    def test_f8_11_metrics_refuses_a_stage_that_has_not_started(self):
        self.autostart = False
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements")
        self.assertNotEqual(code, 0, out)
        self.assertIn("has not started", out)
        self.assertFalse(self.path.exists())
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements", "--dry-run")
        self.assertNotEqual(code, 0, out)
        self.run_cli("stage-start", "feature-099", at=T0)
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements")
        self.assertEqual(code, 0, out)  # an in_progress stage is accepted

    def test_f5_6_no_warning_at_stage_start_when_the_previous_block_exists(self):
        self.run_cli("stage-start", "feature-099", at=T0)
        self.run_cli("stage-done", "feature-099", at=T1)
        self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)
        self.run_cli("metrics", "feature-099", "--stage", "requirements")
        code, out = self.run_cli("stage-start", "feature-099", at=T1)
        self.assertEqual(code, 0, out)
        self.assertNotIn("no metrics block", out)

    def test_f5_16_approve_warns_when_the_stage_has_no_audit_entry(self):
        self.run_cli("stage-start", "feature-099", at=T0)
        self.run_cli("stage-done", "feature-099", at=T1)
        code, out = self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)
        self.assertEqual(code, 0, out)
        self.assertIn("WARNING: no audit entry for stage requirements in feature-099/audit.md", out)
        # a differently named heading does not count; an exact stage id heading does
        (self.folder / "audit.md").write_text("\n## Requirements review\n**Timestamp**: x\n---\n", encoding="utf-8")
        self.assertIn("no audit entry for stage requirements", aisdlc._audit_warning(self.folder, "requirements"))
        (self.folder / "audit.md").write_text("\n## requirements\n**Timestamp**: x\n---\n", encoding="utf-8")
        self.assertIsNone(aisdlc._audit_warning(self.folder, "requirements"))

    def test_f3_19_no_warning_once_the_block_exists_for_that_stage(self):
        self.run_cli("stage-start", "feature-099", at=T0)
        self.run_cli("stage-done", "feature-099", at=T1)
        self.run_cli("metrics", "feature-099", "--stage", "requirements")  # block first, then the approve
        code, out = self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)
        self.assertEqual(code, 0, out)
        self.assertNotIn("no metrics block", out)

    def test_f3_19_a_block_for_another_stage_does_not_count_and_stage_done_warns_only_without_a_gate(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path.write_text("# Metrics\n\n## design\n- Recorded: x\n", encoding="utf-8")
        s = {"stages": [{"id": "requirements", "approval": {"state": "pending"}},
                        {"id": "build", "approval": {"state": "not_required"}}]}
        self.assertIsNone(aisdlc._metrics_warning(self.folder, s, "approve", "requirements"))  # F5-6: never at approve
        self.assertIsNone(aisdlc._metrics_warning(self.folder, s, "stage-done", "requirements"))  # gated: block follows approve
        self.assertIn("stage build", aisdlc._metrics_warning(self.folder, s, "stage-done", "build"))
        self.assertIsNone(aisdlc._metrics_warning(self.folder, s, "stage-done", "design"))  # stage not in state
        self.path.unlink()  # unreadable or missing metrics.md counts as no block
        self.assertIn("stage build", aisdlc._metrics_warning(self.folder, s, "stage-done", "build"))

    def test_f6_4_stage_done_warning_for_an_ungated_stage_has_no_card_steps(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        s = {"status": "in_progress", "stages": [{"id": "adr", "status": "done", "approval": {"state": "not_required"}},
                                                 {"id": "design-review", "status": "in_progress"}]}
        text = aisdlc._metrics_warning(self.folder, s, "stage-done", "adr")
        self.assertIn("state metrics", text)
        self.assertIn("--stage adr", text)
        self.assertIn("no approval gate", text)
        self.assertNotIn("card-review,", text)
        self.assertIn("card-review", aisdlc._metrics_warning(self.folder, s, "stage-start", "design-review"))  # other paths keep the gate order

    def test_f5_6_stage_start_and_check_contract(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path.write_text("# Metrics\n\n## design\n- Recorded: x\n", encoding="utf-8")
        s = {"status": "in_progress", "stages": [{"id": "requirements", "status": "skipped"}, {"id": "design", "status": "done"},
                                                 {"id": "build", "status": "done"}, {"id": "test", "status": "in_progress"}]}
        w = aisdlc._metrics_warning
        self.assertIsNone(w(self.folder, s, "stage-start", "requirements"))  # first stage: nothing before it
        self.assertIsNone(w(self.folder, s, "stage-start", "design"))  # the one before is skipped, not done
        self.assertIsNone(w(self.folder, s, "stage-start", "build"))  # design has its block
        self.assertIn("stage build", w(self.folder, s, "stage-start", "test"))  # build is done and has none
        self.assertIsNone(w(self.folder, s, "stage-start", "unknown"))
        self.assertIsNone(w(self.folder, s, "check", "build"))  # workflow not done: no report
        s["status"] = "done"
        s["stages"][3]["status"] = "done"
        self.assertIn("stage build", w(self.folder, s, "check", "build"))  # the last stage never gets a stage-start
        self.assertIn("stage test", w(self.folder, s, "check", "test"))
        self.assertIsNone(w(self.folder, s, "check", "design"))
        self.assertIsNone(w(self.folder, s, "check", "requirements"))  # skipped

    def test_values_from_state_and_flags(self):
        self.make_stage_done()
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "1200",
                                 "--tokens-out", "300", "--files-searched", "7", "--files-opened", "3",
                                 "--files-changed", "2", "--index-status", "fresh",
                                 "--verify", "pytest = 12 passed", "--verify", "lint = clean")
        self.assertEqual(code, 0, out)
        text = self.path.read_text(encoding="utf-8")
        self.assertNotIn("\r", text)
        self.assertTrue(text.startswith("# Metrics\n"))
        for line in ("## requirements", f"- Started: {T0}", f"- Completed: {T1}", f"- First started: {T0}",
                     "- Elapsed (last attempt): 1h 0m 0s", "- Elapsed (since first start): 1h 0m 0s",
                     "- Input tokens: 1200", "- Output tokens: 300", "- Total tokens: 1500", "- Attempts: 1",
                     "- Rework cycles: 0", "- Files searched: 7", "- Files opened: 3", "- Files changed: 2",
                     "- Index status: fresh", "- Verification: pytest = 12 passed; lint = clean",
                     "- Gate decision: approved by Owner"):
            self.assertIn(line + "\n", text, line)

    def test_unset_values_are_unavailable(self):
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements")
        self.assertEqual(code, 0, out)
        text = self.path.read_text(encoding="utf-8")
        for line in (f"- Started: {T0}", "- Completed: unavailable", f"- First started: {T0}",  # F8-11: the stage is started, not finished
                     "- Elapsed (last attempt): unavailable", "- Elapsed (since first start): unavailable",
                     "- Input tokens: unavailable", "- Output tokens: unavailable", "- Total tokens: unavailable",
                     "- Files searched: unavailable", "- Files opened: unavailable", "- Files changed: unavailable",
                     "- Index status: unavailable", "- Verification: unavailable", "- Gate decision: pending"):
            self.assertIn(line + "\n", text, line)
        self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "5", "--replace")  # F10-7: same attempt, so --replace
        self.assertIn("- Total tokens: unavailable\n", self.path.read_text(encoding="utf-8"))  # one side only

    def test_second_call_appends_one_header(self):
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements")[0], 0)
        self.run_cli("stage-done", "feature-099", at=T1)
        self.run_cli("approve", "feature-099", "--by", "Owner", at=T1)  # F10-7: the stage is now completed, so the second call is not a duplicate
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements")
        self.assertEqual(code, 0, out)
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual((text.count("# Metrics"), text.count("## requirements")), (1, 2))

    def test_f10_7_same_attempt_is_refused_and_writes_nothing(self):
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "1", "--tokens-out", "2")[0], 0)
        before = self.path.read_text(encoding="utf-8")
        for extra in ((), ("--dry-run",)):
            code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements", *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("already recorded for this attempt", out)
            self.assertIn(f"Started: {T0}", out)
            self.assertIn("--replace", out)
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_f10_7_replace_rewrites_the_block_in_place(self):
        self.make_stage_done()
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "1", "--tokens-out", "2")[0], 0)
        nxt = json.loads((self.folder / "state.json").read_text(encoding="utf-8"))["stages"][1]["id"]
        self.run_cli("stage-start", "feature-099", at=T1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", nxt)[0], 0)
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "9", "--tokens-out", "9", "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn("replaced", out)
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual((text.count("## requirements\n"), text.count(f"## {nxt}\n"), text.count("# Metrics")), (1, 1, 1))
        self.assertIn("- Input tokens: 9\n", text)
        self.assertNotIn("- Input tokens: 1\n", text)
        self.assertLess(text.index("## requirements\n"), text.index(f"## {nxt}\n"))  # the later block stays after it
        self.assertIn("\n\n## " + nxt, text)  # one blank line between blocks

    def test_f10_7_replace_without_an_earlier_block_appends(self):
        code, out = self.run_cli("metrics", "feature-099", "--stage", "requirements", "--replace")
        self.assertEqual(code, 0, out)
        self.assertIn("appended", out)
        self.assertEqual(self.path.read_text(encoding="utf-8").count("## requirements\n"), 1)

    def test_f10_7_only_the_latest_block_of_the_stage_counts(self):
        blk = lambda n: f"\n## requirements\n- Started: a\n- Completed: b\n- Attempts: {n}\n- Credits: x\n"  # noqa: E731
        old = "# Metrics\n" + blk(1) + blk(2) + "\n## design\n- Started: c\n"
        self.assertIsNone(S.metrics_duplicate(old, "requirements", blk(1)))  # an older attempt, not the latest block
        start, end, _ = S.metrics_duplicate(old, "requirements", blk(2))
        self.assertTrue(old[start:end].startswith("## requirements\n- Started: a\n- Completed: b\n- Attempts: 2"))
        self.assertTrue(old[end:].startswith("## design"))
        self.assertIsNone(S.metrics_duplicate(old, "build", blk(2)))  # no block for that stage

    def test_refusals_and_dry_run(self):
        self.assertEqual(self.run_cli("metrics", "feature-099")[0], 1)  # needs --stage
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "nope")[0], 1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "many")[0], 1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--files-opened", "-1")[0], 1)
        for bad in ("\u00b2", "\u0663", " 3"):  # superscript, Arabic-Indic digit, space
            self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", bad)[0], 1, bad)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "x", "--dry-run")[0], 1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--dry-run")[0], 0)
        self.assertFalse(self.path.exists())

    LOG = ("# Usage log\n\n- Session: `x`\n- Updated: 2026-12-12 15:31:00 UTC\n\n## Per workflow and stage (approximate)\n\n"
           "Sessions read: 4 (range a to b)\n\n"
           "| Workflow | Stage | Sessions | Turns | Credits | Agent time (s) | Tool calls |\n|---|---|---:|---:|---:|---:|---:|\n"
           "| feature-099 | requirements | 4 | 9 | 3.42 | 100 | 5 |\n| feature-099 | adr | 1 | 2 | 0.50 | 10 | 1 |\n"
           "| - | outside stages | 1 | 1 | 0.10 | 1 | 0 |\n")

    def write_log(self, text):
        (self.root / "sdlc-docs" / "usage-log.md").write_text(text, encoding="utf-8")

    def test_credits_line_from_the_usage_log(self):
        self.write_log(self.LOG)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements")[0], 0)
        self.assertIn("- Credits: 3.42 (from usage-log at 2026-12-12 15:31:00 UTC, 4 sessions)\n", self.path.read_text(encoding="utf-8"))
        # F8-11: `adr` has not started, so `state metrics` refuses it; the credits text is read directly
        self.assertEqual(S.credits_from_usage_log(self.root / "sdlc-docs" / "usage-log.md", "feature-099", "adr"),
                         "0.50 (from usage-log at 2026-12-12 15:31:00 UTC, 1 session)")

    def test_credits_line_is_unavailable_without_a_log_or_without_that_stage(self):
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements")[0], 0)  # no log
        self.write_log(self.LOG)
        log = self.root / "sdlc-docs" / "usage-log.md"  # F8-11: only `requirements` has started, so other stages are read directly
        self.assertIn(S.credits_from_usage_log(log, "feature-099", "build"), (None, "unavailable"))  # log without this stage
        self.assertIn("- Credits: unavailable\n", self.path.read_text(encoding="utf-8"))
        self.write_log("# Usage log\n- Status: unavailable: no Kiro session found for this repository\n")  # log without a table
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--replace")[0], 0)  # F10-7: same attempt
        self.assertIn("- Credits: unavailable\n", self.path.read_text(encoding="utf-8"))
        self.write_log(self.LOG.replace("3.42", "lots"))  # unreadable number
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--replace")[0], 0)
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual((text.count("- Credits: unavailable\n"), text.count("## requirements\n")), (1, 1))

    def test_credits_of_another_workflow_are_not_used(self):
        self.write_log(self.LOG.replace("feature-099", "feature-050"))
        self.run_cli("metrics", "feature-099", "--stage", "requirements")
        self.assertIn("- Credits: unavailable\n", self.path.read_text(encoding="utf-8"))

    def test_header_says_the_credits_line_can_be_stale(self):
        self.run_cli("metrics", "feature-099", "--stage", "requirements")
        text = self.path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Metrics\n"))
        self.assertIn("can be stale", text)
        self.assertIn("pipeline.py usage-log", text)

    def test_f4_11_credits_block_lists_every_stage_and_numbers_each_run(self):
        self.make_stage_done()
        self.write_log(self.LOG.replace("2026-12-12 15:31:00", "2099-01-01 00:00:00"))
        code, out = self.run_cli("credits", "feature-099")
        self.assertEqual(code, 0, out)
        self.assertNotIn("WARNING", out)
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("\n## Credits (final, run 1)\n", text)
        self.assertIn("- Source: usage-log at 2099-01-01 00:00:00 UTC", text)
        self.assertIn("| requirements | 4 | 3.42 |", text)
        self.assertIn("| adr | 1 | 0.50 |", text)
        self.assertIn("| build | unavailable | unavailable |", text)  # a stage with no row
        self.assertIn("- Total: 3.92", text)
        self.assertEqual(self.run_cli("credits", "feature-099")[0], 0)  # append-only: a second run is a second block
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("## Credits (final, run 2)", text)
        self.assertEqual(text.count("## Credits (final, run 1)"), 1)
        s = json.loads((self.folder / "state.json").read_text(encoding="utf-8"))
        self.assertIsNotNone(aisdlc._metrics_warning(self.folder, {**s, "status": "done"}, "check", "requirements"))  # a Credits heading is not a stage block

    def test_f4_11_credits_warns_when_the_log_is_older_than_the_last_completion_or_has_no_time(self):
        self.make_stage_done()
        self.write_log(self.LOG.replace("2026-12-12 15:31:00", "2020-01-01 00:00:00"))
        code, out = self.run_cli("credits", "feature-099")
        self.assertEqual(code, 0, out)
        self.assertIn("older than the last stage completion", out)
        self.write_log(self.LOG.replace("- Updated: 2026-12-12 15:31:00 UTC\n", "- Updated: soon\n"))
        code, out = self.run_cli("credits", "feature-099")
        self.assertEqual(code, 0, out)
        self.assertIn("usage-log time is unknown", out)
        self.assertIn("usage at an unknown time".replace("usage at", "usage-log at"), self.path.read_text(encoding="utf-8"))

    def test_f4_11_credits_without_a_log_and_dry_run(self):
        self.make_stage_done()
        self.assertEqual(self.run_cli("credits", "feature-099", "--dry-run")[0], 0)
        self.assertFalse(self.path.exists())
        self.assertEqual(self.run_cli("credits", "feature-099")[0], 0)
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("- Source: unavailable (no usage-log.md)", text)
        self.assertIn("- Total: unavailable", text)

    def test_credits_reader_never_raises(self):
        self.assertEqual(S.credits_from_usage_log(self.root / "nope.md", "w", "s"), "unavailable")
        (self.root / "bin.md").write_bytes(b"\xff\xfe\x00|||")
        self.assertEqual(S.credits_from_usage_log(self.root / "bin.md", "w", "s"), "unavailable")

    def test_gate_and_rework_are_read_from_state(self):
        self.make_stage_done()
        s = S.load(self.folder)
        s["stages"][0]["approval"] = {"state": None}
        self.assertIn("- Gate decision: unavailable\n", S.metrics_entry(s, "requirements", {}))
        del s["stages"][0]["attempts"]
        self.assertIn("- Attempts: unavailable\n", S.metrics_entry(s, "requirements", {}))
        s["stages"][0]["attempts"] = None
        s["stages"][0]["started"] = 5
        s["stages"][0]["approval"] = "approved"  # hand-corrupted: not a dict
        out = S.metrics_entry(s, "requirements", {})
        for line in ("- Attempts: unavailable", "- Gate decision: unavailable", "- Started: 5"):
            self.assertIn(line + "\n", out, line)

    def test_at_cannot_forge_a_heading_and_huge_counts_are_refused(self):
        out = S.metrics_entry(S.load(self.folder), "requirements", {}, at="x\n## fake")
        self.assertIn("- Recorded: x ## fake\n", out)
        self.assertNotIn("\n## fake", out)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "9" * 16)[0], 1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "0" * 15 + "7")[0], 1)
        self.assertEqual(self.run_cli("metrics", "feature-099", "--stage", "requirements", "--tokens-in", "9" * 15)[0], 0)

    def test_elapsed_needs_a_valid_span(self):
        self.assertEqual(S._elapsed(T1, T0), "unavailable")  # ends before it starts
        self.assertEqual(S._elapsed("garbage", T0), "unavailable")
        self.assertEqual(S._elapsed(T0, "2026-12-09T10:00:42+00:00"), "0h 0m 42s")


class Writer(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def state(self, *a):
        return cli("state", *a, "--root", str(self.root), "--at", T1)

    def folder(self, wid="feature-099"):
        return self.root / "sdlc-docs" / "state" / "workflows" / wid

    def test_init_dry_run_writes_nothing(self):
        code, out = self.state("init", "feature", "99", "--slug", "demo", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["id"], "feature-099")
        self.assertFalse(self.folder().exists())

    def test_init_check_and_refuse_second_init(self):
        self.assertEqual(self.state("init", "feature", "99", "--slug", "demo")[0], 0)
        self.assertTrue((self.folder() / "state.json").is_file())
        self.assertTrue((self.folder() / "state.md").is_file())
        self.assertEqual(self.state("check", "feature-099")[0], 0)
        self.assertEqual(self.state("init", "feature", "99", "--slug", "demo")[0], 1)

    def test_init_without_number_prints_usage(self):
        code, out = self.state("init", "feature", "--slug", "demo")
        self.assertEqual(code, 1)
        self.assertIn("usage: state init <type> <number>", out)
        self.assertNotIn("index out of range", out)
        self.assertEqual(self.state("init", "feature", "abc", "--slug", "demo")[0], 1)
        self.assertEqual(self.state("init", "--slug", "demo")[0], 1)

    def test_init_refuses_other_types_and_bad_slug(self):
        self.assertEqual(self.state("init", "tech-debt", "1", "--slug", "demo")[0], 1)
        self.assertEqual(self.state("init", "feature", "98", "--slug", "Bad")[0], 1)

    def test_init_migration_creates_state_flow3(self):
        self.assertEqual(self.state("init", "migration", "1", "--slug", "java-21")[0], 0)
        self.assertEqual(self.state("check", "migration-001")[0], 0)
        s = json.loads((self.folder("migration-001") / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(s["id"], "migration-001")
        self.assertEqual([x["id"] for x in s["stages"]], [d["id"] for d in S.definition(KIT, "migration")])
        self.assertEqual(self.state("stage-start", "migration-001")[0], 0)
        self.assertEqual(self.state("check", "migration-001")[0], 0)

    def test_migration_definition_is_active_with_guides_flow3(self):
        w = aisdlc.read_yaml(KIT / "workflows" / "migration.yaml")
        self.assertEqual((w["status"], w["version"]), ("active", "0.3.1"))
        ids = [s["id"] for s in w["stages"]]
        self.assertEqual(ids, ["assessment", "poc", "transformation", "validation", "commit", "push-review", "pull-request", "cutover"])
        by = {s["id"]: s for s in w["stages"]}
        self.assertEqual(by["transformation"]["findings"], ["transformation-notes.md"])  # F5-22: the card reads its review rows
        for s in w["stages"]:
            self.assertTrue(s.get("phase"), s["id"])
            for g in s["guides"]:
                self.assertTrue((KIT / "stages" / g).is_file(), g)
                if g.startswith("migration/"):
                    self.assertIn(g, aisdlc.STAGE_REQUIRED)
        for rel in ("migration/targets/java-21.md", "migration/targets/spring-boot-4.md", "migration/targets/react.md"):
            self.assertIn(rel, aisdlc.STAGE_REQUIRED)
        for v in ("0.3.0", "0.3.1"):
            self.assertTrue((KIT / "workflows" / "history" / f"migration-{v}.yaml").is_file(), v)

    def test_cli_flow_and_resume(self):
        self.state("init", "feature", "99", "--slug", "demo")
        self.assertEqual(self.state("stage-start", "feature-099")[0], 0)
        self.assertEqual(self.state("checkpoint", "feature-099", "--step", "draft 2", "--commit", "abc")[0], 0)
        code, out = self.state("resume", "feature-099")
        self.assertIn("draft 2", out)
        self.assertEqual(self.state("approve", "feature-099", "--by", "O")[0], 1)  # not awaiting approval
        self.assertEqual(self.state("check", "feature-099")[0], 0)
        self.assertIn("in_progress", (self.folder() / "state.md").read_text())

    def test_interrupted_write_keeps_old_file(self):
        self.state("init", "feature", "99", "--slug", "demo")
        before = (self.folder() / "state.json").read_text()
        with mock.patch("os.replace", side_effect=OSError("killed")):
            code, _ = self.state("stage-start", "feature-099")
        self.assertEqual(code, 1)
        self.assertEqual((self.folder() / "state.json").read_text(), before)
        self.assertFalse((self.folder() / "state.json.lock").exists())
        self.assertEqual(self.state("check", "feature-099")[0], 0)

    def test_second_writer_fails_on_lock(self):
        self.state("init", "feature", "99", "--slug", "demo")
        with S.Lock(self.folder()):
            code, out = self.state("stage-start", "feature-099")
        self.assertEqual(code, 1)
        self.assertIn("held by another writer", out)

    def test_stale_lock_is_taken_over(self):
        self.state("init", "feature", "99", "--slug", "demo")
        (self.folder() / "state.json.lock").write_text(f"{os.getpid()} 1")  # live pid but very old
        self.assertEqual(self.state("stage-start", "feature-099")[0], 0)

    def test_dead_pid_lock_is_taken_over(self):
        self.state("init", "feature", "99", "--slug", "demo")
        (self.folder() / "state.json.lock").write_text("999999 " + str(int(__import__("time").time())))
        self.assertEqual(self.state("stage-start", "feature-099")[0], 0)

    def test_hand_edit_is_found_by_check(self):
        self.state("init", "feature", "99", "--slug", "demo")
        p = self.folder() / "state.json"
        s = json.loads(p.read_text())
        s["stages"][3]["status"] = "done"
        p.write_text(json.dumps(s))
        self.assertEqual(self.state("check", "feature-099")[0], 1)

    def test_schema_file_matches_validator(self):
        on_disk = (KIT / "schemas" / "state.schema.json").read_text(encoding="utf-8")
        self.assertEqual(on_disk, S.schema_doc())
        doc = json.loads(on_disk)
        self.assertEqual(set(doc["properties"]), set(S.TOP_REQUIRED) | set(S.TOP_OPTIONAL))


class Consistency(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.folder = self.root / "feature-001"
        self.folder.mkdir()
        self.adr = self.root / "adr"
        self.adr.mkdir()
        self.s, self.defn = fresh()

    def mark_done(self, *ids):
        for st in self.s["stages"]:
            if st["id"] in ids:
                st.update(status="done", completed=T1, approval={"state": "approved", "by": "O", "at": T1}
                          if st["approval"]["state"] == "pending" else st["approval"])

    def test_requirements_needs_spec_status(self):
        (self.folder / "spec.md").write_text("| **Status** | Draft |\n")
        self.mark_done("requirements")
        self.assertTrue(any("spec.md Status" in e for e in S.consistency(self.s, self.folder)))
        (self.folder / "spec.md").write_text("| **Status** | Verified (T-10 evidence in section 14) |\n")
        self.assertEqual(S.consistency(self.s, self.folder), [])

    def test_pre_only_for_migrated(self):
        (self.folder / "spec.md").write_text("| **Status** | Pre-baked, already built |\n")
        self.mark_done("requirements")
        self.assertTrue(S.consistency(self.s, self.folder))
        self.s["migrated_from"] = {"paths": ["x"], "commit": "c"}
        self.assertEqual(S.consistency(self.s, self.folder), [])

    def test_plan_and_tasks(self):
        row = "| T-1 | x | FR-1 | - | dev | in | out | check | no | {} |\n"
        (self.folder / "plan.md").write_text("| **Status** | Approved |\n" + row.format("Built"))
        self.mark_done("requirements", "adr", "design-review", "plan", "build")
        (self.folder / "spec.md").write_text("| **Status** | Approved |\n")
        self.assertEqual([e for e in S.consistency(self.s, self.folder, self.adr) if "build" in e], [])
        self.mark_done("test")
        self.assertTrue(any("none is Verified" in e for e in S.consistency(self.s, self.folder, self.adr)))

    def test_stage_column_counts_tasks_against_their_own_stage_f1_9(self):
        row = "| {} | x | FR-1 | - | dev | in | out | check | no | {} | {} |\n"
        (self.folder / "spec.md").write_text("| **Status** | Approved |\n")
        plan = self.folder / "plan.md"
        head = "| **Status** | Approved |\n"
        plan.write_text(head + row.format("T-1", "Built", "build") + row.format("T-2", "Todo", "test")
                        + row.format("T-3", "Todo", ""))
        self.mark_done("requirements", "adr", "design-review", "plan", "build")
        errs = [e for e in S.consistency(self.s, self.folder, self.adr) if "task" in e]
        self.assertEqual(errs, ["build is done but a plan task is not Built or Verified: T-3"])  # empty Stage = build
        plan.write_text(head + row.format("T-1", "Built", "build") + row.format("T-2", "Todo", "test"))
        self.assertEqual([e for e in S.consistency(self.s, self.folder, self.adr) if "task" in e], [])
        self.mark_done("test")
        errs = [e for e in S.consistency(self.s, self.folder, self.adr) if "task" in e]
        self.assertIn("test is done but a plan task is not Built or Verified: T-2", errs)
        self.assertIn("test is done but no plan task of a done stage is Verified", errs)
        plan.write_text(head + row.format("T-1", "Built", "build") + row.format("T-2", "Verified", "`test`"))
        self.assertEqual([e for e in S.consistency(self.s, self.folder, self.adr) if "task" in e], [])
        plan.write_text(head + row.format("T-1", "Built", "deploy"))
        self.assertTrue(any("Stage 'deploy'" in e for e in S.consistency(self.s, self.folder, self.adr)))
        plan.write_text(head + row.format("T-1", "Verified", "Build") + row.format("T-2", "Withdrawn", "test")
                        + row.format("T-3", "Verified", "—"), encoding="utf-8")  # capitals, a withdrawn task, a dash for empty
        self.assertEqual([e for e in S.consistency(self.s, self.folder, self.adr) if "task" in e], [])

    def test_plan_without_stage_column_keeps_the_old_rule_f1_9(self):
        row = "| {} | x | FR-1 | - | dev | in | out | check | no | {} |\n"
        (self.folder / "spec.md").write_text("| **Status** | Approved |\n")
        (self.folder / "plan.md").write_text("| **Status** | Approved |\n" + row.format("T-1", "Built")
                                             + row.format("T-2", "Todo"))
        self.mark_done("requirements", "adr", "design-review", "plan", "build")
        self.assertIn("build is done but a plan task is not Built or Verified",
                      S.consistency(self.s, self.folder, self.adr))

    def test_adr_rows(self):
        self.mark_done("requirements", "adr")
        (self.folder / "spec.md").write_text("| **Status** | Approved |\n")
        self.assertTrue(any("no ADR file" in e for e in S.consistency(self.s, self.folder, self.adr)))
        (self.adr / "_index.md").write_text("## Features without ADRs\n| Feature | Reason |\n|---|---|\n| 1 | old |\n")
        self.assertEqual(S.consistency(self.s, self.folder, self.adr), [])

    def test_design_review_needs_no_proposed_adr(self):
        (self.adr / "ADR-020-x.md").write_text("---\nstatus: proposed\nfeature: 1\n---\n# x\n")
        (self.folder / "spec.md").write_text("| **Status** | Approved |\n")
        self.mark_done("requirements", "adr", "design-review")
        self.assertTrue(any("still 'proposed'" in e for e in S.consistency(self.s, self.folder, self.adr)))

    def test_bug_status_order(self):
        s, d = fresh("bug", 1)
        (self.folder / "bug.md").write_text("| **Status** | Triaged |\n")
        for st in s["stages"][:2]:
            st.update(status="done", completed=T1, approval={"state": "approved", "by": "O", "at": T1}
                      if st["approval"]["state"] == "pending" else st["approval"])
        errs = S.consistency(s, self.folder)
        self.assertEqual(len(errs), 1)
        self.assertIn("reproduce", errs[0])
        (self.folder / "bug.md").write_text("| **Status** | Fix Proposed |\n")
        self.assertEqual(S.consistency(s, self.folder), [])


class Hash(unittest.TestCase):
    def test_hash_rules(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        p = d / "ADR-1.md"
        base = "---\nstatus: proposed\ndate: 2026-01-01\ndecision-makers:\nfeature: 1\n---\n# T\n## Decision Outcome\nChosen A.\n## Design review\n| rows |\n"
        p.write_bytes(base.encode())
        h = S.adr_hash(p)
        p.write_bytes(base.replace("\n", "\r\n").encode())
        self.assertEqual(S.adr_hash(p), h, "CRLF must not matter")
        p.write_bytes(base.replace("proposed", "accepted").replace("| rows |", "| more rows |").encode())
        self.assertEqual(S.adr_hash(p), h, "status and design review rows must not matter")
        p.write_bytes(base.replace("Chosen A.", "Chosen B.").encode())
        self.assertNotEqual(S.adr_hash(p), h)
        s, _ = fresh()
        s["stages"][1]["artifacts"] = [{"path": "ADR-1.md", "sha256": h}]
        self.assertTrue(S.hash_findings(s, d))
        p.write_bytes(base.encode())
        self.assertEqual(S.hash_findings(s, d), [])


class MigratedFixtures(unittest.TestCase):
    """One fixture per D-7 row passes the validator."""

    def ok(self, s, d):
        self.assertEqual(S.validate(s, d), [])

    def test_feature_001(self):
        st = {"requirements": ("done", "migrated"), "adr": ("skipped", "not_required"),
              "design-review": ("skipped", "migrated"), "plan": ("skipped", "migrated"),
              "build": ("skipped", "not_required"), "test": ("skipped", "migrated"),
              "review": ("skipped", "migrated")}
        self.ok(*migrated("feature", 1, st))

    def test_feature_002(self):
        st = {"requirements": ("done", "migrated"), "adr": ("done", "not_required"),
              "design-review": ("skipped", "migrated"), "plan": ("done", "migrated"),
              "build": ("done", "not_required"), "test": ("done", "migrated"), "review": ("done", "migrated")}
        self.ok(*migrated("feature", 2, st))

    def test_bug_closed(self):
        st = {"triage": ("done", "migrated"), "reproduce": ("done", "not_required"),
              "fix-proposal": ("done", "migrated"), "regression-test": ("done", "not_required"),
              "implement": ("done", "not_required"), "verify": ("done", "migrated")}
        self.ok(*migrated("bug", 2, st))

    def test_bug_deferred_with_null_checkpoint(self):
        s, d = migrated("bug", 4, {"triage": ("done", "migrated")}, wf="deferred")
        self.assertEqual(s["current_stage"], "reproduce")
        self.assertIsNone(s["checkpoint"])
        self.ok(s, d)

    def test_migrated_without_source_is_rejected(self):
        s, d = migrated("bug", 4, {"triage": ("done", "migrated")}, wf="deferred")
        s["migrated_from"] = None
        self.assertTrue(S.validate(s, d))


class Workflows(unittest.TestCase):
    def copy_kit(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        shutil.copytree(KIT, d / "ai-sdlc", ignore=shutil.ignore_patterns("tools", "docs", "scripts", "node_modules", "__pycache__"))
        return d / "ai-sdlc"

    def test_real_kit_ok(self):
        self.assertEqual(cli("workflows", "--check")[0], 0)

    def test_stage_without_phase(self):
        kit = self.copy_kit()
        f = kit / "workflows" / "bug.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace("    phase: validation\n", ""), encoding="utf-8")
        code, out = cli("--kit", str(kit), "workflows", "--check")
        self.assertEqual(code, 1)
        self.assertIn("phase missing", out)

    def test_output_without_kind(self):
        kit = self.copy_kit()
        f = kit / "workflows" / "bug.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace("        kind: file\n        file: bug.md\n", "        file: bug.md\n"),
                     encoding="utf-8")
        code, out = cli("--kit", str(kit), "workflows", "--check")
        self.assertEqual(code, 1)
        self.assertIn("kind must be one of", out)

    def test_stage_list_change_without_version_bump(self):
        kit = self.copy_kit()
        f = kit / "workflows" / "bug.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace("id: verify\n    phase: validation", "id: verify\n    phase: review"),
                     encoding="utf-8")
        code, out = cli("--kit", str(kit), "workflows", "--check")
        self.assertEqual(code, 1)
        self.assertIn("bump the version", out)

    def test_unrecorded_version(self):
        kit = self.copy_kit()
        (kit / "workflows" / "history" / "bug-0.3.0.yaml").unlink()
        code, out = cli("--kit", str(kit), "workflows", "--check")
        self.assertEqual(code, 1)
        self.assertIn("workflows --record", out)
        self.assertEqual(cli("--kit", str(kit), "workflows", "--record")[0], 0)
        self.assertEqual(cli("--kit", str(kit), "workflows", "--check")[0], 0)

    def test_old_version_state_validates_against_history(self):
        s, defn = S.new_state(KIT, "bug", 1, "old", at=T0)
        old = S.definition(KIT, "bug", "0.1.0")
        self.assertEqual([d["id"] for d in old], ["triage", "reproduce", "fix", "verify"])
        self.assertNotEqual([d["id"] for d in old], [d["id"] for d in defn])


class StepB(unittest.TestCase):
    """Fix loop 1 step B: F1-13 (no `artifacts` written), time metric (`first_started`), F1-12 (skip note)."""
    def setUp(self):
        self.s, self.defn = fresh()
    def stage(self, s, sid):
        return next(x for x in s["stages"] if x["id"] == sid)
    def test_init_writes_no_artifacts_and_validates_f1_13(self):
        self.assertTrue(all("artifacts" not in x for x in self.s["stages"]))
        self.assertEqual(S.validate(self.s, self.defn, "feature-001"), [])
    def test_artifacts_in_an_older_file_are_still_accepted_f1_13(self):
        self.s["stages"][0]["artifacts"] = []
        self.assertEqual(S.validate(self.s, self.defn, "feature-001"), [])
    def test_first_started_is_kept_and_started_follows_the_last_attempt(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T0)
        s = S.apply(s, self.defn, "stage-done", at=T0)
        s = S.apply(s, self.defn, "approve", at=T0, by="Owner")
        st = self.stage(s, "requirements")
        self.assertEqual((st["first_started"], st["started"]), (T0, T0))
        s = S.apply(s, self.defn, "rework", at=T1, to="requirements")
        st = self.stage(s, "requirements")
        self.assertEqual((st["first_started"], st["started"], st["attempts"]), (T0, T1, 2))
        self.assertEqual(S.validate(s, self.defn, "feature-001"), [])
    def test_reset_stage_keeps_first_started_and_restarts_started(self):
        s = run_all(self.s, self.defn)
        first = self.stage(s, "build")["first_started"]
        s = S.apply(s, self.defn, "rework", at="2026-12-09T12:00:00Z", to="requirements")
        b = self.stage(s, "build")
        self.assertEqual((b["first_started"], b["started"]), (first, None))
    def test_old_state_without_first_started_falls_back_to_started(self):
        s = run_all(self.s, self.defn)
        for x in s["stages"]:
            x.pop("first_started", None)
        text = S.metrics_entry(s, "build", {}, at=T1)
        self.assertIn(f"- First started: {T1}\n", text)
        s = S.apply(s, self.defn, "rework", at="2026-12-09T12:00:00Z", to="build")
        b = self.stage(s, "build")
        self.assertEqual((b["first_started"], b["started"]), (T1, "2026-12-09T12:00:00Z"))
    def test_rework_of_a_stage_without_any_start_writes_no_first_started_key(self):
        s = run_all(self.s, self.defn)
        for x in s["stages"]:
            x.pop("first_started", None)
            x["started"] = None
        s = S.apply(s, self.defn, "rework", at=T1, to="build")
        self.assertNotIn("first_started", self.stage(s, "build"))
    def test_spec_change_restarts_the_requirements_clock_and_keeps_first_started(self):
        s = self.s
        while s["current_stage"] != "build":  # spec-change is for an open workflow: stop before build
            s = S.apply(s, self.defn, "stage-start", at=T1)
            s = S.apply(s, self.defn, "stage-done", at=T1)
            if self.stage(s, s["current_stage"])["status"] == "awaiting_approval":
                s = S.apply(s, self.defn, "approve", at=T1, by="Owner")
        first = self.stage(s, "requirements")["first_started"]
        s = S.apply(s, self.defn, "spec-change", at="2026-12-09T13:00:00Z",
                    spec={"version": "2", "reason": "x", "requested_by": "Owner"})
        r = self.stage(s, "requirements")
        self.assertEqual((r["first_started"], r["started"]), (first, "2026-12-09T13:00:00Z"))
    def test_short_note_is_still_accepted_on_a_non_conditional_stage_f1_12(self):
        s = S.apply(self.s, self.defn, "skip", at=T1, stage="build", note="n", by="Owner")
        self.assertEqual(self.stage(s, "build")["status"], "skipped")
    def test_metrics_print_both_elapsed_times(self):
        s = S.apply(self.s, self.defn, "stage-start", at=T0)
        s = S.apply(s, self.defn, "stage-done", at=T0)
        s = S.apply(s, self.defn, "approve", at=T0, by="Owner")
        s = S.apply(s, self.defn, "rework", at=T1, to="requirements")
        s = S.apply(s, self.defn, "stage-done", at="2026-12-09T11:20:00Z")
        s = S.apply(s, self.defn, "approve", at="2026-12-09T11:30:00Z", by="Owner")
        text = S.metrics_entry(s, "requirements", {}, at=T1)
        for line in (f"- First started: {T0}", "- Elapsed (last attempt): 0h 30m 0s", "- Elapsed (since first start): 1h 30m 0s"):
            self.assertIn(line + "\n", text, line)
    def test_skip_note_of_a_conditional_stage_must_be_long_enough_f1_12(self):
        with self.assertRaises(S.StateError) as cm:
            S.apply(self.s, self.defn, "skip", at=T1, stage="user-stories", note="not needed")
        self.assertIn("Criteria:", str(cm.exception))
        crit = next(d["criteria"] for d in self.defn if d["id"] == "user-stories")
        self.assertTrue(crit)
        self.assertIn(crit, str(cm.exception))
        ok = S.apply(self.s, self.defn, "skip", at=T1, stage="user-stories", note="Skip IF: infrastructure change, no user impact")
        self.assertEqual(self.stage(ok, "user-stories")["status"], "skipped")
if __name__ == "__main__":
    unittest.main()
