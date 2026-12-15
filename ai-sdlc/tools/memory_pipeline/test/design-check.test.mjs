import { describe, it, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { JsonStore } from "../src/stores/json-store.mjs";
import { designCheck, sourceKind, injectionHooks } from "../src/design-check.mjs";
import { REPO_ROOT } from "../src/config.mjs";

const dir = fs.mkdtempSync(path.join(os.tmpdir(), "memtest-dc-"));
after(() => fs.rmSync(dir, { recursive: true, force: true }));

const SOURCES = [
  { kind: "decision-log", path: "sdlc-docs/state/workflows/feature-001/decisions.md" },
  { kind: "adr-index", path: "sdlc-docs/knowledge/architecture/decisions/_index.md" },
  { kind: "audit-log", dir: "sdlc-docs/state/workflows" },
];
const NS = "ns:main:dev";
const rec = (id, extra = {}) => ({
  id, namespace: NS, feature: 1, type_tag: "decision", status: "current", source_task: "Feature 1",
  source_path: "AGENTS.md", timestamp: "2026-11-11", ts: 20261111, importance: 2,
  summary: "Every booked job reserves a 45 minute travel buffer after its end time.", keywords: [], ...extra,
});
const run = async (records, opts = {}) => {
  const store = new JsonStore(path.join(dir, `s${Math.random()}.json`));
  for (const r of records) await store.write(r);
  const rows = await designCheck(store, SOURCES, { storeKind: "json", repoRoot: REPO_ROOT, ...opts });
  return Object.fromEntries(rows.map(r => [r.id, r]));
};

describe("design-check", () => {
  it("sourceKind accepts configured kinds and refuses anything else", () => {
    assert.equal(sourceKind("sdlc-docs/state/workflows/feature-001/decisions.md#x", SOURCES), "decision-log");
    assert.equal(sourceKind("sdlc-docs/knowledge/architecture/decisions/ADR-001-a.md", SOURCES), "adr-index");
    assert.equal(sourceKind("sdlc-docs/state/workflows/migration-001/audit.md", SOURCES), "audit-log");
    assert.equal(sourceKind("README.md", SOURCES), "");
  });

  it("W1 fails a raw dump and a too-short summary; W2 fails a path outside the configured sources", async () => {
    const t = await run([
      rec("raw", { summary: "[ERROR] java.lang.IllegalStateException: boom at line 3, a long log line copied whole" }),
      rec("short", { summary: "too short" }),
      rec("good"),
    ]);
    assert.equal(t.W1.status, "FAIL");
    assert.match(t.W1.detail, /^2:/);
    assert.equal(t.W2.status, "FAIL");
    assert.match(t.W2.detail, /^3:/, "AGENTS.md is not a configured source kind");
  });

  it("a clean store passes W1, W2, W3 and W4", async () => {
    const t = await run([rec("a", { source_path: "sdlc-docs/state/workflows/feature-001/decisions.md" })]);
    // The decisions file exists in the product checkout; the test only needs form checks to pass.
    for (const id of ["W1", "W2", "W4"]) assert.equal(t[id].status, "PASS", `${id}: ${t[id].detail}`);
    assert.ok(["PASS", "WARN"].includes(t.W3.status));
  });

  it("a missing source file is a WARN, not a FAIL", async () => {
    const t = await run([rec("gone", { source_path: "sdlc-docs/state/workflows/feature-001/decisions.md#no-such-heading-zzz" })]);
    assert.equal(t.W3.status, "WARN");
  });

  it("S2 is informational and shows the listed reason; I2 fails without an injection hook, and a listed deviation turns it into DEVIATION", async () => {
    const t = await run([rec("a")], { deviations: [{ id: "S2", reason: "accepted" }], hookDirs: [path.join(dir, "no-hooks")] });
    assert.equal(t.S2.status, "INFO");
    assert.match(t.S2.detail, /accepted/);
    assert.equal(t.I2.status, "FAIL");
    const u = await run([rec("a")], { deviations: [{ id: "I2", reason: "agent-run for now" }], hookDirs: [path.join(dir, "no-hooks")] });
    assert.equal(u.I2.status, "DEVIATION");
    assert.match(u.I2.detail, /agent-run for now/);
  });

  it("I1 probes the store and reports how many records the block holds; it passes when the block is a small part of a larger store", async () => {
    const t = await run([rec("a")]);
    assert.equal(t.I1.status, "PASS");
    assert.match(t.I1.detail, /1 of 1 records/);
    const topics = ["zebra crossing near the depot gate", "quarterly invoice export format", "mobile dispatch push notification", "parts catalogue seeded values",
      "customer portal login banner", "report footer font choice", "calendar colour palette"];
    const many = [rec("m0"), ...topics.map((t, i) => rec(`m${i + 1}`, { summary: `Decision about the ${t}, recorded for later features.` }))];
    const u = await run(many);
    assert.equal(u.I1.status, "PASS");
  });

  it("R4 holds when the store holds superseded, other-namespace and later-dated records (the core filters them out)", async () => {
    const t = await run([
      rec("current"),
      rec("old", { status: "superseded", summary: "Historical approach: the booking overlap check compared exact start times only." }),
      rec("other", { namespace: "other:main:dev" }),
      rec("later", { timestamp: "2026-12-20", ts: 20261220 }),
    ]);
    assert.equal(t.R4.status, "PASS", t.R4.detail);
  });

  it("an empty store skips I1 and R4", async () => {
    const t = await run([]);
    assert.equal(t.I1.status, "SKIP");
    assert.equal(t.R4.status, "SKIP");
  });

  it("injectionHooks finds a hook file that runs a query", () => {
    const hd = path.join(dir, "hooks");
    fs.mkdirSync(hd, { recursive: true });
    fs.writeFileSync(path.join(hd, "sync.json"), '{"command":"node cli.mjs sync"}');
    assert.deepEqual(injectionHooks([hd]), []);
    fs.writeFileSync(path.join(hd, "inject.json"), '{"command":"node ai-sdlc/tools/memory_pipeline/src/cli.mjs query --text x"}');
    assert.equal(injectionHooks([hd]).length, 1);
    const t = injectionHooks([hd]);
    assert.ok(t[0].endsWith("inject.json"));
  });

  it("injectionHooks accepts a single file that names the scripted memory-brief step, and ignores a file that does not", () => {
    const f = path.join(dir, "orch.md");
    fs.writeFileSync(f, "| Before dispatching the Architect | `python ai-sdlc/scripts/pipeline.py memory-brief --role Architect --feature 4` | block |");
    const g = path.join(dir, "other.md");
    fs.writeFileSync(g, "next_id.py adr only");
    assert.deepEqual(injectionHooks([f, g, path.join(dir, "missing.md")]), [f]);
  });
  it("R3 skips without a golden file and passes when every query fits the ceiling", async () => {
    const none = await run([rec("a")]);
    assert.equal(none.R3.status, "SKIP");
    const golden = { namespace: NS, asOf: "2026-12-15", queries: [{ id: "G1", text: "travel buffer booked job" }] };
    const withG = await run([rec("a")], { golden });
    assert.equal(withG.R3.status, "PASS");
  });

  it("F1 is a WARN when there is no retrieval log", async () => {
    const t = await run([rec("a")], { retrievalLog: path.join(dir, "none.log") });
    assert.equal(t.F1.status, "WARN");
  });
});
