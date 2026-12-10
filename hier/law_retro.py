"""Ustav čl. 90 st. 4-5 for laws, on every act of every law in force as published
(base, amendments, corrections): dates of entry into force or of application earlier
than publication. The consolidated-text detector misses these, because transitional and
final provisions of amending acts are not part of the consolidated law.

Output: hier/out/law_retro.json   Usage: NN_OFFLINE=1 python -I -X utf8 hier/law_retro.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import detectors as D  # noqa: E402
import nn  # noqa: E402
import parse  # noqa: E402
from vacatio import pub_date  # noqa: E402


def main() -> None:
    idx = {}
    for line in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        idx[r["eli"]] = r
    out, seen, miss = [], set(), 0
    for L in C.in_force_laws():
        for e in [L["base"]] + list(L.get("amendments") or []) + list(L.get("pt") or []):
            if e in seen or e not in idx:
                continue
            seen.add(e)
            r = idx[e]
            if "pročišćeni" in r["title"].lower():
                continue
            try:
                h = nn.html(e)
            except FileNotFoundError:
                miss += 1
                continue
            pub = pub_date(h)
            if not pub:
                continue
            act = parse.parse_act(h, e)
            for x in D.dated_force(act, pub):
                q = x["quote"]
                if q.count("»") > q.count("«"):      # quoted replacement text of an amending act
                    continue
                out.append({"slug": L["slug"], "law": L["title"], "eli": e, "act_title": r["title"], **x})
    (C.OUT / "law_retro.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(seen), "acts;", miss, "not cached;", len(out), "candidates;",
          sum(1 for x in out if x["whole_act"]), "whole-act")


if __name__ == "__main__":
    main()
