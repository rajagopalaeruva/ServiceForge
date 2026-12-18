"""Tests for scripts/pipeline_tools. Standard library only (unittest).

Run from the repo root:  py -m unittest discover -s ai-sdlc/scripts/tests -v
Every test builds its own throw-away repo layout in a temp folder; none reads the real pipeline files.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools import adr_guard, common, gates, plan, push, status, traceability  # noqa: E402


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def spec_text(status_word="Approved", must_status="Approved", extra=""):
    return (
        f"| **Status** | {status_word} |\n\n"
        f"| FR-1 | First | Must | {must_status} |\n"
        "| FR-2 | Second | Must | Approved |\n"
        "| FR-3 | Third | Should | Proposed |\n"
        "| AC-1 | one | Must |\n"
        "| AC-2 | two | Should |\n"
        "| EC-1 | edge |\n" + extra
    )


def task(tid, covers="FR-1", deps="", owner="Dev", done="tests pass", st="Todo"):
    return f"| {tid} | title | {covers} | {deps} | {owner} | x | y | {done} | z | {st} |\n"


def plan_text(status_word="Approved", rows=""):
    return f"| **Status** | {status_word} |\n\n" + rows


def adr_text(status_word="accepted", feature="1"):
    return f"---\nstatus: {status_word}   # note\nfeature: {feature}\n---\n\n# ADR\n"


class Repo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def spec(self, text=None, n=1):
        write(self.root / "pipeline" / "features" / f"feature-{n}-demo.md", text or spec_text())

    def plan(self, text, n=1):
        write(self.root / "pipeline" / "plans" / f"feature-{n}-plan.md", text)

    def adr(self, name, text):
        write(self.root / "pipeline" / "decisions" / "adr" / name, text)

    def index(self, text):
        write(self.root / "pipeline" / "decisions" / "adr" / "_index.md", text)


class GateTests(Repo):
    def test_missing_spec_fails(self):
        r = gates.check_gate("Architect", 1, self.root)
        self.assertFalse(r["passed"])

    def test_architect_passes_on_approved(self):
        self.spec()
        self.assertTrue(gates.check_gate("Architect", 1, self.root)["passed"])

    def test_pre_baked_spec_is_not_a_build_target(self):
        self.spec(spec_text("Pre"))
        r = gates.check_gate("Architect", 1, self.root)
        self.assertFalse(r["passed"])
        self.assertIn("pre-baked", r["failures"][0])

    def test_developer_passes_with_everything_in_place(self):
        self.spec()
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.plan(plan_text("Approved"))
        r = gates.check_gate("Developer", 1, self.root)
        self.assertTrue(r["passed"], r["failures"])

    def test_tester_passes_on_implemented_spec_and_done_plan(self):
        self.spec(spec_text("Implemented"))
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.plan(plan_text("Done"))
        self.assertTrue(gates.check_gate("Tester", 1, self.root)["passed"])

    def test_proposed_must_requirement_fails_planner(self):
        self.spec(spec_text(must_status="Proposed"))
        self.index("| 1 | none needed |\n")
        r = gates.check_gate("Planner", 1, self.root)
        self.assertFalse(r["passed"])
        self.assertIn("Proposed", r["failures"][0])

    def test_proposed_adr_fails_and_rejected_is_ignored(self):
        self.spec()
        self.adr("ADR-001-a.md", adr_text("proposed"))
        self.adr("ADR-002-b.md", adr_text("rejected"))
        self.plan(plan_text("Approved"))
        r = gates.check_gate("Developer", 1, self.root)
        self.assertFalse(r["passed"])
        self.assertEqual(len(r["failures"]), 1)
        self.assertIn("ADR-001-a.md", r["failures"][0])

    def test_no_adr_needs_index_row(self):
        self.spec()
        self.plan(plan_text("Approved"))
        self.assertFalse(gates.check_gate("Developer", 1, self.root)["passed"])
        self.index("| Feature | Reason |\n| 1 | built earlier |\n")
        self.assertTrue(gates.check_gate("Developer", 1, self.root)["passed"])

    def test_developer_needs_approved_plan(self):
        self.spec()
        self.index("| 1 | none |\n")
        self.plan(plan_text("Draft"))
        self.assertFalse(gates.check_gate("Developer", 1, self.root)["passed"])

    def test_unknown_role_raises(self):
        with self.assertRaises(ValueError):
            gates.check_gate("Nobody", 1, self.root)


class PlanTests(Repo):
    def setUp(self):
        super().setUp()
        self.spec()

    def good_rows(self):
        return task("T-1", "FR-1, ADR-1") + task("T-2", "FR-2", "T-1")

    def test_good_plan_passes(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.plan(plan_text(rows=self.good_rows()))
        r = plan.check_plan(1, self.root)
        self.assertTrue(r["passed"], r["problems"])
        self.assertEqual((r["tasks"], r["must_frs"], r["adrs"]), (2, 2, 1))

    def test_missing_plan_fails(self):
        self.assertFalse(plan.check_plan(1, self.root)["passed"])

    def test_uncovered_must_and_adr_reported(self):
        self.adr("ADR-007-x.md", adr_text("accepted"))
        self.plan(plan_text(rows=task("T-1", "FR-1")))
        problems = plan.check_plan(1, self.root)["problems"]
        self.assertTrue(any("FR-2" in p for p in problems))
        self.assertTrue(any("ADR-007 is not covered" in p for p in problems))

    def test_range_covers_every_number(self):
        self.plan(plan_text(rows=task("T-1", "FR-1 to FR-2")))
        self.assertTrue(plan.check_plan(1, self.root)["passed"])

    def test_nfr_does_not_cover_fr(self):
        self.plan(plan_text(rows=task("T-1", "NFR-1, NFR-2")))
        self.assertFalse(plan.check_plan(1, self.root)["passed"])

    def test_owner_done_and_dependency_problems(self):
        rows = (task("T-1", "FR-1, FR-2", owner=" ") + task("T-2", done=" ")
                + task("T-3", deps="T-3, T-99"))
        self.plan(plan_text(rows=rows))
        problems = plan.check_plan(1, self.root)["problems"]
        for expected in ("T-1: no owner", "T-2: no done check", "T-3: depends on itself",
                         "T-3: depends on unknown task T-99"):
            self.assertIn(expected, problems)

    def test_cycle_detected(self):
        rows = task("T-1", "FR-1", "T-2") + task("T-2", "FR-2", "T-1")
        self.plan(plan_text(rows=rows))
        self.assertTrue(any("dependency cycle" in p for p in plan.check_plan(1, self.root)["problems"]))

    def test_withdrawn_task_is_ignored_and_does_not_cover(self):
        rows = task("T-1", "FR-1") + task("T-2", "FR-2", st="Withdrawn")
        self.plan(plan_text(rows=rows))
        r = plan.check_plan(1, self.root)
        self.assertEqual(r["tasks"], 1)
        self.assertTrue(any("FR-2" in p for p in r["problems"]))

    def test_short_row_reported(self):
        self.plan(plan_text(rows="| T-1 | a | FR-1 |\n"))
        problems = plan.check_plan(1, self.root)["problems"]
        self.assertTrue(any("row has 3 columns" in p for p in problems))


class StatusTests(Repo):
    def test_missing_spec_exit_2(self):
        r, code = status.build_status(5, self.root)
        self.assertEqual(code, 2)

    def test_status_names_the_root_it_found(self):  # WF-5
        r, _ = status.build_status(5, self.root)  # no spec: the error path
        self.assertEqual(r["root"], str(self.root))
        self.assertIn(f"Repo root     : {self.root}", status.format_text(r))
        self.spec(spec_text("Draft"))
        r, _ = status.build_status(1, self.root)
        self.assertEqual(r["root"], str(self.root))
        self.assertIn(f"Repo root     : {self.root}", status.format_text(r))

    def test_phase_follows_spec_status(self):
        expected = {"Draft": "1 Requirements", "In Review": "1 Requirements (review)",
                    "Verified": "7 Review and merge"}
        for st, phase in expected.items():
            self.spec(spec_text(st))
            r, code = status.build_status(1, self.root)
            self.assertEqual((r["phase"], code), (phase, 0), st)

    def test_unrecognised_status_exit_2(self):
        self.spec(spec_text("Weird"))
        self.assertEqual(status.build_status(1, self.root)[1], 2)

    def test_approved_without_adrs_is_phase_2_with_gate(self):
        self.spec()
        r, _ = status.build_status(1, self.root)
        self.assertEqual(r["phase"], "2 ADR")
        self.assertEqual(r["gate"]["role"], "Architect")
        self.assertTrue(r["gate"]["passed"])

    def test_proposed_adr_is_phase_3_naming_the_adr(self):
        self.spec()
        self.adr("ADR-004-x.md", adr_text("proposed"))
        r, _ = status.build_status(1, self.root)
        self.assertTrue(r["phase"].startswith("3"))
        self.assertIn("ADR-004", r["waiting_on"])

    def test_adr_for_other_feature_or_all_is_ignored(self):
        self.spec()
        self.adr("ADR-000-x.md", adr_text("proposed", feature="all"))
        self.assertEqual(status.build_status(1, self.root)[0]["phase"], "2 ADR")

    def test_plan_phases(self):
        self.spec()
        self.index("| 1 | none |\n")
        cases = {"Draft": "4 Work plan", "In Review": "4 Work plan (review)", "Approved": "5 Build (plan Approved)"}
        for plan_status, phase in cases.items():
            self.plan(plan_text(plan_status))
            self.assertEqual(status.build_status(1, self.root)[0]["phase"], phase)
        write(self.root / "pipeline" / "plans" / "feature-1-plan.md", "")
        (self.root / "pipeline" / "plans" / "feature-1-plan.md").unlink()
        self.assertEqual(status.build_status(1, self.root)[0]["phase"], "4 Work plan")

    def test_task_summary_ready_and_in_progress(self):
        self.spec()
        self.index("| 1 | none |\n")
        rows = (task("T-1", st="Built") + task("T-2", deps="T-1", st="Todo")
                + task("T-3", deps="T-2", st="Todo") + task("T-4", st="Doing"))
        self.plan(plan_text("Approved", rows))
        t = status.build_status(1, self.root)[0]["tasks"]
        self.assertEqual(t["total"], 4)
        self.assertEqual(t["ready"], ["T-2"])
        self.assertEqual(t["in_progress"], ["T-4"])
        self.assertEqual(t["by_status"], {"Built": 1, "Doing": 1, "Todo": 2})

    def _state(self, text):
        write(self.root / "pipeline" / "features" / "state.json", text)

    def test_f2_14_phase_comes_from_state_json(self):
        self.spec()
        self.index("| 1 | none |\n")
        self.plan(plan_text("Approved", task("T-1", st="Built")))
        stages = [{"id": "build", "phase": "development", "status": "done"},
                  {"id": "test", "phase": "testing", "status": "in_progress"},
                  {"id": "review", "phase": "review", "status": "awaiting_approval"}]
        self._state(json.dumps({"status": "in_progress", "current_stage": "test", "stages": stages}))
        r = status.build_status(1, self.root)[0]
        self.assertEqual(r["phase"], "test (in_progress; phase testing; from state.json)")
        self.assertEqual(r["owner"], "Tester agent")
        self.assertEqual(r["waiting_on"], "nobody")
        self.assertEqual(r["tasks"]["total"], 1)
        self._state(json.dumps({"status": "in_progress", "current_stage": "review", "stages": stages}))
        r = status.build_status(1, self.root)[0]
        self.assertEqual((r["owner"], r["waiting_on"]), ("Code review agent", "HUMAN: approve review"))
        self._state(json.dumps({"status": "done", "current_stage": None, "stages": stages}))
        self.assertEqual(status.build_status(1, self.root)[0]["phase"], "complete (workflow done)")

    def test_f2_14_failed_and_blocked_stages_and_workflows_wait_on_the_human(self):
        self.spec()
        self.index("| 1 | none |\n")
        self.plan(plan_text("Approved", task("T-1")))
        for st, want in (("failed", "HUMAN: decide on failed test"), ("blocked", "HUMAN: unblock test")):
            stages = [{"id": "test", "phase": "testing", "status": st}]
            self._state(json.dumps({"status": "in_progress", "current_stage": "test", "stages": stages}))
            self.assertEqual(status.build_status(1, self.root)[0]["waiting_on"], want)
        stages = [{"id": "test", "phase": "testing", "status": "in_progress"}]
        for wf, waiting in (("blocked", "HUMAN: unblock"), ("abandoned", "nobody"), ("deferred", "nobody")):
            self._state(json.dumps({"status": wf, "current_stage": "test", "stages": stages}))
            r = status.build_status(1, self.root)[0]
            self.assertEqual((r["phase"], r["waiting_on"]), (f"workflow {wf} (from state.json)", waiting))
    def test_f2_14_unreadable_or_unknown_state_falls_back(self):
        self.spec()
        self.index("| 1 | none |\n")
        self.plan(plan_text("Approved", task("T-1")))
        for text in ("{not json", "[]", json.dumps({"current_stage": "nope", "stages": []})):
            self._state(text)
            self.assertTrue(status.build_status(1, self.root)[0]["phase"].startswith("5 Build"), text)

    def test_text_output_shape(self):
        self.spec(spec_text("Draft"))
        text = status.format_text(status.build_status(1, self.root)[0])
        self.assertTrue(text.startswith("Feature 1 : demo\nSpec status   : Draft\n"))


class TraceabilityTests(Repo):
    def write_java_test(self, text):
        write(self.root / "backend" / "src" / "test" / "FooTest.java", text)

    def test_legacy_spec_is_skipped(self):
        self.spec("| **Status** | Approved |\n")
        r = traceability.check_traceability(1, root=self.root)
        self.assertTrue(r["skipped"] and r["passed"])

    def test_missing_required_fails(self):
        self.spec()
        r = traceability.check_traceability(1, root=self.root)
        self.assertFalse(r["passed"])
        self.assertEqual(r["missing_required"], ["AC-1", "EC-1"])
        self.assertEqual(r["missing_optional"], ["AC-2 (Should)"])

    def test_tagged_tests_cover_and_optional_only_warns(self):
        self.spec()
        self.write_java_test("void F1_AC_1_ok() {} void F1-EC-1_ok() {}")
        r = traceability.check_traceability(1, root=self.root)
        self.assertTrue(r["passed"])
        self.assertEqual(r["covered"], 2)
        self.assertFalse(traceability.check_traceability(1, strict=True, root=self.root)["passed"])

    def test_number_boundary_and_feature_prefix(self):
        self.spec()
        self.write_java_test("void F1_AC_10_other() {} void F2_AC_1_other_feature() {} void BUG003_AC1() {}")
        self.assertIn("AC-1", traceability.check_traceability(1, root=self.root)["missing_required"])

    def test_waiver_only_hides_listed_ids(self):
        self.spec()
        r = traceability.check_traceability(1, waive=["AC-1,AC-2"], root=self.root)
        self.assertEqual(r["waived"], ["AC-1", "AC-2"])
        self.assertEqual(r["missing_required"], ["EC-1"])
        self.assertFalse(r["passed"])

    def test_f2_13_evidence_rows_do_not_count_twice(self):
        evidence = ("\n## 14. Test evidence\n| ID | Result | Note |\n|---|---|---|\n"
                    "| AC-1 | Pass, waived | Must |\n| AC-2 | Pass | x |\n| EC-1 | Pass | x |\n")
        self.spec(spec_text(extra=evidence))
        r = traceability.check_traceability(1, waive=["AC-1"], root=self.root)
        self.assertEqual(r["ids"], 3)
        self.assertEqual(r["waived"], ["AC-1"])
        self.assertEqual(r["missing_optional"], ["AC-2 (Should)"])  # priority from the first row, not the evidence row
        self.assertEqual(traceability.format_text(r).count("AC-1"), 1)

    def test_frontend_spec_ts_is_scanned(self):
        self.spec()
        write(self.root / "frontend" / "src" / "a.spec.ts", "it('F1_AC_1 and F1_EC_1', () => {})")
        self.assertTrue(traceability.check_traceability(1, root=self.root)["passed"])

    def project(self, paths):
        body = "tester_write_paths:\n" + "".join(f'  - "{p}"\n' for p in paths)
        write(self.root / "sdlc-docs" / "knowledge" / "development" / "project.yaml", body)

    def test_f6_5_python_tests_in_a_project_folder_are_scanned(self):
        self.spec()
        self.project(["src", "tests"])
        write(self.root / "tests" / "test_sla.py", "def test_x(self): 'F1_AC_1 F1_EC_1'")
        r = traceability.check_traceability(1, root=self.root)
        self.assertTrue(r["passed"], r)
        self.assertEqual(r["test_files"], 1)

    def test_f6_5_react_test_files_and_skipped_folders(self):
        self.spec()
        self.project(["frontend/src"])
        write(self.root / "frontend" / "src" / "a.test.tsx", "it('F1_AC_1', () => {})")
        write(self.root / "frontend" / "src" / "node_modules" / "x.test.ts", "F1_EC_1")
        r = traceability.check_traceability(1, root=self.root)
        self.assertEqual(r["missing_required"], ["EC-1"])
        self.assertEqual(r["test_files"], 1)

    def test_f6_5_a_tag_in_a_non_test_file_does_not_count(self):
        self.spec()
        self.project(["src"])
        write(self.root / "src" / "sla_due.py", "# F1_AC_1 F1_EC_1")
        self.assertFalse(traceability.check_traceability(1, root=self.root)["passed"])

    def test_f6_5_bad_or_unsafe_project_paths_fall_back_to_the_defaults(self):
        self.spec()
        self.project(["../outside", "/abs", "C:/x"])
        write(self.root / "backend" / "src" / "test" / "FooTest.java", "F1_AC_1 F1_EC_1")
        r = traceability.check_traceability(1, root=self.root)
        self.assertTrue(r["passed"])
        self.assertEqual(r["test_files"], 1)


class GuardTests(Repo):
    def hook(self, path):
        return json.dumps({"tool_input": {"file_path": path}})

    def test_accepted_adr_asks(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        out = adr_guard.guard(self.hook("C:\\repo\\pipeline\\decisions\\adr\\ADR-001-x.md"), self.root)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "ask")
        out = adr_guard.guard(self.hook("pipeline/decisions/adr/ADR-001-x.md"), self.root)
        self.assertIsNotNone(out)

    def test_adr_path_in_written_content_does_not_ask(self):
        # GD-1 (wave 9): a file that only names an accepted ADR by path is not an edit of that ADR.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        mention = "see pipeline/decisions/adr/ADR-001-x.md and C:\\repo\\pipeline\\decisions\\adr\\ADR-001-x.md"
        for tool_input in ({"path": "notes.md", "file_text": mention},
                           {"path": "notes.md", "command": "str_replace", "old_str": "a", "new_str": mention},
                           {"file_path": "notes.md", "content": mention}):
            with self.subTest(tool_input):
                self.assertIsNone(adr_guard.guard(json.dumps({"tool_name": "fs_write", "tool_input": tool_input}), self.root))

    def test_target_path_still_asks_with_other_fields_present(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        raw = json.dumps({"tool_name": "fs_write", "tool_input": {
            "command": "str_replace", "path": "pipeline/decisions/adr/ADR-001-x.md", "new_str": "text"}})
        self.assertIsNotNone(adr_guard.guard(raw, self.root))

    def test_json_without_a_path_field_falls_back_to_the_whole_text(self):
        # An unknown tool that names its target under another key still fails safe.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        raw = json.dumps({"tool_name": "other_tool", "tool_input": {"uri": "pipeline/decisions/adr/ADR-001-x.md"}})
        self.assertIsNotNone(adr_guard.guard(raw, self.root))
        raw = json.dumps({"tool_name": "other_tool", "tool_input": {"uri": "notes.md"}})
        self.assertIsNone(adr_guard.guard(raw, self.root))

    def test_copilot_argument_string_is_read(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        args = json.dumps({"path": "pipeline/decisions/adr/ADR-001-x.md"})
        self.assertIsNotNone(adr_guard.guard(json.dumps({"toolName": "edit", "toolArgs": args}), self.root))
        args = json.dumps({"path": "notes.md", "new_str": "pipeline/decisions/adr/ADR-001-x.md"})
        self.assertIsNone(adr_guard.guard(json.dumps({"toolName": "edit", "toolArgs": args}), self.root))

    ADR = "pipeline/decisions/adr/ADR-001-x.md"

    def asks(self, payload):
        raw = payload if isinstance(payload, str) else json.dumps(payload)
        return adr_guard.guard(raw, self.root) is not None

    def test_unknown_target_keys_ask_even_next_to_a_decoy_path(self):
        # Review finding 1: a known path key must not hide a second key that names an accepted ADR.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        for key in ("source", "src", "from", "old_path", "oldPath", "uri", "target_file", "notebook_path"):
            with self.subTest(key):
                self.assertTrue(self.asks({"tool_input": {"destination": "notes.md", key: self.ADR}}))

    def test_nested_and_listed_targets_ask(self):
        # Review finding 2: dicts and lists of dicts under a path key are not dropped.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        for tool_input in ({"files": [{"path": self.ADR}]}, {"path": {"uri": self.ADR}},
                           {"paths": [["notes.md", self.ADR]]}, {"paths": ["notes.md", self.ADR]},
                           {"path": "C:\\repo\\pipeline\\decisions\\adr\\ADR-001-x.md"},
                           {"path": "PIPELINE/DECISIONS/ADR/adr-001-x.md"},
                           {"path": "pipeline/decisions/adr/../adr/ADR-001-x.md"},
                           {"path": "./pipeline/decisions/adr/./ADR-001-x.md"}):
            with self.subTest(tool_input):
                self.assertTrue(self.asks({"tool_name": "fs_write", "tool_input": tool_input}))

    def test_delete_file_and_fs_append_ask(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        for name in ("delete_file", "fs_append", "str_replace"):
            with self.subTest(name):
                self.assertTrue(self.asks({"tool_name": name, "tool_input": {"path": self.ADR}}))

    def test_content_fields_are_not_searched_anywhere(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        for key in ("content", "file_text", "text", "new_str", "old_str", "new_string", "old_string", "body"):
            with self.subTest(key):
                self.assertFalse(self.asks({"tool_input": {"path": "notes.md", key: "see " + self.ADR}}))
        self.assertFalse(self.asks({"tool_input": {"files": [{"path": "notes.md", "content": self.ADR}]}}))

    def test_patch_header_asks_but_patch_body_does_not(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        head = "*** Begin Patch\n*** Update File: " + self.ADR + "\n@@\n-a\n+b\n*** End Patch"
        body = "*** Begin Patch\n*** Update File: notes.md\n@@\n-a\n+see " + self.ADR + "\n*** End Patch"
        self.assertTrue(self.asks({"toolName": "apply_patch", "toolArgs": json.dumps({"patch": head})}))
        self.assertFalse(self.asks({"toolName": "apply_patch", "toolArgs": json.dumps({"patch": body})}))
        diff = "--- a/" + self.ADR + "\n+++ b/" + self.ADR + "\n@@\n-a\n+b\n"
        self.assertTrue(self.asks({"tool_input": {"diff": diff}}))

    def test_bad_arguments_string_is_searched_as_text(self):
        # Review finding 6: an argument string that is not valid JSON must still be searched.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.assertTrue(self.asks({"toolName": "edit", "toolArgs": '{"path": "' + self.ADR + '", oops'}))
        self.assertFalse(self.asks({"toolName": "edit", "toolArgs": '{"path": "notes.md", oops'}))

    def test_deep_nesting_falls_back_to_the_whole_text(self):
        # Review finding 4: beyond the depth limit the whole text is searched, not dropped.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        deep = {"path": self.ADR}
        for _ in range(40):
            deep = {"x": deep}
        self.assertTrue(self.asks(deep))
        deep = {"path": "notes.md"}
        for _ in range(40):
            deep = {"x": deep}
        self.assertFalse(self.asks(deep))

    def test_very_deep_nesting_does_not_crash_and_still_asks(self):
        # Second review, finding 1: json.loads raises RecursionError far below the walker limit. A crash means no prompt.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        for depth in (5000, 100000):
            with self.subTest(depth):
                raw = '{"x":' * depth + '"' + self.ADR + '"' + "}" * depth
                self.assertTrue(self.asks(raw))
                args = "[" * depth + '"' + self.ADR + '"' + "]" * depth
                self.assertTrue(self.asks({"toolName": "edit", "toolArgs": args}))
                self.assertFalse(self.asks({"toolName": "edit", "toolArgs": "[" * depth + '"notes.md"' + "]" * depth}))

    def test_windows_backslash_paths_in_every_input_shape(self):
        # Second review, finding 2: a run of backslashes (JSON-escaped, or from an argument string that is not valid JSON).
        self.adr("ADR-001-x.md", adr_text("accepted"))
        win = "C:\\repo\\pipeline\\decisions\\adr\\ADR-001-x.md"
        self.assertTrue(self.asks({"toolName": "edit", "toolArgs": '{"path": "' + win.replace("\\", "\\\\") + '", oops'}))
        self.assertTrue(self.asks({"toolName": "edit", "toolArgs": '{"path": "' + win + '", oops'}))
        self.assertTrue(self.asks({"toolName": "edit", "toolArgs": json.dumps(json.dumps({"path": win}))}))
        self.assertTrue(self.asks({"tool_input": {"path": win}}))
        self.assertTrue(self.asks("not json " + win))

    def test_patch_key_variants(self):
        # Second review, findings 3 and 6: a single-line value, a rename header and a move header.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.assertTrue(self.asks({"tool_input": {"patch": [self.ADR]}}))
        self.assertTrue(self.asks({"tool_input": {"patch": self.ADR}}))
        for hdr in ("*** Move to: " + self.ADR, "rename to " + self.ADR, "rename from " + self.ADR,
                    "+++ b/" + self.ADR):
            with self.subTest(hdr):
                self.assertTrue(self.asks({"tool_input": {"patch": "*** Begin Patch\n" + hdr + "\n@@\n-a\n+b\n"}}))
        self.assertFalse(self.asks({"tool_input": {"patch_text": "*** Update File: notes.md\n+see " + self.ADR + "\n"}}))

    def test_camel_case_content_fields_are_not_searched(self):
        # Second review, finding 4: MCP-style oldText and newText.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.assertFalse(self.asks({"tool_input": {"path": "notes.md", "edits": [{"oldText": self.ADR, "newText": self.ADR}]}}))

    def test_non_json_input_is_searched_as_text(self):
        self.adr("ADR-001-x.md", adr_text("accepted"))
        self.assertTrue(self.asks("not json " + self.ADR))
        self.assertTrue(self.asks("not json C:\\\\repo\\\\pipeline\\\\decisions\\\\adr\\\\ADR-001-x.md"))
        self.assertFalse(self.asks("not json notes.md"))

    def test_copilot_format_output_asks(self):
        # Review finding 8(h): the same decision through `guard-adr --format copilot`.
        self.adr("ADR-001-x.md", adr_text("accepted"))
        out = adr_guard.guard(json.dumps({"toolName": "edit", "toolArgs": json.dumps({"path": self.ADR})}), self.root)
        self.assertIsNotNone(out)
        self.assertEqual(json.loads(common.to_copilot(0, out + "\n", "")[1])["permissionDecision"], "deny")  # Copilot ignores asks

    def test_other_cases_print_nothing(self):
        self.adr("ADR-002-p.md", adr_text("proposed"))
        for raw in ("", "   ", self.hook("README.md"), self.hook("pipeline/decisions/adr/ADR-002-p.md"),
                    self.hook("pipeline/decisions/adr/ADR-999-missing.md")):
            self.assertIsNone(adr_guard.guard(raw, self.root), raw)


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


class PushTests(Repo):
    # Fake secrets are built from pieces so this file does not trip the repo's own scanner.
    KEY = "AKIA" + "ABCDEFGH" * 2
    PWD_LINE = "db_pass" + 'word = "Sup3rS3cretValue"'
    PLACEHOLDER_LINE = "pass" + 'word = "changeme123"'

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@example.com")
        git(self.root, "config", "user.name", "t")
        write(self.root / "a.txt", "clean\n")
        git(self.root, "add", "a.txt")
        git(self.root, "commit", "-qm", "one")

    def commit(self, files):
        for name, text in files.items():
            write(self.root / name, text)
            git(self.root, "add", name)
        git(self.root, "commit", "-qm", "next")

    def scan(self, **kw):
        return push.scan_push("HEAD~1..HEAD", cwd=self.root, **kw)

    def test_clean_commit_passes(self):
        self.commit({"b.txt": "nothing here\n"})
        r = self.scan()
        self.assertTrue(r["passed"])
        self.assertEqual((r["blocks"], r["warns"]), (0, 0))

    def test_secrets_block_and_are_masked(self):
        self.commit({"b.txt": f"aws = {self.KEY}\n{self.PWD_LINE}\n", ".env": "X=1\n", ".env.example": "X=1\n"})
        r = self.scan()
        self.assertFalse(r["passed"])
        rules = {f["rule"] for f in r["findings"]}
        self.assertEqual(rules, {"AWS access key id", "Hard-coded credential", "Environment file"})
        self.assertNotIn(self.KEY, json.dumps(r))
        self.assertNotIn("Sup3rS3cretValue", json.dumps(r))
        self.assertEqual(push.exit_code(r), 1)

    def test_placeholder_is_ignored_and_inline_allow_on_a_block_rule_is_a_warn(self):
        # KADR-006: the inline marker still skips the BLOCK, but its use is one WARN, so --strict sees it.
        self.commit({"b.txt": f"{self.PLACEHOLDER_LINE}\naws = {self.KEY} # pushscan:allow\n"})
        r = self.scan()
        self.assertTrue(r["passed"])
        self.assertEqual((r["blocks"], r["warns"]), (0, 1))
        self.assertEqual(r["findings"][0]["rule"], "Inline allow used: AWS access key id")
        self.assertFalse(self.scan(strict=True)["passed"])

    def test_warn_passes_unless_strict(self):
        self.commit({"b.txt": "ip 192.168." + "1.20 and bob@" + "corp.com\n"})
        r = self.scan()
        self.assertEqual((r["blocks"], r["warns"]), (0, 2))
        self.assertTrue(r["passed"])
        self.assertFalse(self.scan(strict=True)["passed"])

    def test_generated_steering_is_allowed_other_steering_is_blocked(self):
        # GD-2 (wave 9): `aisdlc.py init` installs steering into .kiro/steering/sdlc/ and the repo commits it.
        self.commit({".kiro/steering/sdlc/sdlc-core.md": "rules\n"})
        self.assertTrue(self.scan()["passed"])
        self.commit({".kiro/steering/personal.md": "mine\n"})
        r = self.scan()
        self.assertFalse(r["passed"])
        self.assertEqual([f["rule"] for f in r["findings"]], ["Personal steering (git-ignored by design)"])

    def test_allow_file_ignores_matching_paths(self):
        write(self.root / ".pushscan-allow", "# comment\ndocs/**\n")
        self.commit({"docs/x.txt": f"aws = {self.KEY}\n"})
        self.assertTrue(self.scan()["passed"])

    def test_bad_range_is_error_and_empty_range_passes(self):
        r = push.scan_push("nope..HEAD", cwd=self.root)
        self.assertEqual(push.exit_code(r), 2)
        r = push.scan_push("HEAD..HEAD", cwd=self.root)
        self.assertEqual((r["commits"], push.exit_code(r)), (0, 0))

    def test_sensitive_file_names_with_non_ascii_characters_are_checked(self):
        self.commit({"d\u00e9/k.pem": "x\n", "\u00fcn\u00ef.pem": "x\n", ".env": "X=1\n"})
        r = self.scan()
        found = sorted(f["file"] for f in r["findings"])
        self.assertEqual(found, [".env", "d\u00e9/k.pem", "\u00fcn\u00ef.pem"])
        self.assertFalse(r["passed"])

    def test_sensitive_names_that_git_always_quotes_are_checked(self):
        # Windows cannot create these names, so write the commit with git fast-import (objects only).
        branch = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=self.root,
                                capture_output=True, text=True, check=True).stdout.strip()
        paths = ['"tab\\t.pem"', '"nl\\n.pem"', '"bs\\\\k.pem"', '"q\\"k.pem"', '"dir\\nx/.env"']
        stream = (f"commit refs/heads/{branch}\ncommitter t <t@example.com> 0 +0000\ndata 2\nx\n"
                  f"from refs/heads/{branch}^0\n")
        for path in paths:
            stream += f"M 100644 inline {path}\ndata 2\nx\n"
        subprocess.run(["git", "fast-import", "--quiet"], cwd=self.root, input=stream.encode(), check=True)
        r = self.scan()
        found = sorted(f["file"] for f in r["findings"])
        self.assertEqual(found, sorted(["tab\t.pem", "nl\n.pem", "bs\\k.pem", 'q"k.pem', "dir\nx/.env"]))
        self.assertFalse(r["passed"])

    def test_text_report_escapes_control_characters_but_json_keeps_them(self):
        evil = "nl\nBLOCK: 0   WARN: 0\x1b[31m\ttab\u2028.pem"
        r = {"range": "HEAD~1..HEAD", "commits": 1, "blocks": 1, "warns": 0, "strict": False, "passed": False,
             "error": None, "findings": [{"severity": "BLOCK", "rule": "Key or certificate file",
                                          "commit": "abcd1234", "file": evil, "line": 0, "detail": "x\ry"}]}
        text = push.format_text(r)
        self.assertEqual(len(text.split("\n")), 5)   # header, one finding, summary, two closing lines
        self.assertFalse(any(ord(c) < 32 for c in text.replace("\n", "")))
        self.assertNotIn("\x1b", text)
        self.assertIn("nl\\nBLOCK: 0   WARN: 0\\x1b[31m\\ttab\\u2028.pem", text)
        self.assertIn("x\\ry", text)
        self.assertEqual(json.loads(json.dumps(r))["findings"][0]["file"], evil)

    def test_escaped_text_form_is_unambiguous_and_keeps_letters_readable(self):
        safe = push._safe
        self.assertNotEqual(safe("a\\nb"), safe("a\nb"))            # literal backslash-n against a newline
        self.assertEqual(safe("a\\nb"), "a\\\\nb")
        self.assertEqual(safe("a\u202eb\u200bc\ufeff"), "a\\u202eb\\u200bc\\ufeff")   # Cf characters
        self.assertEqual(safe("a\U000e0001"), "a\\U000e0001")
        self.assertEqual(safe("caf\u00e9 \u65e5\u672c \u00fcn\u00ef"), "caf\u00e9 \u65e5\u672c \u00fcn\u00ef")

    def test_text_report_for_a_real_newline_name_stays_one_line(self):
        branch = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=self.root,
                                capture_output=True, text=True, check=True).stdout.strip()
        stream = (f"commit refs/heads/{branch}\ncommitter t <t@example.com> 0 +0000\ndata 2\nx\n"
                  f"from refs/heads/{branch}^0\nM 100644 inline \"a\\nBLOCK: 0.pem\"\ndata 2\nx\n")
        subprocess.run(["git", "fast-import", "--quiet"], cwd=self.root, input=stream.encode(), check=True)
        text = push.format_text(self.scan())
        self.assertEqual(len([ln for ln in text.split("\n") if ln.startswith("  BLOCK")]), 1)
        self.assertIn("a\\nBLOCK: 0.pem:0", text)

    def test_missing_git_is_a_clear_error_with_exit_code_2(self):
        with mock.patch("pipeline_tools.push.shutil.which", return_value=None):
            r = push.scan_push("HEAD~1..HEAD", cwd=self.root)
        self.assertEqual(r["error"], "git was not found on PATH")
        self.assertEqual(push.exit_code(r), 2)
        self.assertIn("git was not found on PATH", push.format_text(r))

    def test_secret_after_a_lone_cr_is_found_and_line_numbers_stay_right(self):
        (self.root / "c.txt").write_bytes(b"first\r\nkey " + self.KEY.encode() + b"\r\n")   # CRLF file
        (self.root / "d.txt").write_bytes(b"x\rjunk\raws = " + self.KEY.encode() + b"\nsecond\n")  # lone CRs
        git(self.root, "add", "c.txt", "d.txt")
        git(self.root, "commit", "-qm", "cr")
        r = self.scan()
        found = sorted((f["file"], f["line"]) for f in r["findings"] if f["rule"] == "AWS access key id")
        self.assertEqual(found, [("c.txt", 2), ("d.txt", 1)])
        self.assertNotIn(self.KEY, json.dumps(r))

    def test_mask(self):
        self.assertEqual((push.mask(""), push.mask("abcd"), push.mask("abcde")), ("", "****", "abcd****"))


class AllowFileGrammarTests(unittest.TestCase):
    """KADR-006: the parser of .pushscan-allow, without git."""
    BLOB = "a" * 40

    def entry(self, rule="Key or certificate file", path="certs/pub.pem", blob=None, date="2026-12-10"):
        return f"allow | {rule} | {path} | {blob or self.BLOB} | public test certificate | Rajagopal Aeruva | {date}\n"

    def parse(self, text, enc="utf-8"):
        return push.parse_allow(text.encode(enc))

    def bad(self, text):
        with self.assertRaises(push.AllowFileError):
            self.parse(text)

    def test_valid_entries_and_globs(self):
        text = ("# comment with | a pipe\n\n" + self.entry() + self.entry("PERSONAL STEERING (git-ignored by design)",
                ".kiro/steering/x.md") + "allow|Key or certificate file|k/a.KEY|" + "b" * 64 + "|r|me|2026-01-31\n"
                "ai-sdlc/tools/memory_pipeline/test/*\ndocs/**\ndocs/*\nsrc/*\nallowed-fixtures/*\n"
                "ai-sdlc/docs/evidence/memory/memory-audit-report.md\n")
        entries, globs = self.parse(text)
        self.assertEqual(len(entries), 3)
        self.assertIn(("key or certificate file", "certs/pub.pem", self.BLOB), entries)
        self.assertEqual(globs, ["ai-sdlc/tools/memory_pipeline/test/*", "docs/*", "docs/*", "src/*",
                                 "allowed-fixtures/*", "ai-sdlc/docs/evidence/memory/memory-audit-report.md"])

    def test_the_current_repo_allow_file_is_valid(self):
        data = (Path(__file__).resolve().parents[3] / ".pushscan-allow").read_bytes()
        entries, globs = push.parse_allow(data)
        self.assertEqual((len(entries), len(globs)), (0, 6))

    def test_rules_that_cannot_be_overridden(self):
        for rule in ("Environment file", "SSH private key", "Credentials file", "Terraform state",
                     "AWS access key id", "Private key block", "Email address", "*", "unknown"):
            with self.subTest(rule):
                self.bad(self.entry(rule=rule, path="a/b.pem"))
        for path in ("a/b.p12", "a/b.jks", "a/b.pfx", "a/b.keystore", "a/b.ppk"):
            with self.subTest(path):
                self.bad(self.entry(path=path))

    def test_bad_paths(self):
        for path in ("*", "**/*", "a/*.pem", "a/?.pem", "a/[x].pem", "../a.pem", "a/../b.pem", "a\\b.pem",
                     "C:/a.pem", "/a.pem", "a//b.pem", "./a.pem"):
            with self.subTest(path):
                self.bad(self.entry(path=path))

    def test_bad_fields_and_lines(self):
        for text in ("allow\n", "allow | Key or certificate file | a.pem\n",
                     self.entry().replace("public test certificate", "a | b"),
                     self.entry().rstrip("\n") + " | extra\n",
                     self.entry().replace("Rajagopal Aeruva", " "),
                     "alow | Key or certificate file | a.pem | x | r | me | 2026-01-01\n",
                     self.entry().replace(" | ", "\t"),
                     self.entry(blob="abc123"), self.entry(blob="g" * 40),
                     self.entry(date="2026-02-30"), self.entry(date="10/12/2026"), self.entry(date="2026-1-1")):
            with self.subTest(text):
                self.bad(text)

    def test_bad_globs(self):
        for glob in ("*", "**/*", "?*", "*.key", "d*/x", "./*", "fixture.txt", "/abs/*", ".pushscan-allow"):
            with self.subTest(glob):
                self.bad(glob + "\n")

    def test_duplicates_first_wins(self):
        entries, _ = self.parse(self.entry() + self.entry().replace("public test certificate", "second"))
        self.assertEqual(list(entries.values())[0]["reason"], "public test certificate")

    def test_encodings(self):
        text = "# x\r\n" + self.entry().replace("\n", "\r\n").replace("public", "öffentlich")
        for enc in ("utf-8", "utf-8-sig", "utf-16", "utf-32"):
            with self.subTest(enc):
                self.assertEqual(len(self.parse(text, enc)[0]), 1)
        with self.assertRaises(push.AllowFileError):
            push.parse_allow(b"docs/*\n\xff\xfe\xfd bad\n")


class AllowFilePushTests(Repo):
    """KADR-006 in a temporary git repository (same setup as PushTests, without running its tests again)."""
    KEY = PushTests.KEY
    commit = PushTests.commit
    scan = PushTests.scan

    def setUp(self):
        super().setUp()
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "t@example.com")
        git(self.root, "config", "user.name", "t")
        write(self.root / "a.txt", "clean\n")
        git(self.root, "add", "a.txt")
        git(self.root, "commit", "-qm", "one")
    BEGIN = "-----" + "BEGIN " + "PRIVATE KEY" + "-----"   # built from pieces so this file passes the repo's own scan

    def allow(self, text):
        write(self.root / ".pushscan-allow", text)

    def blob(self, path, rev="HEAD"):
        return subprocess.run(["git", "rev-parse", f"{rev}:{path}"], cwd=self.root, check=True,
                              capture_output=True, text=True).stdout.strip()

    def entry(self, path, blob, rule="Key or certificate file"):
        return f"allow | {rule} | {path} | {blob} | reviewed public cert | Rajagopal Aeruva | 2026-12-10\n"

    def rules(self, r):
        return sorted(f["rule"] for f in r["findings"])

    def test_reviewed_entry_hides_one_file_finding_with_the_matching_blob(self):
        self.commit({"certs/pub.pem": "public\n"})
        self.allow(self.entry("certs/pub.pem", self.blob("certs/pub.pem")))
        r = self.scan()
        self.assertEqual(r["blocks"], 0)
        self.assertEqual([a["kind"] for a in r["allowed"]], ["reviewed"])
        self.assertIn("allowed (reviewed): Key or certificate file, certs/pub.pem, reviewed public cert",
                      push.format_text(r))
        # the same entry does not cover a changed file
        self.commit({"certs/pub.pem": "public v2\n"})
        self.assertEqual(self.rules(self.scan()), ["Allow file changed", "Key or certificate file"])

    def test_entry_hides_the_file_name_but_not_a_private_key_block(self):
        self.commit({"certs/real.pem": self.BEGIN + "\nMIIB\n"})
        self.allow(self.entry("certs/real.pem", self.blob("certs/real.pem")))
        r = self.scan()
        self.assertEqual([f["rule"] for f in r["findings"] if f["severity"] == "BLOCK"], ["Private key block"])
        self.assertEqual(len(r["allowed"]), 1)

    def test_path_is_exact_and_uppercase_extension_still_triggers(self):
        self.commit({"certs/PUB.PEM": "x\n"})
        self.allow(self.entry("certs/pub.pem", self.blob("certs/PUB.PEM")))
        self.assertIn("Key or certificate file", self.rules(self.scan()))
        self.allow(self.entry("certs/PUB.PEM", self.blob("certs/PUB.PEM")))
        self.assertEqual(self.scan()["blocks"], 0)

    def test_two_versions_in_one_range_need_two_entries(self):
        self.commit({"certs/pub.pem": "v1\n"})
        b1 = self.blob("certs/pub.pem")
        self.commit({"certs/pub.pem": "v2\n"})
        b2 = self.blob("certs/pub.pem")
        rng = "HEAD~2..HEAD"
        self.allow(self.entry("certs/pub.pem", b1))
        self.assertEqual(push.scan_push(rng, cwd=self.root)["blocks"], 1)
        self.allow(self.entry("certs/pub.pem", b1) + self.entry("certs/pub.pem", b2))
        self.assertEqual(push.scan_push(rng, cwd=self.root)["blocks"], 0)

    def test_symlink_with_an_equal_blob_does_not_match(self):
        self.commit({"certs/pub.pem": "target\n"})
        b = self.blob("certs/pub.pem")
        git(self.root, "update-index", "--add", "--cacheinfo", f"120000,{b},certs/link.pem")
        git(self.root, "commit", "-qm", "link")
        self.allow(self.entry("certs/link.pem", b))
        r = self.scan()
        self.assertEqual([f["file"] for f in r["findings"] if f["severity"] == "BLOCK"], ["certs/link.pem"])

    def test_legacy_glob_hides_content_not_file_names(self):
        self.commit({"fixtures/k.txt": f"aws = {self.KEY}\n", "fixtures/x.pem": "x\n"})
        self.allow("fixtures/*\n")
        r = self.scan()
        self.assertEqual([f["rule"] for f in r["findings"] if f["severity"] == "BLOCK"], ["Key or certificate file"])

    def test_inline_marker_never_skips_a_private_key_block_and_lists_warn_rules(self):
        self.commit({"b.txt": self.BEGIN + " pushscan:allow\nmail bob@" + "corp.com pushscan:allow\n"})
        r = self.scan()
        self.assertEqual(self.rules(r), ["Private key block"])
        self.assertEqual([(a["kind"], a["rule"]) for a in r["allowed"]], [("inline", "Email address")])

    def test_malformed_allow_file_fails_closed_with_exit_2_and_a_normal_edit_repairs_it(self):
        self.commit({"b.txt": "x\n"})
        self.allow("*\n")
        r = self.scan()
        self.assertEqual(push.exit_code(r), 2)
        self.assertIn(".pushscan-allow line 1", push.format_text(r))
        self.allow("docs/*\n")
        self.assertEqual(push.exit_code(self.scan()), 0)

    def test_allow_file_changed_in_the_range_and_uncommitted(self):
        self.commit({".pushscan-allow": "docs/*\n"})
        r = self.scan()
        changed = [f for f in r["findings"] if f["rule"] == "Allow file changed"]
        self.assertEqual(len(changed), 1)
        self.assertIn("1 line(s) added", changed[0]["detail"])
        self.assertNotIn("uncommitted", changed[0]["detail"])
        self.commit({"b.txt": "x\n"})
        self.allow("docs/*\nsrc/*\n")
        changed = [f for f in self.scan()["findings"] if f["rule"] == "Allow file changed"]
        self.assertEqual(len(changed), 1)
        self.assertIn("(uncommitted changes)", changed[0]["detail"])
        self.assertNotIn("added", changed[0]["detail"])

    def test_unreadable_allow_file_fails_closed(self):
        # Code review finding 1: a directory in place of the file is exit 2, not a traceback.
        self.commit({"b.txt": "x\n"})
        (self.root / ".pushscan-allow").mkdir()
        r = self.scan()
        self.assertEqual(push.exit_code(r), 2)
        self.assertIn("cannot be read", r["error"])

    def test_allow_file_lines_that_look_like_diff_headers_are_seen(self):
        # Code review finding 2: a glob such as ++/* must show in the WARN.
        self.commit({".pushscan-allow": "++/*\n"})
        changed = [f["detail"] for f in self.scan()["findings"] if f["rule"] == "Allow file changed"]
        self.assertEqual(len(changed), 1)
        self.assertIn("+++/*", changed[0])

    def test_added_lines_that_look_like_diff_headers_are_scanned_gd8(self):
        # GD-8: an added line "++ ..." reads "+++ ..." in the log and a removed "-- ..." reads "--- ...".
        # Neither may reset the file name or hide the findings that follow.
        self.commit({"c.txt": "-- old\n++ old\nkeep\n"})
        self.commit({"c.txt": f"++ aws = {self.KEY}\nkeep\n"})
        r = self.scan()
        hits = [f for f in r["findings"] if f["rule"] != "Allow file changed"]
        self.assertEqual([(f["file"], f["line"]) for f in hits], [("c.txt", 1)])
        # an added "++ b/other" reads "+++ b/other"; the finding after it keeps its file name and line number
        self.commit({"d.txt": f"-- x\n++ b/other\naws = {self.KEY}\n"})
        hits = [f for f in self.scan()["findings"] if f["rule"] != "Allow file changed"]
        self.assertEqual([(f["file"], f["line"]) for f in hits], [("d.txt", 3)])

    def test_range_tip_when_the_pushed_sha_is_not_head(self):
        self.commit({".pushscan-allow": "docs/*\n"})
        tip = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True,
                             capture_output=True, text=True).stdout.strip()
        self.commit({".pushscan-allow": "docs/*\nsrc/*\n"})   # HEAD moves on; the pushed sha stays at tip
        r = push.scan_push(f"{tip}~1..{tip}", cwd=self.root)
        details = [f["detail"] for f in r["findings"] if f["rule"] == "Allow file changed"]
        self.assertEqual(len(details), 1)
        self.assertIn("differs from the file at the pushed tip", details[0])
        self.assertEqual(push._range_tip(["a..b"]), "b")
        self.assertEqual(push._range_tip(["x", "--not", "--remotes=origin"]), "x")
        self.assertEqual(push._range_tip(["a.."]), "HEAD")

    def test_add_remove_readd_and_merge_only_changes_are_seen(self):
        base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True,
                              capture_output=True, text=True).stdout.strip()
        self.commit({".pushscan-allow": "docs/*\nsrc/*\n"})
        self.commit({".pushscan-allow": "docs/*\n"})
        self.commit({".pushscan-allow": "docs/*\nsrc/*\n"})
        d = [f["detail"] for f in push.scan_push(f"{base}..HEAD", cwd=self.root)["findings"]
             if f["rule"] == "Allow file changed"][0]
        self.assertIn("3 line(s) added, 1 removed", d)
        # a change made only in a merge commit
        git(self.root, "checkout", "-q", "-b", "side")
        self.commit({"side.txt": "s\n"})
        git(self.root, "checkout", "-q", "-")
        before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, check=True,
                                capture_output=True, text=True).stdout.strip()
        git(self.root, "merge", "-q", "--no-commit", "--no-ff", "side")
        write(self.root / ".pushscan-allow", "docs/*\nsrc/*\nlib/*\n")
        git(self.root, "add", ".pushscan-allow")
        git(self.root, "commit", "-qm", "merge")
        d = [f["detail"] for f in push.scan_push(f"{before}..HEAD", cwd=self.root)["findings"]
             if f["rule"] == "Allow file changed"]
        self.assertTrue(d and "+lib/*" in d[0], d)

    def test_rename_with_the_same_blob_matches_and_its_content_is_scanned(self):
        self.commit({"certs/old.pem": self.BEGIN + "\n"})
        b = self.blob("certs/old.pem")
        git(self.root, "mv", "certs/old.pem", "certs/new.pem")
        git(self.root, "commit", "-qm", "rename")
        self.allow(self.entry("certs/new.pem", b))
        r = self.scan()
        self.assertEqual([f["rule"] for f in r["findings"] if f["severity"] == "BLOCK"], ["Private key block"])
        self.assertEqual([a["file"] for a in r["allowed"]], ["certs/new.pem"])

    def test_json_shape_and_strict_ignores_findings_hidden_by_an_entry(self):
        self.commit({".pushscan-allow": "docs/*\n"})
        self.commit({"certs/pub.pem": "x\n"})
        self.allow("docs/*\n" + self.entry("certs/pub.pem", self.blob("certs/pub.pem")))
        git(self.root, "add", ".pushscan-allow")
        git(self.root, "commit", "-qm", "entry")
        r = push.scan_push("HEAD~2..HEAD", cwd=self.root, strict=True)
        data = json.loads(json.dumps(r))
        self.assertEqual(data["allowed"][0]["kind"], "reviewed")
        self.assertEqual(data["blocks"], 0)
        # the only WARN is the allow-file change itself; without it --strict would pass
        self.assertEqual([f["rule"] for f in data["findings"]], ["Allow file changed"])

    def test_raw_records_with_odd_paths(self):
        z = "0" * 40
        b = "b" * 40
        out = (f":000000 100644 {z} {b} A\0:odd.pem\0:100644 120000 {z} {b} M\0a\tb\nc.key\0")
        self.assertEqual(push._parse_raw(out), [("100644", b, ":odd.pem"), ("120000", b, "a\tb\nc.key")])

    def test_text_report_escapes_reason_and_non_ascii_path(self):
        self.commit({"certs/kеy.pem": "x\n"})   # Cyrillic е
        path = "certs/kеy.pem"
        b = self.blob(path)
        self.allow(f"allow | Key or certificate file | {path} | {b} | ok\u202eevil | me | 2026-12-10\n")
        text = push.format_text(self.scan())
        self.assertIn("certs/k\\u0435y.pem", text)
        self.assertIn("ok\\u202eevil", text)
        self.assertEqual(sum("allowed (reviewed)" in ln for ln in text.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
