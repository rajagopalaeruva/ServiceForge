import { describe, it, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { JsonStore } from "../src/stores/json-store.mjs";
import { runGolden } from "../src/golden.mjs";
import { GOLDEN_FILE, EXTRACTED_STORE_FILE } from "../src/config.mjs";

const dir = fs.mkdtempSync(path.join(os.tmpdir(), "memtest-golden-"));
after(() => fs.rmSync(dir, { recursive: true, force: true }));

const NS = "ns:main:dev";
const rec = (id, summary, extra = {}) => ({
  id, namespace: NS, feature: 1, type_tag: "decision", status: "current", source_task: "t", source_path: "AGENTS.md",
  timestamp: "2026-11-11", ts: 20261111, importance: 2, summary, keywords: [], ...extra,
});
async function store(records) {
  const s = new JsonStore(path.join(dir, `g${Math.random()}.json`));
  for (const r of records) await s.write(r);
  return s;
}
const base = { namespace: NS, asOf: "2026-12-15", threshold: { meanRecall: 0.8, holdOutGap: 0.1, mustNotViolations: 0 } };

describe("golden set runner", () => {
  const records = [
    rec("buffer", "Every booked job keeps a 45 minute travel buffer after its end time."),
    rec("lock", "One lock serialises every stock change of the parts service."),
    rec("old", "Historical approach: the travel buffer was ignored.", { status: "superseded" }),
  ];

  it("scores recall, finds nothing missed, and passes when thresholds hold", async () => {
    const g = { ...base, queries: [
      { id: "A", kind: "k", split: "tune", features: [1], text: "travel buffer booked job", mustHave: ["buffer"], mustNot: ["lock"] },
      { id: "B", kind: "k", split: "hold", features: [1], text: "lock stock change parts", mustHave: ["lock"], mustNot: ["buffer"] },
    ] };
    const r = await runGolden(await store(records), g);
    assert.deepEqual(r.rows.map(x => x.recall), [1, 1]);
    assert.equal(r.summary.pass, true);
  });

  it("counts returned records that are neither must-have nor optional, without failing the set", async () => {
    const g = { ...base, queries: [
      { id: "A", kind: "k", split: "tune", features: [1], text: "travel buffer booked job lock stock", mustHave: ["buffer"] },
      { id: "B", kind: "k", split: "hold", features: [1], text: "lock stock change parts", mustHave: ["lock"], optional: ["buffer"] },
    ] };
    const r = await runGolden(await store(records), g);
    assert.equal(r.rows[0].returned, 2);
    assert.equal(r.rows[0].other, 1, "lock is returned but not expected");
    assert.equal(r.summary.pass, true);
  });

  it("reports a missed must-have and a must-not violation, and fails the set", async () => {
    const g = { ...base, queries: [
      { id: "A", kind: "k", split: "tune", features: [1], text: "travel buffer booked job", mustHave: ["buffer", "ghost"], mustNot: ["buffer"] },
      { id: "B", kind: "k", split: "hold", features: [1], text: "lock stock change parts", mustHave: ["lock"] },
    ] };
    const r = await runGolden(await store(records), g);
    assert.deepEqual(r.rows[0].missed, ["ghost"]);
    assert.deepEqual(r.rows[0].violations, ["buffer"]);
    assert.equal(r.summary.pass, false);
    assert.equal(r.summary.checks.mustNot, false);
  });

  it("hiddenWithoutHistory: superseded ids show with history and must stay hidden without it", async () => {
    const g = { ...base, queries: [
      { id: "H", kind: "k", split: "hold", features: [1], includeHistory: true, hiddenWithoutHistory: true, text: "travel buffer ignored historical", mustHave: ["old"] },
    ] };
    const r = await runGolden(await store(records), g);
    assert.equal(r.rows[0].recall, 1);
    assert.deepEqual(r.rows[0].violations, []);
  });

  it("an overfit gap larger than the threshold fails the set", async () => {
    const g = { ...base, threshold: { meanRecall: 0, holdOutGap: 0.1, mustNotViolations: 0 }, queries: [
      { id: "A", kind: "k", split: "tune", features: [1], text: "travel buffer booked job", mustHave: ["buffer"] },
      { id: "B", kind: "k", split: "hold", features: [1], text: "travel buffer booked job", mustHave: ["ghost"] },
    ] };
    const r = await runGolden(await store(records), g);
    assert.equal(r.summary.checks.gap, false);
  });
});

// Live set on the extracted store. Skipped when the store or the golden file is absent (a fresh clone).
// Always asserted: the file is well formed, every id exists in the store, no must-not id appears, no query goes over the ceiling.
// Recall thresholds are asserted only with MEMORY_GOLDEN_STRICT=1 (the set is a measurement until retrieval is tuned).
const live = fs.existsSync(GOLDEN_FILE) && fs.existsSync(EXTRACTED_STORE_FILE);
describe("golden set on the extracted store", { skip: live ? false : "golden file or extracted store not present" }, () => {
  const golden = live ? JSON.parse(fs.readFileSync(GOLDEN_FILE, "utf8")) : null;
  const s = live ? new JsonStore(EXTRACTED_STORE_FILE) : null;

  it("has 10 queries, 6 tune and 4 hold, and every expected id exists in the store", async () => {
    assert.equal(golden.queries.length, 10);
    assert.equal(golden.queries.filter(q => q.split === "tune").length, 6);
    assert.equal(golden.queries.filter(q => q.split === "hold").length, 4);
    const have = new Set((await s.all()).map(r => r.id));
    const missing = golden.queries.flatMap(q => [...q.mustHave, ...(q.optional ?? []), ...(q.mustNot ?? [])]).filter(id => !have.has(id));
    assert.deepEqual(missing, []);
  });

  it("has no must-not violations and no query over the token ceiling", async () => {
    const r = await runGolden(s, golden);
    assert.equal(r.summary.violations, 0, JSON.stringify(r.rows.filter(x => x.violations.length)));
    assert.equal(r.summary.over, 0);
  });

  it("meets the recall thresholds (strict mode only)", { skip: process.env.MEMORY_GOLDEN_STRICT === "1" ? false : "set MEMORY_GOLDEN_STRICT=1" }, async () => {
    const r = await runGolden(s, golden);
    assert.equal(r.summary.pass, true, JSON.stringify(r.summary));
  });
});
