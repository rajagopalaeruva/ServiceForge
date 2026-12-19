"""Tests for the usage log (`pipeline.py usage-log`, pipeline_tools/usage_log.py). Standard library only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline_tools import run_summary, usage_log  # noqa: E402
from test_run_summary import SID, SID2, ev, happy_events, make_session, usage  # noqa: E402

PIPELINE = Path(__file__).resolve().parents[1] / "pipeline.py"
HOOK_JSON = Path(__file__).resolve().parents[2] / "hooks" / "kiro" / "usage-log.json"
NOW = datetime(2026, 11, 25, 10, 1, 0, tzinfo=timezone.utc)
MARKER = "SECRET-MARKER-Q9"


def iso(sec, z=True):
    return "2026-11-25T10:00:%02d%s" % (sec, "Z" if z else "")


def stage(sid, first=None, started=None, completed=None, **extra):
    d = {"id": sid, "status": "done"}
    if first:
        d["first_started"] = first
    if started:
        d["started"] = started
    if completed:
        d["completed"] = completed
    d.update(extra)
    return d


class Case(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self.home = self.tmp / "kiro"
        self.root = self.tmp / "repo"
        self.root.mkdir()

    def session(self, events=None, sid=SID, **kw):
        return make_session(self.home, [str(self.root)], happy_events() if events is None else events, sid=sid, **kw)

    def workflow(self, wf_id, stages):
        d = self.root / "sdlc-docs" / "state" / "workflows" / wf_id
        d.mkdir(parents=True, exist_ok=True)
        p = d / "state.json"
        p.write_text(json.dumps({"stages": stages}), encoding="utf-8")
        return p

    def run_log(self, **kw):
        kw.setdefault("now", NOW)
        return usage_log.run(root=self.root, kiro_home=self.home, **kw)

    def text(self):
        return (self.root / "sdlc-docs" / "usage-log.md").read_text(encoding="utf-8")


class PerTurn(Case):
    def test_totals_and_rows(self):
        self.session()
        code, msg = self.run_log()
        self.assertEqual(code, 0)
        self.assertIn("3 turns", msg)
        t = self.text()
        self.assertIn("- Turns: 3", t)
        self.assertIn("| 1 | 2026-11-25 10:00:05 | 0.50 | 0.50 | 1 | 1 |", t)
        self.assertIn("| 3 | 2026-11-25 10:00:22 | 1.50 | 3.00 | 3 | 1 |", t)
        self.assertIn("- Agent time: 0.1 minutes", t)
        self.assertIn("- Latest context use: 15.0%", t)

    def header_total(self):
        line = [x for x in self.text().splitlines() if x.startswith("- Credits used: ")][0]
        return float(line.split()[3])

    def test_header_has_one_total_and_names_the_credits_not_in_a_finished_turn(self):
        # F8-8: the header total is the sum of the finished turns; the session meter (3.75) is ahead by the open turn
        folder = self.session()
        self.run_log()
        self.assertEqual(run_summary.summarize(folder, root=self.root)["cost"]["total"], 3.75)
        t = self.text()
        self.assertEqual(self.header_total(), 3.0)
        self.assertEqual(sum(1 for x in t.splitlines() if x.startswith("- Credits used")), 1)
        self.assertIn("- Not in a finished turn yet: 0.75 (session meter 3.75: main ", t)
        self.assertNotIn("sum of per-turn credits", t)

    def test_no_open_turn_line_when_meter_and_turns_agree(self):
        evs = [e for e in happy_events() if e[1].get("key") != "creditSplit"]
        evs.append(ev(40, type="session_metadata", key="creditSplit", value={"main": 3.0, "delegated": 0.0, "auxiliary": 0.004}))
        self.session(evs)
        self.run_log()
        self.assertNotIn("Not in a finished turn yet", self.text())

    def test_by_hand_latest_says_it_may_not_be_your_session_and_a_pinned_session_does_not(self):
        self.session()
        self.run_log()
        self.assertIn("- Note: this is the latest session of this folder", self.text())
        self.run_log(session=SID)
        self.assertNotIn("- Note: this is the latest session", self.text())
        self.run_log(hook=True, stdin_text=json.dumps({"session_id": SID}))
        self.assertNotIn("- Note: this is the latest session", self.text())

    def test_without_credit_split_the_per_turn_sum_is_the_total(self):
        evs = [e for e in happy_events() if e[1].get("key") != "creditSplit"]
        folder = self.session(evs)
        self.run_log()
        total = run_summary.summarize(folder, root=self.root)["cost"]["total"]
        self.assertEqual(self.header_total(), total)
        self.assertIn("- Credits used: 3.00\n", self.text())

    def test_bad_elapsed_and_usage_values_never_raise(self):
        raw = []
        for el in ("1e30", "Infinity", "NaN", "-5000", '"slow"', "null"):
            raw.append('{"timestamp":"2026-11-25T10:00:30.000Z","payload":{"type":"usage_summary","elapsedTime":%s,'
                       '"promptTurnSummaries":[{"usage":-3,"usedTools":[]},{"usage":Infinity}]}}' % el)
        self.session([], raw_after=raw)
        self.assertEqual(self.run_log()[0], 0)
        t = self.text()
        self.assertIn("- Turns: 6", t)
        self.assertIn("- Credits used: 0.00", t)
        self.assertIn("- Agent time: 0.0 minutes", t)

    def test_missing_timestamp_and_extreme_timestamps(self):
        raw = ['{"payload":{"type":"usage_summary","promptTurnSummaries":[{"usage":2}]}}',
               '{"timestamp":"0001-01-01T00:00:00+05:00","payload":{"type":"usage_summary","elapsedTime":1000,'
               '"promptTurnSummaries":[{"usage":1}]}}']
        self.session([], raw_after=raw)
        self.assertEqual(self.run_log()[0], 0)
        t = self.text()
        self.assertIn("- Credits used: 3.00", t)
        self.assertIn("| 1 | unknown | 2.00 |", t)

    def test_malformed_lines_are_skipped(self):
        self.session(raw_after=["{not json", "[]", '{"payload": 3}'])
        self.run_log()
        self.assertIn("- Turns: 3", self.text())

    def test_session_without_tool_calls_still_reports(self):
        evs = [e for e in happy_events() if e[1].get("type") not in ("tool_call", "tool_result")]
        self.session(evs)
        self.run_log()
        self.assertIn("- Turns: 3", self.text())

    def test_session_with_no_usage_records(self):
        self.session([ev(1, type="session_start"), ev(2, type="turn_start", turnId="t1")])
        self.run_log()
        self.assertIn("the session has no usage records yet", self.text())

    def test_non_numeric_usage_counts_as_zero(self):
        evs = [ev(5, type="usage_summary", turnId="t1", elapsedTime=1000,
                  promptTurnSummaries=[{"usage": "lots", "usedTools": "x"}, "junk"])]
        self.session(evs)
        self.run_log()
        self.assertIn("| 1 | 2026-11-25 10:00:05 | 0.00 | 0.00 | 1 | 0 |", self.text())

    def test_format_change_is_a_warning(self):
        self.session(schema="9.9.9")
        self.run_log()
        self.assertIn("- Warning: " + run_summary.FORMAT_MSG, self.text())


class PerStage(Case):
    def turns(self):
        return run_summary.read_turns(self.session())["turns"]

    def test_turn_inside_outside_and_overlapping_windows(self):
        # turn 1 starts at :04, turn 2 at :12, turn 3 at :19
        self.workflow("feature-001", [
            stage("requirements", first=iso(0), completed=iso(10)),
            stage("design", first=iso(11), started=iso(15), completed=iso(18)),  # rework reset: first_started wins
        ])
        self.workflow("bug-001", [stage("fix", started=iso(3), completed=iso(30))])  # overlaps all three turns
        acc = usage_log.attribute(self.turns(), usage_log.stage_windows(self.root, NOW))
        # latest-started window wins: turn 1 (:04) -> fix (:03 beats requirements :00); turn 2 (:12) -> design (:11 beats fix :03);
        # turn 3 (:19) -> fix (design ended at :18)
        self.assertEqual(acc[("bug-001", "fix")]["turns"], 2)
        self.assertEqual(acc[("feature-001", "design")]["turns"], 1)
        self.assertNotIn(("feature-001", "requirements"), acc)
        self.assertAlmostEqual(acc[("bug-001", "fix")]["credits"], 2.0)

    def test_turn_outside_every_window(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(2))])
        acc = usage_log.attribute(self.turns(), usage_log.stage_windows(self.root, NOW))
        self.assertEqual(acc[("", usage_log.OUTSIDE)]["turns"], 3)

    def test_turn_that_completes_a_stage_counts_in_that_stage(self):
        # turn 1 ends at :05 and started at :04, the stage completes at :05
        # the stage completes at :04, after the turn started and before it ended: attribution is by turn start
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(4))])
        acc = usage_log.attribute(self.turns(), usage_log.stage_windows(self.root, NOW))
        self.assertEqual(acc[("feature-001", "requirements")]["turns"], 1)

    def test_open_stage_runs_until_now(self):
        self.workflow("feature-001", [stage("build", first=iso(0))])
        acc = usage_log.attribute(self.turns(), usage_log.stage_windows(self.root, NOW))
        self.assertEqual(acc[("feature-001", "build")]["turns"], 3)

    @staticmethod
    def turn(a, b, credits=1.0):
        t = lambda s: datetime(2026, 11, 25, 10, 0, 0, tzinfo=timezone.utc) + timedelta(seconds=s)  # noqa: E731
        return {"start": t(a), "end": t(b), "credits": credits, "elapsed_ms": (b - a) * 1000, "tools": 0}

    def test_f8_8_turn_that_starts_before_a_stage_and_works_inside_it_counts_in_the_stage(self):
        # run 8 shape: the turn starts 57 s before the stage and does its work inside it
        self.workflow("feature-001", [stage("requirements", first=iso(10), completed=iso(40))])
        windows = usage_log.stage_windows(self.root, NOW)
        acc = usage_log.attribute([self.turn(5, 35, 34.0), self.turn(0, 4, 0.5)], windows)
        self.assertAlmostEqual(acc[("feature-001", "requirements")]["credits"], 34.0)
        self.assertAlmostEqual(acc[("", usage_log.OUTSIDE)]["credits"], 0.5)  # no overlap, before the first start

    def test_f8_8_the_turn_goes_to_the_window_with_the_longer_overlap_and_a_tie_to_the_later_start(self):
        self.workflow("feature-001", [stage("a", first=iso(0), completed=iso(15)), stage("b", first=iso(15), completed=iso(40))])
        windows = usage_log.stage_windows(self.root, NOW)
        acc = usage_log.attribute([self.turn(10, 30, 2.0)], windows)  # 5 s in a, 15 s in b
        self.assertEqual(list(acc), [("feature-001", "b")])
        acc = usage_log.attribute([self.turn(10, 20, 2.0)], windows)  # 5 s in each: later-started wins
        self.assertEqual(list(acc), [("feature-001", "b")])

    def test_f8_8_a_turn_with_no_overlap_keeps_the_start_time_rule(self):
        self.workflow("feature-001", [stage("a", first=iso(10), completed=iso(20))])
        windows = usage_log.stage_windows(self.root, NOW)
        acc = usage_log.attribute([self.turn(15, 15, 1.0)], windows)  # zero length, starts inside
        self.assertEqual(list(acc), [("feature-001", "a")])

    def test_stage_without_start_has_no_window(self):
        self.workflow("feature-001", [stage("build")])
        self.assertEqual(usage_log.stage_windows(self.root, NOW), [])

    def test_mixed_z_and_naive_times(self):
        self.workflow("feature-001", [stage("a", first=iso(0, z=False), completed=iso(10, z=True))])
        acc = usage_log.attribute(self.turns(), usage_log.stage_windows(self.root, NOW))
        self.assertEqual(acc[("feature-001", "a")]["turns"], 1)

    def test_bad_state_files_are_ignored(self):
        d = self.root / "sdlc-docs" / "state" / "workflows" / "feature-002"
        d.mkdir(parents=True)
        (d / "state.json").write_text("{broken", encoding="utf-8")
        self.workflow("feature-003", "not a list")
        self.assertEqual(usage_log.stage_windows(self.root, NOW), [])

    def test_table_is_in_the_log(self):
        self.session()
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10))])
        self.run_log()
        t = self.text()
        self.assertIn("| feature-001 | requirements | 1 | 1 | 0.50 | 1 | 1 |", t)
        self.assertIn("| - | outside stages | 1 | 2 | 2.50 |", t)
        self.assertIn("Sessions read: 1 (range 2026-11-25 10:00:00 to 2026-11-25 10:00:10 UTC)", t)

    def test_state_json_is_not_changed(self):
        p = self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10))])
        before = p.read_bytes()
        self.session()
        self.run_log()
        self.assertEqual(p.read_bytes(), before)


SID3 = "sess_bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee"
NEW, OLD = 2000000000, 1000000000  # file mtimes: after and before the workflow range (2026-11-25)


class MultiSession(Case):
    """A5: all sessions in the workflow date range, the gap rule, the mtime filter and the hook cap."""
    def two_stage_workflow(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10)),
                                      stage("design", first=iso(30), completed=iso(40))])

    def row(self, wf, stg):
        for ln in self.text().splitlines():
            cells = [c.strip() for c in ln.strip("|").split("|")]
            if ln.startswith("|") and cells[:2] == [wf, stg]:
                return cells
        self.fail(f"no row for {wf} / {stg}")

    def test_two_sessions_are_added_and_counted_per_stage(self):
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000), usage(21, "b", 0.5, 1000)], sid=SID, ws="ws-1", mtime=NEW)  # :04 in requirements, :20 in the gap
        self.session([usage(9, "c", 2.0, 1000), usage(36, "d", 4.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)  # :08 requirements, :35 design
        self.run_log()
        t = self.text()
        self.assertIn("Sessions read: 2 (range 2026-11-25 10:00:00 to 2026-11-25 10:00:40 UTC)", t)
        self.assertEqual(self.row("feature-001", "requirements")[2:5], ["2", "3", "3.50"])  # gap turn :20 joins the finished stage
        self.assertEqual(self.row("feature-001", "design")[2:5], ["1", "1", "4.00"])
        self.assertNotIn("outside stages", t.split("## Per turn")[0].split("| Workflow |")[1])

    def test_turns_before_the_first_stage_and_after_the_last_completion_are_outside(self):
        self.workflow("feature-001", [stage("requirements", first=iso(10), completed=iso(20))])
        self.session([usage(5, "a", 1.0, 1000), usage(15, "b", 2.0, 1000), usage(30, "c", 4.0, 1000)], mtime=NEW)
        self.run_log()
        self.assertEqual(self.row("feature-001", "requirements")[3:5], ["1", "2.00"])
        self.assertEqual(self.row("-", "outside stages")[3:5], ["2", "5.00"])

    def test_gap_between_two_workflows_is_outside(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10))])
        self.workflow("feature-002", [stage("requirements", first=iso(30), completed=iso(40))])
        self.session([usage(21, "a", 1.0, 1000)], mtime=NEW)
        self.run_log()
        self.assertEqual(self.row("-", "outside stages")[3:5], ["1", "1.00"])

    def test_gap_turn_goes_to_the_stage_that_completed_most_recently(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10)),
                                      stage("design", first=iso(12), completed=iso(20)),
                                      stage("build", first=iso(40), completed=iso(50))])
        self.session([usage(31, "a", 1.0, 1000)], mtime=NEW)  # starts :30, after design completed at :20
        self.run_log()
        self.assertEqual(self.row("feature-001", "design")[3:5], ["1", "1.00"])

    def test_f8_8_all_turns_of_an_in_range_session_are_listed_and_the_total_row_adds_up(self):
        self.workflow("feature-001", [stage("requirements", first=iso(10), completed=iso(20))])
        self.session([usage(15, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        # other session: one turn inside the range, one after it (used to be dropped), the total must hold both
        self.session([usage(16, "b", 2.0, 1000), usage(40, "c", 4.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        # a session with no turn in the range adds nothing
        self.session([usage(50, "d", 8.0, 1000)], sid=SID3, ws="ws-3", mtime=NEW - 200)
        self.run_log()
        self.assertEqual(self.row("feature-001", "requirements")[2:5], ["2", "2", "3.00"])
        self.assertEqual(self.row("-", "outside stages")[2:5], ["1", "1", "4.00"])
        self.assertEqual(self.row("**Total**", "all")[2:5], ["2", "3", "7.00"])

    def test_f8_8_run_8_shape_one_long_turn_that_starts_before_the_first_stage(self):
        self.workflow("feature-001", [stage("discovery", first=iso(10), completed=iso(50))])
        self.session([usage(5, "a", 0.4, 1000), usage(30, "b", 35.0, 24000), usage(55, "c", 1.5, 1000)], mtime=NEW)  # b runs :06 to :30
        self.run_log()
        self.assertEqual(self.row("feature-001", "discovery")[3:5], ["1", "35.00"])
        self.assertEqual(self.row("-", "outside stages")[3:5], ["2", "1.90"])
        self.assertEqual(self.row("**Total**", "all")[3:5], ["3", "36.90"])

    def test_a_session_last_written_before_the_range_is_not_read(self):
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 9.0, 1000)], sid=SID2, ws="ws-2", mtime=OLD)  # mtime before 2026-11-25
        self.session([usage(7, "c", 2.0, 1000)], sid=SID3, ws="ws-3", mtime=NEW - 100)
        read = []
        real = usage_log.read_turns
        with mock.patch.object(usage_log, "read_turns", side_effect=lambda f: (read.append(f.name), real(f))[1]):
            self.run_log()
        self.assertNotIn(SID2, read)
        self.assertIn(SID3, read)
        self.assertEqual(self.row("feature-001", "requirements")[2:5], ["2", "2", "3.00"])
        self.assertIn("Sessions read: 2", self.text())

    def test_old_session_is_skipped_in_hook_mode_too(self):
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 9.0, 1000)], sid=SID2, ws="ws-2", mtime=OLD)
        self.run_log(hook=True, stdin_text=json.dumps({"session_id": SID}))
        self.assertIn("Sessions read: 1", self.text())

    def test_f4_12_sessions_read_counts_sessions_with_turns_in_range_and_files_opened_is_the_second_figure(self):
        self.two_stage_workflow()  # finished: requirements :00-:10, design :30-:40
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(55, "b", 9.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)  # opened, but its turn is after the last completion
        self.run_log()
        t = self.text()
        self.assertIn("Sessions read: 1 (range 2026-11-25 10:00:00 to 2026-11-25 10:00:40 UTC); files opened: 2", t)
        self.assertNotIn("9.00", t.split("## Per turn")[0])  # the other session's turn is after the range: not added

    def test_f4_12_hook_and_by_hand_differ_for_a_finished_workflow_in_an_older_session_and_the_log_says_so(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10))])  # finished
        self.workflow("feature-002", [stage("design", first=iso(30))])  # open
        t_mid = datetime(2026, 11, 25, 10, 0, 20, tzinfo=timezone.utc).timestamp()  # written before the open workflow started
        self.session([usage(35, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(5, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=t_mid)  # turns of the finished workflow
        self.run_log(hook=True, stdin_text=json.dumps({"session_id": SID}))
        hook_text = self.text()
        self.assertIn("Sessions read: 1 (range", hook_text)
        self.assertIn("files opened: 1", hook_text)
        self.assertIn("rows of finished workflows can be lower", hook_text)
        self.assertEqual(self.row("feature-002", "design")[3:5], ["1", "1.00"])
        self.assertNotIn("| feature-001 | requirements |", hook_text)  # hook mode did not read the older session
        self.run_log()  # by hand
        self.assertIn("Sessions read: 2 (range", self.text())
        self.assertEqual(self.row("feature-001", "requirements")[3:5], ["1", "2.00"])

    def open_workflow(self):
        self.workflow("feature-001", [stage("requirements", first=iso(0), completed=iso(10)), stage("design", first=iso(30))])

    def test_f3_20_hook_with_every_workflow_finished_still_reads_the_sessions_of_the_last_workflow(self):
        # Run 3: the Stop hook ran after the last completion; the range started at that completion, so only the current
        # session was read ("Sessions read: 1"). The range must start at the start of the workflow that completed last.
        self.two_stage_workflow()  # finished: requirements :00-:10, design :30-:40
        t_mid = datetime(2026, 11, 25, 10, 0, 20, tzinfo=timezone.utc).timestamp()  # written before the last completion
        self.session([usage(45, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(5, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=t_mid)  # requirements chat
        self.run_log(hook=True, stdin_text=json.dumps({"session_id": SID}))
        t = self.text()
        self.assertIn("Sessions read: 1 (range", t)  # F4-12: the current session's turn (:45) is after the range
        self.assertIn("files opened: 2", t)  # but both files were opened
        self.assertEqual(self.row("feature-001", "requirements")[2:5], ["1", "1", "2.00"])

    def test_hook_cap_counts_the_other_sessions_only_and_keeps_the_last_good_log(self):
        self.open_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        with mock.patch.object(usage_log, "MAX_HOOK_SESSIONS", 1):
            self.run_log(hook=True, stdin_text="")  # one other session: at the cap, not over it
            self.assertIn("Sessions read: 2", self.text())
            self.session([usage(7, "c", 4.0, 1000)], sid=SID3, ws="ws-3", mtime=NEW - 200)  # two others: over
            before = self.text()
            code, msg = self.run_log(hook=True, stdin_text="")
            self.assertEqual(code, 0)
            self.assertIn("kept", msg)
            self.assertEqual(self.text(), before)  # the good log is not replaced by a status page
            self.run_log()  # by hand: no cap
            self.assertIn("Sessions read: 3", self.text())

    def test_hook_cap_without_a_log_writes_the_large_page(self):
        self.open_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        with mock.patch.object(usage_log, "MAX_HOOK_SESSIONS", 0):
            self.run_log(hook=True, stdin_text="")
        self.assertIn("too many sessions in range", self.text())

    def test_hook_cap_on_total_bytes(self):
        self.open_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        with mock.patch.object(usage_log, "MAX_HOOK_TOTAL_BYTES", 10):
            self.run_log(hook=True, stdin_text="")
        self.assertIn("too many sessions in range", self.text())

    def test_hook_mtime_filter_ignores_finished_workflows(self):
        # feature-000 finished long before; feature-001 is open from :30. A session written between them is not read in hook mode.
        self.workflow("feature-000", [stage("requirements", first=iso(0), completed=iso(10))])
        self.workflow("feature-001", [stage("requirements", first=iso(30))])
        t_mid = datetime(2026, 11, 25, 10, 0, 20, tzinfo=timezone.utc).timestamp()
        self.session([usage(33, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(15, "b", 9.0, 1000)], sid=SID2, ws="ws-2", mtime=t_mid)
        read = []
        real = usage_log.read_turns
        with mock.patch.object(usage_log, "read_turns", side_effect=lambda f: (read.append(f.name), real(f))[1]):
            self.run_log(hook=True, stdin_text=json.dumps({"session_id": SID}))
        self.assertNotIn(SID2, read)
        read.clear()
        with mock.patch.object(usage_log, "read_turns", side_effect=lambda f: (read.append(f.name), real(f))[1]):
            self.run_log()  # by hand: the earliest start of any workflow
        self.assertIn(SID2, read)

    def test_latest_session_without_usage_keeps_the_table_of_the_other_sessions(self):
        self.two_stage_workflow()
        self.session([ev(5, type="turn_start", turnId="x")], sid=SID, ws="ws-1", mtime=NEW)  # newest, no usage record yet
        self.session([usage(9, "c", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        self.run_log()
        self.assertIn("the session has no usage records yet", self.text())
        self.assertEqual(self.row("feature-001", "requirements")[2:5], ["1", "1", "2.00"])

    def test_gap_turn_before_an_open_stage_goes_to_the_finished_stage(self):
        self.open_workflow()
        self.session([usage(21, "a", 1.0, 1000)], mtime=NEW)
        self.run_log()
        self.assertEqual(self.row("feature-001", "requirements")[3:5], ["1", "1.00"])

    def test_a_broken_other_session_is_skipped_without_error(self):
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(6, "b", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100, raw_after=("{not json", "[]", "null"))
        folder = self.home / "sessions" / "ws-3" / SID3
        folder.mkdir(parents=True)
        (folder / "session.json").write_text(json.dumps({"workspacePaths": [str(self.root)]}), encoding="utf-8")
        (folder / "messages.jsonl").write_bytes(b"\xff\xfe\x00garbage")
        os.utime(folder / "messages.jsonl", (NEW - 200, NEW - 200))
        self.assertEqual(self.run_log()[0], 0)
        self.assertEqual(self.row("feature-001", "requirements")[3:5], ["2", "3.00"])

    def test_the_limits_are_20_files_and_100_mb(self):
        self.assertEqual((usage_log.MAX_HOOK_SESSIONS, usage_log.MAX_HOOK_TOTAL_BYTES), (20, 100 * 1024 * 1024))

    def test_metrics_reader_reads_what_the_log_writes(self):
        from aisdlc_lib import state as S
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000)], sid=SID, ws="ws-1", mtime=NEW)
        self.session([usage(9, "c", 2.0, 1000)], sid=SID2, ws="ws-2", mtime=NEW - 100)
        self.run_log()
        self.assertEqual(S.credits_from_usage_log(self.root / "sdlc-docs" / "usage-log.md", "feature-001", "requirements"),
                         "3.00 (from usage-log at 2026-11-25 10:01:00 UTC, 2 sessions)")

    def test_text_says_the_gap_rule_is_approximate(self):
        self.two_stage_workflow()
        self.session([usage(5, "a", 1.0, 1000)], mtime=NEW)
        self.run_log()
        self.assertIn("This rule is approximate.", self.text())


class Hook(Case):
    def hook(self, stdin):
        return self.run_log(hook=True, stdin_text=stdin)

    def test_hook_uses_the_session_id_from_stdin(self):
        self.session(sid=SID, mtime=2000000000)  # newest, but not the one asked for
        evs = [usage(5, "t1", 7.0, 1000)]
        self.session(evs, sid=SID2, ws="ws-2", mtime=1000000000)
        code, msg = self.hook(json.dumps({"session_id": SID2, "hook_event_name": "Stop", "cwd": "x"}))
        self.assertEqual((code, msg.startswith("usage-log: wrote")), (0, True))
        self.assertIn("- Credits used: 7.00", self.text())
        self.assertIn(SID2, self.text())

    def test_id_without_the_session_prefix_falls_back_to_latest(self):
        self.session()
        self.hook(json.dumps({"session_id": "not-a-session"}))
        self.assertIn("- Turns: 3", self.text())

    def test_bad_stdin_still_exits_zero(self):
        self.session()
        for stdin in ("", "{", "[]", "null", '{"session_id": 5}', "\x00\xff"):
            with self.subTest(stdin=stdin):
                self.assertEqual(self.hook(stdin)[0], 0)
                self.assertIn("- Turns: 3", self.text())

    def test_no_session_writes_unavailable_and_exits_zero(self):
        code, _ = self.hook("")
        self.assertEqual(code, 0)
        self.assertIn("- Status: unavailable: no Kiro session found for this repository", self.text())

    def test_large_file_is_skipped_in_hook_mode_only(self):
        self.session()
        with mock.patch.object(usage_log, "MAX_HOOK_BYTES", 10):
            self.hook("")
            self.assertIn("skipped: large session file", self.text())
            self.run_log()  # by hand: no cap
            self.assertIn("- Turns: 3", self.text())

    def test_write_failure_never_fails_the_hook(self):
        self.session()
        with mock.patch.object(usage_log, "write_log", side_effect=PermissionError("locked")):
            self.assertEqual(self.hook("")[0], 0)
            code, msg = self.run_log()
        self.assertEqual(code, 2)
        self.assertEqual(msg, "usage-log: could not write the log")
        self.assertNotIn("locked", msg)

    def test_real_replace_failure_leaves_no_temp_file_and_the_old_log(self):
        self.session()
        self.run_log()
        before = (self.root / "sdlc-docs" / "usage-log.md").read_bytes()
        with mock.patch("pipeline_tools.usage_log.os.replace", side_effect=PermissionError("locked")):
            self.assertEqual(self.hook("")[0], 0)
            self.assertEqual(self.run_log()[0], 2)
        self.assertEqual((self.root / "sdlc-docs" / "usage-log.md").read_bytes(), before)
        self.assertEqual([p.name for p in (self.root / "sdlc-docs").glob(".usage-log-*")], [])

    def test_unexpected_error_in_hook_mode_exits_zero_and_keeps_the_old_log(self):
        self.session()
        self.run_log()
        before = self.text()
        with mock.patch.object(usage_log, "read_turns", side_effect=RuntimeError(MARKER)):
            code, msg = self.hook("")
        self.assertEqual(code, 0)
        self.assertEqual(self.text(), before)
        self.assertNotIn(MARKER, msg + self.text())

    def test_valid_but_unknown_session_id_falls_back_to_latest(self):
        self.session()
        self.hook(json.dumps({"session_id": SID2}))
        self.assertIn("- Turns: 3", self.text())
        self.assertIn(SID, self.text())

    def test_pipeline_main_in_hook_mode_prints_nothing_and_reads_a_bounded_stdin(self):
        import io
        import pipeline
        seen = {}

        def fake_run(**kw):
            seen.update(kw)
            return 0, "usage-log: wrote x"

        class Stdin:
            buffer = io.BytesIO(b'{"session_id": "x"}' + b" " * 70000)

            def isatty(self):
                return False

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["pipeline", "usage-log", "--hook"]), mock.patch.object(sys, "stdin", Stdin()), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err), \
                mock.patch.object(usage_log, "run", fake_run):
            self.assertEqual(pipeline.main(), 0)
        self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))
        self.assertTrue(seen["hook"])
        self.assertLessEqual(len(seen["stdin_text"]), 65536)
        self.assertIn("session_id", seen["stdin_text"])

    def test_hook_with_a_bad_flag_exits_zero_silently(self):
        r = subprocess.run([sys.executable, str(PIPELINE), "usage-log", "--hook", "--bogus"], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = subprocess.run([sys.executable, str(PIPELINE), "usage-log", "--bogus"], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 2)


class Output(Case):
    def test_rewritten_not_appended_lf_only_no_temp_files(self):
        self.session()
        self.run_log()
        self.run_log()
        raw = (self.root / "sdlc-docs" / "usage-log.md").read_bytes()
        self.assertEqual(raw.count(b"# Usage log"), 1)
        self.assertNotIn(b"\r", raw)
        self.assertEqual([p.name for p in (self.root / "sdlc-docs").glob(".usage-log-*")], [])

    def test_no_outside_text_reaches_the_file(self):
        evs = happy_events() + [
            ev(30, type="user", content=MARKER),
            ev(31, type="usage_summary", turnId="t9", elapsedTime=500, status="bad %s" % MARKER,
               promptTurnSummaries=[{"usage": 1.0, "usedTools": [MARKER]}]),
        ]
        self.session(evs)
        self.workflow("feature-001", [stage("bad %s" % MARKER, first=iso(0), completed=iso(40), note=MARKER)])
        self.run_log()
        t = self.text()
        self.assertNotIn(MARKER, t)
        self.assertNotIn(str(self.root), t)
        self.assertNotIn(str(self.home), t)
        self.assertIn("<other>", t)

    def test_unavailable_reasons_are_fixed_text(self):
        self.run_log()
        self.assertIn("unavailable: " + usage_log.REASONS["no_session"], self.text())


class Wiring(unittest.TestCase):
    def test_hook_json(self):
        d = json.loads(HOOK_JSON.read_text(encoding="utf-8"))
        self.assertEqual(len(d["hooks"]), 1)
        h = d["hooks"][0]
        self.assertEqual(h["trigger"], "Stop")
        self.assertIs(h["enabled"], True)
        self.assertEqual(h["action"]["command"], "python ai-sdlc/scripts/pipeline.py usage-log --hook")
        self.assertLessEqual(h["timeout"], 10)

    def test_installed_copy_equals_the_source(self):
        installed = HOOK_JSON.parents[3] / ".kiro" / "hooks" / "usage-log.json"
        if not installed.is_file():
            self.skipTest("run `aisdlc.py init` to install the hook")
        # line endings may differ (init copies text; git may convert): compare the content
        self.assertEqual(installed.read_bytes().replace(b"\r\n", b"\n"), HOOK_JSON.read_bytes().replace(b"\r\n", b"\n"))

    def test_help_lists_the_command(self):
        r = subprocess.run([sys.executable, str(PIPELINE), "usage-log", "--help"], capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(r.returncode, 0)
        self.assertIn("--hook", r.stdout)

    def test_gitignore_lists_the_log(self):
        gi = (Path(__file__).resolve().parents[3] / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("/sdlc-docs/usage-log.md", gi)


if __name__ == "__main__":
    unittest.main()
