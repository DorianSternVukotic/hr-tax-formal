"""Pretraga cijelog teksta spremljenih akata Narodnih novina (po članku), za recenzente i arbitre.

    NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "ovlašt* pravilnik*" --eli-prefix 2019/ --limit 20
    NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "evidencij* ljekarn*" --laws-only
    NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "prodaj* daljin* ministar* propis*" --law "Zakon o lijekovima"
    NN_OFFLINE=1 python -I -X utf8 tools/nn_search.py "\"na temelju članka 136\" lijekovima" --type pravilnik

Traži data/nn_fts.sqlite (izradite je jedanput s tools/nn_fts_build.py). Ništa drugo ne čita i nikad ne ide na mrežu.

Upit: riječi se povezuju s I (--any ih povezuje s ILI). Riječ sa * na kraju pogađa svaki nastavak: hrvatski ima padeže,
zato pišite osnove, npr. "ovlašt*" (ovlašten, ovlaštenje; za ovlašćuje dodajte i "ovlašć*"), "pravilnik*", "propis*".
--stem to radi umjesto vas (svaka riječ od 5 i više slova gubi do 2 zadnja slova i dobiva *). Dijakritički znakovi se
zanemaruju ("ovlast*" = "ovlašt*"). Radi i puna sintaksa SQLite FTS5: izrazi "a b", OR, NOT, NEAR(a b, 10), filtri
stupaca (heading: naknad*). Poredak je prema BM25.

Rezultati: jedan redak po članku: ELI, članak, [kind vrsta godina], naslov akta, zatim odlomak koji odgovara upitu.
kind 'nn' je akt kako je objavljen u NN-u (kod izmjene je 'čl. N' njezin vlastiti članak, a tekst sadrži upute i nove
riječi u navodnicima); kind 'law' je NAŠ pročišćeni tekst zakona na snazi danas (UNVERIFIED, izrađen strojno: svaki citat
prije oslanjanja potvrdite u nn.html(eli)). Članak 'preamble' je pravna osnova "Na temelju ..."; akti bez članaka imaju
retke 'I', 'II', ... ili 'p1', 'p2', ...

Filtri: --law NAZIV|SLUG|ELI (taj zakon: naš pročišćeni tekst i svaki akt NN-a koji smo na nj primijenili; smije se
ponoviti), --laws-only (zakoni i Ustav), --kind nn|law, --type pravilnik (prva riječ naslova; smije se ponoviti),
--eli E, --eli-prefix 2019/, --exclude-eli E, --year-from/--year-to, --per-act N (najviše N redaka po aktu).
Ispis: --limit N (zadano 20), --full (cijeli tekst članka), --json (jedan JSON objekt po retku), --count.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "nn_fts.sqlite"
RAW_RE = re.compile(r'["()]|\bAND\b|\bOR\b|\bNOT\b|\bNEAR\b|\w:')
BARE_RE = re.compile(r"^\w+\*?$")
WEIGHTS = (0.2, 1.5, 1.0)   # bm25 weights: title, heading, text


def build_query(q: str, any_: bool = False, stem: bool = False) -> str:
    """Turn plain words into an FTS5 expression; pass FTS5 syntax through unchanged."""
    if RAW_RE.search(q):
        return q
    terms = []
    for tok in q.split():
        tok = tok.strip(".,;:!?»«„“”'")
        if not tok:
            continue
        if BARE_RE.match(tok):
            if stem and not tok.endswith("*") and len(tok) >= 5 and not tok.isdigit():
                tok = tok[:max(4, len(tok) - 2)] + "*"
            terms.append(tok)
        else:
            inner = tok.rstrip("*").replace('"', "")
            if re.search(r"\w", inner):
                terms.append(f'"{inner}"')
    return (" OR " if any_ else " ").join(terms)


def connect(db: Path | str = DB) -> sqlite3.Connection:
    p = Path(db)
    if not p.exists():
        sys.exit(f"no index at {p}: build it with  NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py")
    return sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)


def resolve_law(con: sqlite3.Connection, x: str) -> list[str]:
    """Law name, slug or ELI -> consolidated-law slugs."""
    x = x.strip()
    if re.fullmatch(r"\d{4}/\d+/\d+", x):
        rows = con.execute("SELECT DISTINCT slug FROM family WHERE eli=? UNION SELECT slug FROM laws WHERE base=?",
                           (x, x)).fetchall()
        return sorted({r[0] for r in rows})
    if con.execute("SELECT 1 FROM laws WHERE slug=?", (x,)).fetchone():
        return [x]
    rows = con.execute("SELECT slug, title FROM laws").fetchall()
    xl = x.lower()
    exact = [s for s, t in rows if (t or "").lower() == xl]
    return exact or sorted(s for s, t in rows if xl in (t or "").lower())


def search(query: str, *, con: sqlite3.Connection | None = None, any_: bool = False, stem: bool = False,
           eli: tuple = (), eli_prefix: tuple = (), exclude_eli: tuple = (), law: tuple = (),
           kind: str | None = None, types: tuple = (), laws_only: bool = False,
           year_from: int | None = None, year_to: int | None = None, limit: int = 20,
           per_act: int | None = None, snippet_tokens: int = 40, full: bool = False,
           count: bool = False) -> dict:
    """Run a search; returns {"fts": expression, "laws": resolved slugs, "count": n|None, "hits": [...]}."""
    own = con is None
    con = con or connect()
    fts = build_query(query, any_, stem)
    where, args = ["fts MATCH ?"], [fts]
    if eli:
        where.append(f"eli IN ({','.join('?' * len(eli))})")
        args += list(eli)
    if eli_prefix:
        where.append("(" + " OR ".join("eli LIKE ?" for _ in eli_prefix) + ")")
        args += [p.rstrip("%") + "%" for p in eli_prefix]
    if exclude_eli:
        where.append(f"eli NOT IN ({','.join('?' * len(exclude_eli))})")
        args += list(exclude_eli)
    slugs: list[str] = []
    if law:
        for x in law:
            slugs += resolve_law(con, x)
        slugs = sorted(set(slugs))
        if not slugs:
            return {"fts": fts, "laws": [], "count": 0, "hits": [], "error": f"no law matches {list(law)}"}
        q = ",".join("?" * len(slugs))
        where.append(f"((kind='law' AND slug IN ({q})) OR (kind='nn' AND eli IN "
                     f"(SELECT eli FROM family WHERE slug IN ({q}))))")
        args += slugs + slugs
    if kind:
        where.append("kind=?")
        args.append(kind)
    if types:
        where.append(f"type IN ({','.join('?' * len(types))})")
        args += [t.lower() for t in types]
    if laws_only:
        where.append("(kind='law' OR type IN ('zakon','ustav','ustavni'))")
    if year_from:
        where.append("year>=?")
        args.append(year_from)
    if year_to:
        where.append("year<=?")
        args.append(year_to)
    w = " AND ".join(where)
    n = con.execute(f"SELECT count(*) FROM fts WHERE {w}", args).fetchone()[0] if count else None
    textcol = "text" if full else f"snippet(fts, 2, '[', ']', ' … ', {snippet_tokens})"
    fetch = limit * 20 if per_act else limit
    sql = (f"SELECT eli, art, kind, type, year, slug, title, heading, {textcol}, "
           f"bm25(fts, {', '.join(map(str, WEIGHTS))}) AS score FROM fts WHERE {w} ORDER BY score LIMIT ?")
    hits, seen = [], {}
    for r in con.execute(sql, args + [fetch]):
        key = (r[2], r[0], r[5])
        seen[key] = seen.get(key, 0) + 1
        if per_act and seen[key] > per_act:
            continue
        hits.append({"eli": r[0], "art": r[1], "kind": r[2], "type": r[3], "year": r[4], "slug": r[5],
                     "title": r[6], "heading": r[7], "text": r[8], "score": round(r[9], 3)})
        if len(hits) >= limit:
            break
    if own:
        con.close()
    return {"fts": fts, "laws": slugs, "count": n, "hits": hits}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("--any", action="store_true", help="OR the words instead of AND")
    ap.add_argument("--stem", action="store_true", help="turn each word of 5+ letters into a prefix query")
    ap.add_argument("--law", action="append", default=[], help="law title (or part), slug or ELI; repeatable")
    ap.add_argument("--laws-only", action="store_true", help="only laws (zakoni) and the Ustav")
    ap.add_argument("--kind", choices=["nn", "law"])
    ap.add_argument("--type", action="append", default=[], help="act type: zakon, pravilnik, uredba, odluka, ...")
    ap.add_argument("--eli", action="append", default=[])
    ap.add_argument("--eli-prefix", action="append", default=[])
    ap.add_argument("--exclude-eli", action="append", default=[])
    ap.add_argument("--year-from", type=int)
    ap.add_argument("--year-to", type=int)
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--per-act", type=int)
    ap.add_argument("--full", action="store_true", help="print the whole article text")
    ap.add_argument("--json", action="store_true", help="one JSON object per hit")
    ap.add_argument("--count", action="store_true", help="also count all matching rows")
    ap.add_argument("--db", default=str(DB))
    a = ap.parse_args()
    con = connect(a.db)
    try:
        res = search(a.query, con=con, any_=a.any, stem=a.stem, eli=tuple(a.eli), eli_prefix=tuple(a.eli_prefix),
                     exclude_eli=tuple(a.exclude_eli), law=tuple(a.law), kind=a.kind, types=tuple(a.type),
                     laws_only=a.laws_only, year_from=a.year_from, year_to=a.year_to, limit=a.limit,
                     per_act=a.per_act, full=a.full, count=a.count)
    except sqlite3.OperationalError as e:
        sys.exit(f"query error: {e}  (FTS5 expression: {build_query(a.query, a.any, a.stem)})")
    if res.get("error"):
        sys.exit(res["error"])
    if a.json:
        for h in res["hits"]:
            print(json.dumps(h, ensure_ascii=False))
        return
    head = f"query: {res['fts']}"
    if res["laws"]:
        head += f"   law: {', '.join(res['laws'])}"
    if res["count"] is not None:
        head += f"   matching rows: {res['count']}"
    print(head)
    for i, h in enumerate(res["hits"], 1):
        art = h["art"] if not re.match(r"^\d", h["art"]) else f"čl. {h['art']}"
        src = f"law {h['slug']} UNVERIFIED" if h["kind"] == "law" else f"nn {h['type']}"
        print(f"{i:2}. {h['eli']} {art}  [{src} {h['year']}]  {(h['title'] or '')[:110]}")
        if h["heading"]:
            print(f"    ({h['heading'][:120]})")
        txt = re.sub(r"\s*\n\s*", " / " if not a.full else "\n    ", h["text"] or "")
        print("    " + txt)
    if not res["hits"]:
        print("no hits")


if __name__ == "__main__":
    main()
