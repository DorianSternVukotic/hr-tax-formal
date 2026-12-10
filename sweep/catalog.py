"""Catalogue every Croatian law (zakon) in the NN title index, with its
amendments, official consolidated texts and repeals.

Reads data/nn_index.jsonl (titles of every act in the official part of
Narodne novine) and writes sweep/laws.json:

  {slug, title, base, published_key, kind, amendments: [eli], pt: [eli]
   (pročišćeni tekst), corrections: [eli], superseded_by, repealed_by,
   temporary, in_force}

Rules (all from titles; the repeal clauses inside other laws are added later
by sweep/repeals.py):
* base law: a title whose head noun is zakon/zakonik/ustavni zakon and which
  is not an amendment, ratification, repeal act, ispravak or pročišćeni tekst;
* amendment: 'Zakon|Uredba o izmjen*/dopun*/izmjeni/dopuni [i …] Zakona o X'
  (Uredba: decrees with force of law under a Zakon o ovlasti Vladi);
* a later base law with the same title supersedes the earlier one; every
  amendment and pročišćeni tekst goes to the base in force when it appeared;
* 'Zakon o prestanku važenja Zakona o X' repeals X;
* annual or dated laws ('… za 2019. godinu') are temporary and spent once
  their year has passed.

Usage: python -I -X utf8 sweep/catalog.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = ROOT / "data" / "nn_index.jsonl"
OUT = ROOT / "sweep" / "laws.json"
TODAY_YEAR = 2026


def clean(t: str) -> str:
    t = t.replace("​", "").replace("﻿", "").replace("­", "").replace("\xa0", " ")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s*\(\s*$", "", t)
    return t


def key(t: str) -> tuple[int, int, int]:
    return tuple(int(x) for x in t.split("/"))  # type: ignore[return-value]


def slugify(title: str, year: int) -> str:
    s = unicodedata.normalize("NFKD", title.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"^zakon o ", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return f"{s[:60].rstrip('-')}-{year}"


GEN_ADJ = re.compile(r"^(?P<adj>[a-zčćđšž]+?)(?:i|a|og|oga|ega|eg|om|ome|im)?\s+(?P<noun>zakon|zakonik)(?:a|u|om)?$")


PT_WORD = r"pr[oe][čc]i[šs][ćc]eni\s+te[kx]s?t\b"


def law_key(phrase: str) -> str | None:
    """Case-independent key of a law name: 'zakon o X' -> 'o X'; 'Kazneni
    zakon' / 'Kaznenog zakona' -> 'adj:kazn|zakon'; 'Ustavni zakon o X' -> 'u:o X'."""
    p = phrase.lower().strip(" .,;:")
    # NN titles misspell it: 'pročišćeni tekt', 'pročiščeni tekst', 'pročišćeni tekst )'
    p = re.sub(r"\s*\(\s*(?:službeni\s+)?" + PT_WORD + r"\s*\)\s*$", "", p)
    p = re.sub(r"\s*-\s*" + PT_WORD + r"\s*$", "", p)
    m = re.match(r"^ustavn\w*\s+zakon\w*\s+(o\s+.+)$", p)
    if m:
        return "u:" + m.group(1)
    m = re.match(r"^zakon(?:ik)?\w*\s+(o\s+.+)$", p)
    if m:
        return m.group(1)
    m = re.match(r"^([a-zčćđšž]+)\s+(zakonik|zakon)\w*$", p)
    if m:
        return f"adj:{stem(m.group(1))}|{m.group(2)}"
    m = re.match(r"^([a-zčćđšž]+)\s+([a-zčćđšž]+)\s+(zakonik|zakon)\w*$", p)  # 'opći porezni zakon'
    if m:
        return f"adj:{stem(m.group(1))}.{stem(m.group(2))}|{m.group(3)}"
    return None


def stem(adj: str) -> str:
    """Adjective stem without case ending: opći/općeg/općem -> opć."""
    return re.sub(r"(?:oga|ega|ome|emu|og|eg|om|em|im|ih|i|a|e|u)$", "", adj)


AMEND = re.compile(r"^(?:ustavni\s+)?(?:zakon|uredba)\s+o\s+(?:izmjen\w*|dopun\w*)(?:\s+i\s+(?:izmjen\w*|dopun\w*))?\s+(?P<target>.+)$")
REPEAL = re.compile(r"^zakon\s+o\s+(?:prestanku\s+važenja|stavljanju\s+izvan\s+snage)\s+(?P<target>.+)$")
NOT_BASE = re.compile(r"^(?:zakon|ustavni zakon)\s+o\s+(?:izmjen|dopun|potvrđivanju|prestanku važenja|stavljanju izvan snage|ovlasti vlad)"
                      r"|^ispravak|^vjerodostojno tumačenje|^odluka|^rješenje|^uredba|^pravilnik|^naredba"
                      r"|^plan |^program |^zaključak|^deklaracija|^rezolucija|^izvješće|^preporuka")
BASE = re.compile(r"^(?:ustavni\s+zakon\s+o\s+.+|zakon\s+o\s+.+|zakonik\s+o\s+.+|[a-zčćđšž]+(?:\s+[a-zčćđšž]+)?\s+(?:zakon|zakonik)(?:\s+republike hrvatske)?)$")


TODAY = "2026-12-03"


def apply_pt_bases(laws: list[dict]) -> None:
    """A base law whose own title is a pročišćeni tekst (the original act is
    older than the online NN, or the law was renamed) consolidates an earlier
    base law: the earlier base that its opening paragraphs name, followed by a
    citation of that base's issue, is superseded by it."""
    import sys
    sys.path.insert(0, str(ROOT / "ingest"))
    sys.path.insert(0, str(ROOT / "sweep"))
    import nn
    import parse
    from build_all import law_rx
    by_issue: dict = {}
    for l in laws:
        y, i, _ = l["base"].split("/")
        by_issue.setdefault((int(i), int(y)), []).append(l)
    for l in laws:
        if not re.search(PT_WORD, l["title"], re.I):
            continue
        if not nn._cache_path(nn.eli_url(l["base"]) + "/hrv/html", ".html").exists():
            continue
        head = []
        for k, t in parse.blocks(nn.html(l["base"])):
            if k == "art":
                break
            head.append(t)
        head_t = " ".join(head)
        for m in re.finditer(r"Narodne\s+novine\s*«?,?\s*(?:br\.|broj)\s*([^)]*)", head_t):
            for i, y in re.findall(r"(\d+)\s*/\s*(\d{2,4})", m.group(1)):
                y = int(y)
                y = y if y > 1900 else (1900 + y if y > 50 else 2000 + y)
                for o in by_issue.get((int(i), y), []):
                    if o is l or key(o["base"]) >= key(l["base"]) or not o.get("key") or not l.get("key"):
                        continue
                    # the citation must follow o's own name (one NN issue holds several laws)
                    names = list(law_rx(o).finditer(head_t[:m.start()]))
                    if not names or m.start() - names[-1].end() > 40:
                        continue
                    o.setdefault("repeal_evidence", []).append({"source": "pt-base", "by": l["base"]})
                    if o["in_force"]:
                        o["in_force"] = False
                        o["superseded_by"] = l["base"]


def apply_repeals(laws: list[dict]) -> None:
    """Repeals found in law texts and ELI metadata by sweep/repeals.py."""
    p = ROOT / "sweep" / "repeals.json"
    if not p.exists():
        return
    rep = json.loads(p.read_text(encoding="utf-8"))
    by_base = {l["base"]: l for l in laws}
    old_slug = {}
    for l in laws:  # repeals.json is keyed by the slug of the run that wrote it
        old_slug.setdefault(slugify(l["title"], l["year"]), []).append(l)
    def find(slug: str, eli: str | None = None) -> dict | None:
        if eli and eli in by_base:
            return by_base[eli]
        c = old_slug.get(re.sub(r"(-\d{4})-\d+$", r"\1", slug), [])
        return c[0] if len(c) == 1 else next((x for x in c if x["slug"] == slug), None)
    for r in rep.get("clauses", []):
        if r["kind"] == "partial" or r["pending"]:
            continue
        l = find(r["law"])
        if l is None:
            continue
        l.setdefault("repeal_evidence", []).append({"source": "text", "by": r["by"], "kind": r["kind"]})
        if l["in_force"]:
            l["in_force"] = False
            l["repealed_by"] = l["repealed_by"] or r["by"]
    for r in rep.get("eli", []):
        l = find(r["law"], r["eli"])
        if l is None:
            continue
        dn = r.get("date_no_longer_in_force")
        if r["repealed_by"] or (dn and dn <= TODAY):
            l.setdefault("repeal_evidence", []).append({"source": "eli", "by": r["repealed_by"], "date": dn})
            if l["in_force"]:
                l["in_force"] = False
                l["repealed_by"] = l["repealed_by"] or (r["repealed_by"] or ["eli:date_no_longer_in_force"])[0]


def lev(a: str, b: str, cap: int = 4) -> int:
    """Edit distance, giving up (returning cap + 1) once it exceeds `cap`."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def fuzzy_owner(k: str | None, eli: str, by_key: dict) -> tuple[dict | None, str | None, int]:
    """The law an amendment title names with a small spelling slip (edit
    distance <= 3, at most one word differing), if exactly one law fits."""
    if not k:
        return None, None, 0
    hits = []
    for kk, ls in by_key.items():
        if kk[:2] != k[:2] or abs(len(kk) - len(k)) > 3:
            continue
        cap = 1 if len(k) < 20 else (2 if len(k) < 40 else 3)
        d = lev(k, kk, cap)
        if d > cap:
            continue
        wa, wb = k.split(), kk.split()
        if abs(len(wa) - len(wb)) > 1 or sum(x != y for x, y in zip(wa, wb)) > (1 if len(wa) == len(wb) else len(wa)):
            continue
        cands = [l for l in ls if key(l["base"]) < key(eli)]
        if cands:
            hits.append((d, kk, cands[-1]))
    if len(hits) != 1:
        return None, None, 0
    d, kk, l = hits[0]
    return l, kk, d


def main() -> None:
    rows = []
    for line in IDX.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        r["title"] = clean(r["title"])
        r["t"] = r["title"].lower()
        # 1990s: the law is listed under its promulgation decree ('Odluka o
        # proglašenju Zakona o X'), which is printed together with the law
        m = re.match(r"^odluka o (?:proglašenju|donošenju)\s+(.+)$", r["t"])
        if m and re.match(r"^(?:ustavnog\s+)?zakon|^[a-zčćđšž]+(?:\s+[a-zčćđšž]+)?\s+zakon", m.group(1)):
            t = m.group(1)
            t = re.sub(r"^ustavnog zakona\b", "ustavni zakon", t)
            t = re.sub(r"^zakona\b", "zakon", t)
            t = re.sub(r"^([a-zčćđšž]+(?:\s+[a-zčćđšž]+)?)\s+zakon(?:a|ika)$",
                       lambda x: x.group(1) + (" zakonik" if x.group(0).endswith("ika") else " zakon"), t)
            r["t"] = t
            r["title"] = t[0].upper() + t[1:]
            r["promulgation"] = True
        rows.append(r)
    rows.sort(key=lambda r: key(r["eli"]))
    bases, amends, pts, corrs, repeals = [], [], [], [], []
    for r in rows:
        t = r["t"]
        if t.startswith("ispravak"):
            m = re.match(r"^ispravak\s+(.+)$", t)
            corrs.append((r, law_key(re.sub(r"^ispravka?\s+", "", m.group(1))) if m else None))
            continue
        m = REPEAL.match(t)
        if m:
            repeals.append((r, law_key(m.group("target"))))
            continue
        m = AMEND.match(t)
        if m:
            k = law_key(m.group("target"))
            if k:
                amends.append((r, k))
            continue
        if re.search(PT_WORD, t, re.I):
            k = law_key(t)
            if k:
                pts.append((r, k))
            continue
        if NOT_BASE.search(t):
            continue
        if BASE.match(t):
            k = law_key(t)
            if k:
                bases.append((r, k))
    base_keys = {}
    for r, k in bases:
        base_keys.setdefault(k, r["eli"])
    orphan_pts = [(r, k) for r, k in pts if k not in base_keys or key(base_keys[k]) > key(r["eli"])]
    orphan_first = {}
    for r, k in orphan_pts:
        orphan_first.setdefault(k, (r, k))
    bases = sorted(bases + list(orphan_first.values()), key=lambda x: key(x[0]["eli"]))
    pts = [x for x in pts if x not in orphan_first.values()]
    by_key: dict[str, list[dict]] = {}
    laws = []
    for r, k in bases:
        y = int(r["eli"].split("/")[0])
        law = {"slug": slugify(r["title"], y), "title": r["title"], "key": k, "base": r["eli"], "year": y,
               "amendments": [], "pt": [], "corrections": [], "superseded_by": None, "repealed_by": None,
               "temporary": False, "in_force": True}
        m = re.search(r"\b(?:za|u)\s+(\d{4})\.?\s+godin", r["t"])
        if m and int(m.group(1)) < TODAY_YEAR:
            law["temporary"] = True
            law["in_force"] = False
        prev = by_key.get(k, [])
        if prev:
            prev[-1]["superseded_by"] = r["eli"]
            prev[-1]["in_force"] = False
        by_key.setdefault(k, []).append(law)
        laws.append(law)

    def owner(k: str | None, eli: str) -> dict | None:
        cands = [l for l in by_key.get(k or "", []) if key(l["base"]) < key(eli)]
        return cands[-1] if cands else None

    unmatched, variants = [], []
    for r, k in amends:
        l = owner(k, r["eli"])
        if not l:
            l, kk, dist = fuzzy_owner(k, r["eli"], by_key)
            if l:
                variants.append({"eli": r["eli"], "title": r["title"], "named": k, "law": kk, "distance": dist})
                l.setdefault("title_variants", []).append(r["eli"])
        if l:
            l["amendments"].append(r["eli"])
        else:
            unmatched.append({"eli": r["eli"], "title": r["title"], "kind": "amendment"})
    for r, k in pts:
        l = owner(k, r["eli"])
        if l:
            l["pt"].append(r["eli"])
        else:
            unmatched.append({"eli": r["eli"], "title": r["title"], "kind": "pročišćeni tekst"})
    for r, k in corrs:
        l = owner(k, r["eli"])
        if l:
            l["corrections"].append(r["eli"])
    for r, k in repeals:
        l = owner(k, r["eli"])
        if l and l["in_force"]:
            l["repealed_by"] = r["eli"]
            l["in_force"] = False
    apply_pt_bases(laws)
    apply_repeals(laws)
    seen: dict[str, int] = {}
    for l in laws:
        if l["slug"] in seen:
            seen[l["slug"]] += 1
            l["slug"] += f"-{seen[l['slug']]}"
        else:
            seen[l["slug"]] = 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"laws": laws, "unmatched": unmatched, "title_variants": variants}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    live = [l for l in laws if l["in_force"]]
    print(f"{len(laws)} base laws, {len(live)} in force by title rules; "
          f"{sum(len(l['amendments']) for l in laws)} amendments matched, {len(unmatched)} unmatched; "
          f"{sum(len(l['amendments']) for l in live)} amendments of laws in force; "
          f"{sum(1 for l in live if l['pt'])} in-force laws have a pročišćeni tekst")


if __name__ == "__main__":
    main()
