"""Fetch the EU acts that Croatian laws and bylaws cite: Croatian text (latest consolidated version, else as published)
and what links them to Croatia (measures notified by Croatia, EU court cases interpreting them).

Source: EU Publications Office (publications.europa.eu), public and reusable. Only CELEX numbers are sent. One process,
at most one act per second; everything is cached, so a stopped run continues where it was. Run only from a claimed
fetch-eu-* task (AGENTS.md rule 5).

Cache:  data/eurlex/<sha>.json            SPARQL answers
        data/eurlex/text/<celex>.<lang>.html.gz   act texts (celex starting with 0 = consolidated version)
        data/eurlex/text/missing.json     {celex: reason} for texts that do not exist as HTML
Output: hier/out/eu_acts.json  {celex: {title, force, end, date, repealed_by, consolidated, text, lang, hr_measures,
        cases, laws, bylaws, transposed_by}}
Usage:  python -I -X utf8 hier/eu_fetch.py meta         (metadata for every cited act)
        python -I -X utf8 hier/eu_fetch.py text [--max-seconds N] [CELEX ...]
        python -I -X utf8 hier/eu_fetch.py raw CELEX [...]   (any document by number, e.g. an EU court judgment
                                                         6....CJ....; Croatian, else English)
        python -I -X utf8 hier/eu_fetch.py recitals [CELEX ...]   (directives read in a consolidated version, which has no
                                                         recitals: fetch the text as published as well)
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import eurlex as X  # noqa: E402

TEXT = X.CACHE / "text"
TEXT.mkdir(parents=True, exist_ok=True)
MISSING = TEXT / "missing.json"
GAP = 1.0
PFX = "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
Q_CONS = PFX + """SELECT DISTINCT ?celex ?cons WHERE { VALUES ?celex { %s } ?w cdm:resource_legal_id_celex ?celex .
 ?x cdm:act_consolidated_based_on_resource_legal ?w . ?x cdm:resource_legal_id_celex ?cons }"""
Q_NIM = PFX + """SELECT DISTINCT ?celex ?m ?t WHERE { VALUES ?celex { %s } ?w cdm:resource_legal_id_celex ?celex .
 ?x cdm:measure_national_implementing_implements_resource_legal ?w . ?x cdm:resource_legal_id_celex ?m .
 FILTER(CONTAINS(STR(?m), "HRV"))
 OPTIONAL { ?e cdm:expression_belongs_to_work ?x ; cdm:expression_title ?t } }"""
Q_CASE = PFX + """SELECT DISTINCT ?celex ?c WHERE { VALUES ?celex { %s } ?w cdm:resource_legal_id_celex ?celex .
 ?x cdm:case-law_interpretes_resource_legal ?w . ?x cdm:resource_legal_id_celex ?c }"""


def rows(q: str, celexes: list[str], step: int) -> list[dict]:
    out = []
    for i in range(0, len(celexes), step):
        d = X.sparql(q % " ".join(f'"{c}"{X.XS}' for c in celexes[i:i + step]))
        out += [{k: v["value"] for k, v in b.items()} for b in d["results"]["bindings"]]
        print(f"  {min(i + step, len(celexes))}/{len(celexes)}", flush=True)
    return out


def cited() -> tuple[dict, dict, dict]:
    laws, bylaws, tr = defaultdict(set), defaultdict(set), defaultdict(set)
    for r in json.loads((C.OUT / "eu_refs.json").read_text(encoding="utf-8")):
        laws[r["celex"]].add(r["slug"])
        if r["transposition"]:
            tr[r["celex"]].add(r["slug"])
    for r in json.loads((C.OUT / "eu_refs_bylaws.json").read_text(encoding="utf-8")):
        bylaws[r["celex"]].add(r["eli"])
        if r["transposes"]:
            tr[r["celex"]].add(r["eli"])
    return laws, bylaws, tr


def meta() -> None:
    laws, bylaws, tr = cited()
    cel = sorted(set(laws) | set(bylaws))
    print(len(cel), "cited acts: status")
    st = X.lookup(cel)
    reps = sorted({x for s in st.values() for x in s["repealed_by"] + s["implicitly_repealed_by"]} - set(st))
    print(len(reps), "repealing acts: status")
    st.update(X.lookup(reps))
    known = sorted(st)
    print("consolidated versions")
    cons = defaultdict(set)
    for r in rows(Q_CONS, known, 40):
        cons[r["celex"]].add(r["cons"])
    print("measures notified by Croatia")
    nim = defaultdict(dict)
    for r in rows(Q_NIM, [c for c in known if c[5] in "LFD"], 25):
        nim[r["celex"]][r["m"]] = r.get("t") or nim[r["celex"]].get(r["m"])
    print("court cases")
    cases = defaultdict(set)
    for r in rows(Q_CASE, known, 40):
        cases[r["celex"]].add(r["c"])
    out = {}
    for c in known:
        s = st[c]
        today = C.TODAY.replace("-", "")
        out[c] = {**s, "consolidated": sorted(x for x in cons[c] if x[0] == "0" and x[-8:] <= today),
                  "hr_measures": nim[c], "cases": sorted(cases[c]), "laws": sorted(laws.get(c, ())),
                  "bylaws": sorted(bylaws.get(c, ())), "transposed_by": sorted(tr.get(c, ()))}
    C.write("eu_acts.json", out)
    print(len(out), "acts;", sum(1 for v in out.values() if v["consolidated"]), "with a consolidated version;",
          sum(1 for v in out.values() if v["hr_measures"]), "with Croatian measures;", len(set(cel) - set(st)), "unknown;",
          Counter(v["force"] for v in out.values()))


def get(celex: str, lang: str) -> bytes | None:
    """HTML of one act in one language, None when the office has no such HTML (HTTP 404/406)."""
    req = urllib.request.Request(f"https://publications.europa.eu/resource/celex/{celex}",
                                 headers={"User-Agent": X.UA, "Accept": "application/xhtml+xml, text/html;q=0.8",
                                          "Accept-Language": lang})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (300, 404, 406):
                return None
            if e.code in (401, 403, 429):      # refused or told to slow down: stop, do not hammer
                raise
            err: Exception = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        if attempt == 3:
            raise err
        time.sleep(15 * (attempt + 1))
    return None


def path(celex: str, lang: str) -> Path:
    return TEXT / f"{celex.replace('/', '_')}.{lang}.html.gz"


def have(celex: str) -> Path | None:
    for lang in ("hrv", "eng"):
        if path(celex, lang).exists():
            return path(celex, lang)
    return None


def stub(body: bytes) -> bool:
    """A repealed act's last consolidated "version" is a page that only names the repealing act (no articles)."""
    return len(body) < 15_000 and not re.search(r">\s*(?:Članak|Article)\s+(?:1|I|prvi)\b", body.decode("utf-8", "replace"))


def drop_stubs(missing: dict) -> None:
    for f in TEXT.glob("0*.html.gz"):
        if f.stat().st_size < 8_000 and stub(gzip.decompress(f.read_bytes())):
            missing[".".join(f.name.split(".")[:2])] = "repeal notice"
            f.unlink()


def fetch_text(a: dict, celex: str, missing: dict) -> str:
    """Latest consolidated Croatian text, else the Croatian text as published, else English in the same order."""
    order = [(c, "hrv") for c in reversed(a["consolidated"][-2:])] + [(celex, "hrv"), (celex, "eng")]
    for c, lang in order:
        k = f"{c}.{lang}"
        if path(c, lang).exists():
            return "cached"
        if k in missing:
            continue
        body = get(c, lang)
        time.sleep(GAP)
        if body and stub(body):         # a repealed act's last "version" only says what repealed it: take the one before
            missing[k] = "repeal notice"
            continue
        if body and len(body) > 1500:
            path(c, lang).write_bytes(gzip.compress(body, 6))
            return f"{k} {len(body) // 1000} kB"
        missing[k] = "no HTML" if not body else f"only {len(body)} bytes"
    return "none"


def text() -> None:
    acts = json.loads((C.OUT / "eu_acts.json").read_text(encoding="utf-8"))
    args = sys.argv[2:]
    limit = float(args[args.index("--max-seconds") + 1]) if "--max-seconds" in args else 1e9
    only = [x for x in args if x[:1] == "3"]
    missing = json.loads(MISSING.read_text(encoding="utf-8")) if MISSING.exists() else {}
    drop_stubs(missing)
    # most used first: transposed acts, then by number of Croatian acts citing them
    todo = only or sorted(acts, key=lambda c: (-len(acts[c]["transposed_by"]), -(len(acts[c]["laws"]) * 3 + len(acts[c]["bylaws"])), c))
    t0, n = time.monotonic(), Counter()
    try:
        for i, c in enumerate(todo, 1):
            r = fetch_text(acts[c], c, missing)
            n["cached" if r == "cached" else "none" if r == "none" else "fetched"] += 1
            if r != "cached" and i % 25 == 0:
                print(i, "/", len(todo), c, r, dict(n), flush=True)
                MISSING.write_text(json.dumps(missing, indent=0), encoding="utf-8")
            if time.monotonic() - t0 > limit:
                print("stopped at the time limit; run again to continue")
                break
    finally:
        MISSING.write_text(json.dumps(missing, indent=0), encoding="utf-8")
    print("done", dict(n))


def recitals() -> None:
    acts = json.loads((C.OUT / "eu_acts.json").read_text(encoding="utf-8"))
    missing = json.loads(MISSING.read_text(encoding="utf-8")) if MISSING.exists() else {}
    todo = [c for c, a in acts.items() if c[5] in "LF" and (a["laws"] or a["bylaws"]) and a["consolidated"]
            and not path(c, "hrv").exists() and not path(c, "eng").exists()]
    todo.sort(key=lambda c: -len(acts[c]["transposed_by"]))
    if sys.argv[2:]:
        todo = [c for c in todo if c in sys.argv[2:]]
    n = Counter()
    try:
        for i, c in enumerate(todo, 1):
            for lang in ("hrv", "eng"):
                if f"{c}.{lang}" in missing:
                    continue
                body = get(c, lang)
                time.sleep(GAP)
                if body and len(body) > 1500:
                    path(c, lang).write_bytes(gzip.compress(body, 6))
                    n[lang] += 1
                    break
                missing[f"{c}.{lang}"] = "no HTML"
            if i % 50 == 0:
                print(i, "/", len(todo), dict(n), flush=True)
                MISSING.write_text(json.dumps(missing, indent=0), encoding="utf-8")
    finally:
        MISSING.write_text(json.dumps(missing, indent=0), encoding="utf-8")
    print("done", len(todo), dict(n))


def raw() -> None:
    for arg in sys.argv[2:]:
        c, _, only = arg.partition(":")         # "32010L0075:eng" also keeps the English text next to the Croatian one
        langs = (only,) if only else ("hrv", "eng")
        got = "cached" if any(path(c, lang).exists() for lang in langs) else None
        for lang in langs:
            if got:
                break
            body = get(c, lang)
            time.sleep(GAP)
            if body and len(body) > 1500:
                path(c, lang).write_bytes(gzip.compress(body, 6))
                got = f"{lang} {len(body) // 1000} kB"
        print(c, got or "no HTML", flush=True)


if __name__ == "__main__":
    {"meta": meta, "text": text, "recitals": recitals, "raw": raw}[sys.argv[1] if len(sys.argv) > 1 else "meta"]()
