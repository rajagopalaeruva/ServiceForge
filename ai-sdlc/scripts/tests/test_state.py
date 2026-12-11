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
        text = wf.read_text(encoding="utf-8").replace("version: 0.4.0", "version: 0.5.0")
        text += ("  - id: release\n    phase: review\n    maker: orchestrator-agent\n    checker: null\n"
                 "    gate: x\n    approval: true\n    outputs:\n      - id: notes\n        kind: product\n")
        wf.write_text(text, encoding="utf-8")
        s2, defn = S.migrate_workflow(s, kit, T1)
        self.assertEqual(s2["workflow"]["version"], "0.5.0")
        self.assertEqual(s2["stages"][-1]["id"], "release")
        self.assertEqual(S.validate(s2, defn), [])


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
        self.assertEqual((s2["schema_version"], s2["workflow"]["version"]), (2, "0.4.0"))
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
        for v in (0, 3, True, "2"):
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

    def test_init_refuses_other_types_and_bad_slug(self):
        self.assertEqual(self.state("init", "migration", "1", "--slug", "demo")[0], 1)
        self.assertEqual(self.state("init", "feature", "98", "--slug", "Bad")[0], 1)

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


if __name__ == "__main__":
    unittest.main()
