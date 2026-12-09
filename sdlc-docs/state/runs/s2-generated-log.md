# S2 generated layer log (ADR-012, ADR-015)

Starting commit `eb9dafb` (tag `pre-S2`), branch `stage/S2`, 2026-12-09. Plan digest e5013c4136389669.

## Checks

* PASS: baseline commands python unit tests  exit 0   203 tests, OK                            ok | memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok | MATCHES BASELINE: yes
* PASS: status shows the slug feature 1: ok; feature 2: ok
* PASS: state check x6 all valid and consistent
* PASS: knowledge folders 8 folders present
* PASS: FR/NFR/AC/EC ids unchanged 60 ids; lost []; new []
* PASS: bug numbers unchanged ['BUG-001', 'BUG-002', 'BUG-003', 'BUG-004']
* PASS: memory record ids unchanged 30 ids; lost []; new []
* PASS: memory source paths resolve all resolve
* PASS: relative links 29 broken now, 29 expected from the dry run, none new
* PASS: layer manifest: no CROSS-LAYER none

## State between S2 and S3 (read before --apply)

S2 moves the records and flips the layout, but agents, skills, `AGENTS.md`, `CLAUDE.md`, the hook descriptions and Java comments
still name the old folders until S3 moves the framework files. Until then:
* Do not start a new feature, bug or ADR run. The spec, ADR and bug skills and ten agents write to `pipeline/features`,
  `pipeline/plans`, `pipeline/bugs`; the gates look in `sdlc-docs/state/workflows/<type>-NNN/`, so a new feature reports "no spec file".
* New product ADRs go to `sdlc-docs/knowledge/architecture/decisions/` and their "Features without ADRs" rows to the product index;
  framework ADRs stay in `pipeline/decisions/adr/` (config key `extra_adr_dirs`, removed in S3). The ADR skill still writes to the old index.
* `python scripts/pipeline.py paths --check` exits 1 under v2 (framework files name old roots); it is an S3 gate (ADR-012 D4).
* `next_id.py` prints v2 paths for new bugs and product ADRs while the bug skill text says `pipeline/bugs/`.
* `AGENTS.md`, the memory-sync hook description and `.pushscan-allow` name `pipeline/memory`; the memory tool itself reads the new folder.
* Deviations from the ADR text: no file is moved for `pipeline/validation/tester-agent/` (it has no tracked file); the three derived
  memory files (extracted store, sync.log, .sync.lock) are not moved, the hook rebuilds them; `pipeline/memory/.gitignore` stays and a copy is created in `sdlc-docs/memory/`.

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
python unit tests  exit 0   194 tests, OK                            ok
memory tests       exit 1   tests 171, pass 160, fail 7, skipped 4   ok
MATCHES BASELINE: yes
```

