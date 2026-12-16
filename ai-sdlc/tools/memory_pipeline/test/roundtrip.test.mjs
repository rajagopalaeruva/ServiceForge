// The scripted demo round trip runs end to end on a scratch repo and leaves no trace.
import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { PIPELINE_DIR, DEFAULT_STORE_FILE, EXTRACTED_STORE_FILE } from "../src/config.mjs";

const SCRIPT = path.join(PIPELINE_DIR, "demo", "roundtrip.mjs");
const mtime = f => (fs.existsSync(f) ? fs.statSync(f).mtimeMs : 0);

describe("demo round trip", () => {
  it("all 10 steps pass, the scratch repo is removed, and the real stores are not touched", () => {
    const before = [mtime(DEFAULT_STORE_FILE), mtime(EXTRACTED_STORE_FILE)];
    const left = () => fs.readdirSync(os.tmpdir()).filter(n => n.startsWith("memdemo-")).length;
    const dirsBefore = left();
    const r = spawnSync(process.execPath, [SCRIPT], { encoding: "utf8", timeout: 120000 });
    assert.equal(r.status, 0, r.stdout + r.stderr);
    assert.match(r.stdout, /10 of 10 steps ok/);
    assert.match(r.stdout, /Score breakdown:/);
    assert.equal(left(), dirsBefore, "the scratch repo is deleted");
    assert.deepEqual([mtime(DEFAULT_STORE_FILE), mtime(EXTRACTED_STORE_FILE)], before);
  });

  it("--keep leaves the scratch repo in place for inspection", () => {
    const r = spawnSync(process.execPath, [SCRIPT, "--keep", "--quiet"], { encoding: "utf8", timeout: 120000 });
    assert.equal(r.status, 0, r.stdout + r.stderr);
    const dirs = fs.readdirSync(os.tmpdir()).filter(n => n.startsWith("memdemo-")).map(n => path.join(os.tmpdir(), n));
    assert.ok(dirs.length >= 1);
    for (const d of dirs) fs.rmSync(d, { recursive: true, force: true });
  });
});
