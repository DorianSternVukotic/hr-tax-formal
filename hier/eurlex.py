"""Look up the status of every EU act the laws in force cite, in the EU
Publications Office SPARQL endpoint (public data; only CELEX numbers are sent).
Responses are cached in data/eurlex/. One request every 2 s.

Then compare: unknown CELEX, cited title vs official Croatian title, acts no
longer in force (with the repealing act), and OJ dates.

Output: hier/out/eurlex_status.json, hier/out/eu_candidates.json
Usage:  python -I -X utf8 hier/eurlex.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
from detectors import stems  # noqa: E402

CACHE = C.ROOT / "data" / "eurlex"
CACHE.mkdir(parents=True, exist_ok=True)
EP = "https://publications.europa.eu/webapi/rdf/sparql"
UA = "legal-research script (python-urllib)"
XS = "^^<http://www.w3.org/2001/XMLSchema#string>"
Q = """PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT ?celex ?force ?end ?date ?rep ?irep ?title WHERE {
 VALUES ?celex { %s }
 ?w cdm:resource_legal_id_celex ?celex .
 OPTIONAL { ?w cdm:resource_legal_in-force ?force }
 OPTIONAL { ?w cdm:resource_legal_date_end-of-validity ?end }
 OPTIONAL { ?w cdm:work_date_document ?date }
 OPTIONAL { ?r cdm:resource_legal_repeals_resource_legal ?w . ?r cdm:resource_legal_id_celex ?rep }
 OPTIONAL { ?r2 cdm:resource_legal_implicitly_repeals_resource_legal ?w . ?r2 cdm:resource_legal_id_celex ?irep }
 OPTIONAL { ?e cdm:expression_belongs_to_work ?w ;
            cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/HRV> ;
            cdm:expression_title ?title }
}"""
_last = 0.0


def sparql(q: str) -> dict:
    global _last
    p = CACHE / (hashlib.sha1(q.encode()).hexdigest()[:20] + ".json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    wait = 2.0 - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    url = EP + "?" + urllib.parse.urlencode({"query": q, "format": "application/sparql-results+json"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            break
        except Exception:  # transient endpoint errors: back off and retry
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    _last = time.monotonic()
    d = json.loads(body)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def lookup(celexes: list[str]) -> dict:
    st: dict = {}
    for i in range(0, len(celexes), 40):
        batch = celexes[i:i + 40]
        d = sparql(Q % " ".join(f'"{c}"{XS}' for c in batch))
        for b in d["results"]["bindings"]:
            v = {k: x["value"] for k, x in b.items()}
            s = st.setdefault(v["celex"], {"force": None, "end": None, "date": None, "repealed_by": set(),
                                            "implicitly_repealed_by": set(), "title": None})
            s["force"] = v.get("force", s["force"])
            s["end"] = v.get("end", s["end"])
            s["date"] = v.get("date", s["date"])
            s["title"] = v.get("title", s["title"])
            if v.get("rep"):
                s["repealed_by"].add(v["rep"])
            if v.get("irep"):
                s["implicitly_repealed_by"].add(v["irep"])
        print(f"{min(i + 40, len(celexes))}/{len(celexes)}", flush=True)
    for s in st.values():
        s["repealed_by"] = sorted(s["repealed_by"])
        s["implicitly_repealed_by"] = sorted(s["implicitly_repealed_by"])
    return st


def title_match(cited: str, official: str) -> float:
    a = stems(cited)
    if not a:
        return 1.0
    return len(a & stems(official)) / len(a)


def main() -> None:
    refs = json.loads((C.OUT / "eu_refs.json").read_text(encoding="utf-8"))
    celexes = sorted({r["celex"] for r in refs})
    st = lookup(celexes)
    C.write("eurlex_status.json", st)
    # repealing acts' titles, for the report
    reps = sorted({x for s in st.values() for x in s["repealed_by"] + s["implicitly_repealed_by"]} - set(st))
    st2 = lookup(reps) if reps else {}
    cands = []
    by = defaultdict(list)
    for r in refs:
        by[(r["slug"], r["celex"])].append(r)
    for (slug, celex), rs in by.items():
        s = st.get(celex)
        r0 = rs[0]
        base = {"slug": slug, "law": r0["law"], "celex": celex, "cited": r0["cited"], "n_refs": len(rs),
                "arts": sorted({r["art"] for r in rs}, key=lambda x: (len(x), x)),
                "transposition_only": all(r["transposition"] for r in rs), "text": r0["text"]}
        if s is None:
            cands.append({**base, "check": "unknown_celex", "tier": "B"})
            continue
        for r in rs:
            if r["title_cited"] and s.get("title"):
                tm = title_match(r["title_cited"], s["title"])
                if tm < 0.5:
                    cands.append({**base, "check": "title_mismatch", "tier": "A" if tm < 0.25 else "B",
                                  "art": r["art"], "stavak": r["stavak"], "title_cited": r["title_cited"],
                                  "title_official": s["title"], "score": round(tm, 2), "text": r["text"]})
                    break
        if s.get("force") == "0":
            rep = s["repealed_by"] or s["implicitly_repealed_by"]
            cands.append({**base, "check": "not_in_force", "tier": "B" if base["transposition_only"] else "A",
                          "end": s.get("end"), "repealed_by": rep,
                          "repealed_by_title": [(st2.get(x) or st.get(x) or {}).get("title") for x in rep],
                          "title_official": s.get("title")})
        for r in rs:
            if r.get("oj") and s.get("date"):
                y = r["oj"]["date"][:4]
                if int(y) < int(s["date"][:4]):
                    cands.append({**base, "check": "oj_before_act", "tier": "B", "art": r["art"], "oj": r["oj"],
                                  "date": s["date"], "text": r["text"]})
                    break
        for r in rs:
            tdate = C.parse_date(re.sub(r"\s+", " ", (s.get("title") or "").replace(" ", " ").replace("оd", "od"))[:160])
            off = tdate or (s.get("date") or "")[:10]
            if r.get("date_cited") and off and r["date_cited"] != off:
                cands.append({**base, "check": "date_mismatch", "tier": "A", "art": r["art"], "stavak": r["stavak"],
                              "date_cited": r["date_cited"], "date_official": off,
                              "title_official": s.get("title"), "text": r["text"]})
                break
    # the kind of act named in the citation vs the official title (implementing/delegated, issuing body)
    for r in refs:
        s = st.get(r["celex"])
        if not s or not s.get("title"):
            continue
        ci = r["cited"].lower()
        head = s["title"].lower().replace(" ", " ")
        head = re.sub(r"^\d{2,4}/\d+/\w+:\s*", "", head)  # "2011/884/EU: Provedbena odluka ..."
        head = head[:head.find(r["celex"][1:5])] if r["celex"][1:5] in head else head[:80]
        bad = None
        if "provedben" in ci and "provedben" not in head:
            bad = "cited as implementing act"
        elif "delegiran" in ci and "delegiran" not in head:
            bad = "cited as delegated act"
        elif "komisije" in ci and "komisij" not in head and "komisij" not in s["title"].lower()[:120]:
            bad = "cited as Commission act"
        elif ("provedben" in head or "delegiran" in head) and "uredb" in ci and "provedben" not in ci and "delegiran" not in ci                 and "parlamenta" in ci:
            bad = "cited as act of Parliament and Council"
        if bad:
            cands.append({"slug": r["slug"], "law": r["law"], "celex": r["celex"], "check": "type_mismatch", "tier": "A",
                          "why": bad, "art": r["art"], "stavak": r["stavak"], "cited": r["cited"],
                          "title_official": s["title"], "text": r["text"]})
    # one-character typos: a number cited rarely in a law, one edit away from a number the same law cites often
    per_law = defaultdict(Counter)
    for r in refs:
        per_law[r["slug"]][r["celex"]] += 1
    for slug, cnt in per_law.items():
        for c1, n1 in cnt.items():
            for c2, n2 in cnt.items():
                if c1 == c2 or n1 > 4 or n2 < n1 + 2 or c1[5] != c2[5]:
                    continue
                a, b = c1[1:5] + c1[6:], c2[1:5] + c2[6:]
                if sum(x != y for x, y in zip(a, b)) == 1 or sorted(a) == sorted(b) and sum(x != y for x, y in zip(a, b)) == 2:
                    r0 = next(r for r in refs if r["slug"] == slug and r["celex"] == c1)
                    if c1 in st and c2 in st:
                        t1, t2 = stems(st[c1].get("title") or ""), stems(st[c2].get("title") or "")
                        if t1 and t2 and len(t1 & t2) / min(len(t1), len(t2)) >= 0.3:
                            continue  # sibling acts on the same subject (ESA regulations, CAP package): not a typo
                    cands.append({"slug": slug, "law": r0["law"], "celex": c1, "likely": c2, "n_refs": n1, "n_likely": n2,
                                  "check": "near_number", "tier": "A" if c1 not in st else "B",
                                  "exists": c1 in st, "title_official": (st.get(c1) or {}).get("title"),
                                  "likely_title": (st.get(c2) or {}).get("title"), "art": r0["art"],
                                  "cited": r0["cited"], "text": r0["text"]})
    C.write("eu_candidates.json", cands)
    print(Counter((c["check"], c["tier"]) for c in cands))
    print(Counter(s.get("force") for s in st.values()), len(set(celexes) - set(st)), "unknown")


if __name__ == "__main__":
    main()
