// Golden retrieval set: runs each query and scores recall of the must-have ids and violations of the must-not ids.
// Read-only. The set is product data (sdlc-docs/memory/config/golden-set.json).
import { retrieve } from "./core.mjs";
import { BUDGET_TOKENS } from "./config.mjs";

const mean = xs => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
const round = n => Math.round(n * 1000) / 1000;

async function ask(store, golden, q, includeHistory) {
  return retrieve(store, {
    namespace: golden.namespace, asOf: q.asOf ?? golden.asOf, features: q.features ?? [1, "all"],
    includeHistory, budget: golden.budget ?? BUDGET_TOKENS, text: q.text,
    limit: q.limit ?? golden.limit, disclosure: q.disclosure ?? golden.disclosure,
  });
}

/** Returns { rows, summary }. A row: id, kind, split, recall, found, missed, violations, optionalFound, tokens, ok, note. */
export async function runGolden(store, golden) {
  const rows = [];
  for (const q of golden.queries) {
    const r = await ask(store, golden, q, Boolean(q.includeHistory));
    const ids = new Set(r.items.map(i => i.id));
    const found = q.mustHave.filter(id => ids.has(id));
    const missed = q.mustHave.filter(id => !ids.has(id));
    const violations = (q.mustNot ?? []).filter(id => ids.has(id));
    let note = "";
    if (q.hiddenWithoutHistory) {
      const plain = await ask(store, golden, q, false);
      const shown = q.mustHave.filter(id => plain.items.some(i => i.id === id));
      if (shown.length) { violations.push(...shown.map(id => `${id} (shown without history)`)); }
      note = "history check";
    }
    rows.push({
      id: q.id, kind: q.kind, split: q.split, recall: round(found.length / q.mustHave.length), found, missed, violations,
      optionalFound: (q.optional ?? []).filter(id => ids.has(id)),
      // Informational only: records in the block that are neither must-have nor optional.
      returned: r.items.length, other: r.items.filter(i => !q.mustHave.includes(i.id) && !(q.optional ?? []).includes(i.id)).length,
      tokens: r.tokens, budget: r.budget, note,
      ok: violations.length === 0 && r.tokens <= r.budget,
    });
  }
  const of = split => rows.filter(r => r.split === split);
  const t = golden.threshold ?? {};
  const tune = round(mean(of("tune").map(r => r.recall)));
  const hold = round(mean(of("hold").map(r => r.recall)));
  const violations = rows.reduce((n, r) => n + r.violations.length, 0);
  const over = rows.filter(r => r.tokens > r.budget).length;
  const checks = {
    tuneRecall: tune >= (t.meanRecall ?? 0.8),
    holdRecall: hold >= (t.meanRecall ?? 0.8),
    gap: tune - hold <= (t.holdOutGap ?? 0.1) + 1e-9,
    mustNot: violations <= (t.mustNotViolations ?? 0),
    ceiling: over === 0,
  };
  return { rows, summary: { tune, hold, violations, over, checks, pass: Object.values(checks).every(Boolean) } };
}

export function formatGolden({ rows, summary }) {
  const out = rows.map(r => `${r.id.padEnd(4)} ${r.split.padEnd(5)} recall ${r.recall.toFixed(2)}  tokens ${String(r.tokens).padStart(3)}/${r.budget}  other ${r.other}/${r.returned}  ${r.kind}` +
    `${r.missed.length ? `\n       missed: ${r.missed.join(", ")}` : ""}` +
    `${r.violations.length ? `\n       must-not violations: ${r.violations.join(", ")}` : ""}` +
    `${r.optionalFound.length ? `\n       optional found: ${r.optionalFound.join(", ")}` : ""}`);
  const c = summary.checks;
  out.push(`\nmean recall: tune ${summary.tune.toFixed(3)}, hold-out ${summary.hold.toFixed(3)}; must-not violations ${summary.violations}; over ceiling ${summary.over}`);
  out.push(`checks: tune recall ${c.tuneRecall ? "ok" : "FAIL"}, hold-out recall ${c.holdRecall ? "ok" : "FAIL"}, overfit gap ${c.gap ? "ok" : "FAIL"}, must-not ${c.mustNot ? "ok" : "FAIL"}, ceiling ${c.ceiling ? "ok" : "FAIL"}`);
  out.push(summary.pass ? "GOLDEN SET: PASS" : "GOLDEN SET: FAIL");
  return out.join("\n");
}
