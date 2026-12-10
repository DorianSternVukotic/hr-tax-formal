"""Misnamed laws: amending acts whose title names the amended law with a
spelling slip, and base laws whose title differs from how all amendments name
them (sweep/laws.json 'title_variants', found by edit distance <= 3).

  python -I -X utf8 sweep/titles.py [--fetch]

For each pair it reads the titles as printed in the acts themselves (the
heading block of the NN HTML), so a slip in the search index alone does not
count.  Writes sweep/out/titles.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402
import parse  # noqa: E402

OUT = ROOT / "sweep" / "out"


def printed_title(eli: str, fetch: bool) -> str | None:
    if not fetch and not nn._cache_path(nn.eli_url(eli) + "/hrv/html", ".html").exists():
        return None
    try:
        bl = parse.blocks(nn.html(eli))
    except Exception:
        return None
    ts = [t for k, t in bl[:12] if k == "title"]
    # the act's title is the block right after the bare word ZAKON / UREDBU
    for i, t in enumerate(ts):
        if t.strip().upper() in ("ZAKON", "UREDBU", "UREDBA", "ZAKONIK") and i + 1 < len(ts):
            return re.sub(r"\s+", " ", ts[i + 1]).strip()
    return re.sub(r"\s+", " ", ts[0]).strip() if ts else None


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xad", "")).strip().lower()


def main(fetch: bool) -> None:
    cat = json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))
    by_slug = {l["slug"]: l for l in cat["laws"]}
    out = []
    for v in cat.get("title_variants", []):
        law = next((l for l in cat["laws"] if v["eli"] in l.get("title_variants", [])), None)
        if law is None:
            continue
        am = printed_title(v["eli"], fetch)
        base = printed_title(law["base"], fetch)
        others = [e for e in law["amendments"] if e != v["eli"]]
        out.append({"amendment": v["eli"], "amendment_title_index": v["title"], "amendment_title_printed": am,
                    "law": law["slug"], "law_base": law["base"], "law_title_index": law["title"],
                    "law_title_printed": base, "named_as": v["named"], "law_key": v["law"], "distance": v["distance"],
                    "in_force": law["in_force"], "n_other_amendments": len(others),
                    "printed_slip_confirmed": bool(am) and v["named"].split(" ")[-1] in norm(am)
                    and v["law"].split(" ")[-1] not in norm(am) if v["named"].split(" ")[-1] != v["law"].split(" ")[-1] else None})
    (OUT / "titles.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "title variants;", sum(1 for o in out if o["amendment_title_printed"]), "with printed titles read")


if __name__ == "__main__":
    main("--fetch" in sys.argv)
