"""Mechanical hierarchy checks over the bylaw catalogue.

H1  missing bylaws: a law in force set a deadline for a bylaw (or mandatorily
    authorises one) and no bylaw in force cites that article as its basis.
H2  orphaned bylaws: every law a bylaw in force rests on is no longer in force,
    and the successor law does not keep it alive.
H3  wrong legal basis: the cited article does not exist in the law as it stood
    when the bylaw was published, or contains no authorisation; or the bylaw
    was published before the law it rests on entered into force.
H4  retroactive bylaws (Ustav čl. 90 st. 4): entry into force or application
    from a date before publication.
H5  binding content left to web-only publication (Ustav čl. 90 st. 1).
H6  stale references: citations of laws no longer in force, and descriptive
    references ("zakon kojim se uređuje X") to a subject now governed by a
    renamed law.
Plus the text detectors from hier/detectors.py, gazette citation checks from
sweep/audit_all.py, and internal references to articles the bylaw lacks.

Output: hier/out/bylaw_candidates.json
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/bylaw_checks.py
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
import detectors as D  # noqa: E402
from vacatio import FORCE, classify  # noqa: E402

sys.path.insert(0, str(C.ROOT / "audit"))
import audit_all as AA  # noqa: E402
import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402

CORPUS = C.ROOT / "hier" / "bylaw_corpus"
AUTH_WORDS = re.compile(r"pravilnik|propis|uredb|naredb|naput|uput|ministar|vlad|odluk|metodologij|pravila|tarif|kodeks|"
                        r"statut|cjenik|obraz|donosi|donijet|utvrđuje|utvrdit|ravnatelj|agencij|vijeće|odbor|program|plan", re.I)
WEB = re.compile(r"(?:objavljuj\w*|objavit\s+će|objavljen\w*|objavi|dostupn\w*|stavlja\s+se\s+na\s+raspolaganje)[^.;]{0,60}?"
                 r"(?:na\s+(?:službenim\s+|svojim\s+)?mrežn\w+\s+stranic\w+|na\s+internetsk\w+\s+stranic\w+|na\s+web)", re.I)
WEB_WHAT = re.compile(r"\b(?:obraz\w*|uput\w*|kriterij\w*|smjernic\w*|metodologij\w*|cjenik\w*|tarif\w*|pravil\w*|odluk\w*|"
                      r"standard\w*|zahtjev\w*\s+za|uvjet\w*|način\w*|postup\w*|program\w*|popis\w*|naknad\w*|iznos\w*)", re.I)
INTERNAL = re.compile(r"\bčlan\w*\s+(\d+)\.\s*([a-z])?(?![a-zčćđšž])\.?\s*(?:stav\w*\s+(\d+)\.)?\s*(?:točk\w*\s+(\d+)\.)?\s*"
                      r"(?:ovoga|ovog|ove|ovih)\s+(?:pravilnika|uredbe|naredbe|naputka|pravila|upute|kodeksa|statuta|"
                      r"poslovnika|metodologije|tarife|standarda)", re.I)


def current(eli: str) -> tuple[dict | None, set[str]]:
    d = CORPUS / eli.replace("/", "_")
    vs = sorted((d / "versions").glob("*.json"))
    vs = [v for v in vs if v.stem <= C.TODAY] or vs
    if not vs:
        return None, set()
    act = json.loads(vs[-1].read_text(encoding="utf-8"))
    act["version"] = vs[-1].stem
    log = json.loads((d / "log.json").read_text(encoding="utf-8")) if (d / "log.json").exists() else []
    shaky = {str((r.get("loc") or ["*"])[0]) for r in log if r["status"] in ("failed", "unparsed")}
    return act, shaky


_FAMILY_ELIS: dict = {}


def nn_mentions(law: dict, art: str) -> list[str]:
    """Acts of the law's family in the NN index (by title) whose text names 'Članak <art>':
    evidence that the article exists and our consolidated corpus missed it."""
    if not _FAMILY_ELIS:
        rows = [json.loads(l) for l in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
        _FAMILY_ELIS["rows"] = rows
    rx = law_rx(law)
    num = re.escape(art.replace(".", "").rstrip("."))
    num = re.sub(r"(\d)([a-z])", r"\1\\.?\\s*\2", num)
    pat = re.compile(r"[Čč]lan\w*\s+" + num + r"\.?(?![\da-z])")
    out = []
    for r in _FAMILY_ELIS["rows"]:
        if r["title"].lower().startswith("zakon") and rx.search(r["title"]):
            try:
                h = nn.html(r["eli"])
            except FileNotFoundError:
                continue
            if pat.search(re.sub(r"<[^>]+>", " ", h)):
                out.append(r["eli"])
    return out


def law_at(slug: str, date: str) -> dict | None:
    return C.law_text(slug, date)


def art_of(act: dict, num: str) -> dict | None:
    n = parse.norm_artnum(num).rstrip(".")
    for a in act.get("articles", []):
        if parse.norm_artnum(a["num"]).rstrip(".") == n:
            return a
    return None


def main() -> None:
    t0 = time.time()
    AA.setup()
    AA.load_index()
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    laws = {l["slug"]: l for l in C.load_laws()}
    live = {l["slug"] for l in C.in_force_laws()}
    survivals = json.loads((C.OUT / "survivals.json").read_text(encoding="utf-8"))
    deadlines = json.loads((C.OUT / "deadlines.json").read_text(encoding="utf-8"))
    auths = json.loads((C.OUT / "authorisations.json").read_text(encoding="utf-8"))
    titles_live = [D.stems(laws[s]["title"]) for s in live]
    titles_gone = [(D.stems(l["title"]), l["title"]) for l in laws.values() if l["slug"] not in live]
    by_issue = defaultdict(list)
    for l in laws.values():
        for e in [l["base"]] + l["pt"]:
            y, i, _ = e.split("/")
            by_issue[(int(i), int(y))].append(l["slug"])
    out: list[dict] = []
    alive = [c for c in cat if c["role"] == "base" and c["status"] in ("in_force?", "superseded?")]

    # token frequencies for one_word: laws in force + bylaws in force
    freq: dict = {}
    texts = {}
    for c in alive:
        act, shaky = current(c["eli"])
        if act:
            texts[c["eli"]] = (act, shaky)
            for a in act["articles"]:
                for p in a["paras"]:
                    for w in D.TOK.findall(p.lower()):
                        if w.isalpha():
                            freq[w] = freq.get(w, 0) + 1
    for s in live:
        act = C.law_text(s)
        for a in (act or {}).get("articles", []):
            for p in a["paras"]:
                for w in D.TOK.findall(p.lower()):
                    if w.isalpha():
                        freq[w] = freq.get(w, 0) + 1

    covered = defaultdict(set)      # law slug -> article numbers cited as basis by a bylaw in force
    ever = defaultdict(set)         # ... by any bylaw, in force or not
    cites_law = defaultdict(list)   # law slug -> bylaws in force citing it
    for c in cat:
        for b in c["basis"]:
            if not b.get("law_slug"):
                continue
            arts = {parse.norm_artnum(a) for a in b["arts"]}   # '24.b' and '24b' are the same article
            ever[b["law_slug"]] |= arts
            if c["role"] == "base" and c["status"] in ("in_force?", "superseded?"):
                cites_law[b["law_slug"]].append(c["eli"])
                covered[b["law_slug"]] |= arts
            elif c["role"] == "amendment":
                covered[b["law_slug"]] |= arts   # an amendment of a bylaw in force also exercises the authorisation

    for n, c in enumerate(alive, 1):
        base = {"eli": c["eli"], "title": c["title"], "issuer": c["issuer"], "published": c["published"],
                "status": c["status"]}
        # ---------------- H2 / H3 on the legal basis
        slugs = [b["law_slug"] for b in c["basis"] if b.get("law_slug")]
        if slugs and all(s not in live for s in slugs):
            gone = [laws[s] for s in slugs]
            succ = [g.get("superseded_by") or g.get("repealed_by") for g in gone]
            keep = [sv for sv in survivals for g in gone
                    if (sv["slug"] in succ or sv["slug"] == (g.get("superseded_by") or ""))
                    and (re.search(re.escape(g["key"][:40]), sv["text"], re.I)
                         or any(f"{g['base'].split('/')[1]}/{g['base'][2:4]}" in r for r in sv["nn_refs"]))]
            out.append({**base, "check": "H2_orphan", "tier": "B" if keep else "A", "basis_laws": slugs,
                        "successors": succ, "survival_clauses": [(k["slug"], k["art"], k["text"][:300]) for k in keep][:3],
                        "basis_raw": c["basis_raw"][:500]})
        for b in c["basis"]:
            s = b.get("law_slug")
            if not s or not b["arts"] or not c["published"]:
                continue
            L = law_at(s, c["published"])
            if L is None:
                first = sorted((C.ROOT / "sweep" / "corpus" / s / "versions").glob("*.json"))
                out.append({**base, "check": "H3_before_law", "tier": "B", "law": s,
                            "law_in_force": first[0].stem if first else None, "basis_raw": c["basis_raw"][:500]})
                continue
            have = {tuple(x["eli"].split("/")[:2]) for x in C.sources(s)}
            gap = [x for x in b["nn"] if (x.split("/")[1], x.split("/")[0]) not in have]
            lawlog = C.ROOT / "sweep" / "corpus" / s / "log.json"
            shaky_law = {str((r.get("loc") or ["*"])[0]) for r in json.loads(lawlog.read_text(encoding="utf-8"))
                         if r["status"] in ("failed", "unparsed")} if lawlog.exists() else set()
            for an in b["arts"]:
                a = art_of(L, an)
                if a is None:
                    now = art_of(C.law_text(s) or {}, an)
                    seen_nn = nn_mentions(laws[s], an) if now is None else []
                    unsure = bool(gap) or an in shaky_law or bool(seen_nn)
                    out.append({**base, "check": "H3_no_article", "tier": "C" if unsure else ("A" if now is None else "B"),
                                "law": s, "law_version": L["version"], "art": an, "exists_today": now is not None,
                                "corpus_gap": gap, "law_log_shaky": an in shaky_law, "named_in_nn_acts": seen_nn[:5],
                                "basis_raw": c["basis_raw"][:500]})
                elif not AUTH_WORDS.search(" ".join(a["paras"]) + " " + (a.get("heading") or "")):
                    out.append({**base, "check": "H3_no_authorisation", "tier": "B", "law": s, "law_version": L["version"],
                                "art": an, "art_text": " ".join(a["paras"])[:700], "basis_raw": c["basis_raw"][:500]})

        tx = texts.get(c["eli"])
        if not tx:
            continue
        act, shaky = tx
        # ---------------- text detectors
        for det in (D.ref_content(act), D.near_dup(act), D.one_word(act, freq), D.descr_ref(act, titles_live, titles_gone)):
            for x in det:
                x["shaky"] = str(x.get("art")) in shaky or "*" in shaky
                out.append({**base, "check": x.pop("detector"), **x})
        # ---------------- internal references to missing units
        for a in act["articles"]:
            for st, _, p in C.labelled(a["paras"]):
                for m in INTERNAL.finditer(p):
                    num = m.group(1) + ("." + m.group(2) if m.group(2) else "")
                    t = art_of(act, num)
                    miss = None
                    if t is None:
                        miss = f"članak {num}"
                    elif m.group(3) and C.unit_text(t, m.group(3)) is None:
                        miss = f"članak {num} stavak {m.group(3)}"
                    elif m.group(3) and m.group(4) and C.unit_text(t, m.group(3), m.group(4)) is None:
                        miss = f"članak {num} stavak {m.group(3)} točka {m.group(4)}"
                    if miss:
                        out.append({**base, "check": "REF_internal", "tier": "B" if (shaky and (num in shaky or a["num"] in shaky or "*" in shaky)) else "A",
                                    "art": a["num"], "stavak": st, "missing": miss, "quote": p[:400]})
                # ---------------- H5 web-only
                if WEB.search(p) and WEB_WHAT.search(p) and not re.search(r"narodn\w+\s+novin", p, re.I):
                    out.append({**base, "check": "H5_web", "tier": "C", "art": a["num"], "stavak": st, "quote": p[:500]})
                # ---------------- H6 stale citations of laws no longer in force; gazette citation checks
                for m in AA.CIT_RX.finditer(p):
                    nums = AA.D.nn_nums(re.sub(r"U-[IVX]+[A-Z]?-\d+/\d{2,4}(?:-\d+)?", "", m.group(1))) if hasattr(AA, "D") else []
                    if not nums:
                        import detect as DD
                        nums = DD.nn_nums(m.group(1))
                    pre = p[max(0, m.start() - 260):m.start()].rstrip()
                    for s2 in by_issue.get(nums[0], []) if nums else []:
                        Lw = laws[s2]
                        if s2 in live or Lw.get("temporary"):
                            continue
                        nm = None
                        for nm in law_rx(Lw).finditer(pre):
                            pass
                        if nm is None or nm.end() < len(pre) - 2:
                            continue
                        trans = bool(AA.NOT_OPERATIVE.search(p)) or bool(re.search(r"prijelazn|završn", (a.get("heading") or "") + (a.get("chapter") or ""), re.I))
                        out.append({**base, "check": "H6_stale_law", "tier": "B" if trans else "A", "art": a["num"],
                                    "stavak": st, "law": s2, "law_title": Lw["title"],
                                    "successor": Lw.get("superseded_by") or Lw.get("repealed_by"),
                                    "quote": p[max(0, m.start() - 200):m.end() + 60]})
                for r in AA.check_citations(p, f"čl. {a['num']}", act["version"], True, None, []):
                    out.append({**base, "check": "CIT_" + r["evidence"]["type"], "tier": "B", "art": a["num"],
                                "evidence": r["evidence"]})
        if n % 500 == 0:
            print(f"{n}/{len(alive)} bylaws, {len(out)} candidates, {time.time() - t0:.0f}s", flush=True)

    # ---------------- H4 retroactivity: every bylaw act as published (base, amendment, repeal)
    for c in cat:
        if not c["published"]:
            continue
        try:
            act = parse.parse_act(nn.html(c["eli"]), c["eli"])
        except FileNotFoundError:
            continue
        for x in D.dated_force(act, c["published"]):
            out.append({"eli": c["eli"], "title": c["title"], "issuer": c["issuer"], "published": c["published"],
                        "status": c["status"], "check": "H4_retroactive_application", **{k: v for k, v in x.items() if k != "detector"}})
        for a in act["articles"][-4:]:
            for st, _, p in C.labelled(a["paras"]):
                for m in FORCE.finditer(p):
                    cls, days = classify(m.group("rest"), c["published"])
                    if days is not None and days < 0:
                        out.append({"eli": c["eli"], "title": c["title"], "issuer": c["issuer"], "published": c["published"],
                                    "status": c["status"], "check": "H4_retroactive_entry", "tier": "A", "art": a["num"],
                                    "days": days, "quote": p[max(0, m.start() - 150):m.end()][:400]})

    # ---------------- H1 missing bylaws
    alive_slugs = live
    for d in deadlines:
        if d["slug"] not in alive_slugs or d["deadline"] >= C.TODAY:
            continue
        if d["generic"]:
            hit = [e for e in cites_law.get(d["slug"], [])]
            if not hit:
                out.append({"check": "H1_no_bylaw_at_all", "tier": "A", **{k: d[k] for k in ("slug", "law", "act", "art", "deadline", "text")}})
            continue
        miss = [t for t in d["targets"] if t and parse.norm_artnum(t) not in covered.get(d["slug"], set())]
        if miss:
            out.append({"check": "H1_deadline_missed", "tier": "A" if not any(parse.norm_artnum(t) in ever.get(d["slug"], set()) for t in miss) else "B",
                        "missing_articles": miss, "ever_cited": sorted(t for t in miss if parse.norm_artnum(t) in ever.get(d["slug"], set())),
                        **{k: d[k] for k in ("slug", "law", "act", "art", "deadline", "refs", "targets", "text")}})
    seen = set()
    for a in auths:
        if a["optional"] or a["slug"] not in alive_slugs:
            continue
        k = (a["slug"], a["art"])
        if k in seen:
            continue
        seen.add(k)
        if parse.norm_artnum(a["art"]).rstrip(".") not in {parse.norm_artnum(x).rstrip(".") for x in covered.get(a["slug"], set())}:
            out.append({"check": "H1_authorisation_unused", "tier": "C", "slug": a["slug"], "law": a["law"], "art": a["art"],
                        "stavak": a["stavak"], "instrument": a["instrument"], "issuer_words": a["issuer"], "text": a["text"],
                        "ever_cited": parse.norm_artnum(a["art"]) in ever.get(a["slug"], set())})
    C.write("bylaw_candidates.json", out)
    print(Counter((x["check"], x.get("tier")) for x in out))


if __name__ == "__main__":
    main()
