// Usage (from ai-sdlc/tools/memory_pipeline/):
//   node src/cli.mjs ingest [--seed <file>] [--reset]     load hand-written records through the Retain/Discard filter
//   node src/cli.mjs extract [--sources <file>] [--out <file>]   propose candidates from repo documents (read-only; prints a summary)
//   node src/cli.mjs sync [--sources <file>]               extract, then write only what is new or changed (idempotent)
//   node src/cli.mjs stale [--sources <file>]              report new / changed / removed records without writing; exit 3 if any, 0 if in sync
//   node src/cli.mjs design-check [--golden <file>] [--json]   check the extracted store against the B1/B2 design checklist; exit 5 on any FAIL
//   node src/cli.mjs show --id <record id> [--namespace ns]   print one record in full (the detail fetch after a --brief query)
//   query and golden print brief lines by default (id plus first sentence per record); [--full] gives the whole summary with source, status and date ([--brief] is accepted and changes nothing). Both take [--limit N] (store candidates, default 10)
//   node src/cli.mjs golden [--file <file>] [--json]       run the retrieval golden set on the extracted store (recall, must-not, ceiling); exit 6 if it fails
//   node src/cli.mjs query --text "<task text>" [--as-of YYYY-MM-DD] [--namespace ns] [--features 1,all]   (default 1,all; use --features 1,2,3,4,5,all to include later features)
//                          [--include-history] [--budget 500] [--json]
//   Each query appends one line (ids and counts, no text) to retrieval.log in the state folder; env MEMORY_CALLER names the caller.
// Store: --store json (default), chroma or qdrant. sync and stale default to the extracted store
// (memory_store.extracted.json, or the memory_extracted collection), never the hand-written replay seed.
// Add --extracted to query or any command to use the extracted store.
// Exit codes: 0 ok, 1 bad usage or input, 2 records discarded by the filter, 3 stale found drift, 4 sync busy (another writer holds the lock).
import fs from "node:fs";
import { DEFAULT_STORE_FILE, SEED_FILE, REPO_ROOT, REPLAY_AS_OF, REPLAY_NAMESPACE, BUDGET_TOKENS, EXTRACT_SOURCES_FILE, EXTRACTED_STORE_FILE, EXTRACTED_COLLECTION, SYNC_LOCK_FILE, SYNC_LOCK_MAX_AGE_MS, RETRIEVAL_LOG_FILE, DEVIATIONS_FILE, GOLDEN_FILE } from "./config.mjs";
import path from "node:path";
import { openStore } from "./open-store.mjs";
import { ingest } from "./retain.mjs";
import { retrieve } from "./core.mjs";
import { extractAll } from "./extract.mjs";
import { sync, hasDrift } from "./sync.mjs";
import { takeLock, releaseLock } from "./lock.mjs";
import { tsOf } from "./record.mjs";
import { designCheck, formatTable } from "./design-check.mjs";
import { runGolden, formatGolden } from "./golden.mjs";

function parse(argv) {
  const [cmd, ...rest] = argv;
  const opts = {};
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (!a.startsWith("--")) continue;
    const key = a.slice(2);
    const next = rest[i + 1];
    if (next === undefined || next.startsWith("--")) opts[key] = true;
    else { opts[key] = next; i++; }
  }
  return { cmd, opts };
}

const { cmd, opts } = parse(process.argv.slice(2));
const fail = (msg, code = 1) => { console.error(`error: ${msg}`); process.exit(code); };

const extractedMode = cmd === "sync" || cmd === "stale" || cmd === "design-check" || cmd === "golden" || cmd === "show" || Boolean(opts.extracted);
const store = await openStore(opts.store ?? "json", {
  file: opts.file ?? (extractedMode ? EXTRACTED_STORE_FILE : undefined),
  collection: opts.collection ?? (extractedMode ? EXTRACTED_COLLECTION : undefined),
});

const loadConfig = () => JSON.parse(fs.readFileSync(opts.sources ?? EXTRACT_SOURCES_FILE, "utf8"));

if (cmd === "extract") {
  const { candidates, skipped } = extractAll(loadConfig(), { repoRoot: REPO_ROOT });
  if (opts.out) fs.writeFileSync(opts.out, JSON.stringify({ records: candidates }, null, 2) + "\n", "utf8");
  console.log(`candidates ${candidates.length}, skipped ${skipped.length}${opts.out ? `, written to ${opts.out}` : ""}`);
  for (const c of candidates) console.log(`  ${c.id}  ${c.status}  ${c.timestamp}${c.note ? " (date assumed)" : ""}`);
  for (const s of skipped) console.log(`  skipped ${s.source}: ${s.reason}`);
} else if (cmd === "sync" || cmd === "stale") {
  const config = loadConfig();
  const { candidates } = extractAll(config, { repoRoot: REPO_ROOT });
  // sync writes, so it takes the same lock as the Stop hook worker. stale only reads.
  const token = cmd === "sync" ? takeLock(SYNC_LOCK_FILE, { maxAgeMs: SYNC_LOCK_MAX_AGE_MS }) : null;
  if (cmd === "sync" && !token) fail(`another sync is running (lock file ${SYNC_LOCK_FILE}); try again in a moment`, 4);
  let r;
  try { r = await sync(store, candidates, { repoRoot: REPO_ROOT, dryRun: cmd === "stale", namespace: config.namespace }); }
  finally { releaseLock(SYNC_LOCK_FILE, token); }
  const verb = cmd === "stale" ? "would be marked" : "marked";
  console.log(`${cmd}: ${hasDrift(r) ? `added ${r.added.length}, changed ${r.changed.length}, removed from source ${r.removed.length}` : "no change"}; unchanged ${r.unchanged}`);
  for (const id of r.added) console.log(`  + ${id}`);
  for (const id of r.changed) console.log(`  ~ ${id}`);
  for (const id of r.removed) console.log(`  - ${id} (source section gone; ${verb} superseded, record kept)`);
  for (const d of r.discarded) console.log(`  discarded ${d.id}: ${d.reasons.join("; ")}`);
  if (r.discarded.length) process.exitCode = 2;
  if (cmd === "stale" && hasDrift(r)) process.exitCode = 3;
} else if (cmd === "design-check") {
  const sources = loadConfig().sources;
  const golden = opts.golden && opts.golden !== true ? JSON.parse(fs.readFileSync(opts.golden, "utf8")) : null;
  const deviations = fs.existsSync(DEVIATIONS_FILE) ? JSON.parse(fs.readFileSync(DEVIATIONS_FILE, "utf8")).deviations : [];
  const rows = await designCheck(store, sources, {
    storeKind: opts.store ?? "json", repoRoot: REPO_ROOT, golden, deviations,
    hookDirs: [path.join(REPO_ROOT, ".kiro", "hooks"), path.join(REPO_ROOT, "ai-sdlc", "hooks", "kiro"), path.join(REPO_ROOT, "ai-sdlc", "agents", "orchestrator-agent.md")],
    retrievalLog: RETRIEVAL_LOG_FILE,
  });
  console.log(opts.json ? JSON.stringify(rows, null, 2) : formatTable(rows));
  if (rows.some(r => r.status === "FAIL")) process.exitCode = 5;
} else if (cmd === "show") {
  if (!opts.id || opts.id === true) fail("--id is required");
  const ns = opts.namespace ?? REPLAY_NAMESPACE;
  const rec = (await store.all()).find(r => r.id === opts.id && r.namespace === ns);
  if (!rec) fail(`no record "${opts.id}" in namespace ${ns}`);
  console.log(`[${rec.id}] ${rec.type_tag}, feature ${rec.feature}, ${rec.status}, ${rec.timestamp}, importance ${rec.importance}`);
  console.log(`source: ${rec.source_path}`);
  console.log(rec.summary);
  if (rec.supersedes) console.log(`supersedes: ${rec.supersedes}`);
} else if (cmd === "golden") {
  const golden = JSON.parse(fs.readFileSync(opts.file && opts.file !== true ? opts.file : GOLDEN_FILE, "utf8"));
  if (opts.split && opts.split !== true) golden.queries = golden.queries.filter(q => q.split === opts.split);   // tuning looks at tune only
  golden.disclosure = opts.full ? "full" : (golden.disclosure ?? "brief");   // brief is the default injection format; --full gives the old one
  if (opts.limit && opts.limit !== true) golden.limit = Number(opts.limit);
  const res = await runGolden(store, golden);
  console.log(opts.json ? JSON.stringify(res, null, 2) : formatGolden(res));
  if (!res.summary.pass) process.exitCode = 6;
} else if (cmd === "ingest") {
  if (opts.reset) await store.reset();
  const records = JSON.parse(fs.readFileSync(opts.seed ?? SEED_FILE, "utf8")).records;
  const res = await ingest(store, records, { repoRoot: REPO_ROOT });
  console.log(`written ${res.written.length}, discarded ${res.discarded.length}`);
  for (const d of res.discarded) console.log(`  discarded ${d.id}: ${d.reasons.join("; ")}`);
} else if (cmd === "query") {
  if (!opts.text || opts.text === true) fail("--text is required");
  const budget = opts.budget === undefined ? BUDGET_TOKENS : (/^\d+$/.test(String(opts.budget)) ? Number(opts.budget) : NaN);
  if (!Number.isInteger(budget) || budget < 1) fail(`--budget must be a positive whole number, got "${opts.budget}"`);
  const asOf = opts["as-of"] ?? REPLAY_AS_OF;
  try { tsOf(asOf); } catch (e) { fail(`--as-of: ${e.message}`); }
  const namespace = opts.namespace ?? REPLAY_NAMESPACE;
  const features = String(opts.features ?? "1,all").split(",").map(f => (f === "all" ? "all" : Number(f)));
  const r = await retrieve(store, {
    namespace,
    asOf,
    features,
    includeHistory: Boolean(opts["include-history"]),
    budget,
    text: opts.text,
    disclosure: opts.full ? "full" : "brief",   // brief is the default injection format (owner decision 2026-12-15); --full gives the old one
    ...(opts.limit && opts.limit !== true ? { limit: Number(opts.limit) } : {}),
  });
  // Retrieval log: which records a call returned. A write failure never fails the query.
  try {
    fs.mkdirSync(path.dirname(RETRIEVAL_LOG_FILE), { recursive: true });
    fs.appendFileSync(RETRIEVAL_LOG_FILE, JSON.stringify({
      at: new Date().toISOString(), caller: process.env.MEMORY_CALLER || "cli", namespace, features,
      ids: r.items.map(i => i.id), skipped: r.skipped.map(s => s.id), rejected: r.rejected.length, tokens: r.tokens, budget: r.budget,
    }) + "\n");
  } catch (e) { console.error(`retrieval log not written: ${e.message}`); }
  if (opts.json) console.log(JSON.stringify(r, null, 2));
  else {
    console.log(r.block || "(nothing relevant found; nothing injected)");
    console.log(`\n${r.tokens}/${r.budget} estimated tokens (characters / 4). skipped: ${r.skipped.map(s => s.id).join(", ") || "none"}; rejected by filter: ${r.rejected.length}`);
  }
} else {
  console.log("commands: ingest | extract | sync | stale | query  (see the header of src/cli.mjs)");
  process.exitCode = 1;
}
