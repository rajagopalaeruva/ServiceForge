---
status: accepted
date: 2026-12-10
decision-makers: Rajagopal Aeruva
feature: all
drivers: []
supersedes:
---
# KADR-006: Record reviewed push-scan overrides in `.pushscan-allow`

Related: ADR-006 (push scanner; this KADR changes its output, its exit-2 cases and the decoding of the allow file), ADR-008 (guard; IR-8 protected files), ADR-013 and ADR-014 (hook and launcher), `ai-sdlc/docs/evidence/wave9-rehearsal-1-framework-problems.md` (GD-3, session item 69). Front matter: process ADR, so `drivers` is empty and `feature` is `all`. `decision-makers` stays empty until a human accepts it. The owner approved drafting this KADR on 2026-12-10 and chose the lean design (option A) after the review of revision 2 (recorded by the assistant on the owner's instruction). Accepted by Rajagopal Aeruva on 2026-12-10 in chat, after four independent reviews (recorded by the assistant on the owner's instruction; the owner sets status and decision-makers). Revision 4 answers the independent review of revision 3 (findings N1 to N11 and the proportionality notes). The numbers KADR-003 to KADR-005 are kept for the designs of delivery stages, approval records and agent write limits.

## Context and Problem Statement
`pipeline.py push` scans the commits a push would send. In rehearsal 1 it blocked the generated `.kiro/steering/sdlc/sdlc-core.md` (fixed as GD-2) and warned on prose. When a human reviews a finding and decides it is harmless there is no way to say so:
* `.pushscan-allow` takes file globs. A glob hides every finding for the file, including file-name rules, and has no reason, reviewer or date.
* An inline `pushscan:allow` skips every content rule on its line, including a private key header, with no record and no report.
* `pipeline.py push` has only `--json`, `--range` and `--strict`.
* The only remaining way to push was `git push --no-verify`, which skips the whole hook.

The decision to accept a finding then lives only in a chat or the audit text.

## Decision Drivers
* A reviewed decision is recorded where the next reviewer sees it, with a reason, a reviewer and a date.
* An override is as narrow as the finding: one rule, one exact path and one version of the file.
* A reviewed entry cannot hide a secret, and cannot hide a private key in a text file. The reviewer who adds an entry for a certificate or key file certifies that it holds no private key.
* Every override that is used is reported, and a used inline override on a BLOCK rule is visible to `--strict`.
* Existing `.pushscan-allow` files keep working for fake-secret fixtures.
* The scan fails closed on a line it does not understand, and the repair needs no `--no-verify`.
* No new dependency (Python standard library). Small enough to maintain.

## Considered Options
1. Keep the globs and use `git push --no-verify` for reviewed false positives.
2. Reviewed entries in `.pushscan-allow`, pinned to a rule, an exact path and a blob id, read from the working tree, plus limits on legacy globs and on the inline marker (chosen).
3. A command-line flag (`--allow RULE:PATH`): leaves no record.
4. Reviewed entries read from the base commit of the pushed range, so a push cannot carry its own entry. Rejected after review of revision 2: the hook range includes every unpushed commit, so an entry committed after the finding never applies without reordering history; "boundary commit" is ambiguous for merges, force pushes and new repositories; a broken base file blocks the push that repairs it; and it still needs no one to review the entry.

## Decision Outcome
Chosen: option 2.

**What can be overridden.** Two file-name rules only: `Personal steering (git-ignored by design)`, and `Key or certificate file` for paths ending in `.pem` or `.key`. For the second rule the content scan still runs on the file, so a PEM private key header is a BLOCK that no entry can hide. Keystore and PuTTY files (`.pfx`, `.p12`, `.jks`, `.keystore`, `.ppk`) have no content rule and cannot be overridden. A harmless keystore fixture has no reviewed route: take it out of the push, or push with `--no-verify` knowingly. This is an accepted limit; the driver about `--no-verify` covers only the repair of a broken allow file. `Environment file` is not overridable until a case appears. The WARN content rules are not overridable: they do not block the hook (it runs without `--strict`) and stay as noise. Never overridable: every BLOCK content rule, `SSH private key`, `Credentials file` and `Terraform state`.

**Entry grammar.** Blank lines and lines whose first non-blank character is `#` are skipped first. A line that matches `^\s*allow\s*(\||$)` (any case) is a reviewed entry and has exactly seven fields separated by `|`:
`allow | <rule name> | <path> | <blob id> | <reason> | <reviewer> | <date>`
* A line with another number of `|`, an empty field, or the word `allow` with no `|` is malformed. Any other line that contains `|` is malformed. `|` is not allowed inside a field. `allowed-fixtures/*` does not match the entry test and is a legacy glob.
* Fields are trimmed. The scanner reads the file as bytes and decodes it itself: UTF-8 (a BOM is accepted), or UTF-16 or UTF-32 when a BOM says so (UTF-32 is tested before UTF-16, because its BOM starts with the UTF-16LE BOM). Text that cannot be decoded strictly fails the scan. `common.read_text` is not changed (ADR-006, known difference 7).
* `<rule name>` is one of the two overridable names, without case. Any other name is malformed.
* `<path>` is one repository-relative path with `/` separators: no `*`, `?`, `[`, `]`, backslash, drive letter, leading `/` or `..`. It is compared exactly as git prints it, case included. For `Key or certificate file` the extension is `.pem` or `.key`, compared without case like the rule itself, and the whole path is compared exactly. In the report, a path with non-ASCII characters is shown with escapes, so a look-alike character can be seen.
* `<blob id>` is the full object id of the file version the reviewer looked at (40 hex in a SHA-1 repository, 64 in a SHA-256 repository), from `git rev-parse <commit>:<path>`. The scanner compares it with the blob of the file in the scanned commit, not with the working-tree file. A file whose mode is `120000` (symlink) or `160000` (submodule) never matches. The same path in several commits of a range has one blob per version, so each version needs its own entry.
* `<date>` is a real calendar date `YYYY-MM-DD`. It is recorded and shown; the scan checks nothing else about it.
* Two lines with the same rule, path and blob id are accepted; the first wins.

**Legacy lines.** A line with no `|` and not matching the entry test is a glob, as today, and hides content-rule findings for matching files. It is refused (malformed) if its first path segment contains `*`, `?`, `[` or `]`, if it has no `/`, or if it is made only of `*`, `?`, `/` and `.`. So `ai-sdlc/tools/memory_pipeline/test/*`, `docs/**`, `docs/*` and `src/*` stay valid; `*`, `**/*`, `?*`, `*.key` and `d*/x` are refused. A glob never hides a file-name rule, and never hides a finding in `.pushscan-allow` itself or the `allow file changed` WARN. The `/` requirement (an exact root-level file is refused too) is what keeps the allow file from being hidden by its own entry, so it must not be relaxed. It still hides every content finding under its directory, including a private key block, because the memory test fixtures need that. Legacy support has no removal date in this KADR.

**Inline marker.** `pushscan:allow` skips the content rules on its line, with these changes: it never skips `Private key block`; each use adds one WARN for every BLOCK rule that the line matches `inline allow used: <rule>, <file>:<line>` (so `--strict` and the push review see it); each use on a WARN rule is listed as `allowed (inline)` only. A fake private key in a fixture needs a legacy glob.

**Fail closed.** The scan stops with the existing error path (`error` set, exit code 2) when the allow file cannot be decoded, or any line is malformed or refused. The message names the line number. Before an upgrade, an owner runs the scan once; the three current lines are valid. The file is read from the working tree, so a repair is a normal edit and push.

**Reading the blob.** The file-name scan changes from `diff-tree -z --name-only` to `diff-tree -z --raw --no-abbrev --no-renames --no-commit-id --diff-filter=AMR`. Each record is `:srcmode dstmode srcsha dstsha status` NUL `path` NUL. The scanner parses the tokens in strict pairs and does not detect a record by a leading `:`, because a path can start with one. It uses the destination mode, the destination blob id and the path. `add()` receives them, and a finding carries `blob` (additive in `--json`).

**Reporting.** A finding hidden by a reviewed entry is listed as `allowed (reviewed): <rule>, <file>, <reason>, <reviewer>, <date>`, in the text report and in `--json` (`allowed`, a list of objects with `kind` `reviewed` or `inline`). Text fields pass through `_safe`. Findings hidden by an entry do not count toward `blocks`, `warns` or `--strict`. The pre-push hook does not call `--json`; `git-push-review-agent` reads the text report.

**Visibility of changes.** One WARN `allow file changed` lists the lines added or removed in any commit of the range (`git log -p -m -U0` on the file, so merges and add-then-remove are seen). It also says `uncommitted` when the working-tree file differs from the file at the tip of the range (the positive revisions as `git rev-parse` resolves them; `B --not --remotes=origin` has the tip `B`). The hook scans each pushed ref, so a push of several refs can show the WARN once per ref; that is intended.

**Protection.** `.pushscan-allow` becomes a protected file in the guard (IR-8), so an edit by an agent asks the human first. That changes `resolver.py` (`DEFAULT_PROTECTED`), which is itself protected, so the owner makes that edit. It is additive to the ADR-008 path list, and `guard-selftest` gets a check for it.

**Messages and roles.** `git-push-review-agent` never adds an entry itself and says that a reviewed entry is the route for a false positive. The text of `.githooks/pre-push` says the same and that `--no-verify` is for a person who knows what they skip. The hook file is protected and owner-run. The reviewer and date fields are the human's; an agent does not fill them in (working agreement).

**What this does not do.** It does not stop a push from carrying its own entry. An entry and the finding it hides can be in the same push. The controls are the human confirmation when an agent edits `.pushscan-allow` (IR-8), the `allow file changed` WARN in the push review, the review of the pull request, and the blob pin, which limits an entry to the file version that was reviewed.

## Consequences
* Good: a reviewed false positive has a recorded home, narrow and pinned to the file version, and the rest of the hook keeps running.
* Good: no secret, credentials file, SSH key, state file or private key block in a text file can be hidden by an entry. A legacy glob never hides a file-name rule, and an inline marker cannot hide a private key block.
* Good: every override that was used shows in the report, and an inline override of a BLOCK rule shows as a WARN.
* Bad: a changed file needs a new entry with a new blob id, and so does each version of a path in one range. A person can write a reason that explains nothing; the field is checked for presence only.
* Bad: a person or an agent that can edit the file and answer the guard prompt can add an entry and a finding in one push (see "What this does not do"). A legacy glob such as `backend/*` hides every content finding under its directory, including a real secret and a private key block, as today; only IR-8 and review protect against a broad glob.
* Known limits: the `reviewer` field is typed text, not an identity. The inline marker does not block in the hook (it runs without `--strict`), so a real key with the marker passes with a WARN; a value that the placeholder check ignores counts as no match. A `.pem` or `.key` with a raw, base64 or binary key and no header has no content rule, so only the reviewer's certification covers it. Files whose type changes (`--diff-filter=AMR` excludes `T`) and files added by a merge commit are not scanned by the file-name rules; both gaps exist today and are separate items. The WARN content rules remain noise. A reason or reviewer that looks like an email or a password makes the allow file itself WARN or BLOCK; the header comment says so.
* The content scan takes `+++ ` and `--- ` as file headers only before the first `@@` of each file diff (GD-8). Inside a hunk, an added `++ ` line or a removed `-- ` line is content and is scanned. Before this fix, an added `++ <secret>` line passed the scan.

## Confirmation
Tests in `ai-sdlc/scripts/tests/test_pipeline_tools.py`, in a temporary git repository like `PushTests`:
* a reviewed entry hides one file-name finding on one exact path with the matching blob id and is reported; a changed file, a rename into the path with a different blob, a symlink at the path (including one with an equal blob id) and a submodule path do not match (a rename with the same blob matches, because it is the reviewed content and git reports it as an add); the same path in two commits with two blobs needs two entries;
* a `.pem` with a private key header: the entry hides the file-name finding and `Private key block` still BLOCKs; a `.p12`, `.jks`, an `Environment file`, a WARN rule name, each never-overridable name, `*` and an unknown name are refused;
* `*`, `**/*`, `?*`, `*.key`, `d*/x`, an empty field, a `..` path, a backslash path and a drive path are refused; `docs/*`, `src/*`, `docs/**` and the three current lines are accepted;
* a reason or path that contains `|`, a line with six or eight fields, `allow` alone, a line `alow | ...` and a tab-separated line fail the scan; `allow|a|b|c|d|e|f` without spaces and `Allow | ...` parse as entries; `allowed-fixtures/*` is a legacy glob; comment lines that contain `|` are skipped;
* an impossible date and a non-ISO date fail;
* a CRLF file, a BOM file, a UTF-16 file and a non-ASCII reason work; undecodable text fails; a broken file in the working tree is repaired by a normal edit, with no `--no-verify`;
* a legacy glob works for content findings and does not hide a file-name finding;
* the inline marker still skips an ordinary content finding, gives `inline allow used` as a WARN on a BLOCK rule, does not skip `Private key block`, and lists a WARN-rule skip as `allowed (inline)`;
* an added, removed and re-added line in the range, a change made only in a merge commit, and an uncommitted change each give `allow file changed`; the last-revision comparison works when the pushed sha is not `HEAD`;
* a reason with a newline, ESC or `U+202E` appears through `_safe` and one finding stays one line; a look-alike path character is escaped; `--json` has `allowed` with `kind` and findings have `blob`;
* `--strict` ignores findings hidden by an entry and fails on `inline allow used`;
* the scanner exits 2 when the scan fails closed, and `.githooks/pre-push` blocks the push with its message and exit 1, because the hook folds every scanner failure into one status (`test_pre_push_hook.py`);
* the new `DEFAULT_PROTECTED` pattern has a unit test and a `guard-selftest` check;
* an added line `++ <fake key>`, an added `++ b/other` line and a removed `-- ` line do not change the file name or the line numbers of the findings (GD-8);
* a legacy glob cannot hide a finding in `.pushscan-allow` itself or the `allow file changed` WARN; an uppercase `.PEM` path triggers the rule and needs an entry with that exact path;

## More Information
Implementation follows acceptance: `ai-sdlc/scripts/pipeline_tools/push.py` (the allow-file parser at the `globs` block, the blob lookup, the inline-marker rule, the report lines), `ai-sdlc/agents/git-push-review-agent.md`, the header comment of `.pushscan-allow`, and the owner's edits of `resolver.py` (`DEFAULT_PROTECTED`, with its test and the `guard-selftest` check) and `.githooks/pre-push` (message). ADR-006 is accepted and immutable, so its changes are recorded as a note in its row of `_index.md`, as was done for ADR-014: the `allowed` output and the blob in findings, exit code 2 for a malformed allow file, strict decoding of the allow file (known difference 7), and the narrower inline marker. A note on the ADR-008 row records the added protected path. Wave 9 evidence id: GD-3. Review history: revision 2 (2 Blockers, 7 Majors) and revision 3 (verdict "ready after the listed fixes", 5 Majors, 6 Minors) are summarised in the evidence file.
