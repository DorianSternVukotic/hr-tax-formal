"""Run every drafting-fault detector over the whole sweep corpus.

  python -I -X utf8 sweep/audit_all.py [--workers 6] [--only slug ...]

Detectors (per law, in parallel):
  REF   cross-references (internal and to other laws in the corpus) that point
        to a unit that does not exist or was deleted, in the version in force on
        the citing date (audit/refs.py logic, generalised to all laws);
  F3    amending instructions that could not be applied (from the build log),
        with a cascade test: was every earlier instruction touching that
        article applied?
  F4    duplicate or out-of-order article / stavak / točka labels;
  F5    unbalanced parentheses or quotation marks in the text in force, and
        quotations left open in the amending acts as published;
  CIT   gazette citation lists of the law that cite an issue carrying no act of
        the law, or omit one;
  META  ELI metadata linking an amendment to the wrong law;
  KUNA  kuna amounts in text in force after 1 January 2023 (statistics only:
        Zakon o uvođenju eura converts them by law).

Output: sweep/out/<detector>.json and sweep/out/summary.json
"""
from __future__ import annotations

import json
import multiprocessing as mp
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "audit"))
sys.path.insert(0, str(ROOT / "sweep"))

CORPUS = ROOT / "sweep" / "corpus"
OUT = ROOT / "sweep" / "out"
EURO_DAY = "2023-01-01"
LAWS: dict = {}
KEYS: dict = {}  # law key -> slug of the law in force (built)


def setup() -> None:
    global LAWS, KEYS
    cat = json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]
    LAWS = {l["slug"]: l for l in cat}
    built = {p.name for p in CORPUS.iterdir() if (p / "log.json").exists()}
    for l in cat:
        if l["slug"] in built:
            KEYS[l["key"]] = l["slug"]


# ------------------------------------------------------------------ references
NAME_HEAD = re.compile(r"^(?:(ustavn\w*)\s+)?(zakon\w*)\s+(o\s+.*)$", re.I | re.S)
ADJ_HEAD = re.compile(r"^([a-zčćđšž]+)\s+(?:([a-zčćđšž]+)\s+)?(zakonik|zakon)\w*", re.I)


def resolve_law(after: str) -> str | None:
    """Slug of the corpus law named at the start of `after`, longest name first."""
    from catalog import stem
    a = after.strip().lower()
    m = ADJ_HEAD.match(a)
    if m:
        k = (f"adj:{stem(m.group(1))}.{stem(m.group(2))}|{m.group(3)}" if m.group(2)
             else f"adj:{stem(m.group(1))}|{m.group(3)}")
        if k in KEYS:
            return KEYS[k]
        if m.group(2):  # 'člankom 5. Kaznenog zakona' after an adjective of the sentence
            k = f"adj:{stem(m.group(2))}|{m.group(3)}"
            if k in KEYS:
                return KEYS[k]
    m = NAME_HEAD.match(a)
    if not m:
        return None
    words = re.split(r"(\s+)", m.group(3))
    tail = re.split(r"[(»«;:]|\s+-\s+|,\s+(?:a|te|kao|odnosno|i)\s", m.group(3))[0]
    toks = tail.split()
    for n in range(min(len(toks), 25), 1, -1):
        cand = " ".join(toks[:n]).rstrip(" ,.")
        k = ("u:" if m.group(1) else "") + cand
        if k in KEYS:
            return KEYS[k]
    return None


def shaky_of(log: list[dict]) -> list[tuple[str, str, str]]:
    return [(str((r.get("loc") or [None])[0] or "*"), r["eff"], r.get("text", ""))
            for r in log if r["status"] in ("failed", "unparsed")]


def touches(shaky: list, art: str, date: str) -> bool:
    """An instruction that failed (or was not parsed) on or before `date`
    concerns article `art`: located there, or unlocated but naming it."""
    return any(d <= date and (k == art or (k == "*" and art in arts_named(t))) for k, d, t in shaky)


def arts_named(t: str) -> set[str]:
    """Article numbers an (unlocated) instruction names: 'članci 125.a i 125.b',
    'članka 12. do 14.' -> {'125a', '125b'} / {'12', '13', '14'}.  Only the
    instruction words count (not the quoted payload)."""
    t = t.split("»")[0]
    out: set[str] = set()
    for m in re.finditer(r"\bčlan\w*\s+((?:(?:od\s+)?\d+\.?(?:[a-zšđčćž]{1,2}(?![a-zšđčćž]))?\.?,?\s*(?:(?:i|do|te)\b)?\s*)+)", t, re.I):
        toks = re.findall(r"\b(do)\b|(\d+)\.?(?:([a-zšđčćž]{1,2})(?![a-zšđčćž]))?", m.group(1))
        rng = False
        last = None
        for d, n, l in toks:
            if d:
                rng = True
                continue
            if rng and last is not None and not l:
                out.update(str(x) for x in range(last + 1, int(n) + 1))
            out.add(n + (l or ""))
            last, rng = int(n), False
    return out


def refs_for(slug: str) -> list[dict]:
    import refs as R
    R.CORPUS = CORPUS
    vers = R.load_versions(slug)
    out = []
    cache: dict[str, list] = {slug: vers}
    log = json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))
    shaky = shaky_of(log)  # instructions on the act that failed or were not parsed
    for v in vers:
        for a in v.data["articles"]:
            cur_st, cur_to = "", ""
            for p in a["paras"]:
                if p.startswith("[TABLE]"):
                    continue
                m = R.ST_RE.match(p)
                if m:
                    cur_st, cur_to = R.nnum(m.group(1)), ""
                m2 = R.TO_RE.match(p)
                if m2:
                    cur_to = R.nnum(m2.group(1))
                body = R.ST_RE.sub("", p, count=1)
                body = R.TO_RE.sub("", body, count=1) if R.TO_RE.match(body) else body
                items = list(R.chains_in(body))
                groups, cur = [], []
                for it in items:
                    if cur and not re.fullmatch(r"\s*(?:,|i|ili|te|odnosno|kao\s+i|i/ili)?\s*", body[cur[-1][5]:it[4]]):
                        groups.append(cur)
                        cur = []
                    cur.append(list(it))
                if cur:
                    groups.append(cur)
                for g in groups:
                    gscope = next(((x[1], x[2], x) for x in reversed(g) if x[1] != "none"), None)
                    for i, x in enumerate(g):
                        if x[1] == "none" and gscope and i < len(g) - 1:
                            x[1], x[2] = gscope[0], gscope[1]
                            x.append(gscope[2])
                        if i > 0 and R.RANK[x[0][0][0]] > R.RANK[g[i - 1][0][0][0]]:
                            x[0] = [u for u in g[i - 1][0] if R.RANK[u[0]] < R.RANK[x[0][0][0]]] + x[0]
                    for x in g:
                        chain, scope, stext, raw, s0, e0 = x[:6]
                        owner = x[6] if len(x) > 6 else x
                        ref = R.Ref(slug, v.date, a["num"], cur_st, cur_to, raw, chain, scope, stext)
                        ref.paren = body[max(0, s0 - 1):s0] == "(" and raw.lower().startswith("članak ")
                        if scope == "ext":
                            o_raw, o_s0 = owner[3], owner[4]
                            idx = o_raw.rfind(owner[2]) if owner[2] else len(o_raw)
                            after = body[o_s0 + max(idx, 0):o_s0 + max(idx, 0) + 300]
                            tgt = resolve_law(after)
                            if not tgt:
                                continue
                            # a citation of an older law of the same name must not be checked against this one
                            cm = re.match(r"[^(]{0,200}?\(»Narodne novine«,?\s*(?:br\.|broj)\s*([^)]*)\)", after)
                            if cm:
                                lt = LAWS[tgt]
                                fam = {tuple(int(z) for z in e.split("/")[:2]) for e in [lt["base"]] + lt["amendments"] + lt["pt"]}
                                y, i_ = lt["base"].split("/")[:2]
                                nums = [(int(b) if int(b) > 100 else (2000 + int(b) if int(b) < 50 else 1900 + int(b)), int(a_))
                                        for a_, b in re.findall(r"(\d{1,3})\s*/\s*(\d{2,4})", cm.group(1))]
                                if nums and (int(y), int(i_)) not in nums and not any(n in fam for n in nums[:1]):
                                    continue
                            if tgt not in cache:
                                cache[tgt] = R.load_versions(tgt)
                            tv = R.in_force(cache[tgt], v.date)
                            ref.target_act = tgt
                            conf = "high"
                        else:
                            tv = v
                            ref.target_act = slug
                            if scope == "none" and chain[0][0] == "art":
                                conf = "medium" if ref.paren else "low"
                            elif scope == "none":
                                conf = "medium"
                            else:
                                conf = "high"
                        if tv is None or conf == "low":
                            continue
                        bad = []
                        for pth in R.paths(ref):
                            if any(n == "" for _, n in pth):
                                continue
                            st, why = tv.resolve(pth)
                            if st != "ok":
                                bad.append((st, why, pth))
                        if not bad:
                            continue
                        st, why, pth = bad[0]
                        tart = next((n for k, n in pth if k == "art"), "")
                        tlog = log if ref.target_act == slug else None
                        if tlog is None:
                            tsh = shaky_of(json.loads((CORPUS / ref.target_act / "log.json").read_text(encoding="utf-8")))
                        else:
                            tsh = shaky
                        uncertain = touches(tsh, tart, v.date) or touches(shaky, a["num"], v.date)
                        out.append({"act": slug, "date": v.date, "art": a["num"], "st": cur_st, "to": cur_to,
                                    "text": raw, "scope": scope, "target_act": ref.target_act, "status": st, "why": why,
                                    "confidence": conf, "consolidation_uncertain": uncertain, "para": p[:400],
                                    "context": body[max(0, s0 - 160):e0 + 160]})
    return out


def group_refs(rows: list[dict], last: dict[str, str]) -> list[dict]:
    groups: dict = {}
    for r in rows:
        k = (r["act"], r["art"], r["st"], r["to"], r["text"], r["why"])
        g = groups.setdefault(k, {**{x: r[x] for x in ("act", "art", "st", "to", "text", "scope", "target_act", "status",
                                                       "why", "confidence", "para", "context")}, "dates": [], "uncertain": False})
        g["dates"].append(r["date"])
        g["uncertain"] |= r["consolidation_uncertain"]
    out = []
    for g in groups.values():
        ds = sorted(set(g.pop("dates")))
        g["from"], g["to_date"], g["live"] = ds[0], ds[-1], ds[-1] == last[g["act"]]
        out.append(g)
    return out


# ------------------------------------------------------------------ other detectors
def detectors(slug: str) -> list[dict]:
    import detect as D
    D.CORPUS = CORPUS
    rows = []
    for fn in (D.f3, f4_lists, D.f5, D.metadata):
        try:
            rows.extend(fn(slug))
        except Exception as e:
            rows.append({"kind": "ERROR", "act": slug, "where": fn.__name__, "evidence": repr(e)})
    rows = [r for r in rows if not (r["kind"] == "F5" and (r.get("evidence") or {}).get("type") == "label")]
    log = json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))
    # F3 cascade test: did an earlier instruction on the same article fail?
    for r in rows:
        if r["kind"] == "F3":
            ins = r["evidence"]["instruction"]
            me = next((x for x in log if x["text"] == ins and x["eff"] == r["from"]), None)
            art = str((me.get("loc") or [None])[0]) if me else None
            earlier = [x for x in log if x["eff"] < r["from"] and x["status"] in ("failed", "unparsed")
                       and str((x.get("loc") or [None])[0]) in (art, "None")]
            r["evidence"]["cascade_risk"] = bool(earlier)
            r["evidence"]["loc"] = me.get("loc") if me else None
            r["evidence"]["amend"] = me.get("amend") if me else None
            r["evidence"]["amend_art"] = me.get("amend_art") if me else None
    # KUNA statistics in the version in force today
    vs = sorted((CORPUS / slug / "versions").glob("*.json"))
    if vs and vs[-1].stem >= EURO_DAY:
        v = json.loads(vs[-1].read_text(encoding="utf-8"))
        n = sum(len(re.findall(r"\d[\d.,]*\s*(?:kuna|kune|kn\b)", p)) for a in v["articles"] for p in a["paras"])
        if n:
            rows.append({"kind": "KUNA", "act": slug, "where": vs[-1].stem, "evidence": {"count": n}, "live": True})
    rows.extend(citations(slug))
    rows.extend(stale(slug))
    return rows


def f4_lists(slug: str) -> list[dict]:
    """Duplicate article / stavak labels, and duplicate point labels within one
    list of points (a list restarts when a point numbered 1 appears)."""
    import detect as D
    from consolidate import AL_RE, PT_RE, ST_RE, TO_RE, nnum
    rows = [r for r in D.f4(slug) if r["evidence"]["type"] != "dup-tocka"]
    hits: dict = {}
    vs = sorted((CORPUS / slug / "versions").glob("*.json"))
    last = vs[-1].stem
    for f in vs:
        v = json.loads(f.read_text(encoding="utf-8"))
        for a in v["articles"]:
            run: list[str] = []
            st = ""
            for p in a["paras"]:
                m = ST_RE.match(p)
                if m:
                    st, run = nnum(m.group(1)), []
                    continue
                m = TO_RE.match(p)
                if m and re.fullmatch(r"\d+", m.group(1)):
                    lab = m.group(1)
                    if lab == "1":
                        run = []
                    if lab in run:
                        hits.setdefault((a["num"], st, lab, p[:120]), []).append(f.stem)
                    elif run and run[-1].isdigit() and int(lab) > int(run[-1]) + 1:
                        hits.setdefault((a["num"], st, f"skip {run[-1]}->{lab}", p[:120]), []).append(f.stem)
                    run.append(lab)
                    continue
                if not (PT_RE.match(p) or AL_RE.match(p) or TO_RE.match(p)):
                    run = []  # a plain paragraph ends the list
    for (art, st, lab, txt), ds in hits.items():
        typ = "skip-tocka" if lab.startswith("skip") else "dup-tocka"
        rows.append({"kind": "F4", "act": slug, "where": f"čl. {art} st{st or '-'} t{lab}", "from": ds[0], "to": ds[-1],
                     "live": ds[-1] == last, "evidence": {"type": typ, "text": txt}, "auto_triage": ""})
    return rows


BY_ISSUE: dict = {}  # (issue, year) -> slugs of laws first published (or re-published as pročišćeni tekst) there
NOT_OPERATIVE = re.compile(r"prestaj\w*\s+(?:s\s+)?važiti|prestaj\w*\s+važenjem|do\s+(?:dana\s+)?(?:stupanja|donošenja|isteka|početka)"
                           r"|primjenjuj\w*\s+se\s+odredb|nastavit\w*\s+će|započet\w*|pokrenut\w*|u\s+tijeku|ostaj\w*\s+na\s+snazi"
                           r"|donesen\w*\s+na\s+temelju|uskladit\w*|osnovan\w*|prestaj\w*\s+s\s+radom|preuzim\w*", re.I)


def stale(slug: str) -> list[dict]:
    """Citations, in the law in force today, of a law that is no longer in force
    (superseded by a new law of the same name, or repealed)."""
    from build_all import law_rx
    import detect as D
    load_index()
    if not BY_ISSUE:
        for l in LAWS.values():
            for e in [l["base"]] + l["pt"]:
                y, i, _ = e.split("/")
                BY_ISSUE.setdefault((int(i), int(y)), []).append(l["slug"])
    vs = sorted((CORPUS / slug / "versions").glob("*.json"))
    v = json.loads(vs[-1].read_text(encoding="utf-8"))
    out = []
    for a in v["articles"]:
        where_tr = " ".join(a.get(k, "") or "" for k in ("part", "chapter", "heading"))
        transitional = bool(re.search(r"prijelazn|završn", where_tr, re.I))
        for p in a["paras"]:
            if p.startswith("[TABLE]"):
                continue
            for m in CIT_RX.finditer(p):
                nums = D.nn_nums(re.sub(r"U-[IVX]+[A-Z]?-\d+/\d{2,4}(?:-\d+)?", "", m.group(1)))  # Constitutional Court case numbers are not NN issues
                if not nums:
                    continue
                pre = p[max(0, m.start() - 260):m.start()].rstrip()
                for s2 in BY_ISSUE.get(nums[0], []):
                    L = LAWS[s2]
                    if s2 == slug or L["in_force"] or L["temporary"]:
                        continue
                    nm = None
                    for nm in law_rx(L).finditer(pre):
                        pass
                    if nm is None or nm.end() < len(pre) - 2:
                        continue
                    succ = L["superseded_by"] or L["repealed_by"] or ""
                    newer = {(int(e.split("/")[1]), int(e.split("/")[0])) for l2 in LAWS.values()
                             if l2["key"] == L["key"] and l2["slug"] != s2 for e in [l2["base"]] + l2["amendments"]}
                    mixed = any(c in newer for c in nums[1:])
                    out.append({"kind": "STALE", "act": slug, "where": f"čl. {a['num']}", "from": vs[-1].stem, "live": True,
                                "evidence": {"type": "mixed-list" if mixed else (
                                    "transitional" if transitional or NOT_OPERATIVE.search(p) else "operative"),
                                             "cited": m.group(1).strip(), "law": s2, "law_title": L["title"],
                                             "successor": L["superseded_by"] or L["repealed_by"],
                                             "context": p[max(0, m.start() - 200):m.end() + 60]}})
    return out


ISSUES: dict = {}   # (issue, year) -> [titles]
FAMILY: dict = {}   # law key -> {(issue, year)}
BASE_AT: dict = {}  # (issue, year) -> [laws whose base or pročišćeni tekst is there]


def load_index() -> None:
    from catalog import clean
    if ISSUES:
        return
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        y, i, _ = r["eli"].split("/")
        ISSUES.setdefault((int(i), int(y)), []).append(clean(r["title"]).lower())
    for l in LAWS.values():
        for e in [l["base"]] + l["pt"]:
            y, i, _ = e.split("/")
            BASE_AT.setdefault((int(i), int(y)), []).append(l)
    for l in LAWS.values():
        fam = FAMILY.setdefault(l["key"], set())
        for e in [l["base"]] + l["amendments"] + l["pt"] + l["corrections"]:
            y, i, _ = e.split("/")
            fam.add((int(i), int(y)))


CIT_RX = re.compile(r"\(»Narodne novine«,?\s*(?:br\.|broj)\s*([^)]*)\)")
YEARS = (1990, 2026)


def cited_law(pre: str):
    """The law named right before a citation, as (law, name_start) or None."""
    from build_all import law_rx
    for m in reversed(list(re.finditer(r"(?:(?<=\s)|^)[A-ZČĆŽŠĐa-zčćžšđ]+", pre))):
        if len(pre) - m.start() > 220:
            break
        tail = pre[m.start():].strip()
        if not re.search(r"zakon", tail, re.I):
            continue
        slug = resolve_law(tail)
        if slug and law_rx(LAWS[slug]).fullmatch(tail.rstrip(" ,")):
            return LAWS[slug], m.start()
    return None


NAME_BEFORE = re.compile(r"(?:Zakon|Zakona|Zakonu|Zakonom)\s+(o\s+[^()»«;:]{4,200}?)\s*,?\s*$")


def misnamed(pre: str, nums: list) -> dict | None:
    """A citation whose issue list starts a law (its base or pročišćeni tekst)
    but whose name is a near miss of that law's name ('Zakon o zakladama i
    fundacijama (NN 36/95)' for 'Zakon o zakladama i fondacijama')."""
    from catalog import lev
    starts = [m.start() for m in re.finditer(r"(?:Zakon|Zakona|Zakonu|Zakonom)\s+o\s", pre)]
    if not starts:
        return None
    m = NAME_BEFORE.match(pre[starts[-1]:])
    if not m:
        return None
    named = re.sub(r"\s+", " ", m.group(1)).strip(" ,").lower()
    if named in FAMILY:
        return None  # the name of another law
    best = None
    for c in nums:
        for L in BASE_AT.get(c, []):
            d = lev(named, L["key"], 4)
            cap = 1 if len(L["key"]) < 20 else (2 if len(L["key"]) < 40 else 4)
            if 0 < d <= cap and (best is None or d < best[0]):
                best = (d, L, c)
    if not best:
        return None
    d, L, c = best
    # a name the law really had (renamed later): it appears in a title of the law's own acts
    fam_titles = [t for cc in FAMILY.get(L["key"], set()) for t in ISSUES.get(cc, [])]
    if any(named in t for t in fam_titles):
        return None
    return {"law": L["slug"], "named": named, "law_name": L["key"], "distance": d, "issue": f"{c[0]}/{c[1]}"}


def check_citations(text: str, where: str, date: str | None, live, expected_family: set | None, first_flag: list) -> list[dict]:
    import detect as D
    out = []
    for m in CIT_RX.finditer(text):
        nums = D.nn_nums(re.sub(r"U-[IVX]+[A-Z]?-\d+/\d{2,4}(?:-\d+)?", "", m.group(1)))  # Constitutional Court case numbers are not NN issues
        bad_issue = [c for c in nums if YEARS[0] <= c[1] <= YEARS[1] and c not in ISSUES]
        pre = text[max(0, m.start() - 220):m.start()]
        hit = cited_law(pre)
        ev = {"cited": m.group(1).strip(), "context": text[max(0, m.start() - 160):m.end() + 30]}
        if bad_issue:
            out.append({"kind": "CIT", "where": where, "from": date, "live": live,
                        "evidence": {**ev, "type": "nonexistent-issue", "issues": [f"{a}/{b}" for a, b in bad_issue],
                                     "law": hit[0]["slug"] if hit else None}})
        if not hit:
            mis = misnamed(pre, nums)
            if mis:
                out.append({"kind": "CIT", "where": where, "from": date, "live": live,
                            "evidence": {**ev, "type": "misnamed-law", **mis}})
            continue
        if re.search(r"(?:^|\W)o\s+(?:[a-zčćđšž]+\s+){0,3}$", pre[:hit[1]], re.I):
            continue
        law = hit[0]
        fam = FAMILY.get(law["key"], set())
        wrong, cc = [], []
        from build_all import law_rx
        lrx = law_rx(law)
        for c in nums:
            if c in fam or c in bad_issue or not (YEARS[0] <= c[1] <= YEARS[1]):
                continue
            titles = ISSUES.get(c, [])
            if any(lrx.search(t) for t in titles):
                continue  # e.g. 'Ispravak Zakona o izmjenama … Zakona o X', or an older law of the same name
            if any("ustavnog suda" in t or "ustavni sud" in t for t in titles):
                cc.append(c)
            else:
                wrong.append(c)
        if wrong:
            out.append({"kind": "CIT", "where": where, "from": date, "live": live,
                        "evidence": {**ev, "type": "issue-without-act-of-law", "law": law["slug"],
                                     "issues": [f"{a}/{b}" for a, b in wrong],
                                     "issue_titles": {f"{a}/{b}": ISSUES.get((a, b), [])[:12] for a, b in wrong}}})
        if expected_family is not None and first_flag and law["key"] == first_flag[0]:
            first_flag.clear()
            miss = sorted(c for c in expected_family if c not in nums)
            if miss:
                out.append({"kind": "CIT", "where": where, "from": date, "live": live,
                            "evidence": {**ev, "type": "omits-earlier-amendment", "law": law["slug"],
                                         "issues": [f"{a}/{b}" for a, b in miss]}})
    return out


def citations(slug: str) -> list[dict]:
    """Every NN citation in the law in force today and in its amending acts."""
    import nn
    from parse import parse_amending
    load_index()
    law = LAWS[slug]
    out = []
    vs = sorted((CORPUS / slug / "versions").glob("*.json"))
    v = json.loads(vs[-1].read_text(encoding="utf-8"))
    for a in v["articles"]:
        for p in a["paras"]:
            for r in check_citations(p, f"čl. {a['num']}", vs[-1].stem, True, None, []):
                r["act"] = slug
                out.append(r)
    src = json.loads((CORPUS / slug / "sources.json").read_text(encoding="utf-8"))
    order = [law["base"]] + law["amendments"] + law["pt"]
    for s in src[1:]:
        am = parse_amending(nn.html(s["eli"]), s["eli"])
        k = tuple(map(int, s["eli"].split("/")))
        exp = {(int(e.split("/")[1]), int(e.split("/")[0])) for e in order if tuple(map(int, e.split("/"))) < k}
        flag = [law["key"]]
        for art in am["articles"]:
            for it in art["items"]:
                for t in [it["text"]] + [p for _, p in it["payload"]]:
                    for r in check_citations(t, f"NN {s['eli']} čl. {art['num']}", s["published"], None, exp, flag):
                        r["act"] = slug
                        out.append(r)
    return out


def one(slug: str) -> dict:
    try:
        setup()
        vs = sorted((CORPUS / slug / "versions").glob("*.json"))
        last = {slug: vs[-1].stem}
        r = refs_for(slug)
        g = group_refs(r, last)
        return {"slug": slug, "ok": True, "refs": g, "detect": detectors(slug)}
    except Exception as e:
        return {"slug": slug, "ok": False, "error": repr(e), "trace": traceback.format_exc()[-1500:]}


def main() -> None:
    args = sys.argv[1:]
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 6
    only = args[args.index("--only") + 1:] if "--only" in args else []
    setup()
    slugs = only or sorted(KEYS.values())
    OUT.mkdir(parents=True, exist_ok=True)
    refs_all, det_all, errors = [], [], []
    with mp.Pool(workers, maxtasksperchild=10) as pool:
        for i, r in enumerate(pool.imap_unordered(one, slugs)):
            if r["ok"]:
                refs_all.extend(r["refs"])
                det_all.extend(r["detect"])
            else:
                errors.append(r)
            if i % 50 == 0:
                print(f"{i + 1}/{len(slugs)}", flush=True)
    (OUT / "refs.json").write_text(json.dumps(refs_all, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "detect.json").write_text(json.dumps(det_all, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=1), encoding="utf-8")
    summ: dict = {}
    for g in refs_all:
        k = f"REF {g['status']} {'live' if g['live'] else 'hist'} {g['confidence']}{' uncertain' if g['uncertain'] else ''}"
        summ[k] = summ.get(k, 0) + 1
    for d in det_all:
        k = f"{d['kind']} {d.get('evidence', {}).get('type', '') if isinstance(d.get('evidence'), dict) else ''}".strip()
        summ[k] = summ.get(k, 0) + 1
    summ["errors"] = len(errors)
    (OUT / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    for k in sorted(summ):
        print(f"{summ[k]:6}  {k}")


if __name__ == "__main__":
    main()
