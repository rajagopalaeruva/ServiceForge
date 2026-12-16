"""Score one run of the memory with/without experiment (final pass, step 5). Standard library only, no model calls.
Plan: ai-sdlc-kit/handoff/MEMORY-EXPERIMENT-PLAN.md.

  python ai-sdlc/scripts/score_arm.py score --arm off|on --run N --checklist known-records.json --corpus <file or folder> [...]
        [--block memory-block.md] [--credits X] [--tokens N] [--files-opened N] [--tool-calls N] [--out results.jsonl]
  python ai-sdlc/scripts/score_arm.py summarize results.jsonl

`score` reads the text the architect wrote (ADR files, decisions.md, plan.md: pass them with --corpus) and the memory block that was
injected (on arm), and prints one JSON row. A record counts as cited when one of its `match` strings appears in the corpus as a
whole token (`ADR-016` does not match `ADR-0160`). Credits, tokens, files opened and tool calls are copied from the flags; a flag
that is not given is recorded as null ("unavailable"), never estimated here.
`summarize` prints a table per arm (mean and range over runs) and checks the draft pass criteria of the plan.
Checklist file: {"feature": 4, "as_of": "YYYY-MM-DD", "must": [{"id": ..., "match": [...]}], "must_not": [{"id": ..., "match": [...]}]}
"""
from __future__ import annotations
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

RECALL_GAIN = 0.20      # ON mean recall must exceed OFF mean recall by at least this
CREDIT_LIMIT = 1.20     # ON mean credits at most this multiple of OFF mean credits
NUM_FIELDS = ("credits", "tokens", "files_opened", "tool_calls")
BLOCK_ID = re.compile(r"^- \[([^\]]+)\]", re.M)


def token_re(text: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![A-Za-z0-9-])" + re.escape(text) + r"(?![A-Za-z0-9])", re.I)


def read_corpus(paths: list) -> str:
    chunks = []
    for p in paths:
        p = Path(p)
        files = sorted(p.rglob("*.md")) if p.is_dir() else [p]
        for f in files:
            if f.is_file():
                chunks.append(f.read_text(encoding="utf-8-sig", errors="replace"))
    return "\n".join(chunks)


def cited(entries: list, corpus: str) -> list:
    return [e["id"] for e in entries if any(token_re(m).search(corpus) for m in e.get("match", []))]


def score(arm: str, run: int, checklist: dict, corpus: str, block: str | None, extra: dict) -> dict:
    must, must_not = checklist.get("must", []), checklist.get("must_not", [])
    ids_must = [e["id"] for e in must]
    got = cited(must, corpus)
    bad = cited(must_not, corpus)
    row = {
        "arm": arm, "run": run, "feature": checklist.get("feature"),
        "must_total": len(must), "cited": got, "missed": [i for i in ids_must if i not in got],
        "recall": round(len(got) / len(must), 3) if must else None,
        "must_not_hits": bad,
    }
    if block is not None:
        injected = BLOCK_ID.findall(block)
        row["injected"] = len(injected)
        row["injected_must"] = [i for i in ids_must if i in injected]
        # Records missing from the block are retrieval misses; records in the block but not cited are ignored ones.
        row["injection_recall"] = round(len(row["injected_must"]) / len(must), 3) if must else None
        row["cited_from_block"] = [i for i in got if i in injected]
        row["cited_share_of_block"] = round(len([i for i in injected if i in got]) / len(injected), 3) if injected else None
    for k in NUM_FIELDS:
        row[k] = extra.get(k)
    return row


def spread(values: list) -> dict | None:
    v = [x for x in values if x is not None]
    if not v:
        return None
    return {"mean": round(statistics.mean(v), 3), "min": min(v), "max": max(v), "n": len(v)}


def summarize(rows: list) -> tuple[dict, list]:
    arms: dict = {}
    for arm in ("off", "on"):
        r = [x for x in rows if x["arm"] == arm]
        arms[arm] = {"runs": len(r), "recall": spread([x["recall"] for x in r]),
                     "must_not_hits": sum(len(x["must_not_hits"]) for x in r)}
        for k in NUM_FIELDS:
            arms[arm][k] = spread([x[k] for x in r])
        if arm == "on":
            arms[arm]["injection_recall"] = spread([x.get("injection_recall") for x in r])
            arms[arm]["cited_share_of_block"] = spread([x.get("cited_share_of_block") for x in r])
    checks = []
    off, on = arms["off"], arms["on"]
    if off["recall"] and on["recall"]:
        gain = round(on["recall"]["mean"] - off["recall"]["mean"], 3)
        overlap = on["recall"]["min"] <= off["recall"]["max"] and off["recall"]["min"] <= on["recall"]["max"]
        checks.append(("recall gain >= %.2f" % RECALL_GAIN, gain >= RECALL_GAIN, f"ON {on['recall']['mean']} vs OFF {off['recall']['mean']}, gain {gain}"))
        checks.append(("ON and OFF recall ranges do not overlap", not overlap,
                       f"ON {on['recall']['min']}..{on['recall']['max']}, OFF {off['recall']['min']}..{off['recall']['max']}"))
    else:
        checks.append(("recall gain", False, "missing runs in one arm"))
    checks.append(("no must-not hit in any ON run", on["must_not_hits"] == 0, f"{on['must_not_hits']} hits (OFF: {off['must_not_hits']})"))
    if off["credits"] and on["credits"]:
        ratio = round(on["credits"]["mean"] / off["credits"]["mean"], 3) if off["credits"]["mean"] else None
        checks.append(("ON credits <= %.0f%% of OFF" % (CREDIT_LIMIT * 100), ratio is not None and ratio <= CREDIT_LIMIT, f"ratio {ratio}"))
    else:
        checks.append(("ON credits <= %.0f%% of OFF" % (CREDIT_LIMIT * 100), False, "credits not recorded"))
    if on.get("injection_recall"):
        checks.append(("search-tool arm needed (ON recall < 0.70 because the block misses records)", on["recall"] is not None and on["recall"]["mean"] < 0.70 and on["injection_recall"]["mean"] < 0.70,
                       f"ON recall {on['recall'] and on['recall']['mean']}, injection recall {on['injection_recall']['mean']} (information only, not a pass condition)"))
    if off["recall"] and off["recall"]["mean"] >= 0.80:
        checks.append(("STOP RULE: OFF recall >= 0.80, memory adds little for this spec", False, f"OFF mean {off['recall']['mean']}"))
    return arms, checks


def format_summary(arms: dict, checks: list) -> str:
    out = []
    for arm in ("off", "on"):
        a = arms[arm]
        out.append(f"{arm.upper()}  runs {a['runs']}  must-not hits {a['must_not_hits']}")
        for k in ("recall",) + NUM_FIELDS + (("injection_recall", "cited_share_of_block") if arm == "on" else ()):
            s = a.get(k)
            out.append(f"  {k:22} " + (f"mean {s['mean']}  range {s['min']}..{s['max']}  (n={s['n']})" if s else "unavailable"))
    out.append("")
    for name, ok, detail in checks:
        out.append(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return "\n".join(out)


def main(argv: list | None = None) -> int:
    p = argparse.ArgumentParser(prog="score_arm")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--arm", choices=("off", "on"), required=True)
    s.add_argument("--run", type=int, required=True)
    s.add_argument("--checklist", required=True)
    s.add_argument("--corpus", nargs="+", required=True)
    s.add_argument("--block", default=None, help="memory-block.md of the run (on arm)")
    s.add_argument("--credits", type=float, default=None)
    s.add_argument("--tokens", type=int, default=None)
    s.add_argument("--files-opened", type=int, default=None)
    s.add_argument("--tool-calls", type=int, default=None)
    s.add_argument("--out", default=None, help="append the row to this JSONL file")
    m = sub.add_parser("summarize")
    m.add_argument("results")
    a = p.parse_args(argv)
    if a.cmd == "score":
        checklist = json.loads(Path(a.checklist).read_text(encoding="utf-8-sig"))
        block = Path(a.block).read_text(encoding="utf-8-sig") if a.block else None
        if a.arm == "on" and block is None:
            print("score_arm: the on arm needs --block (memory-block.md of the run)", file=sys.stderr)
            return 2
        row = score(a.arm, a.run, checklist, read_corpus(a.corpus), block,
                    {"credits": a.credits, "tokens": a.tokens, "files_opened": a.files_opened, "tool_calls": a.tool_calls})
        line = json.dumps(row, sort_keys=True)
        if a.out:
            with open(a.out, "a", encoding="utf-8", newline="\n") as f:
                f.write(line + "\n")
        print(line)
        return 0
    rows = [json.loads(x) for x in Path(a.results).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    arms, checks = summarize(rows)
    print(format_summary(arms, checks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
