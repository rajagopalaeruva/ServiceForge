// `design-check`: asserts the B1 / B2 design checklist on a live store and returns a pass/fail table.
// Read-only. Statuses: PASS, WARN (not counted as a failure), FAIL, DEVIATION (a failed check the owner has listed
// in design-deviations.json, with the reason), SKIP.
import fs from "node:fs";
import path from "node:path";
import { evaluate } from "./retain.mjs";
import { validateRecord, TYPE_TAGS } from "./record.mjs";
import { retrieve } from "./core.mjs";
import { BUDGET_TOKENS, RESERVE_TOKENS, WEIGHTS } from "./config.mjs";

const SOURCE_PROBLEM = /^(source file not found|anchor not found|source_path leaves)/;
const STORE_KINDS = ["json", "qdrant", "chroma"];

/** Does this source_path come from one of the configured source kinds? Returns the kind or "". */
export function sourceKind(sourcePath, sources) {
  const file = String(sourcePath).split("#")[0];
  for (const s of sources) {
    if ((s.kind === "decision-log" || s.kind === "rule") && file === s.path) return s.kind;
    if (s.kind === "adr-index" && path.posix.dirname(file) === path.posix.dirname(s.path) && /\/ADR-\d+[^/]*\.md$/.test(file)) return s.kind;
    if (s.kind === "bug-dir" && file.startsWith(`${s.dir}/`) && file.endsWith("/bug.md")) return s.kind;
    if (s.kind === "audit-log" && file.startsWith(`${s.dir}/`) && file.endsWith("/audit.md")) return s.kind;
  }
  return "";
}

/** Hook files (JSON) under the given folders, and any single file given directly (for example the orchestrator guide), that run a memory query or the scripted `pipeline.py memory-brief` step. */
const INJECTION_PATTERN = /cli\.mjs\s+query|pipeline\.py\s+memory-brief/;
export function injectionHooks(hookDirs) {
  const found = [];
  for (const d of hookDirs) {
    if (!fs.existsSync(d)) continue;
    if (fs.statSync(d).isFile()) {
      if (INJECTION_PATTERN.test(fs.readFileSync(d, "utf8"))) found.push(d);
      continue;
    }
    for (const f of fs.readdirSync(d)) {
      if (!f.endsWith(".json")) continue;
      const text = fs.readFileSync(path.join(d, f), "utf8");
      if (INJECTION_PATTERN.test(text)) found.push(path.join(d, f));
    }
  }
  return found;
}

/**
 * store: opened store (all() and query()). sources: the sources array of extract-sources.json.
 * opts: { storeKind, repoRoot, golden: {namespace, asOf, queries[]} | null, deviations: [{id, reason}], hookDirs, retrievalLog }
 */
export async function designCheck(store, sources, opts) {
  const { storeKind = "json", repoRoot, golden = null, deviations = [], hookDirs = [], retrievalLog } = opts;
  const rows = [];
  const add = (id, area, check, ok, detail, warnOnly = false) => {
    let status = ok ? "PASS" : (warnOnly ? "WARN" : "FAIL");
    if (status === "FAIL") {
      const dev = deviations.find(d => d.id === id);
      if (dev) { status = "DEVIATION"; detail = `${detail} | listed deviation: ${dev.reason}`; }
    }
    rows.push({ id, area, check, status, detail });
  };
  const skip = (id, area, check, detail) => rows.push({ id, area, check, status: "SKIP", detail });
  const list = ids => (ids.length ? `${ids.length}: ${ids.slice(0, 5).join(", ")}${ids.length > 5 ? ", ..." : ""}` : "none");

  const records = await store.all();

  // Write path (B1 retain/discard, B2 segment 3)
  const form = [], source = [], kinds = [];
  for (const r of records) {
    const v = evaluate(r, { existing: [], repoRoot });
    const own = v.reasons.filter(x => !SOURCE_PROBLEM.test(x));
    if (own.length) form.push(`${r.id} (${own[0]})`);
    if (v.reasons.some(x => SOURCE_PROBLEM.test(x))) source.push(r.id);
    if (!sourceKind(r.source_path, sources)) kinds.push(r.id);
  }
  add("W1", "write path", `no raw dumps: every record has provenance fields and a 25 to 600 character summary that passes the retain filter (${records.length} records)`, form.length === 0, list(form));
  add("W2", "write path", "every record's source_path comes from a configured source kind", kinds.length === 0, list(kinds));
  add("W3", "write path", "every source file and anchor still exists in this checkout", source.length === 0, list(source), true);
  const badTag = records.filter(r => !TYPE_TAGS.includes(r.type_tag) || validateRecord(r).length).map(r => r.id);
  add("W4", "write path", "every record has a type tag from the allowed list", badTag.length === 0, list(badTag));

  // Store (B1 store type per fact type, B2 segment 4)
  add("S1", "store", `store type is a supported kind (in use: ${storeKind})`, STORE_KINDS.includes(storeKind), `supported: ${STORE_KINDS.join(", ")}`);
  const types = [...new Set(records.map(r => r.type_tag))].sort();
  const s2 = deviations.find(d => d.id === "S2");
  rows.push({ id: "S2", area: "store", check: "store layout (B1 maps one store type to each fact type)", status: "INFO",
    detail: `one ${storeKind} store holds the type tags in use: ${types.join(", ") || "(empty)"}${s2 ? ` | listed deviation: ${s2.reason}` : ""}` });

  // Read path (B1 hybrid retrieval, B2 segment 5)
  const sum = Object.values(WEIGHTS).reduce((a, b) => a + b, 0);
  add("R1", "read path", "ranking weights sum to 1 and use both relevance and recency", Math.abs(sum - 1) < 1e-9 && WEIGHTS.relevance > 0 && WEIGHTS.recency > 0, `relevance ${WEIGHTS.relevance}, recency ${WEIGHTS.recency}, importance ${WEIGHTS.importance}`);
  add("R2", "read path", "the token ceiling is enforced in code with a reserve below it", BUDGET_TOKENS > 0 && RESERVE_TOKENS < BUDGET_TOKENS, `budget ${BUDGET_TOKENS}, reserve ${RESERVE_TOKENS}`);
  if (!golden) skip("R3", "read path", "every golden query stays within the ceiling", "no golden file given (--golden)");
  else {
    const over = [];
    for (const q of golden.queries) {
      const r = await retrieve(store, {
        namespace: golden.namespace, asOf: q.asOf ?? golden.asOf, features: q.features ?? golden.features ?? [1, "all"],
        includeHistory: Boolean(q.includeHistory), budget: BUDGET_TOKENS, text: q.text,
      });
      if (r.tokens > BUDGET_TOKENS) over.push(`${q.id} (${r.tokens})`);
    }
    add("R3", "read path", `every golden query stays within the ceiling (${golden.queries.length} queries)`, over.length === 0, list(over));
  }

  // Injection (B1 progressive disclosure, B2 segment 5)
  // Probe: one real query on the store, once without history at today's date and once at the earliest record date.
  const byId = new Map(records.map(r => [r.id, r]));
  const probeText = golden?.queries?.[0]?.text ?? (records[0] ? [...(records[0].keywords ?? []), ...records[0].summary.split(/\s+/).slice(0, 6)].join(" ") : "");
  const probeNs = golden?.namespace ?? records[0]?.namespace;
  const probe = asOf => retrieve(store, { namespace: probeNs, asOf, features: ["all", ...new Set(records.map(r => r.feature))], includeHistory: false, budget: BUDGET_TOKENS, text: probeText });
  if (!records.length) {
    skip("I1", "injection", "memory is read on demand with a budget, not loaded whole", "store is empty");
    skip("R4", "read path", "hard filters hold in the injected block", "store is empty");
  } else {
    const today = new Date().toISOString().slice(0, 10);
    const early = records.map(r => r.timestamp).sort()[0];
    const [now, past] = [await probe(today), await probe(early)];
    add("I1", "injection", "memory is read on demand with a budget, not loaded whole", now.tokens <= BUDGET_TOKENS && (records.length < 5 || now.items.length < records.length),
      `probe returned ${now.items.length} of ${records.length} records in ${now.tokens}/${BUDGET_TOKENS} tokens`);
    const bad = [];
    for (const [r, asOf] of [[now, today], [past, early]]) {
      for (const i of r.items) {
        const rec = byId.get(i.id);
        if (!rec) bad.push(`${i.id} (unknown)`);
        else if (rec.status === "superseded") bad.push(`${i.id} (superseded)`);
        else if (rec.namespace !== probeNs) bad.push(`${i.id} (namespace)`);
        else if (rec.timestamp > asOf) bad.push(`${i.id} (after as-of ${asOf})`);
      }
    }
    add("R4", "read path", "hard filters hold in the injected block: no superseded record, other namespace, or record after the as-of date", bad.length === 0, list(bad));
  }
  const hooks = injectionHooks(hookDirs);
  add("I2", "injection", "injection runs at stage start by a hook or a scripted orchestrator step, so no agent has to remember to ask", hooks.length > 0, hooks.length ? hooks.join(", ") : "no hook file or orchestrator step runs `cli.mjs query` or `pipeline.py memory-brief`; only the Stop hook (sync) exists");

  // Feedback (B1 write / read / inject / feedback loop)
  const logged = retrievalLog && fs.existsSync(retrievalLog) ? fs.readFileSync(retrievalLog, "utf8").split("\n").filter(Boolean).length : 0;
  add("F1", "feedback", "retrievals are logged (ids and counts), so use can be reviewed", logged > 0, `${logged} logged queries`, true);

  return rows;
}

export function formatTable(rows) {
  const out = rows.map(r => `${r.id.padEnd(3)} ${r.status.padEnd(9)} ${r.area.padEnd(10)} ${r.check}\n${" ".repeat(14)}${r.detail}`);
  const count = s => rows.filter(r => r.status === s).length;
  out.push(`\n${count("PASS")} pass, ${count("WARN")} warn, ${count("DEVIATION")} deviation, ${count("INFO")} info, ${count("SKIP")} skip, ${count("FAIL")} fail`);
  return out.join("\n");
}
