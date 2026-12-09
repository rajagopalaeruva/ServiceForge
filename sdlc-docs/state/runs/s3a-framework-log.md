# S3a framework layer log (ADR-012)

Starting commit `31a28ce` (tag `pre-S3a`), branch `stage/S3a`, 2026-12-10. Plan digest 01c5a9f91a79989b.

## Checks

* PASS: baseline commands guard-selftest     exit 0   0 FAIL line(s)                           ok | python unit tests  exit 0   303 tests, OK                            ok | memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok | MATCHES BASELINE: yes
* PASS: paths --check exits 0 ok
* PASS: init --check (installed copies equal sources) INIT OK (63 installed files equal their source)
* PASS: aisdlc policy --validate POLICY OK
* PASS: aisdlc scopes --check SCOPES OK
* PASS: state check on every workflow all valid
* PASS: old framework folders hold no files none
* PASS: memory record ids: none lost; only ADR-015 is new 31 ids; lost []; new ['mem-x-adr-015']
* PASS: memory source paths resolve all resolve
* PASS: relative links: no new breaks beyond the dry run 0 predicted new breaks present, none unexpected
* PASS: layer manifest --layout v2 exits 0   product      77 |   mixed        3 |   UNCLASSIFIED 0

## Relative links broken by the moves (known breaks, ADR-012 D3)

none

## Known breakage

* `.github/hooks/guard.json` still calls `python scripts/pipeline.py`, which no longer exists: the Copilot guard does not work until ADR-010 is decided.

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
python unit tests  exit 0   203 tests, OK                            ok
memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok
MATCHES BASELINE: yes
```

