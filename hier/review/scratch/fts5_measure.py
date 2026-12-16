"""Would a full-text search have surfaced the authorisation reviewers missed? (task infra-fts5-search)

    NN_OFFLINE=1 python -I -X utf8 hier/review/scratch/fts5_measure.py [--cases N] [--out PATH]

Cases: the rejections of rounds 3-4 (G01-G31) whose first cause in method_review.py is 'authorisation exists'
(the same keyword heuristic, copied below; 91 cases). Target: the provisions in the adjudicator's
law_provision field, parsed into (law, article) pairs. A search 'surfaces' the target if one of its top-k rows is
that article: a consolidated-law row of that law with that article number, an NN row of an act in that law's
family (base or amending act) with that article number, or an amending-act row that changes or inserts that
article ("U članku N." / "Članak N.").

Queries are built mechanically from what the reviewer had (no adjudication text): the content words of the
finding's bylaw_quote, stemmed to prefixes (Croatian endings), stopwords dropped.
  Q-or   : all stems ORed, BM25 ranking.
  Q-and3 : the 3 rarest stems ANDed (2, then 1 if nothing matches).
Scopes: 'own law' = the laws in the reviewer's batch bundle (lawgroup/<G>/law_*_acts.txt and
law_*_today_UNVERIFIED.txt) with their amending acts; 'all laws' = every law and the Ustav (--laws-only); 'both' = the two searches together.
Sanity check (not a realistic measure): the adjudicator's own law_quote as Q-or query, to validate the matching.
Classes: 'misread' = every target article was already cited by the reviewer (search cannot add much);
'same law' = a target article in a batch law the reviewer did not cite; 'other law' = a target in another law.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "hier" / "review"
sys.path.insert(0, str(ROOT / "tools"))
import nn_search  # noqa: E402

# copied from method_review.py (section 2) so that the case set is identical
CAUSES = [
    ("lapsed/repealed bylaw", r"repealed by|lapsed|spent|no longer in force|ceased"),
    ("stale law text / missed amendment", r"amend|renumber|deleted by|consolidated|replaced by|as rewritten|in force today|was changed"),
    ("authorisation exists", r"authoris|delegat|empower|basis in|express(ly)? (allows|provides)|ovlašt"),
    ("restates law / ZUP", r"restat|repeats|mirrors|copies|ZUP|general administrative"),
    ("EU law requires/allows it", r"Directive|Regulation|EU law|Euratom|Union"),
    ("instructional deadline / late bylaw", r"instructional"),
    ("misread / not in text", r"misread|does not say|not what|no such|does not exist|wrong reading|overstat"),
    ("policy choice / detail", r"policy|procedural detail|technical detail|within the (authoris|delegat)|discretion"),
]
STOP = set("""i u na za od do s sa se je su da ne te ili a o po pri iz k prema kao ako li bi biti bude budu će može
mogu mora moraju ovoga ovog ove ovaj ova ovo ovim ovih tog toga tom taj ta to koji koja koje kojeg kojega kojem kojemu
kojim kojima kojih kojoj čiji svoje svog svoga svojim njegov njegova njegove njihov njihova njihove nakon prije tijekom
između osim ukoliko kada kad gdje što sve svi sva svih svaki svaka svako jedan jedna jedno dva dvije tri dana godine
broj br narodne novine članka članku članak članci članaka stavka stavku stavak stavcima točke točki točka točkom
podstavka podstavku alineje pravilnika pravilnikom pravilnik zakona zakonom zakon sukladno odnosno također već još
samo više manje mjesec mjeseca nije nisu neće treba putem način načina radi zbog ovome onda tada drugi druga drugo
drugih drugim prvi prva prvog iste isti isto istog posebno posebnim propisom propisa propisima propisanim""".split())
EU_RE = re.compile(r"\b(GDPR|Directive|Direktiv\w*|Regulation|\(EU\)|\(EZ\)|\(EEZ\)|TFEU|UFEU|Charter|Povelj\w*)\b")
ELI_RE = re.compile(r"\b(\d{4})/(\d{1,3})/(\d{1,5})\b")
# 'čl. 56.b' / 'čl. 56b' -> 56b; 'čl. 144 t. 3' -> 144 (a letter counts only when attached); 'čl. 79-86' -> range
ART_RE = re.compile(r"\b(?:čl\.?|članak|članka|članku|art\.)\s*(\d+)(?:\.?([a-zšđčćž])(?![\wšđčćž]))?\.?"
                    r"(?:\s*[-–]\s*(\d+)\.?(?![a-z]))?", re.I)
ABBR = {"zup": "Zakon o općem upravnom postupku", "zus": "Zakon o upravnim sporovima",
        "zov": "Zakon o veterinarstvu", "zzop": "Zakon o zaštiti od požara",
        "zspc": "Zakon o sigurnosti prometa na cestama", "zdsv": "Zakon o Državnom sudbenom vijeću",
        "zl": "Zakon o lijekovima", "zpp": "Zakon o parničnom postupku", "zoo": "Zakon o obveznim odnosima"}


def fold(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def load_cases() -> list[dict]:
    raw, adj = {}, {}
    for f in sorted((R / "lawgroup_out").glob("G*.json")):
        for k, x in enumerate(json.loads(f.read_text(encoding="utf-8"))):
            raw[f"{f.stem}-{k:02d}"] = x
    for f in sorted((R / "lawgroup_adjudicate").glob("out_G*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            adj[x["key"]] = x
    out = []
    for k, a in adj.items():
        g = int(re.match(r"G(\d+)", k).group(1))
        if g > 31 or a.get("verdict") != "REJECTED" or raw.get(k, {}).get("category") == "none":
            continue
        hits = [n for n, p in CAUSES if re.search(p, a.get("reason") or "", re.I)]
        if hits and hits[0] == "authorisation exists":
            out.append({"key": k, "batch": k.split("-")[0], "rev": raw[k], "adj": a})
    return out


class Laws:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        self.fam = defaultdict(set)      # slug -> NN elis
        self.slugs_of = defaultdict(set)  # eli -> slugs
        for s, e in con.execute("SELECT slug, eli FROM family"):
            self.fam[s].add(e)
            self.slugs_of[e].add(s)
        self.title = {s: t for s, t in con.execute("SELECT slug, title FROM laws")}
        for s, e in con.execute("SELECT slug, base FROM laws WHERE base != ''"):
            self.fam[s].add(e)
            self.slugs_of[e].add(s)
        self.nn_title = {e: t for e, t in con.execute("SELECT eli, title FROM acts WHERE kind='nn'")}

    def by_name(self, name: str) -> set[str]:
        n = re.sub(r"[\s,;:]+$", "", name.strip())
        n = ABBR.get(n.lower(), n)
        if n.lower().startswith("ustav"):
            return set()
        nl = n.lower()
        m = {s for s, t in self.title.items() if (t or "").lower() == nl}
        if not m:   # inflected: 'Zakona o ...' -> match on the part after the first word
            tail = re.sub(r"^\w+\s+", "", nl)
            if len(tail) > 8:
                m = {s for s, t in self.title.items() if (t or "").lower().endswith(tail)}
        return m


def parse_citation(text: str, laws: Laws, fallback: set[str]) -> tuple[list[dict], list[str]]:
    """Adjudicator/reviewer law_provision -> targets [{slugs, elis, art}] and notes."""
    targets, notes = [], []
    ctx_slugs: set[str] = set()
    ctx_elis: set[str] = set()
    segs, cur, depth = [], "", 0
    for ch in text or "":     # split on ';' outside parentheses
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and depth <= 0:
            segs.append(cur)
            cur = ""
        else:
            cur += ch
    segs.append(cur)
    for seg in segs:
        seg = seg.strip()
        if not seg:
            continue
        if EU_RE.search(seg) and not re.search(r"\b(Zakon|ZUP|Ustav)", seg):
            notes.append("eu: " + seg[:60])
            continue
        elis = list(dict.fromkeys(f"{a}/{int(b)}/{int(c)}" for a, b, c in ELI_RE.findall(seg)))
        m = re.search(r"\b(?:čl\.|članak|članka|članku|art\.)", seg)
        name = seg[:m.start()] if m else seg
        name = re.sub(r"\(.*?\)", "", name).strip(" ,")
        is_ustav = name.lower().startswith("ustav") or re.search(r"\bUstav\w*\b", name or "") is not None
        slugs: set[str] = set()
        for e in elis:   # the law of the first ELI that belongs to a known law (later ones: amendments, repeals)
            slugs = set(laws.slugs_of.get(e, set()))
            if slugs:
                break
        if not slugs and name and not is_ustav:
            slugs = laws.by_name(name)
        nn_elis = set() if slugs else set(elis)
        if is_ustav:
            nn_elis |= {e for e, t in laws.nn_title.items() if (t or "").lower().startswith("ustav republike hrvatske")}
            slugs = set()
        if not slugs and not nn_elis:
            if ctx_slugs or ctx_elis:
                slugs, nn_elis = set(ctx_slugs), set(ctx_elis)
                notes.append("context: " + seg[:40])
            else:
                slugs = set(fallback)
                notes.append("batch-law fallback: " + seg[:40])
        seen = set()
        for mm in ART_RE.finditer(seg):
            a, letter, hi = mm.group(1), (mm.group(2) or "").lower(), mm.group(3)
            arts = ([str(x) for x in range(int(a), int(hi) + 1)] if hi and not letter and 0 < int(hi) - int(a) <= 15
                    else [a + letter])
            # an article of an amending act ("NN 80/22 čl. 12", "2023/30/515 čl. 11", "čl. 13 of the amending act
            # (2011/124/2480)", "čl. 19 ... Zakona o izmjenama ... (2017/127/2879)"): only that act's own article
            pre = seg[max(0, mm.start() - 22):mm.start()]
            post = seg[mm.end():mm.end() + 90]
            if re.match(r"\s*(?:Uredb\w*|Direktiv\w*|Regulation|Directive)\s*\((?:EU|EZ|EEZ)\)", post):
                continue   # an article of an EU act, not in the index
            own = None
            pm = re.search(r"(\d{4}/\d+/\d+|NN\s*\d+/\d+)\s*,?\s*$", pre)
            if pm or re.match(r"\s*(?:(?:st|t|al|podst)\.\s*[\d.\-–, i]+\s*)*(?:of\s+(?:the\s+)?amending|of\s+\d{4}/|"
                              r"of\s+(?:Uredb|Zakon)\w*\s+\d{4}/|Zakona\s+o\s+izmjen|Zakona\s+o\s+dopun|iz\s+\d{4}/)",
                              post):
                if pm and ELI_RE.fullmatch(pm.group(1)):
                    own = pm.group(1)
                else:
                    em = ELI_RE.search(seg, mm.end())
                    own = f"{em.group(1)}/{int(em.group(2))}/{int(em.group(3))}" if em else None
            for x in arts:
                if (x, own) in seen:
                    continue
                seen.add((x, own))
                if own:
                    targets.append({"slugs": [], "elis": [own], "art": x, "ustav": False, "amending_art": True})
                else:
                    targets.append({"slugs": sorted(slugs), "elis": sorted(nn_elis), "art": x, "ustav": is_ustav})
        segt = [t for t in targets if t.get("_seg") is None]
        if any(not t.get("amending_art") for t in segt):
            for t in segt:   # the amending article only carried a law article named in the same segment
                t["vehicle"] = bool(t.get("amending_art"))
        for t in segt:
            t["_seg"] = len(notes) + len(targets)
        if slugs or nn_elis:
            ctx_slugs, ctx_elis = slugs, nn_elis
    for t in targets:
        t.pop("_seg", None)
    return targets, notes


def art_pat(art: str) -> re.Pattern:
    n, l = re.match(r"(\d+)([a-zšđčćž]?)", art).groups()
    tail = rf"\s*\.?\s*{l}(?![\w])" if l else r"\.(?!\s*[a-zšđčćž]\b)"
    return re.compile(rf"(?:^|\n)\s*(?:»\s*)?(?:U\s+članku\s+{n}{tail}|Članak\s+{n}{tail}|Iza\s+članka\s+\d+\.?\s*[a-z]?\s*"
                      rf"dodaje\s+se\s+članak\s+{n}{tail})", re.I)


def is_hit(h: dict, t: dict, laws: Laws) -> bool:
    if h["kind"] == "law":
        return h["slug"] in t["slugs"] and h["art"] == t["art"]
    fam = set(t["elis"])
    for s in t["slugs"]:
        fam |= laws.fam.get(s, set())
    if h["eli"] not in fam:
        return False
    if h["art"].split("#")[0] == t["art"]:
        return True
    if t.get("amending_art"):
        return False
    return bool(art_pat(t["art"]).search(h["text"] or ""))


def stems(text: str, cap: int = 15) -> list[str]:
    out = []
    for w in re.findall(r"[^\W\d_]+", (text or "").lower()):
        if len(w) < 4 or w in STOP:
            continue
        s = w[:max(4, len(w) - 2)]
        if s not in out:
            out.append(s)
    return out[:cap]


class DF:
    """Document frequency of a prefix, from an fts5vocab table (sum over matching terms)."""

    def __init__(self, con: sqlite3.Connection):
        self.con = con
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS temp.vocab USING fts5vocab(main, fts, row)")
        self.cache: dict[str, int] = {}

    def __call__(self, stem: str) -> int:
        p = fold(stem)
        if p not in self.cache:
            hi = p[:-1] + chr(ord(p[-1]) + 1)
            self.cache[p] = self.con.execute("SELECT coalesce(sum(doc),0) FROM vocab WHERE term>=? AND term<?",
                                             (p, hi)).fetchone()[0]
        return self.cache[p]


def run_search(con, q, scope, batch_laws, limit):
    kw = {"law": tuple(batch_laws)} if scope == "own" else {"laws_only": True}
    try:
        return nn_search.search(q, con=con, limit=limit, full=True, **kw)["hits"]
    except sqlite3.OperationalError as e:
        print("  query error", q[:80], e, flush=True)
        return []


def first_rank(hits, targets, laws) -> int | None:
    for i, h in enumerate(hits, 1):
        if any(is_hit(h, t, laws) for t in targets):
            return i
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=0)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--out", default=str(R / "scratch" / "fts5_measure.json"))
    a = ap.parse_args()
    con = nn_search.connect()
    laws = Laws(con)
    df = DF(con)
    cases = load_cases()
    print(f"cases: {len(cases)}", flush=True)
    if a.cases:
        cases = cases[:a.cases]
    t0 = time.time()
    res = []
    for c in cases:
        batch_laws = sorted({re.sub(r"^law_|(_today_UNVERIFIED|_acts)\.txt$", "", f.name)
                             for f in (R / "lawgroup" / c["batch"]).glob("law_*.txt")
                             if re.search(r"(_today_UNVERIFIED|_acts)\.txt$", f.name)})
        targets, notes = parse_citation(c["adj"].get("law_provision", ""), laws, set(batch_laws))
        rtargets, _ = parse_citation(c["rev"].get("law_provision", ""), laws, set(batch_laws))
        cited = {(s, t["art"]) for t in rtargets for s in t["slugs"]}
        for t in targets:
            slugs = set(t["slugs"])
            for e in t["elis"] if t.get("amending_art") else []:
                slugs |= laws.slugs_of.get(e, set())
            if t["ustav"]:
                t["status"] = "ustav"
            elif t.get("vehicle"):
                t["status"] = "vehicle"
            elif any((s, t["art"]) in cited for s in t["slugs"]):
                t["status"] = "cited"
            elif slugs & set(batch_laws):
                t["status"] = "same"
            else:
                t["status"] = "other"
        st_all = [t["status"] for t in targets]
        if not targets:
            cls = "no target"
        elif "other" in st_all:
            cls = "other law"
        elif "same" in st_all:
            cls = "same law"
        elif "cited" in st_all or "vehicle" in st_all:
            cls = "misread"
        else:
            cls = "ustav only"
        new = [t for t in targets if t["status"] in ("same", "other")]
        quote = c["rev"].get("bylaw_quote") or ""
        st = stems(quote)
        q_or = " OR ".join(s + "*" for s in st)
        rare = sorted(st, key=df)
        row = {"key": c["key"], "bylaw": c["adj"].get("bylaw"), "class": cls,
               "adj_law_provision": c["adj"].get("law_provision", ""),
               "rev_law_provision": c["rev"].get("law_provision", ""),
               "targets": [f"{t['status']}: {','.join(t['slugs']) or ','.join(t['elis'][:2])} čl. {t['art']}"
                           for t in targets],
               "notes": notes, "batch_laws": batch_laws, "q_or": q_or, "ranks": {}, "ranks_any": {}, "top": {}}
        runs = {}
        if st and targets:
            for scope in ("own", "all"):
                runs[f"or/{scope}"] = run_search(con, q_or, scope, batch_laws, a.k)
                hits = []
                for n in (3, 2, 1):
                    q = " ".join(s + "*" for s in rare[:n])
                    hits = run_search(con, q, scope, batch_laws, a.k)
                    if hits:
                        break
                row["q_and"] = " ".join(s + "*" for s in rare[:3])
                runs[f"and3/{scope}"] = hits
        lq = stems(c["adj"].get("law_quote") or "", cap=25)
        if lq and targets:
            runs["sanity/all"] = run_search(con, " OR ".join(s + "*" for s in lq), "all", batch_laws, a.k)
        for key, hits in runs.items():
            row["ranks"][key] = first_rank(hits, new, laws) if new else None
            row["ranks_any"][key] = first_rank(hits, targets, laws)
            row["top"][key] = [f"{h['eli']} {h['art']} {h['kind']}" for h in hits]
        res.append(row)
        print(f"{c['key']:8} {time.time() - t0:5.0f}s {cls:10} new {json.dumps(row['ranks'])} "
              f"any {json.dumps(row['ranks_any'])}  {row['targets'][:4]}", flush=True)
    el = time.time() - t0

    def ok(r, key, k, field):
        v = r[field].get(key)
        return v is not None and v <= k

    summary = {"cases": len(res), "seconds": round(el), "classes": Counter(r["class"] for r in res)}
    measurable = [r for r in res if r["ranks_any"]]
    groups = {"missed (same+other law)": ([r for r in measurable if r["class"] in ("same law", "other law")], "ranks"),
              "same law": ([r for r in measurable if r["class"] == "same law"], "ranks"),
              "other law": ([r for r in measurable if r["class"] == "other law"], "ranks"),
              "misread (any target)": ([r for r in measurable if r["class"] == "misread"], "ranks_any"),
              "all measurable (any target)": (measurable, "ranks_any")}
    table = {}
    for gname, (rows, field) in groups.items():
        line = {"n": len(rows)}
        for key in ("or/own", "or/all", "and3/own", "and3/all", "sanity/all"):
            for k in ((5, 10, 20) if key.startswith("or/") else (20,)):
                line[f"{key}@{k}"] = sum(ok(r, key, k, field) for r in rows)
        for S in ("or", "and3"):
            line[f"{S}/own+all@20"] = sum(any(ok(r, f"{S}/{x}", 20, field) for x in ("own", "all")) for r in rows)
        line["any query@20"] = sum(any(ok(r, kk, 20, field) for kk in r[field] if not kk.startswith("sanity"))
                                   for r in rows)
        table[gname] = line
    summary["table"] = table
    Path(a.out).write_text(json.dumps({"summary": summary, "cases": res}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
