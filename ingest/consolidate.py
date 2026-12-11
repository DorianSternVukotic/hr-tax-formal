"""Apply Croatian amending-act instructions ("izmjene i dopune") to a base act.

Deterministic, rule-based. Every instruction gets a status:
  applied        the instruction matched exactly where it points
  widened        the target text was not in the cited unit but was found
                 elsewhere in the same article (possible wrong locator)
  failed         could not be applied (target missing / unit missing)
  unparsed       grammar did not recognise the sentence
  own            a provision of the amending act itself (transitional,
                 entry into force), not an instruction
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

MONTHS = {"siječnja": 1, "veljače": 2, "ožujka": 3, "travnja": 4, "svibnja": 5, "lipnja": 6,
          "srpnja": 7, "kolovoza": 8, "rujna": 9, "listopada": 10, "studenoga": 11,
          "studenog": 11, "prosinca": 12}
ORD = {"prvoga": 1, "prvog": 1, "drugoga": 2, "trećega": 3, "osmoga": 8, "osmog": 8,
       "petnaestoga": 15, "tridesetoga": 30}
ORDINAL_WORD = {"prva": 1, "prve": 1, "prvu": 1, "druga": 2, "druge": 2, "drugu": 2, "treća": 3,
                "treće": 3, "treću": 3, "četvrta": 4, "četvrte": 4, "četvrtu": 4, "peta": 5,
                "pete": 5, "petu": 5, "šesta": 6, "šeste": 6, "zadnja": -1, "zadnje": -1,
                "posljednja": -1, "posljednje": -1}

LET = "a-zčćđšž"
NUM = r"\d+(?:\.?[a-z](?![a-zčćđšž]))?"  # 12 / 12.a / 12a
# quoted text, one nesting level; tolerates the „…“ / »…“ typos found in NN texts
Q = r'[»„]((?:[^»«“"]|»[^»«]*«)*)[«“"]'  # NN 18/11 closes one quote with an ASCII "


def nnum(s: str) -> str:
    s = s.strip().rstrip(".").replace(" ", "").lower()
    return re.sub(r"\.(?!\d)", "", s)


# ---------------------------------------------------------------- model

@dataclass
class Line:
    t: str
    new: str | None = None  # key of the instruction that inserted it


@dataclass
class Article:
    num: str
    heading: str
    lines: list[Line]
    part: str = ""
    chapter: str = ""
    new: str | None = None


@dataclass
class Act:
    eli: str
    title: str
    articles: list[Article]
    log: list[dict] = field(default_factory=list)

    @classmethod
    def from_parsed(cls, p: dict) -> "Act":
        arts = [Article(a["num"], a.get("heading", ""), [Line(x) for x in a["paras"]],
                        a.get("part", ""), a.get("chapter", "")) for a in p["articles"]]
        return cls(p["eli"], p["title"], arts)

    def to_json(self) -> dict:
        return {"eli": self.eli, "title": self.title,
                "articles": [{"num": a.num, "heading": a.heading, "part": a.part,
                              "chapter": a.chapter, "paras": [l.t for l in a.lines]}
                             for a in self.articles]}

    def art_index(self, num: str, key: str | None = None, dosad: bool = False) -> int | None:
        cands = [i for i, a in enumerate(self.articles) if a.num == nnum(num)]
        if dosad and key:
            cands = [i for i in cands if self.articles[i].new != key] or cands
        return cands[0] if cands else None


# ---------------------------------------------------------------- locating units

ST_RE = re.compile(r"^\((\d+[a-z]?)\)\s")
TO_RE = re.compile(r"^(\d+(?:\.\d+)*[a-z]?(?=\.\s)|\d+\.[a-z](?=\.?\s)|\d+[a-z]?(?=\)\s))[.)]?\s")  # 3. / 3.1. / 14a. / 14.a / 3)
PT_RE = re.compile(r"^([a-zčćđšž])\)\s")
AL_RE = re.compile(r"^[–—-]\s?")


def _units(lines: list[Line], lo: int, hi: int, rx: re.Pattern, stop: re.Pattern | None = None,
           pre: bool = False):
    idx = [j for j in range(lo, hi) if rx.match(lines[j].t)]
    out = []
    for k, i in enumerate(idx):
        end = idx[k + 1] if k + 1 < len(idx) else hi
        if stop is not None:
            for j in range(i + 1, end):
                if stop.match(lines[j].t):
                    end = j
                    break
        label = rx.match(lines[i].t).group(1)
        if pre:
            label = (getattr(lines[i], "pre", None) or {}).get(rx.pattern, label)
        out.append((label, i, end))
    return out


def _lab(x: str) -> str:
    return nnum(x).rstrip(")")


def _starts_stavak(t: str) -> bool:
    return not (TO_RE.match(t) or PT_RE.match(t) or AL_RE.match(t) or t.startswith("[TABLE]"))


def pseudo_stavci(lines: list[Line], lo: int, hi: int, key: str | None = None, dosad: bool = False):
    """Stavci of an article printed without '(n)' labels: every paragraph that
    is not a point, dash item or table begins the next stavak.  With `dosad`,
    paragraphs inserted by the current amending article are not counted."""
    starts = [j for j in range(lo, hi) if _starts_stavak(lines[j].t)
              and not (dosad and key and lines[j].new == key)
              and not _continues_list([l.t for l in lines[lo:hi]], j - lo)]
    return [(str(k + 1), i, starts[k + 1] if k + 1 < len(starts) else hi) for k, i in enumerate(starts)]


def _pnum(t: str) -> int | None:
    m = re.match(r"^(\d+)[.)]\s", t)
    return int(m.group(1)) if m else None


def _continues_list(ts: list[str], j: int) -> bool:
    """A plain paragraph inside a numbered list ('2. …', 'Razdoblje … traje …',
    '3. …'): the points around it run on (n, n+1), so it is a continuation of
    point n, not a new stavak."""
    prev = next((_pnum(ts[k]) for k in range(j - 1, -1, -1) if _pnum(ts[k]) is not None), None)
    nxt = next((_pnum(ts[k]) for k in range(j + 1, len(ts)) if _pnum(ts[k]) is not None), None)
    return prev is not None and nxt == prev + 1


def find_unit(lines: list[Line], loc: list[tuple[str, str]], key: str, dosad: bool):
    """Resolve a locator path like [("st","2"),("to","8")] to a line range."""
    lo, hi = 0, len(lines)
    for kind, num in loc:
        if kind == "st":
            units = _units(lines, lo, hi, ST_RE, pre=dosad)
            if not units:  # article printed without '(n)' labels
                units = pseudo_stavci(lines, lo, hi, key, dosad)
                if len(units) <= 1 and num == "1":
                    continue
        elif kind == "to" and re.fullmatch(r"[a-zčćđšž]\)?", num):  # 'točka a)'
            units = _units(lines, lo, hi, PT_RE, stop=ST_RE)
        elif kind == "to":
            units = _units(lines, lo, hi, TO_RE, stop=ST_RE, pre=dosad)
        elif kind == "pt":
            units = _units(lines, lo, hi, PT_RE, stop=TO_RE)
        elif kind == "al":
            units = [(str(n), i, i + 1) for n, i in
                     enumerate([j for j in range(lo, hi) if AL_RE.match(lines[j].t)], 1)]
        elif kind == "ps":  # podstavak: n-th dash item if the unit has them, else n-th line
            dash = [j for j in range(lo, hi) if AL_RE.match(lines[j].t)]
            units = [(str(n), i, i + 1) for n, i in enumerate(dash or range(lo, hi), 1)]
        elif kind == "uvod":
            units, num = [("", lo, lo + 1)], ""
        elif kind == "tab":
            units, num = [("", j, j + 1) for j in range(lo, hi) if lines[j].t.startswith("[TABLE]")][:1], ""
            if not units:
                return None
        else:
            return None
        match = [u for u in units if _lab(u[0]) == _lab(num)]
        if dosad:
            old = [u for u in match if lines[u[1]].new != key]
            match = old or match
        elif len(match) > 1:
            fresh = [u for u in match if lines[u[1]].new is None]
            match = fresh or match
        if not match:
            return None
        _, lo, hi = match[0]
        if kind == "to" and TO_RE.match(lines[lo].t):
            lab = TO_RE.match(lines[lo].t).group(1)
            while hi < len(lines):
                m2 = TO_RE.match(lines[hi].t)
                if not (m2 and m2.group(1).startswith(lab + ".")):
                    break
                hi += 1
                while hi < len(lines) and not TO_RE.match(lines[hi].t) and not ST_RE.match(lines[hi].t):
                    hi += 1
    return lo, hi


# ---------------------------------------------------------------- text edits

def _norm(s: str) -> str:
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+([,.;:%)])", r"\1", s)
    return s.strip()


def _tidy(s: str) -> str:
    s = re.sub(r"[ ]{2,}", " ", s)
    s = re.sub(r" +([,.;:])", r"\1", s)
    s = re.sub(r",\s*,", ",", s)
    return s.strip()


def _tol(needle: str) -> str:
    """Regex for needle tolerant to spacing around punctuation and %, dash kinds."""
    out = []
    for ch in _norm(needle):
        if ch == " ":
            out.append(r"\s+")
        elif ch == "-":
            out.append("[-–—]")
        elif ch in ",.;:%)":
            out.append(r"\s*" + re.escape(ch))
        else:
            out.append(re.escape(ch))
    return "".join(out)


def _span(text: str, needle: str, start: int = 0) -> tuple[int, int] | None:
    i = text.find(needle, start)
    if i >= 0:
        return i, i + len(needle)
    m = re.compile(_tol(needle)).search(text, start)
    return (m.start(), m.end()) if m else None


def sentences(t: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZČĆĐŠŽ»(])", t)
    merged: list[str] = []
    for p in parts:
        if merged and re.search(r"(\d+\.|\b(br|čl|st|tč|t|tzv|npr|odn|sl|dr)\.)$", merged[-1]) and \
                re.match(r"^(Zakona|Pravilnika|Ustava|Uredbe|Općeg|Odluke|Ugovora|Kaznenog|Zakon)\b", p):
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def _insert_text(t: str, pos: int, ins: str) -> str:
    sep = "" if re.match(r"^[,.;:)]", ins) else " "
    after = t[pos:]
    tail_sep = " " if after and not re.match(r"^[\s,.;:)]", after) else ""
    return t[:pos] + sep + ins + tail_sep + after


def text_op(lines: list[Line], lo: int, hi: int, op: dict, heading: list | None = None) -> bool:
    """Apply a word-level operation within lines[lo:hi]; True on success."""
    kind = op["op"]
    targets = heading if heading is not None else lines[lo:hi]
    if kind in ("replace", "delete"):
        hits = [text_op([L], 0, 1, dict(op, _single=True)) for L in targets] if not op.get("_single") else None
        if hits is not None:
            return any(hits)
    for L in targets:
        t = L.t
        if kind == "replace":
            sp = _span(t, op["old"])
            if not sp:
                continue
            new, pos = t, 0
            while sp:
                new = new[:sp[0]] + op["new"] + new[sp[1]:]
                pos = sp[0] + len(op["new"])
                sp = _span(new, op["old"], pos)
            L.t = _tidy(new)
            return True
        if kind == "delete":
            sp = _span(t, op["old"])
            if not sp:
                continue
            while sp:
                t = t[:sp[0]] + t[sp[1]:]
                sp = _span(t, op["old"], sp[0])
            L.t = _tidy(t)
            return True
        if kind in ("insert_after", "insert_before"):
            sp = None
            if kind == "insert_after" and op.get("drop_after"):
                # 'iza riječi: »odgovor« briše se točka': the anchor is the word before that dot, not
                # 'odgovor' inside 'odgovoriti' earlier in the sentence (NN 151/22, porez čl. 17 st. 5)
                sp = _span(t, op["anchor"] + op["drop_after"])
                if sp:
                    sp = (sp[0], sp[1] - len(op["drop_after"]))
            sp = sp or _span(t, op["anchor"])
            if not sp:
                continue
            if kind == "insert_after":
                pos = sp[1]
                if op.get("drop_after") is not None:
                    m = re.match(r"\s*" + re.escape(op["drop_after"]), t[pos:])
                    if m:
                        t = t[:pos] + t[pos + m.end():]
                L.t = _tidy(_insert_text(t, pos, op["new"]))
            else:
                L.t = _tidy(t[:sp[0]] + op["new"] + " " + t[sp[0]:])
            return True
        if kind == "sentence":
            ss = sentences(t)
            k = op["n"] - 1 if op["n"] > 0 else len(ss) - 1
            if k >= len(ss):
                continue
            if op["mode"] == "replace":
                ss[k] = op["new"]
            elif op["mode"] == "delete":
                del ss[k]
            elif op["mode"] == "after":
                ss.insert(k + 1, op["new"])
            elif op["mode"] == "before":
                ss.insert(k, op["new"])
            L.t = _tidy(" ".join(ss))
            return True
    return False


# ---------------------------------------------------------------- instruction grammar

LOC_TOKENS = [
    ("art", re.compile(r"cijelom\s+članku\s+(" + NUM + r")\.?,?\s*", re.I)),
    ("head", re.compile(r"naslovu\s+(?:iznad|ispred)\s+članka\s+(" + NUM + r")\.?,?\s*", re.I)),
    ("art", re.compile(r"(?:dosadašnjem\s+)?članku\s+(" + NUM + r")\.?,?(?:\s*koji postaje članak\s+" + NUM + r"\.?,?)?\s*", re.I)),
    ("st", re.compile(r"(?:dosadašnjem\s+)?stavku\s+(\d+[a-z]?)\.,?(?:\s*koji postaje stavak\s+\d+\.,?)?\s*", re.I)),
    ("sts", re.compile(r"(?:dosadašnjim\s+)?stavcima\s+((?:\d+\.,?\s*(?:i\s+|do\s+)?)+)(?:,?\s*koji postaju stavci\s+(?:\d+\.,?\s*(?:i\s+|do\s+)?)+,?)?\s*", re.I)),
    ("to", re.compile(r"(?:dosadašnjoj\s+)?točki\s+(\d+(?:\.\d+)*[a-z]?)\.,?(?:\s*koja postaje točka\s+\d+\.,?)?\s*", re.I)),
    ("tos", re.compile(r"(?:dosadašnjim\s+)?točkama\s+((?:\d+\.,?\s*(?:i\s+|do\s+)?)+)(?:,?\s*koje postaju točke\s+(?:\d+\.,?\s*(?:i\s+|do\s+)?)+,?)?\s*", re.I)),
    ("to", re.compile(r"podtočki\s+(\d+\.\d+(?:\.\d+)*)\.,?\s*", re.I)),
    ("to", re.compile(r"(?:dosadašnjoj\s+)?točki\s+([a-zčćđšž]\))\s*,?\s*", re.I)),
    ("sent", re.compile(r"(?:u\s+)?(?:prvoj|drugoj|trećoj|četvrtoj|petoj|šestoj|zadnjoj|posljednjoj)\s+rečenici\s*,?\s*", re.I)),
    ("pt", re.compile(r"podtočki\s+([a-zčćđšž])\)\s*", re.I)),
    ("pss", re.compile(r"podstavcima\s+((?:\d+\.,?\s*(?:i\s+)?)+)\s*", re.I)),
    ("ps", re.compile(r"podstavku\s+(\d+)\.\s*", re.I)),
    ("al", re.compile(r"alineji\s+(\d+)\.\s*", re.I)),
    ("uvod", re.compile(r"(?:u\s+)?uvodnoj\s+rečenici\s*,?\s*", re.I)),
    ("tab", re.compile(r"(?:u\s+)?tablici\s*", re.I)),
]
ACT_PREFIX = re.compile(r"^U\s+(?:Zakonu|Zakoniku|Pravilniku|Uredbi|Odluci|Ustavnom\s+zakonu|[A-ZČĆŽŠĐ][a-zčćžšđ]+(?:\s+[a-zčćžšđ]+)?\s+(?:zakonu|zakoniku))\b.{0,400}?\(\s*»?\s*Narodne\s+novine\s*«?[^)]*\)\s*,?\s*", re.S)
GLOBAL_PREFIX = re.compile(r"^U\s+cijelom\s+tekstu\s+(?:Zakona|Pravilnika|Uredbe)?[^(]*(?:\(»Narodne novine«[^)]*\))?\s*", re.I)


NOMINATIVE_LOC = re.compile(r"^Članak\s+(" + NUM + r")\.\s+(?=(?:stavak|stavci|točka|točke|podtočka|naslov)\b)", re.I)


def parse_locator(s: str):
    """Consume a leading 'U članku 5. stavku 2. točki 3.' -> (loc, rest, dosad)."""
    s = ACT_PREFIX.sub("", s)
    s = re.sub(r"^U\s+(Zakonu|Pravilniku|Uredbi|Odluci)\b[^,]{0,200}?\)\s*,?\s*", "", s)
    s = re.sub(r"^Na\s+kraju\s+(točke|stavka)\s+(\d+(?:\.\d+)*[a-z]?)\.\s*",
               lambda m: ("U točki " if m.group(1) == "točke" else "U stavku ") + m.group(2) + ". na kraju ", s)
    nm = NOMINATIVE_LOC.match(s)
    if nm:
        rest = s[nm.end():]
        rest = rest[0].upper() + rest[1:]
        return [("art", nnum(nm.group(1)))], rest, False
    m = re.match(r"^[Uu]\s+", s)
    loc: list[tuple[str, str]] = []
    if not m:
        return loc, s, False
    rest = s[m.end():]
    dosad = "dosadašnj" in rest[:40].lower()
    while True:
        rest = rest.lstrip()
        for kind, rx in LOC_TOKENS:
            mm = rx.match(rest)
            if mm:
                if kind in ("sts", "tos", "pss"):
                    nums = parse_numlist(mm.group(1))
                    loc.append((kind, ",".join(nums)))
                elif kind in ("uvod", "tab", "sent"):
                    loc.append((kind, ""))
                else:
                    loc.append((kind, nnum(mm.group(1))))
                rest = rest[mm.end():]
                break
        else:
            break
    loc = [x for x in loc if x[0] != "sent"]  # text edits search the whole unit
    # 'točki 2. podtočki 2.1.': the dotted label alone identifies the sub-point
    loc = [x for i, x in enumerate(loc) if not (x[0] == "to" and i + 1 < len(loc) and loc[i + 1][0] == "to"
                                                 and loc[i + 1][1].startswith(x[1] + "."))]
    return loc, rest, dosad


def split_ops(rest: str) -> list[str]:
    """Split compound instructions at ', a ' / ' te ' / ', riječi:' outside quotes."""
    parts, depth, buf, i = [], 0, "", 0
    while i < len(rest):
        c = rest[i]
        if c in "»„":
            depth += 1
        elif c in "«“":
            depth = max(0, depth - 1)
        if depth == 0:
            m = re.match(r",\s+a\s+|\s+te\s+(?=(?:se\s+)?(?:iza|ispred|riječ|broj|iznos|na kraju|dosadašnj))|,\s+(?=(?:iza\s+)?riječi?:?\s*[»„])", rest[i:])
            if m and buf.strip():
                parts.append(buf)
                buf = ""
                i += m.end()
                continue
        buf += c
        i += 1
    parts.append(buf)
    return [re.sub(r"\s*\.$", "", p.strip()).strip() for p in parts if p.strip()]


WORD = r"(?:riječ|riječi|broj|brojevi|brojka|brojke|iznos|iznosi|datum|godina|oznaka|oznake|tekst|znak|zarez|zagrada|kratica|slovo|rečenica|rečenice|dio rečenice|izraz|izrazi)"
WORDS_TO = r"(?:riječju|riječima|brojem|brojevima|brojkom|brojkama|iznosom|iznosima|datumom|godinom|oznakom|oznakama|tekstom|znakom|zarezom|kraticom|slovom|rečenicom|rečenicama|izrazom|izrazima)"
OPS = [
    ("replace", re.compile(r"^" + WORD + r":?\s*" + Q + r"\s*(?:,\s*)?zamjenjuj[eu]\s+se\s+" + WORDS_TO + r":?\s*" + Q + r"$", re.I)),
    ("replace_rev", re.compile(r"^umjesto\s+" + WORD + r":?\s*" + Q + r"\s*(?:stavlja|stavljaju|dodaje|dodaju|upisuje|upisuju)\s+se\s+" + WORD + r":?\s*" + Q + r"$", re.I)),
    ("ins_after_comma", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*(?:se\s+)?stavlja\s+se\s+zarez\s+i\s+dodaj[eu](?:\s+se)?\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("ins_after_dotcomma", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*umjesto\s+točke\s+stavlja\s+se\s+zarez\s+i\s+dodaj[eu](?:\s+se)?\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("ins_after_comma", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*,?\s*(?:se\s+)?(?:stavlja|dodaje)\s+se\s+zarez\s+i\s+(?:dodaj[eu](?:\s+se)?\s+)?" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("label_ins", re.compile(r"^ispred\s+" + WORD + r":?\s*" + Q + r"\s*(?:stavlja|dodaje)\s+se\s+oznaka\s+stavka(?:\s+koja\s+glasi)?:?\s*" + Q + r"$", re.I)),
    ("insert_after", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*dodaj[eu]\s+se\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("ins_after_punct", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*(?:dodaje|stavlja)\s+se\s+(točka|zarez|točka sa zarezom|dvotočje)$", re.I)),
    ("insert_before", re.compile(r"^ispred\s+" + WORD + r":?\s*" + Q + r"\s*dodaj[eu]\s+se\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("delete_multi", re.compile(r"^(?:" + WORD + r":?\s*" + Q + r"\s*(?:,|i)\s*)+" + WORD + r":?\s*" + Q + r"\s*,?\s*briš[eu]\s+se$", re.I)),
    ("delete", re.compile(r"^" + WORD + r":?\s*" + Q + r"\s*,?\s*briš[eu]\s+se$", re.I)),
    ("delete", re.compile(r"^briš[eu]\s+se\s+" + WORD + r":?\s*" + Q + r"$", re.I)),
    ("del_after_comma_words", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*(?:briš[eu]\s+se\s+)?(zarez|točka|točka sa zarezom)\s+i\s+" + WORD + r":?\s*" + Q + r"(?:\s*briš[eu]\s+se)?$", re.I)),
    ("del_after_words", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*briš[eu]\s+se\s+" + WORD + r":?\s*" + Q + r"$", re.I)),
    ("del_after_words2", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*" + WORD + r":?\s*" + Q + r"\s*briš[eu]\s+se$", re.I)),
    ("del_after_punct", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*briš[eu]\s+se\s+(zarez|točka|točka sa zarezom)$", re.I)),
    ("word_del_then_punct", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*(?:briše\s+se\s+)?" + WORD + r":?\s*" + Q + r"\s*(?:briše\s+se\s*,?\s*)?(?:i\s+)?stavlja\s+(?:se\s+)?(točka|zarez|točka sa zarezom)$", re.I)),
    # 'iza riječi: »s braniteljem« briše se točka, stavlja zarez i dodaju riječi: »koji …«' (NN 80/22 čl. 15)
    ("dot_comma_add", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*briše\s+se\s+točka\s*,?\s*(?:i\s+)?stavlja\s+(?:se\s+)?zarez\s+(?:i|te)\s+(?:se\s+)?dodaj[eu](?:\s+se)?\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    # 'iza riječi: »zaštitu« stavlja se zarez i briše riječ: »i«'
    ("comma_del_word", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*stavlja\s+se\s+zarez\s+i\s+briš[eu]\s+(?:se\s+)?" + WORD + r":?\s*" + Q + r"$", re.I)),
    # 'iza riječi: »vode« briše se točka i stavlja se zarez'
    ("after_dot_to", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*briše\s+se\s+točka\s+i\s+stavlja\s+se\s+(zarez|točka\s+sa\s+zarezom)$", re.I)),
    ("dot_then_add", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*briše\s+se\s+(točka|zarez)\s*(?:i\s+)?(?:stavlja se zarez\s+i\s+)?(?:se\s+)?dodaj[eu](?:\s+se)?\s+" + WORD + r"(?:\s+koje?\s+glas[ie])?:?\s*" + Q + r"$", re.I)),
    ("end_add", re.compile(r"^(?:na\s+kraju\s*(?:rečenice|stavka|točke|teksta|podstavka|podtočke|članka)?|iza\s+točke)\s*,?\s*(briše se točka\s+(?:i|te)\s+|umjesto točke stavlja se zarez\s+(?:i|te)\s+|umjesto točke stavlja se točka sa zarezom\s+(?:i|te)\s+)?(?:se\s+)?dodaj[eu](?:\s+se)?\s+(?:nova\s+)?(?:rečenica|rečenice|riječi|riječ|tekst)(?:\s+koj[aie]\s+glas[ie])?:?\s*(?:" + Q + r")?$", re.I)),
    ("sentence", re.compile(r"^(prva|druga|treća|četvrta|peta|šesta|zadnja|posljednja)\s+rečenica\s+(mijenja se i glasi|briše se)\s*:?\s*(?:" + Q + r")?$", re.I)),
    ("sentence_ins", re.compile(r"^(iza|ispred)\s+(prve|druge|treće|četvrte|pete|šeste|zadnje|posljednje)\s+rečenice\s+dodaje\s+se\s+(?:nova\s+)?(?:\w+\s+)?rečenica\s+koja\s+glasi\s*:?\s*(?:" + Q + r")?$", re.I)),
    ("label_del", re.compile(r"^oznaka\s+stavka\s+(\d+)\.\s+briše\s+se$", re.I)),
    ("after_dot_to", re.compile(r"^iza\s+" + WORD + r":?\s*" + Q + r"\s*umjesto\s+točke\s+stavlja\s+se\s+(zarez|točka\s+sa\s+zarezom)$", re.I)),
    ("end_dot_to", re.compile(r"^na\s+kraju\s*(?:rečenice|stavka|točke|teksta|podstavka|podtočke)?\s*,?\s*točka\s+se\s+zamjenjuje\s+(zarezom|točkom\s+sa\s+zarezom)(?:\s+i\s+(?:se\s+)?dodaj[eu](?:\s+se)?\s+" + WORD + r":?\s*" + Q + r")?$", re.I)),
    ("label_ins", re.compile(r"^ispred\s+" + WORD + r":?\s*" + Q + r"\s*stavlja\s+se\s+oznaka\s+stavka\s+koja\s+glasi:?\s*" + Q + r"$", re.I)),
    ("label_rm", re.compile(r"^ispred\s+" + WORD + r":?\s*" + Q + r"\s*briše\s+se\s+oznaka\s+stavka\s+koja\s+glasi:?\s*" + Q + r"$", re.I)),
    ("end_del_punct", re.compile(r"^na\s+kraju\s*(?:rečenice|stavka|točke|teksta|podstavka|podtočke)?\s*briše\s+se\s+(točka|zarez|točka sa zarezom)$", re.I)),
]

STRUCT_UNIT = r"(članak|članci|stavak|stavci|točka|točke|podtočka|podtočke|podstavak|podstavci|alineja|alineje)"
NUMLIST = r"((?:od\s+)?(?:(?:" + NUM + r"|[a-zčćđšž]\))\.?,?\s*(?:i\s+|do\s+|[–—-]\s*)?)+)"


PHRASE_DECL = {
    # case forms of replacement phrases used by global amendments
    "privremena nesposobnost za rad": {"N": "privremena nesposobnost za rad", "G": "privremene nesposobnosti za rad",
                                       "L": "privremenoj nesposobnosti za rad", "A": "privremenu nesposobnost za rad",
                                       "I": "privremenom nesposobnošću za rad"},
}
JE_CASE = {"e": "N", "a": "G", "u": "L", "em": "I", "ima": "L"}


def decline_phrase(phrase: str, ending: str) -> str:
    forms = PHRASE_DECL.get(phrase.lower())
    if not forms:
        return phrase
    return forms.get(JE_CASE.get(ending, "N"), phrase)


def parse_numlist(s: str) -> list[str]:
    s = s.strip()
    m = re.match(r"(?:od\s+)?(\d+)\.?([a-z])\.?\s*(?:do|–|-|—)\s*(\d+)\.?([a-z])", s)
    if m and m.group(1) == m.group(3):
        return [m.group(1) + chr(c) for c in range(ord(m.group(2)), ord(m.group(4)) + 1)]
    if re.search(r"\d+\.\d+", s):
        return [nnum(x) for x in re.findall(r"\d+(?:\.\d+)+|" + NUM, s)]
    m = re.match(r"(?:od\s+)?(\d+)\.?\s*(?:do|–|-|—)\s*(\d+)\.?", s)
    if m:
        return [str(x) for x in range(int(m.group(1)), int(m.group(2)) + 1)]
    letters = re.findall(r"(?<![\w])([a-zčćđšž])\)", s)
    if letters:
        return letters
    return [nnum(x) for x in re.findall(NUM, s)]


UNIT_KIND = {"članak": "art", "članci": "art", "stavak": "st", "stavci": "st", "točka": "to",
             "točke": "to", "podtočka": "pt", "podtočke": "pt", "podstavak": "ps",
             "podstavci": "ps", "alineja": "al", "alineje": "al"}
GEN_KIND = {"članka": "art", "stavka": "st", "točke": "to", "podtočke": "pt", "podstavka": "ps", "alineje": "al"}


# ---------------------------------------------------------------- repairs

REPAIRS = json.loads((Path(__file__).resolve().parent / "repairs.json").read_text(encoding="utf-8"))


def apply_repair(eli: str, art: str, item: dict) -> tuple[dict, dict | None]:
    """Evident-intent corrections of verified drafting faults (ingest/repairs.json).
    The instruction is applied as repaired and the fault stays on record."""
    for r in REPAIRS:
        if r["eli"] == eli and r["art"] == art and r["match"] in item["text"]:
            new = dict(item)
            if "replace" in r:
                new["text"] = item["text"].replace(r["replace"][0], r["replace"][1])
            if "payload_prefix" in r and item["payload"]:
                k, t = item["payload"][0]
                t2 = re.sub(r"^([»„]\s*)", r"\1" + r["payload_prefix"], t)
                new["payload"] = [(k, t2)] + list(item["payload"][1:])
            return new, {"fault": r["fault"], "kind": r["kind"]}
    return item, None


# ---------------------------------------------------------------- engine

class Consolidator:
    def __init__(self, act: Act):
        self.act = act

    @staticmethod
    def payload_lines(payload: list[tuple[str, str]]) -> list[tuple[str, str]]:
        items = list(payload)
        if not items:
            return []
        k0, t0 = items[0]
        items[0] = (k0, re.sub(r"^[»„]\s*", "", t0))
        k1, t1 = items[-1]
        items[-1] = (k1, re.sub(r"[«“]\.?\s*$", "", t1).rstrip())
        return [(k, t) for k, t in items if t]

    @staticmethod
    def _mk(k: str, t: str, key: str) -> Line:
        return Line(t if k != "table" else "[TABLE]\n" + t, key)

    def payload_articles(self, payload, key) -> list[Article]:
        arts: list[Article] = []
        heading = ""
        for k, t in self.payload_lines(payload):
            m = re.match(r"^Članak\s+(" + NUM + r")\.?$", t)
            if m:
                arts.append(Article(nnum(m.group(1)), heading, [], new=key))
                heading = ""
            elif not arts or (k in ("heading", "title") and arts[-1].lines):
                heading = t
            elif arts:
                arts[-1].lines.append(self._mk(k, t, key))
        return arts

    def apply(self, amend: dict, eff: str) -> list[dict]:
        results = []
        for art in amend["articles"]:
            ctx: dict = {"art": None, "st": None}
            # remember every unit's label as it stood before this amending article
            for A in self.act.articles:
                for L in A.lines:
                    pre = {}
                    for rx in (ST_RE, TO_RE):
                        m = rx.match(L.t)
                        if m:
                            pre[rx.pattern] = m.group(1)
                    L.pre = pre  # type: ignore[attr-defined]
            for n, item in enumerate(x for it in art["items"] for x in self.expand(it)):
                # lines inserted by any instruction of the same amending article
                # are "new" for the article's later "dosadašnji ..." references
                key = f"{amend['eli']}#{art['num']}"
                orig = item["text"]
                item, repair = apply_repair(amend["eli"], art["num"], item)
                try:
                    res = self.apply_one(item, key, ctx)
                    if res["status"] not in ("own", "amending-act") and not item.get("amending_act"):
                        self.implicit_renumber(ACT_PREFIX.sub("", item["text"]), key, ctx, token=f"{key}.{n}")
                except Exception as e:  # never let one instruction kill the build
                    res = {"status": "failed", "why": f"exception: {e!r}"}
                if repair:
                    res["repair"] = repair
                    if res["status"] in ("applied", "widened"):
                        res["status"] = "repaired"
                res.update({"amend": amend["eli"], "amend_art": art["num"], "eff": eff,
                            "text": orig[:600]})
                results.append(res)
        self.act.log.extend(results)
        return results

    @staticmethod
    def expand(item: dict) -> list[dict]:
        text = ACT_PREFIX.sub("", item["text"].strip())
        text0 = text
        text = re.sub(r"\b(koj[aeiu]\w*)\s+(?:je|su)\s+posta(?:o|la|li|le|lo)\b", r"\1 postaje", text)
        # 'Iza članka 125. dodaju naslovi … i članci 125.a i 125.b koji glase:' (reflexive 'se' left out)
        text = re.sub(r"^(Iza\s+\S+\s+\S+\s+)(dodaj[eu])\s+(?!se\b)(?=naslov|član|stav|toč|podtoč|podstav)", r"\1\2 se ", text)
        if re.match(r"^(?:Iznad|Ispred|Iza)\s+(?:naslova\s+)?(?:iznad\s+)?član\w*\s+" + NUM + r"\.?.{0,60}?\b(?:glav\w*|poglavlj\w*|odjelj\w*|dio|dijel\w*|GLAV\w*|POGLAVLJ\w*|ODJELJ\w*|DIO|DIJEL\w*)\b", text) \
                or re.match(r"^(?:U\s+)?(?:naslovu|nazivu|Naslov|Naziv)\s+(?:glave|poglavlja|odjeljka|dijela|Glave|Poglavlja|Odjeljka|Dijela|GLAVE|POGLAVLJA|ODJELJKA|DIJELA)\b", text):
            if not re.search(r"\bčlan(?:ak|ci|ke|aka)\s+(?:od\s+)?\d", text[12:]):  # inserting articles too: not ignorable
                return [dict(item, text=text, ignore="part/chapter heading (not modelled)")]
        m = re.match(r"^Naslov(?:i)?\s+(?:iznad|ispred)\s+član(?:ka|aka)\s+(?:" + NUM + r"\.?\s+)?(?:i|te)\s+(članak|članci)\s+(.+?)\s+(briš[eu]\s+se|mijenja(?:ju)?\s+se\s+i\s+glas[ie])(.*)$", text, re.S)
        if m:
            unit = m.group(1)[0].upper() + m.group(1)[1:]
            if m.group(3).startswith("briš"):
                verb = "briše se" if unit == "Članak" else "brišu se"
                return [dict(item, text=f"{unit} {m.group(2)} {verb}.")]
            return [dict(item, text=f"{unit} {m.group(2)} i naslov iznad njega mijenjaju se i glase{m.group(4)}")]
        m = re.match(r"^(?:Iznad|Ispred)\s+članka\s+(" + NUM + r")\.?\s+(?:se\s+)?dodaje\s+(?:se\s+)?(?:novi\s+)?naslov(?:\s+koji\s+glasi)?\s*:?(.*)$", text, re.S)
        if m:
            return [dict(item, text=f"Naslov iznad članka {m.group(1)}. mijenja se i glasi:{m.group(2)}")]
        m = re.match(r"^Dosadašnj\w+\s+(stav\w+|točk\w+|podstav\w+|alinej\w+)\s+(.+?\s+briš[eu]\s+se\.?)$", text, re.S)
        if m:
            u = m.group(1)
            return [dict(item, text=u[0].upper() + u[1:] + " " + m.group(2))]
        m = re.match(r"^U\s+naslovu\s+(?:iznad|ispred)\s+članka\s+(" + NUM + r")\.?\s+i\s+(?:u\s+)?članku\s+(" + NUM + r")\.?\s*,?\s*(.*)$", text, re.S)
        if m and nnum(m.group(1)) == nnum(m.group(2)):
            n, rest = m.group(1), m.group(3)
            return [dict(item, text=f"U naslovu iznad članka {n}. {rest}"), dict(item, text=f"U članku {n}. {rest}")]
        m = re.match(r"^U\s+člank(?:u|ima)\s+((?:\d+\.?[a-z]?\.,?\s*(?:i\s+)?){2,})(?=riječ|broj|iza|ispred|na\s+kraju|iznos)(.*)$", text, re.S)
        if m:
            nums = re.findall(r"\d+(?:\.?[a-z](?![a-zčćđšž]))?", m.group(1))
            return [dict(item, text=f"U članku {k}. {m.group(2)}") for k in nums]
        if text != text0:  # 'koji je postao' -> 'koji postaje'
            return [dict(item, text=text)]
        return [item]

    # ------------------------------------------------------------ one instruction
    def apply_one(self, item: dict, key: str, ctx: dict) -> dict:
        if item.get("ignore"):
            return {"status": "ignored", "why": item["ignore"]}
        if item.get("amending_act"):  # amends an earlier amending act, not the law (patch_amending_acts)
            return dict(item["amending_act"])
        # a stray opening quote mark before the instruction ("»Članak 125. mijenja se i glasi:")
        text = re.sub(r"^[»„\"“]\s*(?=Članak\s+\d)", "", item["text"].strip())
        payload = item["payload"]
        if re.match(r"^(Ovaj|Ova|Ovim|Odredbe|Odredba)\s", text) or re.match(r"^\(\d+\)", text) or not re.search(
                r"(zamjenjuj|dodaj|briš|mijenja|glasi|glase|postaj|stavlja|umeć)", text):
            return {"status": "own"}
        t_noact = ACT_PREFIX.sub("", text)
        if t_noact != text and re.match(r"^u\s+cijelom\s+tekstu", t_noact, re.I):
            return self.global_replace(re.sub(r"^u\s+cijelom\s+tekstu\s*(?:ovoga\s+Zakona\s*)?,?\s*", "", t_noact, flags=re.I))
        if GLOBAL_PREFIX.match(text):
            return self.global_replace(GLOBAL_PREFIX.sub("", text))
        res = self.insert_after_part(t_noact, key, ctx, payload)
        if res is not None:
            return res
        loc, rest, dosad = parse_locator(text)
        head = next((v for k, v in loc if k == "head"), None)
        art = next((v for k, v in loc if k == "art"), None)
        if art:
            ctx["art"], ctx["st"] = art, None
        sub = [(k, v) for k, v in loc if k not in ("art", "head")]
        if any(k in ("st", "sts") for k, _ in sub):
            ctx["st"] = next(v for k, v in sub if k in ("st", "sts"))
        elif sub and ctx.get("st") and sub[0][0] in ("to", "tos", "pt", "uvod", "al", "ps", "pss") and not art:
            sub = [("st", ctx["st"])] + sub
        rest = rest.strip()
        if head:
            ai = self.act.art_index(head, key)
            if ai is None:
                return {"status": "failed", "why": f"article {head} not found (heading)"}
            A = self.act.articles[ai]
            hl = [Line(A.heading)]
            sts = []
            for part in split_ops(rest):
                op = self.parse_op(part, payload)
                if op is None:
                    sts.append(("unparsed", part[:150]))
                elif text_op([], 0, 0, op, heading=hl):
                    sts.append(("applied", ""))
                else:
                    sts.append(("failed", f"heading text not found: {op.get('old') or op.get('anchor')}"))
            A.heading = hl[0].t
            return self._summ(sts, [head, "heading"])
        ssub = sub
        if ctx.get("st") and not any(k in ("st", "sts") for k, _ in sub) and re.match(
                r"^(?:Iza|Ispred|Dosadašnj\w+)?\s*(?:točk|podtočk|alinej|podstav)", rest, re.I):
            ssub = [("st", ctx["st"].split(",")[0])] + sub
        res = self.structural(rest, ssub, key, ctx, payload, dosad)
        if res is not None:
            return res
        if not ctx.get("art"):
            return {"status": "unparsed", "why": "no article context"}
        ai = self.act.art_index(ctx["art"], key, dosad)
        if ai is None:
            return {"status": "failed", "why": f"article {ctx['art']} not found"}
        A = self.act.articles[ai]
        ranges = self.ranges_for(A, sub, key, dosad)
        if ranges is None:
            return {"status": "failed", "why": f"unit {sub} not found in čl. {A.num}"}
        statuses = []
        for part in split_ops(rest):
            psub, pranges, prest = sub, ranges, part
            if re.match(r"^u\s+(?:točki|stavku|podstavku|podtočki|alineji|uvodnoj|tablici)", part, re.I):
                l2, prest, _ = parse_locator("U" + part[1:])
                if l2:
                    psub = l2 if any(k in ("st", "sts") for k, _ in l2) else [x for x in sub if x[0] == "st"] + l2
                    pranges = self.ranges_for(A, psub, key, dosad)
                    if pranges is None:
                        statuses.append(("failed", f"unit {psub} not found in čl. {A.num}"))
                        continue
            op = self.parse_op(prest, payload)
            if op is None:
                sres = self._struct_part(prest, psub, key, ctx, payload, dosad)
                if sres is not None:
                    statuses.append((sres["status"], sres.get("why", "")))
                else:
                    statuses.append(("unparsed", prest[:150]))
                continue
            statuses.append(self.exec_op(A, pranges, op, key, psub))
        return self._summ(statuses, [ctx["art"]] + [f"{k}{v}" for k, v in sub])

    PART_WORD = {"glave": "GLAVA", "dijela": "DIO", "poglavlja": "POGLAVLJE", "odjeljka": "ODJELJAK"}

    def insert_after_part(self, text: str, key: str, ctx: dict, payload) -> dict | None:
        """'Iza glave IV. dodaju se glava IV.a s nazivom glave, poglavlja 1. do 4. … te članci 221.a do 221.p
        s naslovima iznad članaka koji glase:' (NN 151/22 čl. 56): the new articles go after the last article
        of glava IV; the new glava's own title becomes their chapter."""
        m = re.match(r"^Iza\s+(glave|dijela|poglavlja|odjeljka)\s+([IVXLC]+|\d+)\.?\s+dodaj[eu]\s+se\s+.*?\bčlan(?:ak|ci)\s+"
                     + NUM + r"\.?.*?\bglas[ie]\s*:?\s*$", text, re.S)
        if not m or not payload:
            return None
        word, num = self.PART_WORD[m.group(1)], m.group(2)
        # 'GLAVA IV. …' or just 'IX. KABOTAŽA'
        rx = re.compile(r"^\s*(?:" + word + r"\s+)?" + re.escape(num) + r"\.?(?![\w.])", re.I)
        last, field = None, "chapter"
        for fld in (("chapter", "part") if word in ("GLAVA", "POGLAVLJE", "ODJELJAK") else ("part", "chapter")):
            hits = [i for i, A in enumerate(self.act.articles) if rx.match(getattr(A, fld) or "")]
            if hits:
                last, field = hits[-1], fld
                break
        if last is None:
            return {"status": "failed", "why": f"{m.group(1)} {num} not found"}
        arts = self.payload_articles(payload, key)
        if not arts:
            return {"status": "failed", "why": "no articles in the payload"}
        ref = self.act.articles[last]
        lines = self.payload_lines(payload)
        new_part = " ".join(t for k, t in lines[:1] if k == "title"
                            and re.match(r"^\s*(?:" + word + r"\s+)?[IVXLC\d]+\.?\s*[a-z]?\b", t, re.I))
        for a in arts:
            a.part = ref.part
            a.chapter = re.sub(r"\s+", " ", new_part) if new_part and field == "chapter" else ref.chapter
            if new_part and field == "part":
                a.part = re.sub(r"\s+", " ", new_part)
        self.act.articles[last + 1:last + 1] = arts
        ctx["art"], ctx["st"] = arts[0].num, None
        return {"status": "applied", "loc": [a.num for a in arts]}

    def _struct_part(self, part, sub, key, ctx, payload, dosad):
        """A structural tail of a compound instruction ('..., a točka 4. briše se'):
        sibling units of the one the instruction is located in."""
        part = re.sub(r"^podtočk(\w*)\s+(?=\d+\.\d)", r"točk\1 ", part, flags=re.I)
        m = re.match(r"^(?:Dosadašnj\w+\s+)?" + STRUCT_UNIT, part, re.I)
        if not m:
            return None
        unit = UNIT_KIND[m.group(1).lower()]
        sib = []
        for k, v in sub:
            if k == unit or (unit == "to" and k == "tos"):
                break
            sib.append((k, v))
        return self.structural(part[0].upper() + part[1:], sib, key, ctx, payload, dosad)

    IMPLICIT = re.compile(r"(stavku|stavka|stavcima|točki|točke|točkama|članku|članka)\s+((?:\d+[a-z]?\.,?\s*(?:i\s+|do\s+)?)+),?\s*koj\w+\s+postaj\w+\s+\w+\s+((?:\d+[a-z]?\.,?\s*(?:i\s+|do\s+)?)+)", re.I)

    def implicit_renumber(self, text: str, key: str, ctx: dict, token: str = "") -> None:
        """'U dosadašnjem stavku 4., koji postaje stavak 3., ...' also renumbers."""
        outside = re.sub(Q, "»«", text)
        if re.search(r"mijenja(?:ju)?\s+se\s+i\s+glas", outside) or re.match(r"^\s*Dosadašnj", outside):
            return
        for unit_w, olds, news in self.IMPLICIT.findall(outside):
            unit = {"stavku": "st", "stavka": "st", "stavcima": "st", "točki": "to", "točke": "to",
                    "točkama": "to", "članku": "art", "članka": "art"}[unit_w.lower()]
            o, n = parse_numlist(olds), parse_numlist(news)
            if len(o) != len(n) or o == n:
                continue
            if unit == "art":
                for a, b in zip(o, n):
                    ai = self.act.art_index(a, key, dosad=True)
                    if ai is not None:
                        self.act.articles[ai].num = b
                continue
            ai, A = self._container(ctx, key)
            if A is None:
                continue
            rx = ST_RE if unit == "st" else TO_RE
            idx = []
            for a in o:
                c = [i for i, l in enumerate(A.lines) if rx.match(l.t)
                     and nnum((getattr(l, "pre", None) or {}).get(rx.pattern, rx.match(l.t).group(1))) == a
                     and l.new != key and getattr(l, "_ren", None) != token]
                if c:
                    idx.append(c[-1] if len(c) > 1 else c[0])
                else:
                    idx.append(None)
            for i, b in zip(idx, n):
                if i is None:
                    continue
                L = A.lines[i]
                L.t = (re.sub(r"^\(\d+[a-z]?\)", f"({b})", L.t) if unit == "st"
                       else re.sub(r"^\d+[a-z]?\.", f"{b}.", L.t))
                L._ren = token  # type: ignore[attr-defined]
            if unit == "st" and ctx.get("st") in o:
                ctx["st"] = n[o.index(ctx["st"])]

    @staticmethod
    def _summ(statuses, loc):
        order = ["unparsed", "failed", "widened", "applied"]
        worst = min((s for s, _ in statuses), key=order.index) if statuses else "unparsed"
        return {"status": worst, "why": "; ".join(w for s, w in statuses if w), "loc": loc}

    def exec_op(self, A: Article, ranges, op: dict, key: str, sub) -> tuple[str, str]:
        kind = op["op"]
        if kind == "end_add":
            lo, hi = ranges[-1]
            last = hi - 1
            while last > lo and A.lines[last].t.startswith("[TABLE]"):
                last -= 1
            t = A.lines[last].t
            if op.get("drop_dot"):
                t = re.sub(r"\.\s*$", "", t)
            if op.get("drop_comma"):
                t = re.sub(r"[,;]\s*$", "", t)
            if op.get("comma"):
                t = re.sub(r"\.\s*$", op["comma"], t)
            if op.get("new"):
                t = t + ("" if re.match(r"^[,.;:]", op["new"]) else " ") + op["new"]
            A.lines[last].t = _tidy(t)
            for j, l in enumerate(op.get("append_lines") or []):
                A.lines.insert(hi + j, l if isinstance(l, Line) else Line(l, key))
            return ("applied", "")
        if kind == "label_del":
            r = find_unit(A.lines, [("st", op["n"])], key, False)
            if r is None:
                return ("failed", f"stavak {op['n']} not found in čl. {A.num}")
            A.lines[r[0]].t = ST_RE.sub("", A.lines[r[0]].t)
            return ("applied", "")
        if kind == "delete_multi":
            res = [self.exec_op(A, ranges, {"op": "delete", "old": w}, key, sub) for w in op["words"]]
            bad = [r for r in res if r[0] != "applied"]
            return bad[0] if bad else ("applied", "")
        ok = any([text_op(A.lines, lo, hi, op) for lo, hi in ranges])
        if ok:
            res = ("applied", "")
        elif text_op(A.lines, 0, len(A.lines), op):
            res = ("widened", f"target found outside {sub} in čl. {A.num}: {op.get('old') or op.get('anchor')}")
        else:
            res = ("failed", f"target not found in čl. {A.num} {sub}: {op.get('old') or op.get('anchor') or op.get('mode')}")
        if op.get("append_lines"):
            lo, hi = ranges[-1]
            for j, l in enumerate(op["append_lines"]):
                A.lines.insert(hi + j, l)
        return res

    def ranges_for(self, A: Article, sub, key, dosad):
        paths = [[]]
        for kind, num in sub:
            if kind in ("sts", "tos", "pss"):
                base = {"sts": "st", "tos": "to", "pss": "ps"}[kind]
                paths = [p + [(base, n)] for p in paths for n in num.split(",")]
            else:
                paths = [p + [(kind, num)] for p in paths]
        out = []
        for p in paths:
            r = find_unit(A.lines, p, key, dosad)
            if r is None:
                return None
            out.append(r)
        return out

    def parse_op(self, part: str, payload) -> dict | None:
        tail = [self._mk(k, t, "payload") for k, t in self.payload_lines(payload)] if payload else []
        for name, rx in OPS:
            m = rx.match(part)
            if not m:
                continue
            g = m.groups()
            if name in ("replace", "replace_rev"):
                return {"op": "replace", "old": g[0], "new": g[1]}
            if name == "insert_after":
                return {"op": "insert_after", "anchor": g[0], "new": g[1]}
            if name == "ins_after_comma":
                return {"op": "insert_after", "anchor": g[0], "new": ", " + g[1]}
            if name == "ins_after_dotcomma":
                return {"op": "insert_after", "anchor": g[0], "new": ", " + g[1], "drop_after": "."}
            if name == "ins_after_punct":
                p = {"točka": ".", "zarez": ",", "točka sa zarezom": ";", "dvotočje": ":"}[g[1].lower()]
                return {"op": "insert_after", "anchor": g[0], "new": p}
            if name == "insert_before":
                return {"op": "insert_before", "anchor": g[0], "new": g[1]}
            if name == "delete":
                return {"op": "delete", "old": g[0]}
            if name == "delete_multi":
                return {"op": "delete_multi", "words": re.findall(Q, part)}
            if name == "del_after_comma_words":
                p = {"zarez": ",", "točka": ".", "točka sa zarezom": ";"}[g[1].lower()]
                return {"op": "replace", "old": g[0] + p + " " + g[2], "new": g[0]}
            if name in ("del_after_words", "del_after_words2"):
                return {"op": "replace", "old": g[0] + " " + g[1], "new": g[0]}
            if name == "del_after_punct":
                p = {"zarez": ",", "točka": ".", "točka sa zarezom": ";"}[g[1].lower()]
                return {"op": "replace", "old": g[0] + p, "new": g[0]}
            if name == "word_del_then_punct":
                p = {"zarez": ",", "točka": ".", "točka sa zarezom": ";"}[g[2].lower()]
                return {"op": "replace", "old": g[0] + " " + g[1], "new": g[0] + p}
            if name == "dot_comma_add":
                return {"op": "insert_after", "anchor": g[0], "new": ", " + g[1].lstrip(", "), "drop_after": ".",
                        "append_lines": [Line(l.t, "payload") for l in tail]}
            if name == "comma_del_word":
                return {"op": "replace", "old": g[0] + " " + g[1], "new": g[0] + ","}
            if name == "dot_then_add":
                drop = "." if g[1].lower().startswith("točka") else ","
                return {"op": "insert_after", "anchor": g[0], "new": g[2], "drop_after": drop,
                        "append_lines": [Line(l.t, "payload") for l in tail]}
            if name == "end_add":
                mod = (g[0] or "").lower()
                new = g[1]
                lines = tail
                if new is None and tail and re.search(r"dodaj[eu](?:\s+se)?\s+(?:nova\s+)?(rečenic|riječ|tekst)", part):
                    new, lines = " ".join(l.t for l in tail), []
                return {"op": "end_add", "new": new or "", "drop_dot": "briše se točka" in mod,
                        "comma": ";" if "zarezom" in mod else ("," if "zarez" in mod else None),
                        "append_lines": lines}
            if name == "sentence":
                n = ORDINAL_WORD[g[0].lower()]
                mode = "delete" if "briše" in g[1].lower() else "replace"
                new = g[2] if g[2] is not None else " ".join(l.t for l in tail)
                return {"op": "sentence", "n": n, "mode": mode, "new": new}
            if name == "sentence_ins":
                n = ORDINAL_WORD[g[1].lower()]
                new = g[2] if g[2] is not None else " ".join(l.t for l in tail)
                return {"op": "sentence", "n": n, "mode": "after" if g[0].lower() == "iza" else "before", "new": new}
            if name == "label_del":
                return {"op": "label_del", "n": g[0]}
            if name == "after_dot_to":
                p = "," if g[1].lower() == "zarez" else ";"
                return {"op": "replace", "old": g[0] + ".", "new": g[0] + p}
            if name == "end_dot_to":
                return {"op": "end_add", "new": g[1] or "", "drop_dot": False,
                        "comma": "," if g[0].lower() == "zarezom" else ";", "append_lines": []}
            if name == "label_ins":
                return {"op": "insert_before", "anchor": g[0], "new": g[1]}
            if name == "label_rm":
                return {"op": "replace", "old": g[1] + " " + g[0], "new": g[0]}
            if name == "end_del_punct":
                return {"op": "end_add", "new": "", "drop_dot": g[0].lower() == "točka",
                        "drop_comma": g[0].lower() == "zarez", "append_lines": []}
        # "... briše se točka i dodaju (se) točke 10. i 11. koje glase:" etc.
        m = re.match(r"^(?:iza\s+riječi:?\s*" + Q + r"\s*)?(?:na kraju\s+\w+\s+)?(briše se točka|briše se zarez|umjesto točke stavlja se (?:zarez|točka sa zarezom))\s*(?:i\s+|te\s+)?(?:se\s+)?dodaj[eu](?:\s+se)?\s+(?:riječi:?\s*" + Q + r"\s*i\s+)?(?:nov[aei]\s+)?(točk[ae]|podtočk[ae]|podstav\w+|alinej\w+)", part, re.I)
        if m and payload:
            mod = m.group(2).lower()
            return {"op": "end_add", "new": m.group(3) or "", "drop_dot": "točka" in mod and "umjesto" not in mod,
                    "comma": ";" if "zarezom" in mod else ("," if "umjesto" in mod else None),
                    "append_lines": tail, "drop_comma": "zarez" in mod and "umjesto" not in mod}
        return None

    # ------------------------------------------------------------ global ("U cijelom tekstu")
    def global_replace(self, rest: str) -> dict:
        total, seen = 0, False
        for seg in split_ops(rest):
            inflect = "padež" in seg
            m = re.search(r"zamjenjuj[eu]\s+se", seg)
            if m:
                olds = re.findall(Q, seg[:m.start()])
                news = re.findall(Q, seg[m.end():])
                if olds and len(news) == 1 and len(olds) > 1:
                    news = news * len(olds)
                if not olds or len(olds) != len(news):
                    continue
                seen = True
                for o, n in zip(olds, news):
                    total += self._global_one(o, n, inflect)
            elif re.search(r"briš[eu]\s+se", seg):
                for o in re.findall(Q, seg):
                    seen = True
                    total += self._global_one(o, "", inflect)
        if seen:
            return {"status": "applied" if total else "failed",
                    "why": f"{total} replacements across act" if total else "no occurrence found", "loc": ["*"]}
        return self._global_replace_v1(rest)

    def _global_replace_v1(self, rest: str) -> dict:
        pairs = re.findall(r"(?:riječi|riječ|broj|iznos):?\s*" + Q + r"\s*(?:u\s+određenom\s+broju\s+i\s+padežu\s+)?zamjenjuj[eu]\s+se\s+\w+:?\s*" + Q, rest)
        dels = re.findall(r"(?:riječi|riječ):?\s*" + Q + r"\s*(?:u\s+određenom\s+broju\s+i\s+padežu\s+)?briš[eu]\s+se", rest)
        if not pairs and not dels:
            return {"status": "unparsed", "why": "global instruction not understood"}
        inflect = "padež" in rest
        total = 0
        for old, new in pairs:
            total += self._global_one(old, new, inflect)
        for old in dels:
            total += self._global_one(old, "", inflect)
        return {"status": "applied" if total else "failed",
                "why": f"{total} replacements across act" if total else "no occurrence found", "loc": ["*"]}

    def _global_one(self, old: str, new: str, inflect: bool) -> int:
        if inflect:
            return self._global_inflect(old, new)
        return self._global_plain(old, new, inflect)

    def _global_inflect(self, old: str, new: str) -> int:
        """Replace old phrase in any grammatical case; words shared with the new
        phrase keep the case found in the text."""
        if len(old.split()) == 1 and re.fullmatch("[" + LET + "]{4,}", old, re.I):
            return self._global_word(old, new)
        ow = old.split()
        nw = new.split() if new else []
        parts = []
        for w in ow:
            core = w.rstrip(",.;:")
            punct = w[len(core):]
            if len(core) > 4 and re.fullmatch(r"[" + LET + r"]+", core, re.I):
                stem = core[:-2] if len(core) > 6 else core[:-1]
                parts.append("(" + re.escape(stem) + r"[" + LET + r"]{0,4})" + re.escape(punct))
            else:
                parts.append("(" + re.escape(core) + ")" + re.escape(punct))
        rx = re.compile(r"(?<![" + LET + r"])" + r"\s+".join(parts) + r"(?![" + LET + r"])", re.I)
        old_cores = [w.rstrip(",.;:") for w in ow]

        def repl(m: re.Match) -> str:
            found = dict(zip(old_cores, m.groups()))
            out = []
            for w in nw:
                core = w.rstrip(",.;:")
                out.append(found.get(core, core) + w[len(core):])
            return " ".join(out)

        n = 0
        for A in self.act.articles:
            for L in A.lines:
                L.t, k = rx.subn(repl, L.t)
                if k:
                    L.t = _tidy(L.t)
                n += k
            A.heading, k = rx.subn(repl, A.heading)
            n += k
        return n

    def _global_word(self, old: str, new: str) -> int:
        """'šport' -> 'sport' in every form: the ending found in the text is kept
        ('športaša' -> 'sportaša'); a noun in -je replaced by a phrase takes the
        phrase's form for the case the ending shows ('bolovanju' ->
        'privremenoj nesposobnosti za rad')."""
        stem = old[:-1] if old[-1] in "aeiou" else old
        old_end = old[len(stem):]
        rx = re.compile(r"(?<![" + LET + r"])(" + re.escape(stem) + r")([" + LET + r"]{0,4})(?![" + LET + r"])", re.I)
        nw = new.split()

        def repl(m: re.Match) -> str:
            ending = m.group(2)
            if not new:
                return ""
            if len(nw) == 1:
                base = nw[0]
                nstem = base[:-len(old_end)] if old_end and base.endswith(old_end) else base
                out = nstem + ending if (old_end or ending) else base
            else:
                out = decline_phrase(new, ending)
            if m.group(1)[0].isupper():
                out = out[0].upper() + out[1:]
            return out

        n = 0
        for A in self.act.articles:
            for L in A.lines:
                L.t, k = rx.subn(repl, L.t)
                if k:
                    L.t = _tidy(L.t)
                n += k
            A.heading, k = rx.subn(repl, A.heading)
            n += k
        return n

    def _global_plain(self, old: str, new: str, inflect: bool) -> int:
        ow, nw = old.split(" "), new.split(" ") if new else []
        if inflect and ow and nw and ow[0] == nw[0] and len(ow[0]) > 3:
            stem = ow[0][:-1] if len(ow[0]) <= 5 else ow[0][:-2]
            rx = re.compile(r"\b" + re.escape(stem) + r"[" + LET + r"]{0,3}" + (r"\s+" + _tol(" ".join(ow[1:])) if len(ow) > 1 else ""))
            repl = lambda m: m.group(0).split()[0] + (" " + " ".join(nw[1:]) if len(nw) > 1 else "")  # noqa: E731
        elif inflect and ow and len(ow[0]) > 3:
            stem = ow[0][:-2] if len(ow[0]) > 5 else ow[0][:-1]
            rx = re.compile(r"\b" + re.escape(stem) + r"[" + LET + r"]{0,3}" + (r"\s+" + _tol(" ".join(ow[1:])) if len(ow) > 1 else ""))
            repl = lambda m: new  # noqa: E731
        else:
            rx = re.compile(_tol(old))
            repl = lambda m: new  # noqa: E731
        n = 0
        for A in self.act.articles:
            for L in A.lines:
                L.t, k = rx.subn(repl, L.t)
                if k:
                    L.t = _tidy(L.t)
                n += k
            A.heading, k = rx.subn(repl, A.heading)
            n += k
        return n

    # ------------------------------------------------------------ structural ops
    def structural(self, rest, sub, key, ctx, payload, dosad):
        r = re.sub(r"(?<=[«“\w:])\.\s*$", "", rest.strip())
        becomes = r"(?:,?\s*koj\w+\s+postaj\w+\s+\w+\s+[\d.,\s]*?(?:i\s+\d+\.)?\s*,?)?"
        m = re.match(r"^Dosadašnj\w+\s+" + STRUCT_UNIT + r"\s+" + NUMLIST + r",?\s*postaj[eu]\s+\w+\s+" + NUMLIST + r"\.?$", r, re.I)
        if m and not payload:
            return self.renumber(m, key, ctx, sub)
        m = re.match(r"^(?:Dosadašnj\w+\s+)?" + STRUCT_UNIT + r"\s+" + NUMLIST + becomes +
                     r"(?:\s*(?:i\s+naslov\s+iznad\s+njega|i\s+naslovi\s+iznad\s+njih),?)?\s*mijenja(?:ju)?\s+se\s+i\s+glas[ie]\s*:?\s*(?:" + Q + r")?\.?$", r, re.I)
        if m and (payload or m.group(3) is not None):
            return self.replace_unit(m.group(1).lower(), parse_numlist(m.group(2)), sub, key, ctx, payload,
                                     inline=m.group(3), with_heading="naslov" in r[:120].lower(),
                                     dosad="dosadašnj" in r[:20].lower() or dosad)
        m = re.match(r"^Naslov\s+(?:iznad|ispred)\s+članka\s+(" + NUM + r")\.?\s*mijenja\s+se\s+i\s+glasi\s*:?\s*(?:" + Q + r")?", r, re.I)
        if m:
            ai = self.act.art_index(m.group(1), key)
            if ai is None:
                return {"status": "failed", "why": f"article {m.group(1)} not found"}
            new = m.group(2) if m.group(2) is not None else " ".join(t for _, t in self.payload_lines(payload))
            self.act.articles[ai].heading = new
            return {"status": "applied", "loc": [m.group(1), "heading"]}
        m = re.match(r"^(?:Naslov|Naziv\s+(?:glave|poglavlja|odjeljka|dijela)\s+\S+)\s+(?:iznad|ispred)\s+članka\s+(" + NUM + r")\.?\s*(?:i|te)\s+članak\s+" + NUM + r"\.?\s*briš[eu]\s+se", r, re.I)
        if m:
            return self.delete_unit("članak", [nnum(m.group(1))], sub, key, ctx)
        m = re.match(r"^(?:Naslov|Naziv\s+(?:glave|poglavlja|odjeljka|dijela)\s+\S+)\s+(?:iznad|ispred)\s+članka\s+" + NUM + r"\.?\s*(?:i|te)\s+članci\s+" + NUMLIST + r"\s*briš[eu]\s+se", r, re.I)
        if m:
            return self.delete_unit("članci", parse_numlist(m.group(1)), sub, key, ctx)
        m = re.match(r"^(?:Na\s+kraju\s+članka\s+)?dodaj[eu]\s+se\s+(?:nov[iae]\s+)?(stav(?:ak|ci)|točk[ae])\s+([\d.\si]+?)\s*koj[iae]\s+glas[ie]\s*:?$", r, re.I)
        if m and payload:
            ai, A = self._container(ctx, key)
            if A is None:
                return {"status": "unparsed", "why": "no article context"}
            hi = len(A.lines)
            first = (re.findall(r"\d+", m.group(2)) or ["0"])[0]
            if m.group(1).lower().startswith("točk") and sub:
                rr = find_unit(A.lines, [x for x in sub if x[0] == "st"], key, False)
                if rr:
                    hi = rr[1]
                    # 'dodaju se nove točke 1. i 2.': new points go before the existing point 1
                    ex = find_unit(A.lines, [x for x in sub if x[0] == "st"] + [("to", first)], key, False)
                    if ex and "nov" in r.lower():
                        hi = ex[0]
            for j, (k, tt) in enumerate(self.payload_lines(payload)):
                A.lines.insert(hi + j, self._mk(k, tt, key))
            return {"status": "applied", "loc": [A.num, "+end"]}
        m = re.match(r"^Iza\s+(točke|podtočke|stavka)\s+(\d+(?:\.\d+)*[a-z]?)\.?\s*umjesto\s+točke\s+stavlja\s+se\s+(zarez|točka\s+sa\s+zarezom)\s+i\s+(?:se\s+)?dodaj[eu](?:\s+se)?\s+(.*?)koj[aie]\s+glas[ie]\s*:?$", r, re.I)
        if m and payload:
            ai, A = self._container(ctx, key)
            if A is None:
                return {"status": "unparsed", "why": "no article context"}
            unit = "st" if m.group(1).lower() == "stavka" else "to"
            path = ([x for x in sub if x[0] == "st"] if unit == "to" else []) + [(unit, m.group(2))]
            rr = find_unit(A.lines, path, key, False)
            if rr is None:
                return {"status": "failed", "why": f"{unit} {m.group(2)} not found in čl. {A.num}"}
            lo, hi = rr
            if unit == "to":  # a point's own sub-points (2.1., 2.2.) belong to it
                while hi < len(A.lines) and re.match(r"^" + re.escape(m.group(2)) + r"\.\d", A.lines[hi].t):
                    hi += 1
            t = A.lines[hi - 1].t
            p = "," if m.group(3).lower() == "zarez" else ";"
            t2 = re.sub(r"\.\s*$", p, t)
            A.lines[hi - 1].t = t2
            for j, (k, tt) in enumerate(self.payload_lines(payload)):
                A.lines.insert(hi + j, self._mk(k, tt, key))
            return {"status": "applied" if t2 != t else "failed", "why": "" if t2 != t else f"no '.' at end of {unit} {m.group(2)}",
                    "loc": [A.num, f"{unit}{m.group(2)}"]}
        m = re.match(r"^Naslov\s+(?:iznad|ispred)\s+članka\s+(" + NUM + r")\.?\s*briše\s+se", r, re.I)
        if m:
            ai = self.act.art_index(m.group(1), key)
            if ai is None:
                return {"status": "failed", "why": f"article {m.group(1)} not found"}
            self.act.articles[ai].heading = ""
            return {"status": "applied", "loc": [m.group(1), "heading"]}
        # Iza točke 4. briše se točka te se dodaju riječi: »i/ili« i točka 5. koja glasi:
        m = re.match(r"^Iza\s+(točke|podtočke|stavka|alineje)\s+(\d+|[a-z])[.)]?\s*briše\s+se\s+(zarez|točka)(?:\s+(?:te|i)\s+(?:se\s+)?dodaj[eu]\s+(?:riječi|riječ):?\s*" + Q + r")?(?:\s+i\s+(.*?)\s+koj[aie]\s+glas[ie]\s*:?)?$", r, re.I)
        if m:
            return self.point_tail(m, sub, key, ctx, payload)
        m = re.match(r"^Iza\s+(točke|podtočke|stavka|alineje)\s+(\d+|[a-z])[.)]?\s*briš[eu]\s+se\s+(?:riječi|riječ):?\s*" + Q + r"$", r, re.I)
        if m:
            ai, A = self._container(ctx, key)
            if A is None:
                return {"status": "unparsed", "why": "no article context"}
            unit = GEN_KIND[m.group(1).lower()]
            path = [x for x in sub if x[0] in ("st",)] + [(unit, m.group(2))]
            rr = find_unit(A.lines, path, key, False)
            if rr is None:
                return {"status": "failed", "why": f"{unit} {m.group(2)} not found in čl. {A.num}"}
            ok = text_op(A.lines, rr[0], rr[1], {"op": "delete", "old": m.group(3)})
            return {"status": "applied" if ok else "failed", "why": "" if ok else f"'{m.group(3)}' not in {unit} {m.group(2)}"}
        r = re.sub(r"^(Iza|Ispred)\s+podtočke\s+(?=\d+\.\d)", r"\1 točke ", r, flags=re.I)
        m = re.match(r"^(Iza|Ispred)\s+(?:dosadašnj\w+\s+)?(članka|stavka|točke|podtočke|podstavka|alineje)\s+(\d+(?:\.\d+)+|" + NUM + r"|[a-z]\))\.?,?" + becomes +
                     r"\s*(?:dodaj[eu]|umeć[eu])\s+se\s+(.*?)(?:koj[iae]\s+glas[ie])\s*:?\s*$", r, re.I)
        if m and payload:
            return self.insert_unit(m.group(1).lower(), m.group(2).lower(), m.group(3), m.group(4), sub, key, ctx, payload)
        m = re.match(r"^" + STRUCT_UNIT + r"\s+" + NUMLIST + r"(?:\s*i\s+naslov\s+iznad\s+njega)?\s*briš[eu]\s+se\.?$", r, re.I)
        if m:
            return self.delete_unit(m.group(1).lower(), parse_numlist(m.group(2)), sub, key, ctx)
        # 'U POGLAVLJU II. Odjeljak 5. »Porez na nekretnine« i članci od 30. do 40. brišu se.'
        m = re.match(r"^(?:U\s+)?(?:POGLAVLJU|DIJELU|GLAVI)\s+[IVXL\d]+\.?\s*(?:Odjeljak|odjeljak|Odjeljku)\s+[\d.]+\s*(?:" + Q + r")?\s*i\s+(članak|članci)\s+" + NUMLIST + r"\s*briš[eu]\s+se\.?$", r, re.I)
        if m:
            return self.delete_unit(m.group(2).lower(), parse_numlist(m.group(3)), sub, key, ctx)
        # 'iza točke 4. stavlja se točka' (end the point list at point 4)
        m = re.match(r"^iza\s+(točke|podtočke|alineje)\s+(\d+(?:\.\d+)*[a-z]?)\.?\s*stavlja\s+se\s+(točka|zarez|točka\s+sa\s+zarezom)$", r, re.I)
        if m:
            ai, A = self._container(ctx, key)
            if A is None:
                return {"status": "unparsed", "why": "no article context"}
            path = [x for x in sub if x[0] == "st"] + [("to", m.group(2))]
            rr = find_unit(A.lines, path, key, False)
            if rr is None:
                return {"status": "failed", "why": f"to {m.group(2)} not found in čl. {A.num}"}
            p = {"točka": ".", "zarez": ","}.get(m.group(3).lower(), ";")
            A.lines[rr[1] - 1].t = re.sub(r"[,;.]?\s*$", p, A.lines[rr[1] - 1].t)
            return {"status": "applied", "loc": [A.num, f"to{m.group(2)}"]}
        return None

    def _container(self, ctx, key, dosad=False):
        if not ctx.get("art"):
            return None, None
        ai = self.act.art_index(ctx["art"], key, dosad)
        if ai is None:
            return None, None
        return ai, self.act.articles[ai]

    def point_tail(self, m, sub, key, ctx, payload):
        ai, A = self._container(ctx, key)
        if A is None:
            return {"status": "unparsed", "why": "no article context"}
        unit = GEN_KIND[m.group(1).lower()]
        path = [x for x in sub if x[0] == "st"] + [(unit, m.group(2))] if unit != "st" else [(unit, m.group(2))]
        r = find_unit(A.lines, path, key, False)
        if r is None:
            return {"status": "failed", "why": f"{unit} {m.group(2)} not found in čl. {A.num}"}
        lo, hi = r
        last = hi - 1
        t = A.lines[last].t
        punct = "," if m.group(3).lower() == "zarez" else "."
        t2 = re.sub(re.escape(punct) + r"\s*$", "", t)
        status = "applied" if t2 != t else "failed"
        if m.group(4):
            t2 = t2 + " " + m.group(4)
        A.lines[last].t = _tidy(t2)
        if m.group(5) and payload:
            for j, (k, tt) in enumerate(self.payload_lines(payload)):
                A.lines.insert(hi + j, self._mk(k, tt, key))
        return {"status": status, "why": "" if status == "applied" else f"no '{punct}' at end of {unit} {m.group(2)}",
                "loc": [A.num, f"{unit}{m.group(2)}"]}

    def renumber(self, m, key, ctx, sub):
        unit = UNIT_KIND.get(m.group(1).lower().split()[0], "st")
        old, new = parse_numlist(m.group(2)), parse_numlist(m.group(3))
        if len(old) != len(new):
            return {"status": "unparsed", "why": "renumber list mismatch"}
        if unit == "art":
            for o, n in zip(old, new):
                ai = self.act.art_index(o, key, dosad=True)
                if ai is None:
                    return {"status": "failed", "why": f"article {o} not found"}
                self.act.articles[ai].num = n
            return {"status": "applied"}
        ai, A = self._container(ctx, key)
        if A is None:
            return {"status": "unparsed", "why": "no article context"}
        if unit in ("ps", "al") or (unit == "st" and not any(ST_RE.match(l.t) for l in A.lines)):
            return {"status": "applied", "why": "unnumbered units: renumbering is implicit", "loc": [A.num]}
        if unit == "to" and all(re.fullmatch(r"[a-zčćđšž]\)?", o) for o in old):
            unit, old, new = "pt", [o.rstrip(")") for o in old], [n.rstrip(")") for n in new]
        rx = {"st": ST_RE, "to": TO_RE, "pt": PT_RE}.get(unit)
        if rx is None:
            return {"status": "unparsed", "why": "renumber of " + unit}
        scope = (0, len(A.lines))
        if unit == "to" and ctx.get("st"):
            rr = find_unit(A.lines, [("st", ctx["st"].split(",")[0])], key, True)
            if rr:
                scope = rr
        targets = []
        for o in old:
            cands = [i for i in range(*scope) if rx.match(A.lines[i].t)
                     and nnum((getattr(A.lines[i], "pre", None) or {}).get(rx.pattern, rx.match(A.lines[i].t).group(1))) == o
                     and A.lines[i].new != key]
            if not cands:
                return {"status": "failed", "why": f"{unit} {o} not found in čl. {A.num}"}
            # the old unit is the one that was not inserted by this amending article
            targets.append(cands[-1] if len(cands) > 1 else cands[0])
        for i, n in zip(targets, new):
            l = A.lines[i]
            if unit == "st":
                l.t = re.sub(r"^\(\d+[a-z]?\)", f"({n})", l.t)
            elif unit == "to":
                l.t = re.sub(r"^\d+[a-z]?([.)])", lambda mm: f"{n}{mm.group(1)}", l.t)
            else:
                l.t = re.sub(r"^[a-zčćđšž]\)", f"{n})", l.t)
            l.new = key
        return {"status": "applied", "loc": [A.num]}

    def replace_unit(self, unit_word, nums, sub, key, ctx, payload, inline=None, with_heading=False, dosad=False):
        unit = UNIT_KIND.get(unit_word.split()[0], "art")
        if unit == "art":
            new_arts = self.payload_articles(payload, key)
            if not new_arts:
                pl = self.payload_lines(payload)
                heading = ""
                if with_heading and pl and not ST_RE.match(pl[0][1]):
                    heading = pl.pop(0)[1]
                new_arts = [Article(nums[0], heading, [self._mk(k, t, key) for k, t in pl], new=key)]
            for n, na in zip(nums, new_arts):
                ai = self.act.art_index(n, key, dosad=True)
                if ai is None:
                    return {"status": "failed", "why": f"article {n} not found"}
                old = self.act.articles[ai]
                na.num, na.part, na.chapter = n, old.part, old.chapter
                if not with_heading:
                    na.heading = old.heading
                self.act.articles[ai] = na
            ctx["art"], ctx["st"] = nums[0], None
            return {"status": "applied", "loc": nums}
        ai, A = self._container(ctx, key, dosad)
        if A is None:
            return {"status": "failed" if ctx.get("art") else "unparsed", "why": "no article"}
        if inline is not None and not payload:
            new_lines = [Line(inline, key)]
        else:
            new_lines = [self._mk(k, t, key) for k, t in self.payload_lines(payload)]
        spans = []
        prefix = [x for x in sub if x[0] not in ("sts", "tos", "pss") and x[0] != unit]
        for n in nums:
            r = find_unit(A.lines, prefix + [(unit, n)], key, True)
            if r is None and unit == "st":
                r = find_unit(A.lines, [(unit, n)], key, True)
            if r is None:
                return {"status": "failed", "why": f"{unit} {n} not found in čl. {A.num}"}
            spans.append(r)
        lo, hi = min(s[0] for s in spans), max(s[1] for s in spans)
        A.lines[lo:hi] = new_lines
        if unit == "st":
            ctx["st"] = nums[0]
        return {"status": "applied", "loc": [A.num, f"{unit}{','.join(nums)}"]}

    def insert_unit(self, where, after_unit, after_num, what, sub, key, ctx, payload):
        if after_unit == "članka":
            arts = self.payload_articles(payload, key)
            if not arts:
                m = re.search(r"članak\s+(" + NUM + r")", what, re.I)
                pl = self.payload_lines(payload)
                heading = ""
                if pl and not ST_RE.match(pl[0][1]) and "naslov" in what.lower():
                    heading = pl.pop(0)[1]
                arts = [Article(nnum(m.group(1)) if m else "?", heading, [self._mk(k, t, key) for k, t in pl], new=key)]
            ai = self.act.art_index(after_num, key, dosad=True)
            if ai is None:
                return {"status": "failed", "why": f"article {after_num} not found"}
            ref = self.act.articles[ai]
            for a in arts:
                a.part, a.chapter = ref.part, ref.chapter
            pos = ai + 1 if where == "iza" else ai
            self.act.articles[pos:pos] = arts
            if arts:
                ctx["art"], ctx["st"] = arts[0].num, None
            return {"status": "applied", "loc": [a.num for a in arts]}
        ai, A = self._container(ctx, key)
        if A is None:
            return {"status": "unparsed", "why": "no article context"}
        unit = GEN_KIND[after_unit]
        num = after_num.rstrip(")").rstrip(".")
        path = [x for x in sub if x[0] not in ("sts", "tos", "pss") and x[0] != unit] + [(unit, num)]
        r = find_unit(A.lines, path, key, True)
        if r is None and unit == "st":
            r = find_unit(A.lines, [(unit, num)], key, True)
        if r is None:
            return {"status": "failed", "why": f"{unit} {num} not found in čl. {A.num}"}
        new_lines = [self._mk(k, t, key) for k, t in self.payload_lines(payload)]
        pos = r[1] if where == "iza" else r[0]
        A.lines[pos:pos] = new_lines
        return {"status": "applied", "loc": [A.num, f"+{unit}"]}

    def delete_unit(self, unit_word, nums, sub, key, ctx):
        unit = UNIT_KIND.get(unit_word.split()[0], "art")
        if unit == "art":
            for n in nums:
                ai = self.act.art_index(n, key, dosad=True)
                if ai is None:
                    return {"status": "failed", "why": f"article {n} not found"}
                a = self.act.articles[ai]
                a.lines, a.heading = [Line("Brisan.", key)], ""
            return {"status": "applied", "loc": nums}
        ai, A = self._container(ctx, key)
        if A is None:
            return {"status": "unparsed", "why": "no article context"}
        spans = []
        for n in nums:
            r = find_unit(A.lines, [x for x in sub if x[0] not in ("sts", "tos", "pss") and x[0] != unit] + [(unit, n)], key, True)
            if r is None:
                return {"status": "failed", "why": f"{unit} {n} not found in čl. {A.num}"}
            spans.append(r)
        for lo, hi in sorted(spans, reverse=True):
            del A.lines[lo:hi]
        return {"status": "applied", "loc": [A.num, f"-{unit}{','.join(nums)}"]}


# ---------------------------------------------------------------- entry into force

def _exception_articles(what: str) -> list[str]:
    """'članaka 1. do 6., članaka 8. do 20. i članka 22. ovoga Zakona' -> ['1',..,'6','8',..,'20','22'].
    Exceptions for parts of articles (stavci, točke) are not split out."""
    if not re.search(r"član", what) or re.search(r"\bstav|\btočk|Zakona\s+o\b", what):
        return []
    w = re.sub(r"ovoga\s+Zakona", "", what)
    out: list[str] = []
    for a, b in re.findall(r"(\d+)\.\s*do\s*(\d+)\.", w):
        out += [str(i) for i in range(int(a), int(b) + 1)]
    w = re.sub(r"(\d+)\.\s*do\s*(\d+)\.", "", w)
    out += [nnum(x) for x in re.findall(r"(?<![\d.])(\d+\.?[a-z]?)\.", w)]
    return out


def entry_into_force(amend: dict, published: str) -> dict:
    """Find the 'stupa na snagu' clause -> {'date', 'exceptions', 'raw', 'parsed'}."""
    pub = dt.date.fromisoformat(published)
    for art in reversed(amend["articles"]):
        for item in art["items"]:
            t = item["text"]
            if "na snagu" not in t:
                continue
            date = None
            main = re.split(r",?\s+(?:osim|izuzev)\s+", t, maxsplit=1)[0]  # the exceptions name their own dates
            m = re.search(r"stupa(?:ju)?\s+na\s+snagu\s+(\d{1,2})\.\s*(\w+)\s+(\d{4})", main)
            if m and m.group(2) in MONTHS:
                date = dt.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
            m2 = re.search(r"stupa(?:ju)?\s+na\s+snagu\s+(\w+)\s+dana\s+od\s+dana\s+(?:njegove\s+|njezine\s+)?objave", main)
            if date is None and m2 and m2.group(1) in ORD:
                date = pub + dt.timedelta(days=ORD[m2.group(1)])
            if date is None and re.search(r"stupa(?:ju)?\s+na\s+snagu\s+(?:danom|na dan)\s+objave", main):
                date = pub
            exc = []
            tail = r"\s+(.*?)\s+koj\w+\s+stupa\w*\s+na\s+snagu\s+(\d{1,2})\.\s*(\w+)\s+(\d{4})"
            pos = 0
            while True:
                em = re.compile(r"(?:osim|izuzev|te)" + tail).search(t, pos)
                if not em:
                    break
                while em:
                    if em.group(3) in MONTHS:
                        arts = _exception_articles(em.group(1))
                        exc.append({"what": em.group(1)[:200], "articles": arts,
                                    "date": dt.date(int(em.group(4)), MONTHS[em.group(3)], int(em.group(2))).isoformat()})
                    pos = em.end()
                    # '..., osim članka 55. … koji stupa na snagu 1. srpnja 2023. i članka 56. … koji stupa
                    # na snagu 1. siječnja 2024.' (NN 151/22): the next exception follows with 'i' / ','
                    em = re.compile(r"\.?\s*(?:,\s*)?(?:i|te|a|kao\s+i)" + tail).match(t, pos)
            return {"date": (date or pub).isoformat(), "exceptions": exc, "raw": t[:600], "parsed": date is not None}
    return {"date": published, "exceptions": [], "raw": "", "parsed": False}


# ---------------------------------------------------------------- amendments of amending acts

# 'U Zakonu o izmjenama i dopunama Zakona o kaznenom postupku (»Narodne novine«, br. 80/22.) u članku 49. …'
AMENDING_REF = re.compile(
    r"^U\s+(?:Zakonu|Uredbi)\s+o\s+(?:izmjeni|izmjenama|dopuni|dopunama)(?:\s+i\s+(?:izmjeni|izmjenama|dopuni|dopunama))?"
    r"\s+.{0,300}?\(\s*»?\s*Narodne\s+novine\s*«?\s*,?\s*(?:br\.?|broj)?\s*([^)]*)\)\s*,?\s*", re.S)


def _own_article(art: dict) -> bool:
    """An article of an amending act that changes no text of the law (transitional, final, entry into force)."""
    for it in art["items"]:
        if AMENDING_REF.match(it["text"].strip()):
            return True  # it amends another amending act (a deferral): no text of the law either
        t = ACT_PREFIX.sub("", it["text"].strip())
        if not (re.match(r"^(Ovaj|Ova|Ovim|Odredbe|Odredba)\s", t) or re.match(r"^\(\d+\)", t) or not re.search(
                r"(zamjenjuj|dodaj|briš|mijenja|glasi|glase|postaj|stavlja|umeć)", t)):
            return False
    return True


def _patch_one(target: dict, art_num: str, text: str, payload, ctx: dict) -> tuple[str, str]:
    """Apply one instruction to an article of an amending act (its items' text). Returns (status, why)."""
    arts = target["articles"]
    m = re.match(r"^član(?:ak|ci)\s+" + NUMLIST + r"\s*briš[eu]\s+se\.?$", text, re.I)
    if m:
        nums = parse_numlist(m.group(1))
        before = len(arts)
        target["articles"] = [a for a in arts if a["num"] not in nums]
        return ("amending-act", "") if len(target["articles"]) < before else ("failed", f"article {nums} not in the amending act")
    m = re.match(r"^u\s+članku\s+(" + NUM + r")\.?\s*,?\s*(.*)$", text, re.I | re.S)
    if m:
        art_num, text = nnum(m.group(1)), m.group(2)
    A = next((a for a in arts if a["num"] == art_num), None) if art_num else None
    if A is None:
        return ("failed", f"article {art_num} not in the amending act")
    ctx["art"] = art_num
    m = re.match(r"^(?:u\s+)?stavk(?:u|a)\s+(\d+)\.\s*,?\s*(.*)$", text, re.I | re.S)
    st = None
    if m:
        st, text = m.group(1), m.group(2)
    items = A["items"]
    if st is not None:
        items = [it for it in items if it["text"].startswith(f"({st})")] or items
    m = re.match(r"^oznaka\s+stavka:?\s*»\s*\((\d+)\)\s*«\s*briše\s+se\.?$", text, re.I)
    if m:
        for it in items:
            if it["text"].startswith(f"({m.group(1)})"):
                it["text"] = it["text"][len(m.group(1)) + 2:].lstrip()
                return ("amending-act", "")
        return ("failed", f"stavak ({m.group(1)}) not in article {art_num} of the amending act")
    m = re.match(r"^stavak\s+(\d+)\.\s*briše\s+se\.?$", text, re.I)
    if m:
        keep = [it for it in A["items"] if not it["text"].startswith(f"({m.group(1)})")]
        if len(keep) == len(A["items"]):
            return ("failed", f"stavak ({m.group(1)}) not in article {art_num} of the amending act")
        A["items"] = keep
        return ("amending-act", "")
    m = re.match(r"^" + WORD + r":?\s*" + Q + r"\s*,?\s*zamjenjuj[eu]\s+se\s+" + WORDS_TO + r":?\s*" + Q + r"\.?$", text, re.I)
    if m:
        old, new = m.group(1), m.group(2)
        for it in items:
            if old in it["text"]:
                it["text"] = it["text"].replace(old, new)
                return ("amending-act", "")
            for j, (k, t) in enumerate(it["payload"] or []):
                if old in t:
                    it["payload"][j] = (k, t.replace(old, new))
                    return ("amending-act", "")
        return ("failed", f"'{old}' not in article {art_num} of the amending act")
    return ("failed", "instruction amending an amending act: form not modelled")


def patch_amending_acts(amendments: list[tuple[dict, dict]]) -> dict:
    """Apply instructions that amend an earlier amending act of the same law to that act, never to the law.

    Such an instruction names the amending act ('U Zakonu o izmjenama i dopunama … (»Narodne novine«, br. 80/22.)
    u članku 49. riječi: »1. listopada 2024.« zamjenjuju se riječima: »1. svibnja 2025.«', NN 36/24 čl. 29), so
    applying it to the law's article of the same number corrupts the text (Zakon o službi u OSRH čl. 87 and 88
    by NN 125/19 čl. 58-59). Newer acts are processed first, so a chain of deferrals (NN 72/25 -> 36/24 -> 80/22)
    ends in the last date. A change is made only while it can still matter: to an article that changes no text
    of the law (entry into force, transitional), and, for a replaced date, before that date passes; to an
    instruction article, only if the patch takes effect no later than that article.
    Returns {id(item): result row} for the patched instructions; the amendments are changed in place."""
    out: dict = {}
    order = sorted(range(len(amendments)), key=lambda i: amendments[i][1]["date_publication"], reverse=True)
    for i in order:
        am, md = amendments[i]
        pub = md["date_publication"]
        own_eif = entry_into_force(am, pub)["date"]
        for art in am["articles"]:
            target, ctx = None, {"art": None}
            for it in art["items"]:
                m = AMENDING_REF.match(it["text"].strip())
                if m:
                    refs = re.findall(r"(\d+)\s*/\s*(\d{2,4})", m.group(1))
                    cands = []
                    for no, yy in refs:
                        y = int(yy) if len(yy) == 4 else (2000 + int(yy) if int(yy) < 50 else 1900 + int(yy))
                        cands += [(a, d) for a, d in amendments if a["eli"].startswith(f"{y}/{int(no)}/")]
                    target = cands[-1] if cands else None
                    ctx = {"art": None}
                    if target is None:
                        out[id(it)] = {"status": "failed", "why": f"amends an amending act not merged into this law ({m.group(1).strip()})"}
                        continue
                    text = it["text"].strip()[m.end():]
                elif target is not None:
                    text = it["text"].strip()
                else:
                    continue
                tam, tmd = target
                text = re.sub(r"\s+", " ", text)
                mm = re.match(r"^u\s+članku\s+(" + NUM + r")", text, re.I) or re.match(r"^član(?:ak|ci)\s+(" + NUM + r")", text, re.I)
                anum = nnum(mm.group(1)) if mm else ctx.get("art")
                tart = next((a for a in tam["articles"] if a["num"] == anum), None)
                if tart is not None and not _own_article(tart):
                    teif = entry_into_force(tam, tmd["date_publication"])
                    t_eff = next((e["date"] for e in teif["exceptions"] if anum in e.get("articles", [])), teif["date"])
                    if own_eif > t_eff:
                        out[id(it)] = {"status": "failed", "why": f"amends {tam['eli']} čl. {anum} after it took effect ({t_eff}); not modelled"}
                        continue
                dates = re.findall(r"»\s*(\d{1,2})\.\s*(\w+)\s+(\d{4})\.?\s*«", text)
                if dates and dates[0][1] in MONTHS:
                    d, mo, y = dates[0]
                    if pub >= dt.date(int(y), MONTHS[mo], int(d)).isoformat():
                        out[id(it)] = {"status": "failed", "why": f"changes a date in {tam['eli']} after it passed; not modelled"}
                        continue
                status, why = _patch_one(tam, anum, text, it.get("payload"), ctx)
                out[id(it)] = {"status": status, "why": (why + "; " if why else "") + f"applied to {tam['eli']} čl. {anum}",
                               "loc": None}
    return out


def consolidate(base: dict, amendments: list[tuple[dict, dict]]):
    """Yield (effective_date, amend_eli, Act snapshot, results, eif) in date order."""
    act = Act.from_parsed(base)
    c = Consolidator(act)
    amendments = [(copy.deepcopy(am), md) for am, md in amendments]
    patched = patch_amending_acts(amendments)
    for am, _md in amendments:
        for art in am["articles"]:
            for it in art["items"]:
                if id(it) in patched:
                    it["amending_act"] = patched[id(it)]
    seq = []
    for am, md in amendments:
        eif = entry_into_force(am, md["date_publication"])
        # articles of the amending act that enter into force on their own date
        later: dict = {}
        for e in eif["exceptions"]:
            for a in e.get("articles", []):
                # one amending article named in two exceptions (parts of it on two dates): keep the earlier
                later[a] = min(later.get(a, e["date"]), e["date"])
        main_arts = [a for a in am["articles"] if a["num"] not in later]
        seq.append((eif["date"], md["date_publication"], dict(am, articles=main_arts), md, eif))
        for d in sorted(set(later.values())):
            part = [a for a in am["articles"] if later.get(a["num"]) == d]
            if part:
                seq.append((d, md["date_publication"], dict(am, articles=part), md, dict(eif, part_of=eif["date"])))
    seq.sort(key=lambda x: (x[0], x[1]))
    for eff, _pub, am, md, eif in seq:
        res = c.apply(am, eff)
        yield eff, am["eli"], copy.deepcopy(act), res, eif
