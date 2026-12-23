"""Tokens spent on the corpus-wide hierarchy task, from the Claude Code transcripts.

Counts every API request once (requestId), in the main session and in every subagent,
from the task's start (the user's "Okay but thats a specific case ..." message) until now.
Input is split into uncached input, cache writes and cache reads; output includes thinking.

Output: hier/out/token_usage.json   Usage: python -I -X utf8 hier/token_usage.py [start_iso]
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

SESSION = "10d897a7-2e61-4089-bfc8-1eb5739ef4ec"
TDIR = Path.home() / ".claude" / "projects" / "C--Devstuff-politics"
START = "2026-12-04T13:36:25Z"          # "Okay but thats a specific case ..." (UTC)
OUT = Path(__file__).resolve().parent / "out" / "token_usage.json"
PUBLIC = re.compile(r"(EU review|Adjudicate|Hostile test|Second look|Law-group|Scale|Pilot|Verify|Blind|Triage|Classify findings|Re-sort|"
                    r"Backwards|Sceptic|Resolve items|Read court decisions|FTS5|NN fetcher|Quote-check|Check (clusters|bylaws|findings|the high|"
                    r"seafarers|single items))", re.I)
FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def requests(path: Path, start: str):
    seen = set()
    with path.open("rb") as f:
        for line in f:
            if b'"usage"' not in line or b'"assistant"' not in line:      # most of the 2.5 GB is tool output
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            u = (r.get("message") or {}).get("usage") if r.get("type") == "assistant" else None
            if not u or (r.get("timestamp") or "") < start:
                continue
            key = r.get("requestId") or (r.get("message") or {}).get("id")
            if key in seen:
                continue
            seen.add(key)
            yield r["timestamp"], (r.get("message") or {}).get("model"), u


def tally(path: Path, start: str) -> dict:
    t = {k: 0 for k in FIELDS} | {"requests": 0, "thinking_tokens": 0, "first": None, "last": None, "models": {}}
    for ts, model, u in requests(path, start):
        for k in FIELDS:
            t[k] += u.get(k) or 0
        t["thinking_tokens"] += (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0
        t["requests"] += 1
        t["models"][model] = t["models"].get(model, 0) + 1
        t["first"] = t["first"] or ts
        t["last"] = ts
    t["total"] = sum(t[k] for k in FIELDS)
    return t


def add(a: dict, b: dict) -> None:
    a["agents"] = a.get("agents", 0) + (1 if "agent" in b else 0)
    for k in FIELDS + ("requests", "thinking_tokens", "total"):
        a[k] = a.get(k, 0) + b.get(k, 0)


def main(start: str) -> None:
    main_t = tally(TDIR / f"{SESSION}.jsonl", start)
    agents, groups = [], defaultdict(dict)
    files = sorted((TDIR / SESSION / "subagents").glob("agent-*.jsonl"))
    with ProcessPoolExecutor(6) as pool:
        tallies = list(pool.map(tally, files, [start] * len(files), chunksize=20))
    for p, t in zip(files, tallies):
        if not t["requests"]:
            continue
        meta = p.with_name(p.stem + ".meta.json")
        m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
        desc = m.get("description") or p.stem
        # this file is published: only labels of review work are kept, everything else gets a neutral one
        if not PUBLIC.match(desc) or re.search(r"\bdoc\b|news|mediation|wiki|shortlist|attorney|park pilot", desc, re.I):
            desc = "Maintainer's private work (not in this repository)"
        t |= {"agent": p.stem, "description": desc, "model_requested": m.get("model")}
        agents.append(t)
        add(groups[re.sub(r"\s+[A-Z]?\d+[a-z]?(?::.*)?$", "", desc).strip() or desc], t)
    sub = {}
    for t in agents:
        add(sub, t)
    total = dict(main_t)
    add(total, sub)
    res = {"task_start_utc": start, "as_of_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "total": {k: total[k] for k in FIELDS + ("requests", "thinking_tokens", "total")},
           "main_session": {k: main_t[k] for k in FIELDS + ("requests", "thinking_tokens", "total")},
           "subagents": {"count": len(agents), **{k: sub.get(k, 0) for k in FIELDS + ("requests", "thinking_tokens", "total")}},
           "by_group": dict(sorted(groups.items(), key=lambda kv: -kv[1]["total"])),
           "agents": sorted(agents, key=lambda t: t["first"] or "")}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    def row(name, t):
        return (f"{name:42} {t['total']:>13,} {t['input_tokens'] + t['cache_creation_input_tokens']:>12,} "
                f"{t['cache_read_input_tokens']:>13,} {t['output_tokens']:>10,} {t['requests']:>6,}")
    print(f"since {start}  (as of {res['as_of_utc']})")
    print(f"{'':42} {'total':>13} {'input+write':>12} {'cache read':>13} {'output':>10} {'reqs':>6}")
    print(row("ALL", total))
    print(row("main session", main_t))
    print(row(f"subagents ({len(agents)})", sub))
    for g, t in res["by_group"].items():
        print(row(f"  {g[:34]} ({t['agents']})", t))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else START)
