// Progressive disclosure: brief lines (id plus first sentence) and the `show` detail fetch.
import { describe, it, after } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { retrieve } from "../src/core.mjs";
import { JsonStore } from "../src/stores/json-store.mjs";
import { PIPELINE_DIR } from "../src/config.mjs";

const NS = "ns:main:dev";
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "memtest-brief-"));
after(() => fs.rmSync(dir, { recursive: true, force: true }));

const LONG = "Serialise stock changes with one lock. " + "Every reservation, release and status change takes the lock first, then checks and applies in one step, so two requests never both see the last unit. ".repeat(3);
const rec = (id, extra = {}) => ({
  id, namespace: NS, feature: 2, type_tag: "decision", status: "current", source_task: "Feature 2",
  source_path: "AGENTS.md", timestamp: "2026-11-17", ts: 20261117, importance: 2, summary: LONG, keywords: ["lock", "stock"], ...extra,
});
const filters = { namespace: NS, asOf: "2026-12-15", features: [2], text: "lock stock reservation" };

describe("brief disclosure", () => {
  it("a brief line is the id and the first sentence, without source path or date; a non-current status is shown", async () => {
    const s = new JsonStore(path.join(dir, "a.json"));
    await s.write(rec("adr-a"));
    await s.write(rec("adr-b", { status: "proposed" }));
    const r = await retrieve(s, { ...filters, disclosure: "brief" });
    assert.match(r.block, /^MEMORY ns=ns:main:dev as_of=2026-12-15 n=02 brief; detail: cli\.mjs show --id <id>/);
    assert.match(r.block, /- \[adr-a\] Serialise stock changes with one lock\.$/m);
    assert.match(r.block, /- \[adr-b\] Serialise stock changes with one lock\. \(proposed\)$/m);
    assert.ok(!r.block.includes("source:"));
    assert.ok(!r.block.includes("2026-11-17"));
  });

  it("brief uses fewer tokens than full for the same records, and fits more of them", async () => {
    const s = new JsonStore(path.join(dir, "b.json"));
    for (let i = 0; i < 12; i++) await s.write(rec(`adr-${String(i).padStart(2, "0")}`));
    const full = await retrieve(s, { ...filters, limit: 12 });
    const brief = await retrieve(s, { ...filters, limit: 12, disclosure: "brief" });
    assert.ok(brief.items.length > full.items.length, `brief ${brief.items.length} vs full ${full.items.length}`);
    assert.ok(brief.tokens <= brief.budget);
  });

  it("a long first sentence is cut at a word boundary with three dots", async () => {
    const s = new JsonStore(path.join(dir, "c.json"));
    await s.write(rec("adr-long", { summary: `${"word ".repeat(80)}ends here. Second sentence.` }));
    const r = await retrieve(s, { ...filters, text: "word", disclosure: "brief" });
    const line = r.block.split("\n").find(l => l.startsWith("- [adr-long]"));
    assert.match(line, /\.\.\.$/);
    assert.ok(line.length < 200);
  });

  it("the default stays full: source path, status and date are present", async () => {
    const s = new JsonStore(path.join(dir, "d.json"));
    await s.write(rec("adr-a"));
    const r = await retrieve(s, filters);
    assert.match(r.block, /\(source: AGENTS\.md; current; 2026-11-17\)/);
  });
});

describe("cli query: brief is the default injection format", () => {
  const CLI = path.join(PIPELINE_DIR, "src", "cli.mjs");
  const state = fs.mkdtempSync(path.join(os.tmpdir(), "memtest-default-"));
  after(() => fs.rmSync(state, { recursive: true, force: true }));
  fs.writeFileSync(path.join(state, "memory_store.extracted.json"), JSON.stringify({ records: [rec("adr-a")] }));
  const query = (...extra) => {
    const r = spawnSync(process.execPath, [CLI, "query", "--text", "lock stock reservation", "--extracted", "--namespace", NS, "--as-of", "2026-12-15", "--features", "2", ...extra],
      { env: { ...process.env, MEMORY_STATE_DIR: state }, encoding: "utf8", timeout: 30000 });
    return { code: r.status, out: r.stdout, err: r.stderr };
  };
  it("no flag gives brief lines, --brief is the same, --full gives the whole summary with source, status and date", () => {
    const def = query();
    assert.equal(def.code, 0, def.err);
    assert.match(def.out, /brief; detail: cli\.mjs show --id <id>/);
    assert.match(def.out, /- \[adr-a\] Serialise stock changes with one lock\./);
    assert.ok(!def.out.includes("(source: AGENTS.md"), "no source path in a brief line");
    assert.equal(query("--brief").out.replace(/\d+\/\d+ estimated tokens.*/, ""), def.out.replace(/\d+\/\d+ estimated tokens.*/, ""));
    const full = query("--full");
    assert.equal(full.code, 0, full.err);
    assert.doesNotMatch(full.out, /brief; detail/);
    assert.match(full.out, /\(source: AGENTS\.md; current; 2026-11-17\)/);
  });
});
describe("cli show", () => {
  const CLI = path.join(PIPELINE_DIR, "src", "cli.mjs");
  const state = fs.mkdtempSync(path.join(os.tmpdir(), "memtest-show-"));
  after(() => fs.rmSync(state, { recursive: true, force: true }));
  const show = (...a) => {
    const r = spawnSync(process.execPath, [CLI, "show", ...a, "--namespace", NS], { env: { ...process.env, MEMORY_STATE_DIR: state }, encoding: "utf8", timeout: 30000 });
    return { code: r.status, out: r.stdout, err: r.stderr };
  };

  it("prints one record in full, and refuses a missing or unknown id", () => {
    fs.writeFileSync(path.join(state, "memory_store.extracted.json"), JSON.stringify({ records: [rec("adr-a")] }));
    const ok = show("--id", "adr-a");
    assert.equal(ok.code, 0, ok.err);
    assert.match(ok.out, /^\[adr-a\] decision, feature 2, current, 2026-11-17, importance 2/);
    assert.ok(ok.out.includes("Every reservation, release and status change"), "the full summary is printed");
    assert.equal(show().code, 1);
    const gone = show("--id", "nope");
    assert.equal(gone.code, 1);
    assert.match(gone.err, /no record "nope"/);
  });
});
