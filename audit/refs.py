"""Cross-reference extraction and resolution for consolidated Croatian acts.

A reference is a chain of units with numbers ("članka 9. stavka 1. točke 14.a")
followed by a scope that says where to look:
  ovoga Zakona / ovoga Pravilnika  -> this act (absolute)
  ovoga članka                      -> the citing article
  ovoga stavka                      -> the citing paragraph
  ove točke                         -> the citing point
  Zakona o X / Općega poreznog zakona -> another act (resolved if it is in the corpus)
  (none)                            -> stavak/točka chains: the citing article; others: ambiguous
Every target is checked against the version of the cited act in force on the
date of the citing version.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
from consolidate import AL_RE, PT_RE, ST_RE, TO_RE, nnum  # noqa: E402

CORPUS = ROOT / "corpus"

UNITS = {
    "art": r"članak|članka|članku|člankom|članci|članaka|člancima",
    "st": r"stavak|stavka|stavku|stavkom|stavci|stavaka|stavcima|stavke",
    "to": r"točka|točke|točki|točku|točkom|točaka|točkama",
    "pt": r"podtočka|podtočke|podtočki|podtočku|podtočkom|podtočaka|podtočkama",
    "ps": r"podstavak|podstavka|podstavku|podstavkom|podstavci|podstavaka|podstavcima",
}
UNIT_RE = "|".join(f"(?P<{k}>{v})" for k, v in UNITS.items())
ONE = r"(?:\d+(?:\.\d+)*(?:\.?(?!i\s+\d)[a-z](?![a-zčćđšž]))?\.?|[a-zčćđšž]\))"
NUMS = ONE + r"(?:\s*(?:,|i|ili|do|–|-)\s*(?:od\s+)?" + ONE + r")*"
LINK = re.compile(r"\s*,?\s*(?:" + UNIT_RE + r")\s+(?:od\s+)?(" + NUMS + r")", re.I)
HEAD = re.compile(r"(?<![\w])(?:" + UNIT_RE + r")\s+(?:od\s+)?(" + NUMS + r")", re.I)
SCOPE = re.compile(
    r"\s*(?P<abs>ovoga\s+Zakona|ovog\s+Zakona|ovoga\s+Pravilnika|ovog\s+Pravilnika|ove\s+Uredbe)"
    r"|\s*(?P<rart>ovoga\s+članka|ovog\s+članka)"
    r"|\s*(?P<rst>ovoga\s+stavka|ovog\s+stavka)"
    r"|\s*(?P<rto>ove\s+točke)"
    r"|\s*(?P<ext>(?:Općeg?a?\s+poreznog\s+zakona|Općem\s+poreznom\s+zakonu|Zakon[a-z]*\s+o\s+[^,.;:()»«]{3,120}?|Pravilnik[a-z]*\s+o\s+[^,.;:()»«]{3,120}?|Uredb[a-z]*\s+o\s+[^,.;:()»«]{3,120}?|Ustava[^,.;]{0,40}|Zakona|Zakonu|Pravilnika))(?=[\s,.;:()»«]|$)")

# names of corpus acts as other acts cite them (genitive/dative/instr. stems)
ACT_NAMES = [
    ("zpd", re.compile(r"^Zakon\w*\s+o\s+porezu\s+na\s+dohodak", re.I)),
    ("doprinosi", re.compile(r"^Zakon\w*\s+o\s+doprinosima", re.I)),
    ("opz", re.compile(r"^Opć\w*\s+porezn\w*\s+zakon", re.I)),
    ("zlp", re.compile(r"^Zakon\w*\s+o\s+lokalnim\s+porezima", re.I)),
]
# 'Zakon' alone in a bylaw means the act it implements (defined in its čl. 1)
BARE_ALIAS = {"pravilnik-pd": "zpd"}


@dataclass
class Ref:
    act: str
    date: str
    art: str
    st: str
    to: str
    text: str
    chain: list
    scope: str
    scope_text: str
    target_act: str = ""
    targets: list = field(default_factory=list)
    status: str = ""
    why: str = ""
    confidence: str = ""


def parse_nums(s: str) -> list[str]:
    """Numbers cited; for a range ('1. do 5.') only its end points, since a
    range may legitimately span units deleted without renumbering."""
    s = s.strip()
    out = []
    for x in re.findall(ONE, s):
        if x.endswith(")"):
            out.append(x[:-1])
        else:
            out.append(nnum(x))
    return out


def structure(article: dict) -> dict:
    """{'deleted', 'has_st', 'st': {label: {'to': set, 'pt': {to: set}, 'dash': n}}}"""
    paras = [p for p in article["paras"] if not p.startswith("[TABLE]")]
    deleted = bool(paras) and re.match(r"^(Brisan|Brisano|Prestao|Prestaje)", paras[0]) is not None and len(paras) <= 1
    st: dict = {}
    cur_st, cur_to = "", None
    has_st = any(ST_RE.match(p) for p in paras)
    plain = lambda p: not (TO_RE.match(p) or PT_RE.match(p) or AL_RE.match(p))  # noqa: E731
    def pnum(t: str):
        m = re.match(r"^(\d+)[.)]\s", t)
        return int(m.group(1)) if m else None

    def continues(j: int) -> bool:  # plain paragraph inside a running numbered list
        prev = next((pnum(paras[k]) for k in range(j - 1, -1, -1) if pnum(paras[k]) is not None), None)
        nxt = next((pnum(paras[k]) for k in range(j + 1, len(paras)) if pnum(paras[k]) is not None), None)
        return prev is not None and nxt == prev + 1

    cont = {j for j, p in enumerate(paras) if plain(p) and continues(j)}
    pseudo = not has_st and sum(1 for j, p in enumerate(paras) if plain(p) and j not in cont) > 1  # stavci printed without '(n)'
    n_pseudo = 0
    st[""] = {"to": set(), "pt": {}, "dash": 0, "dash_to": {}}
    if has_st and paras and not ST_RE.match(paras[0]):
        # 'dodaje se stavak 2.' makes the unlabelled first paragraph stavak 1
        cur_st = "1"
        st["1"] = {"to": set(), "pt": {}, "dash": 0, "dash_to": {}}
    for j, p in enumerate(paras):
        if j in cont and not has_st:
            continue
        m = ST_RE.match(p)
        if m:
            cur_st, cur_to = nnum(m.group(1)), None
            st.setdefault(cur_st, {"to": set(), "pt": {}, "dash": 0, "dash_to": {}})
            continue
        if pseudo and plain(p):
            n_pseudo += 1
            cur_st, cur_to = str(n_pseudo), None
            st.setdefault(cur_st, {"to": set(), "pt": {}, "dash": 0, "dash_to": {}})
            continue
        m = TO_RE.match(p)
        if m:
            cur_to = nnum(m.group(1))
            st[cur_st]["to"].add(cur_to)
            continue
        m = PT_RE.match(p)
        if m and cur_to is not None:
            st[cur_st]["pt"].setdefault(cur_to, set()).add(m.group(1))
            continue
        if m:  # 'točka a)' directly in the stavak
            st[cur_st]["to"].add(m.group(1))
            continue
        if AL_RE.match(p):
            st[cur_st]["dash"] += 1
            if cur_to is not None:  # dash items under a točka, often cited by position as 'podtočka N'
                st[cur_st]["dash_to"][cur_to] = st[cur_st]["dash_to"].get(cur_to, 0) + 1
    return {"deleted": deleted, "has_st": has_st or pseudo, "st": st}


class Version:
    def __init__(self, slug: str, date: str, data: dict):
        self.slug, self.date, self.data = slug, date, data
        self.arts = {}
        for a in data["articles"]:
            self.arts.setdefault(a["num"], structure(a))

    def resolve(self, path: list[tuple[str, str]]) -> tuple[str, str]:
        """-> ('ok'|'dangling'|'deleted'|'misplaced', why)"""
        art = next((v for k, v in path if k == "art"), None)
        if art is None:
            return "ok", ""
        S = self.arts.get(art)
        if S is None:
            return "dangling", f"članak {art} does not exist"
        if S["deleted"]:
            return "deleted", f"članak {art} is deleted"
        st = next((v for k, v in path if k == "st"), None)
        to = next((v for k, v in path if k == "to"), None)
        pt = next((v for k, v in path if k == "pt"), None)
        ps = next((v for k, v in path if k == "ps"), None)
        if st is not None:
            if S["has_st"]:
                if st not in S["st"]:
                    alt = [k for k, v in S["st"].items() if st in v["to"]]
                    if alt:
                        return "misplaced", f"članak {art} has no stavak {st} but has točka {st} (wrong level word?)"
                    return "dangling", f"članak {art} has no stavak {st} (has {sorted(k for k in S['st'] if k)})"
            elif st != "1":
                return "dangling", f"članak {art} has no numbered stavci (cited stavak {st})"
        scope_st = st if (st is not None and S["has_st"]) else ("" if not S["has_st"] else None)
        if to is not None:
            pools = [scope_st] if scope_st is not None else list(S["st"])
            found = [k for k in pools if to in S["st"].get(k, {}).get("to", set())]
            if not found and re.fullmatch(r"[a-zčćžšđ]", to):
                # 'točka c)' for a lettered item that sits under a numbered točka: level ambiguity, not reported
                found = [k for k in pools if any(to in v for v in S["st"].get(k, {}).get("pt", {}).values())]
                if found:
                    return "ok", ""
            if not found:
                anywhere = [k for k in S["st"] if to in S["st"][k]["to"]]
                if anywhere:
                    return "misplaced", f"točka {to} is in stavak {anywhere[0] or '-'} of članak {art}, not in stavak {st}"
                if not any(S["st"][k]["to"] for k in S["st"]):
                    return "dangling", f"članak {art}{' st. ' + st if st else ''} has no numbered točke (cited točka {to})"
                return "dangling", f"članak {art}{' st. ' + st if st else ''} has no točka {to}"
            if pt is not None:
                if (pt not in S["st"][found[0]]["pt"].get(to, set())
                        and not (pt.isdigit() and S["st"][found[0]]["dash_to"].get(to, 0) >= int(pt))):
                    return "dangling", f"točka {to} of članak {art} has no podtočka {pt})"
        if ps is not None and scope_st is not None and to is None:
            n = S["st"].get(scope_st, {}).get("dash", 0)
            if n and int(re.sub(r"\D", "", ps) or 0) > n:
                return "dangling", f"članak {art} st. {st} has {n} podstavci (cited {ps})"
        return "ok", ""


def load_versions(slug: str) -> list[Version]:
    out = []
    for f in sorted((CORPUS / slug / "versions").glob("*.json")):
        out.append(Version(slug, f.stem, json.loads(f.read_text(encoding="utf-8"))))
    return out


def in_force(versions: list[Version], date: str) -> Version | None:
    cand = [v for v in versions if v.date <= date]
    return cand[-1] if cand else None


def chains_in(text: str):
    """Yield (chain[(unit, nums)], scope_kind, scope_text, matched_text)."""
    pos = 0
    while True:
        m = HEAD.search(text, pos)
        if not m:
            return
        kind = next(k for k in UNITS if m.group(k))
        chain = [(kind, parse_nums(m.group(len(UNITS) + 1)))]
        end = m.end()
        while True:
            lm = LINK.match(text, end)
            if not lm:
                break
            k2 = next(k for k in UNITS if lm.group(k))
            chain.append((k2, parse_nums(lm.group(len(UNITS) + 1))))
            end = lm.end()
        sm = SCOPE.match(text, end)
        scope, stext = "none", ""
        if sm:
            scope = next(k for k in ("abs", "rart", "rst", "rto", "ext") if sm.group(k))
            stext = sm.group(scope).strip()
            end = sm.end()
        yield chain, scope, stext, text[m.start():end], m.start(), end
        pos = end


def ext_act(stext: str, citing: str) -> str:
    if stext in ("Zakona", "Zakonu", "Pravilnika") and citing in BARE_ALIAS:
        return BARE_ALIAS[citing]
    for slug, rx in ACT_NAMES:
        if rx.match(stext):
            return slug
    return ""


def extract(v: Version) -> list[Ref]:
    refs = []
    for a in v.data["articles"]:
        cur_st, cur_to = "", ""
        for p in a["paras"]:
            if p.startswith("[TABLE]"):
                continue
            m = ST_RE.match(p)
            if m:
                cur_st, cur_to = nnum(m.group(1)), ""
            m2 = TO_RE.match(p)
            if m2:
                cur_to = nnum(m2.group(1))
            body = p
            # skip a line's own label
            body = ST_RE.sub("", body, count=1)
            body = TO_RE.sub("", body, count=1) if TO_RE.match(body) else body
            items = list(chains_in(body))
            # a group of chains joined by 'i', 'ili', ',' shares the scope written
            # after its last member, and a member that starts at a lower level
            # inherits the higher units of the member before it
            groups, cur = [], []
            for it in items:
                if cur and not re.fullmatch(r"\s*(?:,|i|ili|te|odnosno|kao\s+i|i/ili)?\s*", body[cur[-1][5]:it[4]]):
                    groups.append(cur)
                    cur = []
                cur.append(list(it))
            if cur:
                groups.append(cur)
            for g in groups:
                gscope = next(((x[1], x[2]) for x in reversed(g) if x[1] != "none"), None)
                for i, x in enumerate(g):
                    if x[1] == "none" and gscope and i < len(g) - 1:
                        x[1], x[2] = gscope
                    if i > 0 and RANK[x[0][0][0]] > RANK[g[i - 1][0][0][0]]:
                        x[0] = [u for u in g[i - 1][0] if RANK[u[0]] < RANK[x[0][0][0]]] + x[0]
                for chain, scope, stext, raw, s0, e0 in g:
                    r = Ref(v.slug, v.date, a["num"], cur_st, cur_to, raw, chain, scope, stext)
                    r.paren = body[max(0, s0 - 1):s0] == "(" and raw.lower().startswith("članak ")
                    refs.append(r)
    return refs


RANK = {"art": 0, "st": 1, "to": 2, "pt": 3, "ps": 3}


def paths(ref: Ref) -> list[list[tuple[str, str]]]:
    base: list[tuple[str, str]] = []
    if ref.scope == "rart" or (ref.scope == "none" and ref.chain[0][0] in ("st",)):
        base = [("art", ref.art)]
    elif ref.scope == "rst" or (ref.scope == "none" and ref.chain[0][0] in ("to",)):
        base = [("art", ref.art)] + ([("st", ref.st)] if ref.st else [])
    elif ref.scope == "rto" or (ref.scope == "none" and ref.chain[0][0] in ("pt",)):
        base = [("art", ref.art)] + ([("st", ref.st)] if ref.st else []) + [("to", ref.to)]
    out = [base]
    for unit, nums in ref.chain:
        out = [p + [(unit, n)] for p in out for n in (nums or [""])]
    return out


def check(ref: Ref, corpus: dict[str, list[Version]]) -> None:
    if ref.scope == "ext":
        ref.target_act = ext_act(ref.scope_text, ref.act)
        if not ref.target_act:
            ref.status, ref.confidence = "external", ""
            return
    else:
        ref.target_act = ref.act
    if ref.scope == "none" and ref.chain[0][0] == "art" and getattr(ref, "paren", False):
        ref.confidence = "medium"  # '(članak 9. stavak 1. točka 4.)': this act, by drafting convention
    elif ref.scope == "none" and ref.chain[0][0] == "art":
        ref.confidence = "low"  # could be the tail of an external citation
    elif ref.scope == "none":
        ref.confidence = "medium"
    else:
        ref.confidence = "high"
    tv = in_force(corpus.get(ref.target_act, []), ref.date)
    if tv is None:
        ref.status = "unchecked"
        return
    bad = []
    for p in paths(ref):
        if any(n == "" for _, n in p):
            continue
        st, why = tv.resolve(p)
        ref.targets.append({"path": p, "status": st, "why": why})
        if st != "ok":
            bad.append((st, why))
    if bad:
        ref.status, ref.why = bad[0]
    else:
        ref.status = "ok"


def run(slugs: list[str]) -> list[dict]:
    corpus = {s: load_versions(s) for s in slugs}
    rows = []
    for s in slugs:
        for v in corpus[s]:
            for r in extract(v):
                check(r, corpus)
                rows.append(r.__dict__)
    return rows


if __name__ == "__main__":
    slugs = sys.argv[1:] or ["zpd", "doprinosi", "opz", "zlp", "pravilnik-pd"]
    rows = run(slugs)
    out = ROOT / "audit" / "out"
    out.mkdir(parents=True, exist_ok=True)
    (out / "refs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    stats: dict = {}
    for r in rows:
        k = (r["act"], r["status"], r["confidence"])
        stats[k] = stats.get(k, 0) + 1
    for k in sorted(stats):
        print(k, stats[k])
