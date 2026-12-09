# Brownfield Custom-Code Indexing

Use an existing code index to reduce broad file-grepping and repeated context loading, but never trust an index without checking its scope and freshness. Indexing is optional; correctness does not depend on a particular vendor or MCP server.

## 1. Detect and validate

For brownfield projects, check for repository-native symbol search, language server, ctags, SCIP/LSIF, a graph/index tool (for example Graphify), or a client-provided `custom-code-indexing` capability. Record tool name/version, indexed commit or timestamp, supported languages, exclusions, and whether dependencies/generated files are included.

If no index exists, or the index is stale/missing key paths, use targeted search and mark `index_status: unavailable|stale|partial`. Do not silently claim indexed exploration.

## 2. Query-first exploration

Before opening many files, query the index for:
- symbols/types/functions and definitions;
- references/callers/callees;
- dependency/import edges and related tests;
- configuration, API/contract entry points, and ownership boundaries.

Then open only the highest-value source, tests, and configuration files to verify results. The index guides navigation; source code and tests remain authoritative. Before edits, inspect nearby conventions for the exact files being changed rather than indiscriminately reading whole directories.

## 3. Keep it current

Prefer an index aligned to the checked-out commit. If the branch has changed since indexing, refresh incrementally if supported; otherwise treat it as stale and use direct search. After changes, update/rebuild only if supported and needed for subsequent units. Do not make index generation a blocking requirement for small changes.

## 4. Compare token/time cost

For brownfield runs, record index usage, query count, files opened, search calls, elapsed discovery time, and actual token counts when exposed. For a meaningful comparison, use comparable tasks and capture a baseline without index and a run with index. Do not infer token savings from file count alone; report actual measurements or `not available`.

Suggested metrics fields are defined in `examples/metrics.example.md`. Keep task scope, model/client, repository commit, and test criteria comparable. Do not run an artificial duplicate implementation in production code just to create a benchmark.
