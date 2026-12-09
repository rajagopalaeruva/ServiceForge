# S1a resolver log (ADR-012)

Starting commit `3a3a01d` (tag `pre-S1`), branch `stage/S1`, 2026-12-09.

## Edited
* `scripts/pipeline_tools/common.py`
* `scripts/pipeline_tools/adr_guard.py`
* `scripts/pipeline_tools/gates.py`
* `scripts/pipeline_tools/plan.py`
* `scripts/pipeline_tools/status.py`
* `scripts/pipeline_tools/traceability.py`
* `scripts/pipeline_tools/guard_shell.py`
* `scripts/pipeline.py`
* `tools/memory_pipeline/src/config.mjs`

## New
* `pipeline/config/memory-project.json`
* `pipeline/config/path-allowlist.txt`
* `pipeline/config/path-map.txt`
* `pipeline/config/paths.json`
* `pipeline/config/product-exclusions.txt`
* `pipeline/config/product-tokens.txt`
* `scripts/pipeline_tools/paths_check.py`
* `scripts/pipeline_tools/resolver.py`
* `scripts/tests/test_resolver.py`

## Checks
* PASS: python unit tests Ran 190 tests in 27.799s |  | OK
* PASS: guard-selftest guard-selftest: PASS
* PASS: paths --check PATHS OK.

## Baseline before
```
status f1          exit 0   0 FAIL line(s)                           ok
gate f1            exit 1   2 FAIL line(s)                           ok
plan f1            exit 1   1 FAIL line(s)                           ok
traceability f1    exit 0   0 FAIL line(s)                           ok
status f2          exit 0   0 FAIL line(s)                           ok
gate f2            exit 1   1 FAIL line(s)                           ok
plan f2            exit 0   0 FAIL line(s)                           ok
traceability f2    exit 1   1 FAIL line(s)                           ok
guard-selftest     exit 0   0 FAIL line(s)                           ok
python unit tests  exit 0   169 tests, OK                            ok
memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok
MATCHES BASELINE: yes
```
## Baseline after
```
status f1          exit 0   0 FAIL line(s)                           ok
gate f1            exit 1   2 FAIL line(s)                           ok
plan f1            exit 1   1 FAIL line(s)                           ok
traceability f1    exit 0   0 FAIL line(s)                           ok
status f2          exit 0   0 FAIL line(s)                           ok
gate f2            exit 1   1 FAIL line(s)                           ok
plan f2            exit 0   0 FAIL line(s)                           ok
traceability f2    exit 1   1 FAIL line(s)                           ok
guard-selftest     exit 0   0 FAIL line(s)                           ok
python unit tests  exit 0   190 tests, OK                            ok
memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok
MATCHES BASELINE: yes
```
