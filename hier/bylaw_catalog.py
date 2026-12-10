"""Catalogue of every bylaw-type act in the NN cache: legal basis, issuer,
role (base / amendment / repeal / consolidated), links to the acts it amends or
repeals, and whether it is still in force.

Sources, in order of trust: ELI JSON-LD relations (2015 on: based_on, amends,
repeals, repealed_by, changed_by), then the act's own text (preamble "Na temelju
članka ... Zakona o ... (NN ...)", "U Pravilniku o ... (NN ...)", "prestaje
važiti Pravilnik o ... (NN ...)").

Output: hier/out/bylaws.json
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/bylaw_catalog.py
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
from authorisations import art_refs  # noqa: E402
from vacatio import BYLAW_PREFIX, pub_date  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402

NNREF = r"\(\s*[»\"„']?\s*Narodne\s+novine[«\"“']?\s*,?\s*(?:br\.|broj|brojevi)?\s*(?P<nn>[^)]{2,400})\)"
ACT_NAME = (r"(?P<kind>Zakon\w*|Uredb\w*|Pravilnik\w*|Odluk\w*|Naredb\w*|Naput\w*|Ustav\w*|Kodeks\w*|Statut\w*|Pravil\w+|"
            r"Poslovnik\w*|Zakonik\w*|Metodologij\w*|Tarif\w*)")
NAMECH = r"(?:[^()]|\((?:EU|EZ|EEZ|Euratom|EU,\s*Euratom)\))"
BASIS_RX = re.compile(r"(?:" + ACT_NAME + r"\s+(?P<name>(?:o|za|kojim|kojom)\s+" + NAMECH + r"{2,300}?|Republike\s+Hrvatske"
                      + NAMECH + r"{0,80}?)|(?P<name2>[A-ZČĆĐŠŽ][a-zčćđšž]+(?:\s+[a-zčćđšž]+)?)\s+(?P<kind2>zakon\w*|zakonik\w*))\s*"
                      + NNREF, re.S)


def mkind(m: re.Match) -> str:
    return (m.group("kind") or m.group("kind2") or "").lower()


def mname(m: re.Match) -> str:
    return m.group("name") or (m.group("name2") + " " + m.group("kind2"))
REPEAL_RX = re.compile(r"(?:prestaj\w+\s+važiti|prestaje\s+važenje|stavlja\w*\s+se\s+izvan\s+snage|prestaje\s+se\s+primjenjivati)"
                       r"(?P<body>.{0,1500})", re.I | re.S)
NN_ISSUE = re.compile(r"(\d{1,3})\s*/\s*(\d{2,4})")


def nn_issues(s: str) -> list[tuple[int, int]]:
    out = []
    for n, y in NN_ISSUE.findall(s):
        y = int(y)
        if y < 100:
            y += 2000 if y < 50 else 1900
        out.append((y, int(n)))
    return out


def norm(t: str) -> str:
    t = re.sub(r"\s+", " ", t.lower()).strip(" .,")
    return t


def stem_set(t: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-zčćđšž]{3,}", t.lower())} - {"zakon", "pravi", "uredb", "odluk", "narod", "novin"}


def role_of(title: str) -> str:
    t = title.lower()
    if "pročišćeni tekst" in t:
        return "consolidated"
    if re.match(r"uredb\w*\s+o\s+(?:izmjen\w*|dopun\w*)[^,]{0,25}\s+zakona\b", t):
        return "decree_law"   # Vlada decree amending a law under delegated powers (Ustav čl. 88)
    if re.search(r"o\s+prestanku\s+važenja|o\s+stavljanju\s+izvan\s+snage|o\s+ukidanju", t):
        return "repeal"
    if re.search(r"o\s+(?:izmjen\w*|dopun\w*)(?:\s+i\s+(?:izmjen\w*|dopun\w*))?\s+(?:pravilnika|uredbe|naredbe|naputka|pravila|"
                 r"upute|uputa|kodeksa|statuta|poslovnika|metodologije|tarife|standarda)", t):
        return "amendment"
    return "base"


def base_title(title: str) -> str:
    """'Pravilnik o izmjenama Pravilnika o X' -> 'pravilnika o x' -> key 'o x'."""
    t = norm(title)
    m = re.search(r"(?:izmjen\w*|dopun\w*|važenja|snage|ukidanju)\s+(?:pravilnika|uredbe|naredbe|naputka|pravila|upute|uputa|"
                  r"kodeksa|statuta|poslovnika|metodologije|tarife|standarda)\s+(.*)$", t)
    return (m.group(1) if m else re.sub(r"^\w+\s+", "", t)).strip()


class Index:
    """NN index rows by (year, issue), and law slugs by act ELI."""

    def __init__(self) -> None:
        self.rows = [json.loads(l) for l in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
        for r in self.rows:   # NN titles carry soft hyphens that split words
            r["title"] = r["title"].replace("­", "")
        self.by_issue: dict = defaultdict(list)
        for r in self.rows:
            y, i, _ = r["eli"].split("/")
            self.by_issue[(int(y), int(i))].append(r)
        self.law_of: dict = {}
        self.laws = C.load_laws()
        for l in self.laws:
            for e in [l["base"]] + list(l.get("amendments") or []) + list(l.get("pt") or []) + list(l.get("corrections") or []):
                if isinstance(e, dict):
                    e = e.get("eli")
                if e:
                    self.law_of[e] = l["slug"]
        self.law_by_slug = {l["slug"]: l for l in self.laws}

    def resolve(self, kind: str, name: str, issues: list[tuple[int, int]], prefix: str | None = None) -> list[str]:
        """ELIs in the cited NN issues whose title matches 'kind name'."""
        want = stem_set(name)
        out = []
        for yi in issues:
            best, score = None, 0.0
            for r in self.by_issue.get(yi, []):
                t = r["title"].lower()
                if prefix and not t.startswith(prefix):
                    continue
                s = stem_set(t)
                if not want or not s:
                    continue
                sc = len(want & s) / len(want | s)   # Jaccard: a short name must not match a long title
                if sc > score:
                    best, score = r["eli"], sc
            if best and score >= 0.5:
                out.append(best)
        return out


def parse_basis(text: str, idx: Index) -> list[dict]:
    out = []
    pos = 0
    for m in BASIS_RX.finditer(text):
        kind = mkind(m)
        issues = nn_issues(m.group("nn"))
        prefix = "zakon" if kind.startswith("zakon") else None
        nm = mname(m)
        if m.group("name2"):
            prefix = None
        elis = idx.resolve(kind, nm, issues[:1] + issues[-1:], prefix) if issues else []
        slug = next((idx.law_of[e] for e in elis if e in idx.law_of), None)
        out.append({"kind": kind[:6], "name": norm(nm)[:200], "nn": [f"{n}/{y}" for y, n in issues][:20],
                    "arts": art_refs(text[pos:m.start()]),
                    "eli": elis[:1], "law_slug": slug})
        pos = m.end()
    return out


def head(eli: str) -> dict:
    h = nn.html(eli)
    bl = parse.blocks(h)
    issuer, basis = "", ""
    for k, t in bl[:12]:
        if k == "title" and not issuer:
            issuer = t.strip()
        if k == "text" and (re.match(r"\s*(?:Na\s+temelju|Temeljem|Na\s+osnovi|Sukladno|U\s+skladu|Na\s+osnovu)", t)
                            or re.search(r"\bna\s+temelju\s+član", t[:300], re.I)):
            basis = t.strip()
            break
    meta = next((t for k, t in bl if k == "table" and "Donositelj" in t), "")
    m = re.search(r"Donositelj:\s*([^\n]+)", meta)
    return {"html": h, "issuer": (m.group(1).strip() if m else issuer)[:200], "basis_raw": basis[:1500],
            "published": pub_date(h)}


def main() -> None:
    t0 = time.time()
    idx = Index()
    sel = [r for r in idx.rows if r["title"].strip().lower().startswith(BYLAW_PREFIX)]
    cat = []
    miss = 0
    for n, r in enumerate(sel, 1):
        eli = r["eli"]
        try:
            hd = head(eli)
        except FileNotFoundError:
            miss += 1
            continue
        md = {}
        if int(eli[:4]) >= 2015:
            try:
                md = nn.metadata(eli)
            except FileNotFoundError:
                md = {}
        rel = md.get("rel", {})
        act = parse.parse_act(hd["html"], eli)
        text_all = "\n".join(p for a in act.get("articles", []) for p in a.get("paras", []))
        role = role_of(r["title"])
        rec = {"eli": eli, "title": r["title"], "kind": r["title"].split()[0].lower(), "role": role,
               "published": hd["published"] or md.get("date_publication"), "issuer": hd["issuer"],
               "basis_raw": hd["basis_raw"], "basis": parse_basis(hd["basis_raw"], idx),
               "rel": {k: rel.get(k, []) for k in ("based_on", "amends", "repeals", "repealed_by", "changed_by")},
               "key": base_title(r["title"]), "n_arts": len(act.get("articles", [])), "chars": len(text_all)}
        # what an amendment amends: "U Pravilniku o X (NN a/b)"
        if role in ("amendment", "consolidated"):
            m = BASIS_RX.search(text_all[:1500])
            if m:
                rec["target_text"] = idx.resolve(mkind(m), mname(m), nn_issues(m.group("nn"))[:1])
        # what it repeals
        reps = []
        for a in act.get("articles", []):
            for _pre, span in repeal_spans(a.get("paras", [])):
                for b in BASIS_RX.finditer(span):
                    if mkind(b).startswith("zakon"):
                        continue
                    reps += idx.resolve(mkind(b), mname(b), nn_issues(b.group("nn"))[:1])
        if role == "repeal":
            for b in BASIS_RX.finditer(text_all[:2000]):
                if not mkind(b).startswith("zakon"):
                    reps += idx.resolve(mkind(b), mname(b), nn_issues(b.group("nn"))[:1])
        rec["repeals_text"] = sorted(set(reps) - {eli})
        cat.append(rec)
        if n % 2000 == 0:
            print(f"{n}/{len(sel)} {len(cat)} acts, {miss} not cached, {time.time() - t0:.0f}s", flush=True)
    status(cat, idx, law_repeals(idx))
    C.write("bylaws.json", cat)
    print(len(cat), "acts;", miss, "not cached")
    print(Counter(c["role"] for c in cat))
    print(Counter(c["status"] for c in cat if c["role"] == "base"))


SURVIVE_RX = re.compile(r"ostaj\w*\s+(?:i\s+dalje\s+)?na\s+snazi|nastavlj\w*\s+se\s+primjenjiv\w*|primjenjuj\w*\s+se\s+do\s+(?:stupanja|donošenja)|"
                        r"primjenjivat\w*\s+će\s+se\s+do", re.I)
LIST_ITEM = re.compile(r"^\s*(?:[-–•]|\d{1,3}\.(?!\d)|\d{1,3}\)|[a-zčćđšž]\))\s*")


def repeal_spans(paras: list[str]):
    """(text before the clause, the clause) for every repeal clause in an article: the rest of
    its paragraph plus the list items that follow ("prestaju važiti:" then "- Pravilnik o ...")."""
    for i, p in enumerate(paras):
        m = REPEAL_RX.search(p)
        if not m:
            continue
        span = [p[m.start():][:1500]]
        pre = p[max(0, m.start() - 250):m.start()]
        if LIST_ITEM.match(p):
            # a repeal inside a list item ("2. Uredba ..., osim Priloga I. koji prestaju važiti ...") is local to
            # that item; the list's intro ("ostaju na snazi:") decides what the list does
            intro = next((q for q in reversed(paras[:i]) if not LIST_ITEM.match(q)), "")
            yield intro[-250:] + " " + pre, span[0]
            continue
        for q in paras[i + 1:i + 60]:
            if not LIST_ITEM.match(q):
                break
            span.append(q)
        yield pre, "\n".join(span)


COND_RX = re.compile(r"(?:danom\s+stupanja\s+na\s+snagu|do\s+stupanja\s+na\s+snagu|stupanjem\s+na\s+snagu)\s+"
                     r"(?:pravilnik\w*|propis\w*|uredb\w*|odluk\w*|naredb\w*|provedben\w+\s+propis\w*|akat\w*|akt\w*)", re.I)


def law_repeals(idx: Index) -> dict[str, list[dict]]:
    """Bylaws repealed by laws: "Danom stupanja na snagu ovoga Zakona prestaju važiti: Pravilnik o ... (NN ...)".
    A repeal tied to the adoption of the new bylaw ("danom stupanja na snagu pravilnika iz članka X")
    is marked conditional. Cached in hier/out/law_repeals.json (keyed by law ELI)."""
    cache_p = C.OUT / "law_repeals.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    out: dict[str, list[dict]] = defaultdict(list)
    laws = [r for r in idx.rows if r["title"].strip().lower().startswith("zakon")]
    new = 0
    for r in laws:
        eli = r["eli"]
        if eli not in cache:
            try:
                h = nn.html(eli)
            except FileNotFoundError:
                continue
            act = parse.parse_act(h, eli)
            hits = []
            for a in act.get("articles", []):
                for pre, span in repeal_spans(a.get("paras", [])):
                    # survival wording anywhere in the clause ("... ostaju na snazi do ...") means the listed
                    # bylaws are kept, not repealed: better to miss a repeal than to invent one
                    cond = bool(COND_RX.search(pre)) or bool(COND_RX.search(span[:160])) or bool(SURVIVE_RX.search(pre + span))
                    for b in BASIS_RX.finditer(span):
                        if mkind(b).startswith("zakon"):
                            continue
                        for e in idx.resolve(mkind(b), mname(b), nn_issues(b.group("nn"))[:1]):
                            hits.append({"bylaw": e, "art": a.get("num"), "conditional": cond})
            cache[eli] = hits
            new += 1
        for h in cache[eli]:
            out[h["bylaw"]].append({"law": eli, "art": h["art"], "conditional": h["conditional"]})
    if new:
        cache_p.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    print(f"law repeals: {sum(len(v) for v in out.values())} links to {len(out)} bylaws from {len(laws)} laws ({new} scanned now)")
    return out


def status(cat: list[dict], idx: Index, by_law: dict | None = None) -> None:
    """Mark each base act in force or not, with the reason."""
    by_eli = {c["eli"]: c for c in cat}
    gone: dict = {}
    for e, links in (by_law or {}).items():
        for l in links:
            if not l["conditional"] and l["law"] > e:
                gone.setdefault(e, []).append(l["law"])
    amended: dict = defaultdict(list)
    for c in cat:
        for e in c["rel"].get("repeals", []) + c.get("repeals_text", []):
            gone.setdefault(e, []).append(c["eli"])
        for e in c["rel"].get("amends", []) + c.get("target_text", []):
            amended[e].append(c["eli"])
    for c in cat:
        for e in c["rel"].get("repealed_by", []):
            # ELI sometimes inverts repeals/repealed_by: trust it only if the other act is later
            if e > c["eli"]:
                gone.setdefault(c["eli"], []).append(e)
    for c in cat:
        c["repealed_by"] = sorted(set(gone.get(c["eli"], [])))
        c["amended_by"] = sorted(set(amended.get(c["eli"], [])))
        if c["role"] != "base":
            c["status"] = c["role"]
            continue
        if c["repealed_by"]:
            c["status"] = "repealed"
            continue
        m = re.search(r"\bza\s+(\d{4})\.\s*(?:godin|$)", c["title"].lower())
        if m and int(m.group(1)) < int(C.TODAY[:4]):
            c["status"] = "expired_year"
            continue
        c["status"] = "in_force?"
        cond = [l["law"] for l in (by_law or {}).get(c["eli"], []) if l["conditional"] and l["law"] > c["eli"]]
        if cond:
            c["lapses_with_new_bylaw"] = sorted(set(cond))   # a law ends it once the new bylaw is adopted
    # same key and issuer, a later base act: the older one was probably replaced without an explicit clause
    by_key = defaultdict(list)
    for c in cat:
        if c["role"] == "base":
            by_key[(c["kind"], c["key"])].append(c)
    for k, cs in by_key.items():
        cs.sort(key=lambda c: c["published"] or "")
        live = [c for c in cs if c["status"] == "in_force?"]
        for c in live[:-1]:
            c["status"] = "superseded?"
            c["superseded_by"] = live[-1]["eli"]


if __name__ == "__main__":
    main()
