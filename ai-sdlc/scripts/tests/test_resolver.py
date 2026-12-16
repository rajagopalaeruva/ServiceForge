"""Tests for the path resolver and `paths --check` (ADR-012, stage S1). Standard library only.
Every test builds its own throw-away repo layout in a temp folder. Real records (Features 1 and 2,
Bugs 1 to 4) are found through the resolver on the real repo and copied into the temp folder, once per
layout, so the tests keep working after the records move.
Run from the repo root:  python -m unittest discover -s ai-sdlc/scripts/tests -v
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline_tools import adr_guard, common, gates, paths_check, plan, resolver, status, traceability  # noqa: E402
from test_pipeline_tools import Repo, adr_text, plan_text, spec_text, task, write  # noqa: E402
REAL = Path(__file__).resolve().parents[3]
LAYOUTS = ("legacy", "v2")
def set_layout(root: Path, name: str) -> None:
    write(root / "pipeline" / "config" / "paths.json", json.dumps({"layout": name}))
def put_feature(root: Path, n: int, spec: str, plan_: str | None = None) -> None:
    sp = resolver.spec_display(root, n).replace("*", "demo")
    write(root / sp, spec)
    if plan_ is not None:
        write(resolver.plan_path(root, n), plan_)
def put_adr(root: Path, name: str, text: str, framework: bool = False) -> None:
    key = "framework_adr_dir" if framework else "product_adr_dir"
    write(root / resolver.load(root)["paths"][key] / name, text)
class DefaultTests(Repo):
    def test_no_config_means_legacy_paths(self):
        self.assertEqual(resolver.layout(self.root), "legacy")
        self.assertEqual(resolver.spec_display(self.root, 1), "pipeline/features/feature-1-*.md")
        self.assertEqual(resolver.plan_display(self.root, 2), "pipeline/plans/feature-2-plan.md")
        self.assertEqual(resolver.plan_pattern(self.root), "pipeline/plans/feature-N-plan.md")
        self.assertEqual(resolver.adr_dirs(self.root), ["pipeline/decisions/adr"])
        self.assertEqual(resolver.product_index_rel(self.root), "pipeline/decisions/adr/_index.md")
    def test_v2_maps_numbers_to_padded_folders(self):
        set_layout(self.root, "v2")
        self.assertEqual(resolver.spec_display(self.root, 1), "sdlc-docs/state/workflows/feature-001/spec.md")
        self.assertEqual(resolver.plan_display(self.root, 12), "sdlc-docs/state/workflows/feature-012/plan.md")
        self.assertEqual(resolver.plan_pattern(self.root), "sdlc-docs/state/workflows/feature-NNN/plan.md")
        self.assertEqual(resolver.adr_dirs(self.root),
                         ["sdlc-docs/knowledge/architecture/decisions", "ai-sdlc/docs/decisions"])
    def test_environment_overrides_file_and_unknown_layout_fails(self):
        set_layout(self.root, "legacy")
        with mock.patch.dict(os.environ, {"PIPELINE_LAYOUT": "v2"}):
            self.assertEqual(resolver.layout(self.root), "v2")
        with mock.patch.dict(os.environ, {"PIPELINE_LAYOUT": "nope"}):
            with self.assertRaises(ValueError):
                resolver.layout(self.root)
    def test_config_file_can_override_one_path(self):
        write(self.root / "pipeline" / "config" / "paths.json",
              json.dumps({"layout": "legacy", "layouts": {"legacy": {"plan": "plans/p{n}.md"}}}))
        self.assertEqual(resolver.plan_display(self.root, 3), "plans/p3.md")
        self.assertEqual(resolver.spec_display(self.root, 3), "pipeline/features/feature-3-*.md")
class ProbeFeatureTests(Repo):
    """A feature that passes every check, under both layouts, so a passing gate is tested too."""
    def build(self, layout: str) -> None:
        set_layout(self.root, layout)
        put_feature(self.root, 1, spec_text(),
                    plan_text("Approved", task("T-1", "FR-1, FR-2, ADR-1") + task("T-2", "FR-3", "T-1")))
        put_adr(self.root, "ADR-001-demo.md", adr_text("accepted", "1"))
        write(self.root / "backend" / "src" / "test" / "ProbeTest.java", "F1_AC_1 F1_AC_2 F1_EC_1")
    def test_probe_passes_every_check(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                self.setUp()
                self.build(layout)
                for role in gates.ROLES:
                    r = gates.check_gate(role, 1, self.root)
                    self.assertTrue(r["passed"], (layout, role, r["failures"]))
                self.assertTrue(plan.check_plan(1, self.root)["passed"])
                self.assertTrue(traceability.check_traceability(1, root=self.root)["passed"])
                r, code = status.build_status(1, self.root)
                self.assertEqual(code, 0, r)
    def test_missing_spec_message_names_the_layout_path(self):
        set_layout(self.root, "v2")
        r = gates.check_gate("Architect", 7, self.root)
        self.assertEqual(r["failures"], ["no spec file sdlc-docs/state/workflows/feature-007/spec.md"])
        set_layout(self.root, "legacy")
        r = gates.check_gate("Architect", 7, self.root)
        self.assertEqual(r["failures"], ["no spec file pipeline/features/feature-7-*.md"])
    def test_no_adr_message_names_the_product_index(self):
        for layout, index in (("legacy", "pipeline/decisions/adr/_index.md"),
                              ("v2", "sdlc-docs/knowledge/architecture/decisions/_index.md")):
            with self.subTest(layout=layout):
                self.setUp()
                set_layout(self.root, layout)
                put_feature(self.root, 1, spec_text())
                self.assertTrue(any(index in f for f in gates.check_gate("Planner", 1, self.root)["failures"]))
                write(self.root / index, "| 1 | no ADR needed |\n")
                self.assertTrue(gates.check_gate("Planner", 1, self.root)["passed"])
class TwoAdrFolderTests(Repo):
    def test_both_folders_are_searched_and_guarded_under_v2(self):
        set_layout(self.root, "v2")
        put_feature(self.root, 1, spec_text())
        put_adr(self.root, "ADR-001-product.md", adr_text("accepted", "1"))
        put_adr(self.root, "ADR-020-framework.md", adr_text("accepted", "all"), framework=True)
        names = [p.name for p in common.adr_files(self.root)]
        self.assertEqual(sorted(names), ["ADR-001-product.md", "ADR-020-framework.md"])
        r = gates.check_gate("Planner", 1, self.root)
        self.assertIn("ADR-001-product.md is accepted", r["passes"])
        self.assertFalse(any("ADR-020" in x for x in r["passes"] + r["failures"]), "feature: all is not a gate input")
        for rel in ("sdlc-docs/knowledge/architecture/decisions/ADR-001-product.md",
                    "ai-sdlc/docs/decisions/ADR-020-framework.md"):
            out = adr_guard.guard(json.dumps({"tool_input": {"path": rel}}), self.root)
            self.assertIsNotNone(out, rel)
            self.assertIn("accepted and immutable", out)
        self.assertIsNone(adr_guard.guard(json.dumps({"tool_input": {"path": "pipeline/decisions/adr/ADR-001-product.md"}}), self.root))
    def test_legacy_guard_still_asks(self):
        put_adr(self.root, "ADR-001-product.md", adr_text("accepted", "1"))
        out = adr_guard.guard(json.dumps({"tool_input": {"path": "pipeline/decisions/adr/ADR-001-product.md"}}), self.root)
        self.assertIsNotNone(out)
class RealRecordsTests(Repo):
    """Features 1 and 2 give the same results in both layouts; Bugs 1 to 4 resolve in both."""
    def copy_records(self, layout: str, root: Path, n: int) -> None:
        set_layout(root, layout)
        specs = resolver.spec_files(REAL, n)
        if not specs:
            self.skipTest(f"no spec for feature {n} in the real repo")
        write(root / resolver.spec_display(root, n).replace("*", "demo"), specs[0].read_text(encoding="utf-8"))
        real_plan = resolver.plan_path(REAL, n)
        if real_plan.exists():
            write(resolver.plan_path(root, n), real_plan.read_text(encoding="utf-8"))
        for rel in resolver.adr_dirs(REAL):
            for f in (REAL / rel).glob("*.md"):
                if f.name.startswith("ADR-") or (f.name == "_index.md" and rel == resolver.adr_dirs(REAL)[0]):
                    target = root / resolver.load(root)["paths"]["product_adr_dir"] / f.name
                    write(target, f.read_text(encoding="utf-8"))
    def normalise(self, obj, root: Path, n: int):
        text = json.dumps(obj, sort_keys=True)
        specs = resolver.spec_files(root, n)
        for old, new in ((resolver.spec_display(root, n), "<SPEC>"), (resolver.plan_display(root, n), "<PLAN>"),
                         (resolver.plan_pattern(root), "<PLANPATTERN>"), (resolver.product_index_rel(root), "<INDEX>"),
                         (specs[0].name if specs else "", "<SPECFILE>")):
            if old:
                text = text.replace(old, new)
        return json.loads(text)
    def run_all(self, root: Path, n: int) -> dict:
        out = {}
        for role in gates.ROLES:
            out[f"gate-{role}"] = gates.check_gate(role, n, root)
        pl = plan.check_plan(n, root)
        pl.pop("plan")
        out["plan"] = pl
        tr = traceability.check_traceability(n, root=root)
        tr.pop("spec")
        out["trace"] = tr
        st, code = status.build_status(n, root)
        st.pop("slug")
        st.pop("root")  # WF-5: the root differs per temp folder
        out["status"] = [st, code]
        return out
    def test_features_1_and_2_match_across_layouts(self):
        import tempfile
        for n in (1, 2):
            results = {}
            for layout in LAYOUTS:
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.copy_records(layout, root, n)
                    results[layout] = self.normalise(self.run_all(root, n), root, n)
            self.assertEqual(results["legacy"], results["v2"], f"feature {n}")
    def test_bugs_1_to_4_resolve_in_both_layouts(self):
        import tempfile
        found = 0
        for n in (1, 2, 3, 4):
            real = resolver.bug_files(REAL, n)
            if not real:
                continue
            found += 1
            for layout in LAYOUTS:
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    set_layout(root, layout)
                    rel = resolver._fmt(resolver._p(root, "bug"), n).replace("*", "demo")
                    write(root / rel, real[0].read_text(encoding="utf-8"))
                    got = resolver.bug_files(root, n)
                    self.assertEqual(len(got), 1, (n, layout))
                    self.assertEqual(got[0].read_text(encoding="utf-8"), real[0].read_text(encoding="utf-8"))
        self.assertGreater(found, 0, "no bug records found in the real repo")
class PathsCheckTests(Repo):
    def config(self, layout: str) -> None:
        set_layout(self.root, layout)
        d = self.root / "pipeline" / "config"
        write(d / "path-map.txt", "# old roots\npipeline/features\n")
        write(d / "path-allowlist.txt", "docs/history/*\npipeline/config/*\n")
        write(d / "product-tokens.txt", "AcmeApp\ninvoice\n")
        write(d / "product-exclusions.txt", "ai-sdlc/docs/history/*   # history\n")
    def test_legacy_skips_old_root_check(self):
        self.config("legacy")
        write(self.root / "notes.md", "see pipeline/features/x")
        r = paths_check.check_paths(self.root)
        self.assertTrue(r["passed"])
        self.assertIn("skipped", r["old_root_check"])
        self.assertFalse(paths_check.check_paths(self.root, force=True)["passed"])
    def test_v2_flags_old_roots_except_allowlisted(self):
        self.config("v2")
        write(self.root / "notes.md", "see pipeline/features/x")
        write(self.root / "docs" / "history" / "old.md", "pipeline/features/y")
        r = paths_check.check_paths(self.root)
        self.assertFalse(r["passed"])
        self.assertEqual([h.split(":")[0] for h in r["old_root_hits"]], ["notes.md"])
    def test_product_tokens_under_framework_root(self):
        self.config("legacy")
        write(self.root / "ai-sdlc" / "skill.md", "Uses the Invoice table")
        write(self.root / "ai-sdlc" / "docs" / "history" / "h.md", "AcmeApp history")
        write(self.root / "other" / "p.md", "AcmeApp outside ai-sdlc")
        r = paths_check.check_paths(self.root)
        self.assertFalse(r["passed"])
        self.assertEqual([h.split(":")[0] for h in r["product_hits"]], ["ai-sdlc/skill.md"])
    def test_cli_on_real_repo_exits_zero(self):
        if resolver.layout(REAL) == "v2":
            self.skipTest("framework files name old roots until S3 moves them (ADR-012 D4)")
        p = subprocess.run([sys.executable, str(REAL / "scripts" / "pipeline.py"), "paths", "--check"],
                           capture_output=True, text=True, cwd=REAL)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("PATHS OK", p.stdout)
class ConfigSafetyTests(Repo):
    def test_config_adds_protection_but_cannot_remove_it(self):
        write(self.root / "pipeline" / "config" / "paths.json", json.dumps({"layout": "legacy", "protected": ["^extra/"]}))
        got = resolver.protected_patterns(self.root)
        self.assertIn("^extra/", got)
        for p in resolver.DEFAULT_PROTECTED:
            self.assertIn(p, got)
    def test_unreadable_config_leaves_the_builtin_list(self):
        write(self.root / "pipeline" / "config" / "paths.json", "{ not json")
        self.assertEqual(resolver.protected_patterns(self.root), resolver.DEFAULT_PROTECTED)
    def test_pushscan_allow_is_protected_kadr006(self):
        from pipeline_tools import guard_shell
        self.assertTrue(guard_shell.is_protected(".pushscan-allow"))
        self.assertFalse(guard_shell.is_protected("docs/pushscan-allow-notes.md"))

    def test_config_folder_is_protected(self):
        from pipeline_tools import guard_shell
        self.assertTrue(guard_shell.is_protected("pipeline/config/paths.json"))
        self.assertTrue(guard_shell.is_protected("ai-sdlc/config/paths.json"))
        self.assertFalse(guard_shell.is_protected("pipeline/features/feature-1-x.md"))
    def test_real_config_matches_builtin_layouts(self):
        for rel in resolver.CONFIG_CANDIDATES:
            f = REAL / rel
            if f.is_file():
                data = json.loads(f.read_text(encoding="utf-8-sig"))
                self.assertEqual(data["layouts"]["legacy"], resolver.LEGACY)
                self.assertEqual(data["layouts"]["v2"], resolver.V2)
                return
        self.skipTest("no config file in the real repo")
    def test_empty_path_map_fails_the_old_root_check(self):
        set_layout(self.root, "v2")
        r = paths_check.check_paths(self.root)
        self.assertFalse(r["passed"])
        self.assertTrue(any("path-map.txt" in h for h in r["old_root_hits"]))
    def test_path_built_from_parts_is_found(self):
        set_layout(self.root, "v2")
        write(self.root / "pipeline" / "config" / "path-map.txt", "pipeline/plans\n")
        write(self.root / "pipeline" / "config" / "path-allowlist.txt", "pipeline/config/*\n")
        write(self.root / "code.py", 'p = root / "pipeline" / "plans" / "x"')
        r = paths_check.check_paths(self.root)
        self.assertEqual([h.split(":")[0] for h in r["old_root_hits"]], ["code.py"])
if __name__ == "__main__":
    unittest.main()
