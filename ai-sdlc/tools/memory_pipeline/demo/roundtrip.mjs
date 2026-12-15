// Scripted memory round trip for the recorded demo (B2 hands-on: write a decision, retrieve it later, confirm it is injected within budget).
// No LLM. Runs the real CLI on a temporary copy of the pipeline and a scratch repo: the real decision logs and stores are never touched.
//   node ai-sdlc/tools/memory_pipeline/demo/roundtrip.mjs [--keep] [--quiet]
// Exit 0 when every step behaves as expected, 1 otherwise.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const here = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(here, "..", "src");
const keep = process.argv.includes("--keep");
const quiet = process.argv.includes("--quiet");
const say = s => { if (!quiet) console.log(s); };

const root = fs.mkdtempSync(path.join(os.tmpdir(), "memdemo-"));
const NS = "demo:main:dev";
const ASOF = "2026-12-15";
const TASK = "Reserve parts for a booked job without breaking the technician's booked slot and travel buffer";
const write = (rel, text) => { const f = path.join(root, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text, "utf8"); return f; };

// Scratch repo: the pipeline source copied to the layout config.mjs expects, one decision log, one sources file.
fs.cpSync(SRC, path.join(root, "ai-sdlc", "tools", "memory_pipeline", "src"), { recursive: true });
const LOG = "sdlc-docs/state/workflows/feature-001/decisions.md";
const head = "# Feature 1 - Decision Log (scratch copy for the demo)\n\n";
const buffer = "## Decision: standard travel buffer per job is 45 minutes\n\n**What was decided:** every booked job reserves its own start and end time plus a 45-minute travel buffer on the technician's calendar. Recorded 2026-11-11.\n\n";
write(LOG, head + buffer);
write("sdlc-docs/memory/config/extract-sources.json", JSON.stringify({
  namespace: NS, sources: [{ kind: "decision-log", path: LOG, feature: 1, defaultDate: "2026-11-11", dateNote: "demo" }],
}, null, 2));
const state = path.join(root, "memory");
const CLI = path.join(root, "ai-sdlc", "tools", "memory_pipeline", "src", "cli.mjs");
const env = { ...process.env, MEMORY_STATE_DIR: state, MEMORY_CALLER: "demo-roundtrip" };
const run = args => { const r = spawnSync(process.execPath, [CLI, ...args], { env, encoding: "utf8", timeout: 60000 }); return { code: r.status, out: (r.stdout || "") + (r.stderr || "") }; };

const results = [];
function step(n, title, args, check, { echo = true, see = "", expect = "", after = null } = {}) {
  say(`\n=== Step ${n}: ${title}`);
  if (see) say(`You should see: ${see}`);
  if (args) say(`$ node ai-sdlc/tools/memory_pipeline/src/cli.mjs ${args.filter(a => a !== "--json").map(a => (/\s/.test(a) ? `"${a}"` : a)).join(" ")}${args.includes("--json") ? "   (the script reads the JSON form of this output)" : ""}`);
  const r = args ? run(args) : { code: 0, out: "" };
  if (echo && r.out.trim()) say(r.out.trimEnd());
  const problem = check(r);
  if (after) { try { after(r); } catch { /* the check already reported it */ } }
  results.push({ n, title, ok: !problem, problem });
  say(problem ? `FAIL: ${problem}` : `ok (exit ${r.code}${expect ? `, expected: ${expect}` : ""})`);
  return r;
}

const NEW_ID = "mem-x-f1-parts-reservation-must-respect-the-buffered-booking-interval";

try {
  say(`Scratch repo: ${root}\n(the real decision logs and memory stores are not read or written)`);

  step(1, "baseline: sync the scratch decision log (what the Stop hook does after a turn)", ["sync"],
    r => (r.code === 0 && /added 1/.test(r.out) ? "" : "expected exit 0 and 'added 1'"),
    { see: "one record added, the existing 45-minute buffer decision." });

  step(2, "write a decision: append it to the scratch decisions.md", null, () => {
    const f = path.join(root, LOG);
    fs.appendFileSync(f, "## Decision: parts reservation must respect the buffered booking interval\n\n**What was decided:** a parts reservation for a booked job is accepted only if the job's slot, including its 45-minute travel buffer, stays free for the same technician. Decided 2026-12-14.\n\n", "utf8");
    say(`appended to ${LOG}`);
    return "";
  });

  step(3, "stale: the store does not know the new decision yet (exit 3)", ["stale"],
    r => (r.code === 3 && r.out.includes(`+ ${NEW_ID}`) ? "" : "expected exit 3 and the new id marked '+'"),
    { see: "the new decision marked + (not in the store yet); nothing is written.", expect: "drift found" });

  step(4, "sync: write only what is new (idempotent)", ["sync"],
    r => (r.code === 0 && /added 1/.test(r.out) && /unchanged 1/.test(r.out) ? "" : "expected 'added 1' and 'unchanged 1'"),
    { see: "added 1 (the new decision), unchanged 1 (the old one is not rewritten)." });

  step(5, "query a later task: the decision comes back in the 500-token block, brief form", ["query", "--text", TASK, "--extracted", "--namespace", NS, "--as-of", ASOF, "--brief", "--json"],
    r => {
      let j; try { j = JSON.parse(r.out); } catch { return "output is not JSON"; }
      const ids = j.items.map(i => i.id);
      if (!ids.includes(NEW_ID)) return "the new decision was not injected";
      if (j.tokens > j.budget) return `block over budget: ${j.tokens}/${j.budget}`;
      return "";
    }, {
      echo: false, see: "the new decision first, one line per record, well under 500 tokens, with a score for each.",
      after: r => {
        const j = JSON.parse(r.out);
        say(`Block injected into the agent (${j.tokens}/${j.budget} estimated tokens):\n${j.block}\n\nScore breakdown:`);
        for (const i of j.items) say(`  ${i.id}  score ${i.score} = relevance ${i.relevance}, recency ${i.recency}, importance ${i.importance}`);
      },
    });

  step(6, "show: fetch the full record on demand (progressive disclosure)", ["show", "--id", NEW_ID, "--namespace", NS],
    r => (r.code === 0 && r.out.includes("including its 45-minute travel buffer") && r.out.includes("source: sdlc-docs/state/workflows/feature-001/decisions.md") ? "" : "expected the full summary and its source"),
    { see: "the full record: type, feature, status, date, source file and the whole summary." });

  step(7, "change the decision in the source (45 to 60 minutes), then stale reports it as changed", null, () => {
    const f = path.join(root, LOG);
    fs.writeFileSync(f, fs.readFileSync(f, "utf8").replace("including its 45-minute travel buffer", "including its 60-minute travel buffer"), "utf8");
    say("edited the decision text in the scratch decisions.md");
    return "";
  });
  step(8, "stale: drift is reported, nothing is written (exit 3)", ["stale"],
    r => (r.code === 3 && r.out.includes(`~ ${NEW_ID}`) ? "" : "expected exit 3 and the id marked '~'"),
    { see: "the edited decision marked ~ (changed); the store still holds the old text.", expect: "drift found" });
  step(9, "sync: write the change", ["sync"], r => (r.code === 0 && /changed 1/.test(r.out) ? "" : "expected 'changed 1'"),
    { see: "changed 1: the record is rewritten with the 60-minute text." });
  step(10, "stale after sync: store and source agree again", ["stale"], r => (r.code === 0 && /no change/.test(r.out) ? "" : "expected exit 0 and 'no change'"),
    { see: "no change; unchanged 2.", expect: "in sync" });

  const bad = results.filter(r => !r.ok);
  say(`\n${results.length - bad.length} of ${results.length} steps ok${keep ? `; scratch repo kept at ${root}` : ""}`);
  process.exitCode = bad.length ? 1 : 0;
} finally {
  if (!keep) fs.rmSync(root, { recursive: true, force: true });
}
