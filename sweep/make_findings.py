"""Turn reviewed candidates into sweep/findings.json.

  python -I -X utf8 sweep/make_findings.py

Reads sweep/out/candidates.json, sweep/review/verdicts/*.json and the
hand-verified lists in sweep/manual_findings.json.  Every candidate a reviewer
judged a fault becomes a finding; its reviewer quotes are checked against the
published act text (quote_ok).  A certificate spec is attached when the fault
fits one of the generic claim types (the Lean certificates are in the git history) and the claim's ingredients
can be located mechanically; otherwise the finding is reported without one.
Also writes sweep/out/review_stats.json (verdict counts per review category,
for the precision estimates).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "sweep"))
import nn  # noqa: E402
import parse  # noqa: E402

CORPUS = ROOT / "sweep" / "corpus"
OUT = ROOT / "sweep" / "out"
REVIEW = ROOT / "sweep" / "review"
TODAY = "2026-12-03"
LAWS = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


@lru_cache(maxsize=4096)
def blocks(eli: str) -> tuple[str, ...]:
    try:
        return tuple(norm(t) for _, t in parse.blocks(nn.html(eli)))
    except Exception:
        return ()


def quote_ok(eli: str | None, q: str | None) -> bool | None:
    if not eli or not q:
        return None
    eli = eli.replace("NN ", "").strip()
    q = norm(q)
    return any(q in b for b in blocks(eli))


@lru_cache(maxsize=512)
def dates(act: str) -> list[str]:
    return sorted(p.stem for p in (CORPUS / act / "versions").glob("*.json"))


def in_force(act: str, date: str) -> str:
    ds = dates(act)
    c = [d for d in ds if d <= date]
    return c[-1] if c else ds[0]


def before(act: str, date: str) -> str | None:
    c = [d for d in dates(act) if d < date]
    return c[-1] if c else None


@lru_cache(maxsize=2048)
def version(act: str, date: str) -> dict:
    return json.loads((CORPUS / act / "versions" / f"{date}.json").read_text(encoding="utf-8"))


def art_of(act: str, date: str, num: str) -> dict | None:
    return next((a for a in version(act, date)["articles"] if a["num"] == num), None)


def stavak_paras(a: dict, st: str) -> list[str] | None:
    ps = a["paras"]
    i = next((k for k, p in enumerate(ps) if re.match(rf"^\({re.escape(st)}\)\s", p)), None)
    if i is None:
        return None
    j = next((k for k in range(i + 1, len(ps)) if re.match(r"^\(\d+[a-z]?\)\s", ps[k])), len(ps))
    return ps[i:j]


def has_point(ps: list[str], n: str) -> bool:
    return any(p.startswith(n + ". ") or p.startswith(n + ") ") for p in ps)


# ------------------------------------------------------------------ certificates
def ref_cert(c: dict) -> dict | None:
    why = c["why"]
    act, ta = c["act"], c["target_act"]
    d_cite = in_force(act, c["to_date"])
    a_cite = art_of(act, d_cite, c["art"])
    if a_cite is None or not any(c["text"] in p for p in a_cite["paras"]):
        return None
    td = in_force(ta, c["to_date"])
    citing = {"act": act, "date": d_cite, "art": c["art"], "needle": c["text"]}
    base = {"citing": citing, "target_act": ta, "target_date": td}
    m = re.match(r"članak (\S+) does not exist", why)
    if m:
        nums = [a["num"] for a in version(ta, td)["articles"]]
        n = m.group(1)
        if n in nums:
            return None
        lower = [x for x in nums if re.match(r"\d+", x) and int(re.match(r"\d+", x).group()) <= int(re.match(r"\d+", n).group())]
        return {"type": "ref_article_absent", "num": n, "control": lower[-1] if lower else None, **base}
    m = re.match(r"članak (\S+) is deleted", why)
    if m:
        a = art_of(ta, td, m.group(1))
        if a is None or a["paras"][:1] != ["Brisan."]:
            return None
        return {"type": "ref_article_deleted", "num": m.group(1), **base}
    m = re.match(r"članak (\S+) has no stavak (\S+) \(has \[(.*)\]\)", why)
    if m:
        a = art_of(ta, td, m.group(1))
        labels = re.findall(r"'([^']+)'", m.group(3))
        if a is None or stavak_paras(a, m.group(2)) is not None:
            return None
        ctrl = labels[-1] if labels and stavak_paras(a, labels[-1]) is not None else None
        return {"type": "ref_stavak_absent", "art": m.group(1), "num": m.group(2), "control": ctrl, **base}
    m = re.match(r"članak (\S+) has no numbered stavci \(cited stavak (\S+)\)", why)
    if m and m.group(2).isdigit():
        a = art_of(ta, td, m.group(1))
        if a is None or len(a["paras"]) >= int(m.group(2)):
            return None  # unlabelled paragraphs could be meant: no certificate
        return {"type": "ref_stavak_absent", "art": m.group(1), "num": m.group(2), "control": None,
                "max_paras": len(a["paras"]), **base}
    m = re.match(r"točka (\S+) is in stavak (\S+) of članak (\S+), not in stavak (\S+)", why)
    if m:
        t, x, n, st = m.groups()
        a = art_of(ta, td, n)
        if a is None:
            return None
        ps, px = stavak_paras(a, st), stavak_paras(a, x)
        if ps is None or px is None or has_point(ps, t) or not has_point(px, t):
            return None
        return {"type": "ref_point_absent", "art": n, "stavak": st, "num": t, "control": None, "found_in": x, **base}
    m = re.match(r"članak (\S+) has no stavak (\S+) but has točka \2\b", why)
    if m:
        a = art_of(ta, td, m.group(1))
        if a is None or stavak_paras(a, m.group(2)) is not None or not has_point(a["paras"], m.group(2)):
            return None
        return {"type": "ref_stavak_absent", "art": m.group(1), "num": m.group(2), "control": None,
                "point_instead": m.group(2), **base}
    m = re.match(r"članak (\S+)(?: st\. (\S+))? has no numbered točke \(cited točka (\S+)\)", why)
    if m:
        a = art_of(ta, td, m.group(1))
        if a is None:
            return None
        ps = stavak_paras(a, m.group(2)) if m.group(2) else a["paras"]
        if ps is None or has_point(ps, m.group(3)):
            return None
        return {"type": "ref_point_absent", "art": m.group(1), "stavak": m.group(2), "num": m.group(3),
                "control": None, **base}
    m = re.match(r"članak (\S+)(?: st\. (\S+))? has no točka (\S+)", why)
    if m:
        a = art_of(ta, td, m.group(1))
        if a is None:
            return None
        ps = stavak_paras(a, m.group(2)) if m.group(2) else a["paras"]
        if ps is None or has_point(ps, m.group(3)):
            return None
        return {"type": "ref_point_absent", "art": m.group(1), "stavak": m.group(2), "num": m.group(3),
                "control": "1" if has_point(ps, "1") else None, **base}
    return None


_AM: dict = {}


def instruction_texts(eli: str, art: str | None, match: str) -> list[str] | None:
    """Sentence and payload of the instruction (as the certificates embed it)."""
    if eli not in _AM:
        _AM[eli] = parse.parse_amending(nn.html(eli), eli)
    for a in _AM[eli]["articles"]:
        if art is not None and a["num"] != art:
            continue
        for it in a["items"]:
            pay = [t for _, t in it["payload"]]
            if match in it["text"] or any(match in x for x in pay):
                return [it["text"]] + pay
    return None


def pick_needle(eli: str, art: str | None, match: str, needle: str, ps: list[str]) -> str | None:
    """A string that occurs verbatim in the instruction and in no paragraph of
    the unit: the consolidator's target if it is literal, else the longest
    quoted segment before the operative verb (the words to be found)."""
    txts = instruction_texts(eli, art, match)
    if txts is None:
        return None
    absent = lambda x: x and not any(x in p for p in ps)
    if any(needle in t for t in txts) and absent(needle):
        return needle
    head = re.split(r"\b(?:briš|zamjenjuj|zamijen|mijenja|dodaj|stavlja|umeć|ispušt)", txts[0])[0]
    segs = sorted(re.findall(r"»([^«»]+)«", head), key=len, reverse=True)
    return next((x for x in segs if len(x) >= 4 and absent(x)), None)


def f3_cert(c: dict) -> dict | None:
    ev = c["evidence"]
    why = ev.get("why") or ""
    amend, nn_art = ev.get("amend"), ev.get("amend_art")
    if not amend:
        return None
    d = before(c["act"], c["from"])
    if d is None and dates(c["act"]) and dates(c["act"])[0] == c["from"]:
        # the amendment took effect together with the base act (e.g. KZ 125/11 and 144/12,
        # both from 1 Jan 2013): the failed instruction left the base text unchanged
        d = c["from"]
    if d is None:
        return None
    match = ev["instruction"][:60]
    m = re.match(r"unit \[(.*?)\] not found in čl\. (\S+)", why)
    if m:
        units = re.findall(r"\('(\w+)', '([^']+)'\)", m.group(1))
        art = m.group(2)
        a = art_of(c["act"], d, art)
        if a is None or not units:
            return None
        kinds = dict(units)
        if units[-1][0] == "st" and units[-1][1].isdigit():
            n = units[-1][1]
            if stavak_paras(a, n) is not None or len(a["paras"]) >= int(n):
                return None
            return {"type": "unappliable_unit", "unit": "stavak", "nn": amend, "nn_art": nn_art, "match": match,
                    "act": c["act"], "date": d, "art": art, "num": n, "max_paras": len(a["paras"])}
        if units[-1][0] == "to":
            n = units[-1][1]
            if has_point(a["paras"], n):
                return None
            return {"type": "unappliable_unit", "unit": "točka", "nn": amend, "nn_art": nn_art, "match": match,
                    "act": c["act"], "date": d, "art": art, "num": n}
        return None
    m = re.match(r"ps (\S+) not found in čl\. (\S+)", why)
    if m:
        n, art = m.groups()
        a = art_of(c["act"], d, art)
        word = re.search(rf"[Pp]odstav\w*\s+{re.escape(n)}\.", ev["instruction"])
        if a is None or not word or not has_point(a["paras"], n):
            return None
        # the instruction calls a numbered točka a podstavak
        return {"type": "wrong_level", "nn": amend, "nn_art": nn_art, "match": match, "word": word.group(0),
                "act": c["act"], "date": d, "art": art, "num": n}
    m = re.match(r"target not found in čl\. (\S+) \[(.*?)\]: (.+)$", why)
    if m:
        art = m.group(1)
        st = re.search(r"\('st', '([^']+)'\)", m.group(2))
        a = art_of(c["act"], d, art)
        if a is None:
            return None
        ps = stavak_paras(a, st.group(1)) if st else a["paras"]
        if ps is None and st and not any(re.match(r"^\(\d+[a-z]?\)\s", p) for p in a["paras"]):
            st, ps = None, a["paras"]  # stavci printed without labels: claim absence from the whole article
        needle = pick_needle(amend, nn_art, match, m.group(3).strip(), ps or [])
        if ps is None or needle is None:
            return None
        return {"type": "unappliable", "nn": amend, "nn_art": nn_art, "match": match, "act": c["act"], "date": d,
                "art": art, "stavak": st.group(1) if st else None, "needle": needle}
    m = re.match(r"st (\S+) not found in čl\. (\S+)", why)
    if m and m.group(1).isdigit():
        a = art_of(c["act"], d, m.group(2))
        if a is None or stavak_paras(a, m.group(1)) is not None or len(a["paras"]) >= int(m.group(1)):
            return None
        return {"type": "unappliable_unit", "unit": "stavak", "nn": amend, "nn_art": nn_art, "match": match,
                "act": c["act"], "date": d, "art": m.group(2), "num": m.group(1), "max_paras": len(a["paras"])}
    m = re.match(r"to (\S+) not found in čl\. (\S+)", why)
    if m:
        a = art_of(c["act"], d, m.group(2))
        if a is None or has_point(a["paras"], m.group(1)):
            return None
        return {"type": "unappliable_unit", "unit": "točka", "nn": amend, "nn_art": nn_art, "match": match,
                "act": c["act"], "date": d, "art": m.group(2), "num": m.group(1)}
    m = re.match(r"article (\S+) not found", why)
    if m:
        if art_of(c["act"], d, m.group(1)) is not None:
            return None
        return {"type": "unappliable_unit", "unit": "članak", "nn": amend, "nn_art": nn_art, "match": match,
                "act": c["act"], "date": d, "num": m.group(1)}
    return None


def where_of(c: dict) -> dict | None:
    """Location of a CIT candidate's text: an amending act's instruction, or an
    article of the law in force."""
    w = c.get("where") or ""
    m = re.match(r"NN (\d{4}/\d+/\d+) čl\. (\S+)", w)
    if m:
        return {"nn": m.group(1), "art": m.group(2)}
    m = re.match(r"čl\. (\S+)", w)
    if m:
        return {"act": c["act"], "date": in_force(c["act"], c.get("from") or TODAY), "art": m.group(1)}
    return None


def cit_cert(c: dict, needle: str | None) -> dict | None:
    ev = c["evidence"]
    if ev["type"] != "nonexistent-issue" or not needle:
        return None
    wh = where_of(c)
    if wh is None:
        return None
    wh["match"] = needle
    a, y = ev["issues"][0].split("/")
    return {"type": "cit_nonexistent", "where": wh, "needle": needle, "issue": int(a), "year": int(y)}


_ISSUE_TITLES: dict = {}


def issue_titles(issue: int, year: int) -> list[str]:
    if not _ISSUE_TITLES:
        for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            y, i, _ = r["eli"].split("/")
            _ISSUE_TITLES.setdefault((int(i), int(y)), []).append(re.sub(r"\s+", " ", r["title"]).strip())
    return _ISSUE_TITLES.get((issue, year), [])


def name_forms(title: str) -> list[str]:
    """Strings any act of the law would carry in its title.
    'Zakon o obrtu' -> ['o obrtu'];  'Kazneni zakon' -> ['Kazneni zakon',
    'Kaznenog zakona', 'kazneni zakon', 'kaznenog zakona']."""
    t = re.sub(r"\s+", " ", title).strip()
    m = re.match(r"^Zakon(?:ik)? (o .+)$", t)
    if m:
        return [m.group(1)]
    m = re.match(r"^(\w+?)(i|a|o) (zakon|zakonik)$", t, re.I)
    if not m:
        return [t]
    stem, _, noun = m.groups()
    gen = f"{stem}og {noun}a"
    forms = [t, gen]
    return forms + [f[0].lower() + f[1:] for f in forms]


def wrong_issue_cert(c: dict) -> dict | None:
    """The citation of law L names issue N/YY; no act in that issue has a
    form of L's name in its title."""
    ev = c["evidence"]
    if ev.get("type") != "issue-without-act-of-law" or not ev.get("law"):
        return None
    needle = issue_needle(c)
    wh = where_of(c)
    if not needle or wh is None:
        return None
    a, y = map(int, ev["issues"][0].split("/"))
    titles = issue_titles(a, y)
    forms = name_forms(LAWS[ev["law"]]["title"])
    if not titles or any(f in t for f in forms for t in titles):
        return None
    wh["match"] = needle
    return {"type": "cit_wrong_issue", "where": wh, "needle": needle, "issue": a, "year": y,
            "law_name": forms[0], "law_name_variants": forms[1:]}


def quote_mid_cert(c: dict) -> dict | None:
    """F5 quote-closed-mid-insertion: the published blocks of the amending
    article (instruction to the last inserted article) close more »…«
    quotations than they open."""
    m = re.match(r"NN (\d+/\d+/\d+) čl\. (\S+)$", c.get("where") or "")
    if not m:
        return None
    eli, art = m.groups()
    bl = parse.blocks(nn.html(eli))
    arts = [i for i, (k, t) in enumerate(bl) if k == "art" and (mm := parse.ART_RE.match(t))
            and parse.norm_artnum(mm.group(1)) == art]
    for i0 in arts:
        nxt = next((i for i in range(i0 + 1, len(bl)) if bl[i][0] == "art" and (mm := parse.ART_RE.match(bl[i][1]))
                    and parse.norm_artnum(mm.group(1)) == str(int(re.sub(r"\D", "", art) or 0) + 1)), len(bl))
        blocks = [t for _, t in bl[i0 + 1:nxt]]
        ins = next((t for t in blocks if re.search(r"glase\s*:\s*$", t)), None)
        if ins and sum(t.count("»") for t in blocks) < sum(t.count("«") for t in blocks):
            return {"type": "quote_closed_mid", "nn": eli, "art": art, "blocks": blocks, "announce": ins}
    return None


def f4_cert(c: dict) -> dict | None:
    """Duplicate stavak labels in an article, or two articles with one number, in
    the version of the law where the detector saw them."""
    t = (c.get("evidence") or {}).get("type")
    m = re.match(r"čl\. (\S+)", c.get("where") or "")
    if not m or not c.get("from"):
        return None
    if t in ("dup-stavak", "stavak-order"):  # 'stavak-order' with a fault of type duplicate-label: a label repeated out of order
        return {"type": "dup_label", "act": c["act"], "date": c["from"], "art": m.group(1)}
    if t == "dup-article":
        return {"type": "dup_article", "act": c["act"], "date": c["from"]}
    return None


def meta_cert(c: dict) -> dict | None:
    """META: the NN ELI metadata links an act to a law it does not amend, or
    leaves out an act that does amend it."""
    m = re.match(r"NN (\d+/\d+/\d+)", c.get("where") or "")
    if not m:
        return None
    eli = m.group(1)
    law = LAWS.get(c["act"])
    if not law:
        return None
    t = law["title"]
    mz = re.match(r"^Zakon (o .+)$", t)
    if c["evidence"].get("first_instruction"):
        amends = nn.metadata(eli)["rel"].get("amends", [])
        if law["base"] not in amends:
            return None
        am = parse.parse_amending(nn.html(eli), eli)
        first = next((it["text"] for a in am["articles"] for it in a["items"]), None)
        if not first:
            return None
        mm = re.match(r"^((?:\(\d+\)\s*)?U \S+(?: \S+){1,4})", first)
        names = mm.group(1) if mm else first[:40]
        not_names = ("Zakonu " + mz.group(1)) if mz else t
        not_names = " ".join(not_names.split()[:4])
        if not_names in first or names not in first:
            return None
        return {"type": "meta_wrong_link", "nn": eli, "first": first, "names": names, "not_names": not_names,
                "linked_to": law["base"], "amends": amends}
    base = c["evidence"].get("base")
    if not base or not mz:
        return None
    want = ("Zakona " + mz.group(1)).lower()
    title = next((x for x in issue_titles(int(eli.split("/")[1]), int(eli.split("/")[0])) if want in x.lower()), None)
    amended_by = nn.metadata(base)["rel"].get("amended_by", [])
    if title is None or eli in amended_by:
        return None
    i = title.lower().find(want)
    return {"type": "meta_missing_link", "nn": eli, "title": title, "names": title[i:i + len(want)],
            "base": base, "amended_by": amended_by}


def heading_blocks(eli: str) -> list[str]:
    bl = parse.blocks(nn.html(eli))
    first_art = next((i for i, (k, _) in enumerate(bl) if k == "art"), len(bl))
    return [norm(t) for k, t in bl[:min(first_art, 16)]]


def misnamed_cert(c: dict) -> dict | None:
    """'Zakon o prijevozu opsnih tvari' for 'Zakon o prijevozu opasnih tvari'."""
    ev = c["evidence"]
    if ev.get("type") != "misnamed-law":
        return None
    wh = where_of(c)
    if wh is None:
        return None
    ctx = ev["context"]
    i = ctx.lower().find(ev["named"])
    if i < 0:
        return None
    needle = ctx[i:i + len(ev["named"])]
    law = LAWS[ev["law"]]
    hb = heading_blocks(law["base"])
    right = None
    for b in hb:
        j = b.lower().find(ev["law_name"])
        if j >= 0:
            right = b[j:j + len(ev["law_name"])]
            break
    if right is None or any(needle in b for b in hb):
        return None
    wh["match"] = needle
    return {"type": "name_mismatch", "where": wh, "needle": needle, "title_eli": law["base"],
            "title_blocks": hb, "correct": right}


def issue_needle(c: dict) -> str | None:
    """The cited issue as printed ('141/07.'), from the citation's context."""
    a, y = c["evidence"]["issues"][0].split("/")
    m = re.search(rf"(?<![\d/]){a}\s*/\s*(?:{y}|{y[2:]})\.?", c["evidence"]["context"])
    return m.group(0) if m else None


# ------------------------------------------------------------------ main
def summary_of(c: dict, v: dict) -> str:
    return v.get("explanation", "").strip()


def main() -> None:
    cands = {c["cid"]: c for c in json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))}
    verdicts = []
    for f in sorted((REVIEW / "verdicts").glob("batch_*.json")):
        for v in json.loads(f.read_text(encoding="utf-8")):
            v["_file"] = f.name
            verdicts.append(v)
    sel = {}
    for f in sorted(REVIEW.glob("batch_*.json")):
        for p in json.loads(f.read_text(encoding="utf-8")):
            sel[p["cid"]] = p.get("review_category")
    adjf = REVIEW / "adjudications.json"
    adj = {a["cid"]: a for a in json.loads(adjf.read_text(encoding="utf-8"))} if adjf.exists() else {}
    for v in verdicts:
        a = adj.get(v["cid"])
        if a:
            v["reviewer"] = {k: v.get(k) for k in ("verdict", "fault_type", "artefact_cause", "explanation")}
            v.update({k: x for k, x in a.items() if k != "cid"})
    # pre-2000 acts: the NN web text is a later transcription that often merges the printed
    # paragraphs, so a fault resting only on paragraph structure is not established
    STRUCT = re.compile(r"single (?:unnumbered )?(?:paragraph|stavak)|one (?:unnumbered )?(?:paragraph|stavak)|"
                        r"unnumbered paragraph|sentence|only (?:two|three|four|\d+) stavci|has two stavci|"
                        r"printed as one", re.I)
    ndig = 0
    for v in verdicts:
        ev = v.get("evidence") or {}
        ys = [int(e.split("/")[0]) for e in (ev.get("target_eli"), ev.get("citing_eli")) if e and re.match(r"\d{4}/", e)]
        tgt = ev.get("target_eli") or ""
        ty = int(tgt.split("/")[0]) if re.match(r"\d{4}/", tgt) else (min(ys) if ys else 9999)
        if (v["verdict"] == "fault" and not v.get("adjudicated") and ty < 2000
                and ((v.get("fault_type") in ("reference-to-nonexistent-unit", "unappliable-unit-missing", "wrong-unit-level")
                      and STRUCT.search(v.get("explanation", "")))
                     or v.get("fault_type") in ("unbalanced-quote", "unbalanced-paren"))):
            v["reviewer"] = {k: v.get(k) for k in ("verdict", "fault_type", "explanation")}
            v["verdict"], v["artefact_cause"] = "unclear", ("digitisation: typography of the pre-2000 web text" if "unbalanced" in v["fault_type"]
                                                            else "digitisation: paragraph breaks possibly lost (pre-2000 web text)")
            ndig += 1
    print(f"{ndig} pre-2000 structure-only faults set to unclear (digitisation rule)")
    stats: dict = defaultdict(Counter)
    findings = []
    for v in verdicts:
        c = cands.get(v["cid"])
        cat = sel.get(v["cid"], "?")
        stats[cat][v["verdict"]] += 1
        if c is None or v["verdict"] != "fault":
            continue
        ev = v.get("evidence") or {}
        k = c["kind"]
        cert = None
        try:
            if k == "REF":
                cert = ref_cert(c)
            elif k == "F3":
                cert = f3_cert(c)
            elif k == "CIT" and c["evidence"]["type"] == "misnamed-law":
                cert = misnamed_cert(c)
            elif k == "META":
                cert = meta_cert(c)
            elif k == "F5" and c["evidence"].get("type") == "quote-closed-mid-insertion":
                cert = quote_mid_cert(c)
            elif k == "CIT" and c["evidence"]["type"] == "issue-without-act-of-law":
                cert = wrong_issue_cert(c)
            elif k == "CIT":
                cert = cit_cert(c, issue_needle(c))
            elif k == "F4" and v.get("fault_type") == "duplicate-label":
                cert = f4_cert(c)
        except Exception as e:  # a certificate is optional; the finding stands on review
            print("cert error", v["cid"], repr(e))
        if v.get("no_cert"):
            cert = None
        if v.get("cert_override"):
            cert = v["cert_override"]
        live = bool(c.get("live")) if k == "REF" else c.get("live")
        if k == "REF":
            where = f"čl. {c['art']}" + (f" st. {c['st']}" if c.get("st") else "") + f": »{c['text']}«"
            period = f"{c['from']} – {'today' if c['live'] else c['to_date']}"
        else:
            where = c.get("where") or ""
            period = c.get("from") or ""
        if "live" in v:
            live = v["live"]
        if v.get("period"):
            period = v["period"]
        provision = None
        if k == "REF":
            try:
                ca = art_of(c["act"], in_force(c["act"], c["to_date"]), c["art"]) or {}
                sec = " ".join(str(ca.get(x) or "") for x in ("part", "chapter", "heading"))
                provision = "transitional/final" if re.search(r"prijelazn|završn", sec, re.I) else "operative"
            except Exception:
                provision = None
        srcs = sorted({x for x in [ev.get("citing_eli"), ev.get("target_eli")] if x})
        findings.append({
            "id": "S-" + v["cid"], "cid": v["cid"], "kind": k, "act": c["act"], "law": LAWS.get(c["act"], {}).get("title"),
            "review_category": cat, "fault_type": v.get("fault_type"), "severity": v.get("severity"),
            "live": live, "period": period, "where": where, "summary": summary_of(c, v), "sources": srcs,
            "evidence": ev, "quote_ok": {"citing": quote_ok(ev.get("citing_eli"), ev.get("citing_quote")),
                                         "target": quote_ok(ev.get("target_eli"), ev.get("target_quote"))},
            "provision": provision, "cert": cert, **({"adjudicated": v["adjudicated"], "reviewer": v.get("reviewer")} if v.get("adjudicated") else {}),
            **({"no_cert": v["no_cert"]} if v.get("no_cert") else {})})
    seen_cert: dict = {}
    dedup = []
    for fd in findings:
        key = json.dumps(fd["cert"], ensure_ascii=False, sort_keys=True) if fd.get("cert") else None
        if key and key in seen_cert:
            seen_cert[key].setdefault("duplicates", []).append(fd["cid"])
            continue
        if key:
            seen_cert[key] = fd
        dedup.append(fd)
    print(f"{len(findings) - len(dedup)} duplicate findings merged")
    findings = dedup
    man = ROOT / "sweep" / "manual_findings.json"
    if man.exists():
        findings += json.loads(man.read_text(encoding="utf-8"))
    # laws the catalogue held in force but a second repeal scan found repealed (sweep/in_force_check.py)
    corr_p = OUT / "in_force_corrections.json"
    corr = json.loads(corr_p.read_text(encoding="utf-8")) if corr_p.exists() else {}
    ncorr = 0
    for fd in findings:
        if fd["act"] in corr:
            fd["law_repealed_by"] = corr[fd["act"]]["by"]
            if fd.get("live"):
                fd["live"] = False
                fd["period"] = re.sub(r"today$", f"repeal by NN {corr[fd['act']]['by']}", fd.get("period") or "")
                ncorr += 1
    print(f"{ncorr} findings set to not live: their law was repealed (second repeal scan)")
    (ROOT / "sweep" / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "verdicts_final.json").write_text(json.dumps(verdicts, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "review_stats.json").write_text(json.dumps({k: dict(v) for k, v in sorted(stats.items())}, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    print(f"{len(verdicts)} verdicts; {len(findings)} findings; {sum(1 for f in findings if f.get('cert'))} with certificate specs")
    bad = [f["id"] for f in findings if False in (f.get("quote_ok") or {}).values()]
    print(f"{len(bad)} findings with a reviewer quote not found verbatim:", bad[:20])


if __name__ == "__main__":
    main()
