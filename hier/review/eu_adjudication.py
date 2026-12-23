"""Steps around the EU review: build adjudication inputs, check every quote mechanically, sum up the results.

    adj E01 [E02 ...]     hier/review/eu_out/<batch>.json -> hier/review/eu_adjudicate/J_<batch>.json
                          (high and medium findings rated sigurno or argument; the rest stays recorded only)
    check E01 [...]       every quote of eu_out/ and eu_adjudicate/out_ against the NN page / EU text it names;
                          out_<batch>.json must hold exactly one row per input key
    sum [E01 ...]         verdict counts per batch and the confirmed findings, one line each

Usage:  NN_OFFLINE=1 python -I -X utf8 hier/review/eu_adjudication.py adj|check|sum [batch ...]
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "hier"), str(ROOT / "ingest")]
import eu_text as T  # noqa: E402
import nn  # noqa: E402

OUT, ADJ = HERE / "eu_out", HERE / "eu_adjudicate"
ELI = re.compile(r"\b(?:19|20)\d\d/\d{1,3}/\d{1,5}(?:/\d+)?\b")


def norm(s: str) -> str:
    s = html.unescape(s or "").replace("\u00ad", "")
    s = re.sub(r"[„“”\"»«'’‘‚`]", "", s)
    return re.sub(r"[\s\u00a0]+", "", s.replace("–", "-").replace("—", "-")).lower()


@lru_cache(maxsize=64)
def nn_norm(eli: str) -> str:
    try:
        return norm(re.sub(r"<[^>]+>", "", re.sub(r"(?is)<(script|style).*?</\1>", "", nn.html(eli))))
    except Exception:       # not in the cache: reported as "act not cached"
        return ""


@lru_cache(maxsize=64)
def eu_norm(celex: str) -> str:
    return norm(T.plain(celex, max_annex=10 ** 9) or "") if T.file_of(celex) else ""


def inside(quote: str, text: str) -> bool:
    """Every piece of the quote (split at an ellipsis) stands in the text."""
    parts = [norm(p) for p in re.split(r"\[?(?:\.\.\.|…)\]?", quote)]
    return all(p in text for p in parts if len(p) > 3)


def problems(x: dict) -> list[str]:
    bad = []
    q = x.get("bylaw_quote")
    if q:
        elis = list(dict.fromkeys(ELI.findall(x.get("bylaw_provision") or "") + ELI.findall(x.get("bylaw") or "")))
        texts = [nn_norm(e) for e in elis]
        if not any(texts):
            bad.append(f"act not cached {elis}")
        elif not any(inside(q, t) for t in texts):
            bad.append(f"Croatian quote not found in {elis}")
    q = x.get("law_quote")
    if q:
        cel = re.findall(r"3\d{4}[A-Z]\d{4}", str(x.get("eu_celex") or ""))
        texts = [eu_norm(c) for c in cel]
        if not any(texts):
            bad.append(f"EU text not cached {cel}")
        elif not any(inside(q, t) for t in texts):
            bad.append(f"EU quote not found in {cel}")
    return bad


def load(p: Path) -> list[dict]:
    return json.loads(p.read_text(encoding="utf-8"))


def adj(ids: list[str]) -> None:
    ADJ.mkdir(exist_ok=True)
    for b in ids:
        items = load(OUT / f"{b}.json")
        rows = [{"key": f"{b}-{k:02d}", "a": x} for k, x in enumerate(items)
                if x.get("category") != "none" and x.get("severity") in ("high", "medium") and x.get("confidence") in ("sigurno", "argument")]
        (ADJ / f"J_{b}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        c = Counter((x.get("severity"), x.get("confidence")) for x in items if x.get("category") != "none")
        print(b, len(items), "rows,", len(rows), "to adjudicate;", dict(c))


def check(ids: list[str]) -> None:
    for b in ids:
        for p in (OUT / f"{b}.json", ADJ / f"out_{b}.json"):
            if not p.exists():
                continue
            rows = load(p)
            bad = [(x.get("key") or x.get("id"), q) for x in rows for q in problems(x)]
            print(p.parent.name, p.name, len(rows), "rows,", len(bad), "quote problems")
            for k, q in bad:
                print("   ", k, q)
            if p.parent == ADJ:
                want, got = [r["key"] for r in load(ADJ / f"J_{b}.json")], [r["key"] for r in rows]
                if sorted(want) != sorted(got):
                    print("    KEYS DIFFER; missing", sorted(set(want) - set(got)), "extra", sorted(set(got) - set(want)))


def total(ids: list[str]) -> None:
    allc, sev = Counter(), Counter()
    for b in ids:
        p = ADJ / f"out_{b}.json"
        if not p.exists():
            continue
        rows = load(p)
        c = Counter(r["verdict"] for r in rows)
        allc += c
        print(f"== {b}: {dict(c)}")
        for r in rows:
            if r["verdict"] == "CONFIRMED":
                sev[r.get("severity")] += 1
                print(f"  {r['key']} {r.get('severity')}/{r.get('confidence')} {r.get('category')} | {r.get('one_line')}")
    print("ALL", dict(allc), "confirmed by severity", dict(sev))


if __name__ == "__main__":
    cmd, ids = sys.argv[1], sys.argv[2:]
    if not ids:
        ids = sorted(p.stem for p in OUT.glob("E*.json"))
    {"adj": adj, "check": check, "sum": total}[cmd](ids)
