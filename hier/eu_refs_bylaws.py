"""Extract every citation of an EU act from the bylaws presumed in force (same rules as hier/eu_refs.py for laws).

Text: our consolidated version in force today (hier/bylaw_corpus) when there is one, otherwise the act as published.
Whole-act text is searched (articles, preamble, annexes), because many bylaws name the directive only in an annex or in
the title.

Output: hier/out/eu_refs_bylaws.json  [{eli, title, celex, kind, n, transposes, arts, cited, text}], one row per
        bylaw and EU act
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/eu_refs_bylaws.py [--workers 8]
"""
from __future__ import annotations

import json
import multiprocessing as mp
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import eu_refs as E  # noqa: E402

CORPUS = C.ROOT / "hier" / "bylaw_corpus"
# "ovim se Pravilnikom prenose / preuzimaju / usklađuje se ...", "ovom se Uredbom osigurava provedba ..."
TRANSPOSE = re.compile(
    r"(?:ov(?:im|om|ime|aj|a|o)\s+(?:se\s+)?(?:pravilnik|uredb|naredb|napu[tc]|odluk|pravil|metodologij|program)\w*)"
    r"[^.]{0,160}?(?:prenos\w*|preuzim\w*|preuzet\w*|implementira\w*|osigurava\s+(?:se\s+)?provedb\w*|usklađ\w*|"
    r"uređuj\w*\s+provedb\w*|provod\w*|utvrđuj\w*\s+provedb\w*)|sadrži\s+odredbe\s+koje\s+su\s+u\s+skladu", re.I)


def paras_of(act: dict) -> list[tuple[str, str]]:
    return [(a.get("num", ""), p) for a in act.get("articles", []) for p in ([a.get("heading") or ""] + a.get("paras", []))]


def one(rec: dict) -> list[dict]:
    import nn
    import parse
    eli = rec["eli"]
    rows: list[tuple[str, str]] = []
    vs = sorted((CORPUS / eli.replace("/", "_") / "versions").glob("*.json"))
    vs = [v for v in vs if v.stem <= C.TODAY] or vs
    if vs:
        rows += paras_of(json.loads(vs[-1].read_text(encoding="utf-8")))
    try:
        html = nn.html(eli)
    except FileNotFoundError:
        html = ""
    if html:
        if not rows:
            rows += paras_of(parse.parse_act(html, eli))
        seen = {p for _, p in rows}
        rows += [("*", t) for t in parse.blocks_text(html) if t not in seen] if hasattr(parse, "blocks_text") else \
                [("*", t) for t in plain_blocks(html) if t not in seen]
    rows.insert(0, ("title", rec["title"]))
    got: dict[str, dict] = {}
    lead = ""       # "Ovim Pravilnikom se prenose:" governs the list items that follow it
    for art, p in rows:
        if TRANSPOSE.search(p):
            lead = art
        listy = bool(re.match(r"\s*(?:[–\-•]|\d+[.)]|[a-zčćđšž]\))\s*", p)) and lead == art
        for m in E.EU_RX.finditer(p):
            c = E.to_celex(m)
            if not c:
                continue
            tr = bool(TRANSPOSE.search(p)) or listy
            g = got.setdefault(c[0], {"eli": eli, "title": rec["title"], "celex": c[0], "kind": c[1], "n": 0,
                                      "transposes": False, "arts": [], "cited": m.group(0)[:len(m.group(0)) - len(m.group("rest"))],
                                      "text": p[:500]})
            g["n"] += 1
            if tr and not g["transposes"]:
                g["transposes"], g["text"] = True, p[:500]
            if art not in g["arts"]:
                g["arts"].append(art)
    return list(got.values())


def plain_blocks(html: str) -> list[str]:
    import html as H
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    t = re.sub(r"(?i)</(?:p|div|td|th|tr|li|h\d)>|<br\s*/?>", "\n", t)
    t = H.unescape(re.sub(r"<[^>]+>", "", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n") if x.strip()]


def main() -> None:
    n = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    alive = [{"eli": c["eli"], "title": c["title"]} for c in cat if c["role"] == "base" and c["status"] == "in_force?"]
    out: list[dict] = []
    with mp.Pool(n) as pool:
        for i, r in enumerate(pool.imap_unordered(one, alive, chunksize=20), 1):
            out += r
            if i % 1000 == 0:
                print(i, "/", len(alive), flush=True)
    out.sort(key=lambda r: ([int(x) if x.isdigit() else 0 for x in r["eli"].split("/")], r["celex"]))
    C.write("eu_refs_bylaws.json", out)
    print(len(alive), "bylaws;", len({r["eli"] for r in out}), "cite an EU act;", len({r["celex"] for r in out}), "distinct CELEX;",
          len({r["eli"] for r in out if r["transposes"]}), "say they transpose or implement one;", Counter(r["kind"] for r in out))


if __name__ == "__main__":
    main()
