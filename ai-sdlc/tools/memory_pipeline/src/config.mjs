import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));

// ai-sdlc/tools/memory_pipeline/src -> memory_pipeline -> tools -> ai-sdlc -> repo root
export const REPO_ROOT = path.resolve(here, "..", "..", "..", "..");
export const PIPELINE_DIR = path.resolve(here, "..");
// Project data and the memory folder come from the resolver config (ADR-012, Memory pointers).
// Defaults equal the pre-S1 values, so a missing config file changes nothing.
function readJson(file) {
  try { return JSON.parse(fs.readFileSync(file, "utf8").replace(/^\uFEFF/, "")); } catch { return {}; }
}
const PATHS = ["pipeline/config/paths.json", "ai-sdlc/config/paths.json"]
  .map((p) => path.resolve(REPO_ROOT, p)).filter((p) => fs.existsSync(p)).map(readJson)[0] ?? {};
const LAYOUT = process.env.PIPELINE_LAYOUT ?? PATHS.layout ?? "legacy";
const MEMORY_REL = PATHS.layouts?.[LAYOUT]?.memory_dir ?? (LAYOUT === "v2" ? "sdlc-docs/memory" : "pipeline/memory");
const PROJECT_FILES = ["pipeline/config/memory-project.json", "sdlc-docs/memory/config/memory-project.json"]
  .map((p) => path.resolve(REPO_ROOT, p));
const PROJECT = readJson(process.env.MEMORY_PROJECT_FILE ?? PROJECT_FILES.find((p) => fs.existsSync(p)) ?? "");
// Store and state files live in the memory folder from the resolver config (records, not code); see ADR-007.
export const MEMORY_DIR = path.resolve(REPO_ROOT, MEMORY_REL);
export const DEFAULT_STORE_FILE = path.resolve(MEMORY_DIR, "memory_store.json");
export const SEED_FILE = path.resolve(REPO_ROOT, PROJECT.seedFile ?? "sdlc-docs/memory/config/replay-seed.json");
// MEMORY_SOURCES_FILE and MEMORY_STATE_DIR exist so tests can run the hook without touching real files.
export const EXTRACT_SOURCES_FILE = process.env.MEMORY_SOURCES_FILE ?? path.resolve(REPO_ROOT, PROJECT.sourcesFile ?? "sdlc-docs/memory/config/extract-sources.json");
export const STATE_DIR = process.env.MEMORY_STATE_DIR ?? MEMORY_DIR;
// Extracted records live apart from the hand-written replay seed, so the two never mix.
export const EXTRACTED_STORE_FILE = path.join(STATE_DIR, "memory_store.extracted.json");
// The vector collection is per project, so two projects on one Qdrant or Chroma server do not share a collection:
// env MEMORY_COLLECTION, else "extractedCollection" in memory-project.json, else "memory_extracted".
export const EXTRACTED_COLLECTION = process.env.MEMORY_COLLECTION ?? PROJECT.extractedCollection ?? "memory_extracted";
// Stores the Stop hook writes to, in order: env MEMORY_SYNC_STORES (comma list), else "syncStores" (array) in memory-project.json, else "json".
// The JSON file is the local copy; add "qdrant" or "chroma" only when that server is running.
export const SYNC_STORES = (process.env.MEMORY_SYNC_STORES ?? (Array.isArray(PROJECT.syncStores) ? PROJECT.syncStores.join(",") : "json"))
  .split(",").map(s => s.trim()).filter(Boolean);
// Background sync (the Stop hook): log, lock, and how long a lock is trusted.
export const SYNC_LOG_FILE = path.join(STATE_DIR, "sync.log");
export const SYNC_LOCK_FILE = path.join(STATE_DIR, ".sync.lock");
export const SYNC_LOCK_MAX_AGE_MS = 120_000;
// One line per `query` call (ids and counts only, never the query text or record text). Git-ignored.
export const RETRIEVAL_LOG_FILE = path.join(STATE_DIR, "retrieval.log");
// Deliberate departures from the B1 / B2 design, each with a reason; `design-check` shows them as DEVIATION, not FAIL.
export const DEVIATIONS_FILE = path.join(PIPELINE_DIR, "design-deviations.json");
// Retrieval golden set (product data, like the seed and the sources file).
export const GOLDEN_FILE = path.resolve(REPO_ROOT, PROJECT.goldenFile ?? "sdlc-docs/memory/config/golden-set.json");

// Minimum cosine similarity for the vector stores (Chroma, Qdrant): a hit at or below it is not relevant and is dropped (finding F-7).
// 0.283 sits in the measured gap between the highest nonsense top hit (0.2798) and the lowest key-record score (0.2868);
// the gap is only 0.007 wide. Numbers and trade-off: memory-audit-resolution.md. The JSON store uses 0 (raw keyword overlap must be above 0).
export const MIN_COSINE = 0.283;

// Approved in memory-architecture.md, sections 7.3 and 7.4.
export const BUDGET_TOKENS = 500;
export const RESERVE_TOKENS = 100;
export const WEIGHTS = { relevance: 0.60, recency: 0.25, importance: 0.15 };
// Added to the score by type_tag. An episode (bug, audit) ranks below a rule or decision of equal relevance, recency and importance.
export const TYPE_ADJUST = { episode: -0.10 };
// "max" = divide by the best score (approved design, section 7.3). "minmax" = stretch best..worst to 1..0 (under trial).
// MEMORY_SCALING lets the test suite and experiments try minmax without changing code.
export const SCALING = process.env.MEMORY_SCALING ?? "max";

// Replay premise: Feature 2 spec v1.0 was baselined on 2026-11-12.
export const REPLAY_AS_OF = PROJECT.replay?.asOf ?? "2026-11-12";
export const REPLAY_NAMESPACE = PROJECT.replay?.namespace ?? "project:main:dev";
export const REPLAY_FEATURES = PROJECT.replay?.features ?? [1, "all"];
