"""Text detectors for the hierarchy sweep. Each takes one act
({"articles": [...]} as parse.parse_act or our consolidated versions give it)
and yields candidate dicts. They run on laws and on bylaws alike.

  ref_content   "rok iz članka 9. stavka 3." where that unit holds no deadline
  near_dup      two stavci of one article (almost) word for word the same
  one_word      two paragraphs of one act that differ in one word that looks
                like a typo of the other (popis / potpis)
  dated_force   entry into force or application from a date before publication
  descr_ref     'zakon kojim se uređuje X' where no law in force is about X
                but a repealed one was
"""
from __future__ import annotations

import difflib
import re
from collections import defaultdict

from common import DATE_RE, MONTHS, labelled, unit_text

# ---------------------------------------------------------------- ref_content
NOUNS = {
    "rok": (r"rok(?:a|u|om|ovi|ova|ove|ovima)?", r"\brok|\bdan(?:a|e|om)?\b|mjesec|godin|\bsat|tjed|najkasnije|odmah|bez odgode|"
            r"\d{1,2}\.\s*(?:" + "|".join(MONTHS) + ")"),
    "iznos": (r"iznos(?:a|u|om|i|e)?", r"iznos|eur|kun|%|posto|\d"),
    "obrazac": (r"obra(?:zac|sca|scu|scem|sci|zaca)", r"obra(?:zac|sc)"),
    "potvrda": (r"potvrd(?:a|e|u|om|i|ama)", r"potvrd"),
    "registar": (r"regist(?:ar|ra|ru|rom|ri)", r"regist"),
    "upisnik": (r"upisni(?:k|ka|ku|kom)", r"upisni"),
    "evidencija": (r"evidencij(?:a|e|u|om|i)", r"evidencij"),
    "naknada": (r"naknad(?:a|e|u|om|i|ama)", r"naknad"),
    "pristojba": (r"pristojb(?:a|e|u|om|i)", r"pristojb"),
    "suglasnost": (r"suglasnost(?:i|ima)?", r"suglasn"),
    "dozvola": (r"dozvol(?:a|e|u|om|i)", r"dozvol"),
    "licencija": (r"licenc(?:a|e|u|ija|ije|iju|ijom)", r"licenc"),
    "odobrenje": (r"odobrenj(?:e|a|u|em)", r"odobr"),
    "ispit": (r"ispit(?:a|u|om|i)?", r"ispit"),
    "izvješće": (r"izvješ(?:će|ća|ću|ćem|ća)", r"izvješ|izvještaj"),
    "zahtjev": (r"zahtjev(?:a|u|om|i)?", r"zahtjev"),
    "prijava": (r"prijav(?:a|e|u|om|i)", r"prijav"),
    "program": (r"program(?:a|u|om|i)?", r"program"),
    "plan": (r"plan(?:a|u|om|ovi)?", r"\bplan"),
    "ugovor": (r"ugovor(?:a|u|om|i)?", r"ugovor"),
}
NOUN_RX = re.compile(r"\b(?P<noun>" + "|".join(f"(?P<{k}>{v[0]})" for k, v in
                                                 [(k.replace("ž", "z").replace("ć", "c").replace("š", "s"), v) for k, v in NOUNS.items()]) + r")\b"
                     r"(?P<gap>(?:\s+[\wčćđšž]+){0,3}?)\s+iz\s+članka\s+(?P<art>\d+\.?\s?[a-z]?)\.?"
                     r"(?:\s+stavka\s+(?P<st>\d+)\.)?(?:\s+točke\s+(?P<tk>\d+)\.)?(?P<after>.{0,40})", re.I)
GROUP2NOUN = {k.replace("ž", "z").replace("ć", "c").replace("š", "s"): k for k in NOUNS}
EXTERNAL = re.compile(r"^\s*(?:,\s*)?(?:Zakona|zakona|Uredbe|uredbe|Pravilnika|pravilnika|Direktive|Ustava|Odluke|Kaznenog|Općeg|"
                      r"Obiteljskog|Ovršnog|Prekršajnog|Carinskog|Pomorskog|Zakonika)\b")
LISTY = re.compile(r"^\s*(?:i|ili|do|,|te)\s+\d")


def _norm_art(a: str) -> str:
    return a.replace(".", "").replace(" ", "").lower()


def ref_content(act: dict):
    arts = {a["num"]: a for a in act.get("articles", [])}
    for a in act.get("articles", []):
        for st, tk, p in labelled(a.get("paras", [])):
            for m in NOUN_RX.finditer(p):
                after = m.group("after") or ""
                if EXTERNAL.match(after) or LISTY.match(after):
                    continue
                if m.group("st") is None and m.group("tk") is None:
                    continue  # whole-article references are too loose to judge
                noun = next(GROUP2NOUN[g] for g in GROUP2NOUN if m.group(g))
                target_art = arts.get(_norm_art(m.group("art")))
                if not target_art:
                    continue
                tgt = unit_text(target_art, m.group("st"), m.group("tk"))
                if tgt is None:
                    continue
                anchor = re.compile(NOUNS[noun][1], re.I)
                if anchor.search(tgt):
                    continue
                if m.group("gap") and anchor.search(m.group("gap")):
                    continue
                elsewhere = [s for s, _, q in labelled(target_art.get("paras", [])) if anchor.search(q)]
                tier = ("A" if elsewhere else "B") if not (m.group("gap") or "").strip() else "C"
                yield {"detector": "ref_content", "art": a["num"], "stavak": st, "tocka": tk,
                       "quote": m.group(0)[:160].strip(), "noun": noun,
                       "target": f"{target_art['num']}/{m.group('st') or ''}/{m.group('tk') or ''}",
                       "target_text": tgt[:300], "anchor_in_stavci": sorted(set(elsewhere)),
                       "tier": tier, "context": p[:400]}


# ---------------------------------------------------------------- near_dup
PENAL = re.compile(r"kaznit\s+će\s+se|prekršaj|novčanom\s+kaznom", re.I)


def near_dup(act: dict, min_len: int = 70, ratio: float = 0.9):
    for a in act.get("articles", []):
        if PENAL.search(" ".join(a.get("paras", []))[:3000]):
            continue
        ps = [(st, p) for st, _, p in labelled(a.get("paras", []))
              if len(p) >= min_len and not p.startswith("[TABLE]") and re.match(r"^\(\d+\)\s|^\d+\.\s", p)]
        hits = []
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                x, y = ps[i][1], ps[j][1]
                xs, ys = re.sub(r"^\(\d+\)\s*|^\d+\.\s*|^[–-]\s*", "", x), re.sub(r"^\(\d+\)\s*|^\d+\.\s*|^[–-]\s*", "", y)
                sm = difflib.SequenceMatcher(None, xs, ys, autojunk=False)
                if sm.real_quick_ratio() < ratio or sm.quick_ratio() < ratio:
                    continue
                r = sm.ratio()
                diffs = " ".join(xs[i1:i2] + " " + ys[j1:j2] for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")
                if r < 1 and re.search(r"\d", diffs):
                    continue  # same template, different numbers or references
                if r >= ratio and bool(re.match(r"^\(\d+\)", x)) == bool(re.match(r"^\(\d+\)", y)):
                    hits.append({"detector": "near_dup", "art": a["num"], "stavak": ps[i][0], "stavak2": ps[j][0],
                           "ratio": round(r, 3), "quote": x[:300], "quote2": y[:300], "diff": diffs[:200],
                           "tier": "A" if r == 1 else "B"})
        if len(hits) <= 3:  # more pairs = a structured list repeated on purpose
            yield from hits


# ---------------------------------------------------------------- one_word
TOK = re.compile(r"[\wčćđšžČĆĐŠŽ]+|[^\s\w]", re.U)


def _lev(a: str, b: str) -> int:
    if abs(len(a) - len(b)) > 2:
        return 9
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


DIAC = str.maketrans("čćđšž", "ccdsz")


def one_word(act: dict, freq: dict | None = None, min_tokens: int = 6):
    paras = []
    for a in act.get("articles", []):
        for st, _, p in labelled(a.get("paras", [])):
            if p.startswith("[TABLE]"):
                continue
            body = re.sub(r"^\(\d+\)\s*|^\d+\.\s*|^[–-]\s*", "", p)
            toks = TOK.findall(body.lower())
            if len(toks) >= min_tokens:
                paras.append((a["num"], st, p, toks))
    buckets = defaultdict(list)
    for idx, (_, _, _, t) in enumerate(paras):
        buckets[("p", len(t), tuple(t[:3]))].append(idx)
        buckets[("s", len(t), tuple(t[-3:]))].append(idx)
    seen = set()
    for ids in buckets.values():
        if len(ids) < 2 or len(ids) > 60:
            continue
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if (a, b) in seen:
                    continue
                seen.add((a, b))
                ta, tb = paras[a][3], paras[b][3]
                diff = [k for k in range(len(ta)) if ta[k] != tb[k]]
                if len(diff) != 1:
                    continue
                wa, wb = ta[diff[0]], tb[diff[0]]
                if not (wa.isalpha() and wb.isalpha()) or min(len(wa), len(wb)) < 4:
                    continue
                if _lev(wa, wb) > 2:
                    continue
                cp = len(__import__("os").path.commonprefix([wa, wb]))
                if cp >= min(len(wa), len(wb)) - 2:
                    continue  # an inflection ending, not a different word
                fa, fb = (freq or {}).get(wa, 0), (freq or {}).get(wb, 0)
                if wa.translate(DIAC) == wb.translate(DIAC):
                    tier = "C"  # lost diacritics (old web text)
                elif min(fa, fb) <= 2 and max(fa, fb) >= 10:
                    tier = "A"  # one form is rare in all laws, the other common
                else:
                    tier = "C"
                yield {"detector": "one_word", "art": paras[a][0], "stavak": paras[a][1],
                       "art2": paras[b][0], "stavak2": paras[b][1], "word": wa, "word2": wb, "freq": [fa, fb],
                       "quote": paras[a][2][:300], "quote2": paras[b][2][:300], "tier": tier}


# ---------------------------------------------------------------- dated_force
FORCE_RX = re.compile(r"(stupa(?:ju)?\s+na\s+snagu|primjenjuj?e?\s+se\s+od|primjenjivat\s+će\s+se\s+od|primjenjuju\s+se\s+od)"
                      r"[^.;]{0,120}?" + DATE_RE.pattern, re.I)


def dated_force(act: dict, published: str):
    """Dates of entry into force / application earlier than publication."""
    for a in act.get("articles", []):
        for st, _, p in labelled(a.get("paras", [])):
            for m in FORCE_RX.finditer(p):
                d = DATE_RE.search(m.group(0))
                if not d:
                    continue
                date = f"{int(d.group(3)):04d}-{MONTHS[d.group(2).lower()]:02d}-{int(d.group(1)):02d}"
                if date < published:
                    whole = bool(re.search(r"(ovaj|ova|ovo)\s+(zakon|pravilnik|uredba|naredba|odluka|naputak|pravila|statut|kodeks)"
                                           r"[^.;]{0,40}" + re.escape(m.group(1).split()[0]), p, re.I)) and not re.search(r"odredb", p[:m.start()][-80:], re.I)
                    yield {"detector": "dated_force", "art": a["num"], "stavak": st, "date": date,
                           "published": published, "whole_act": whole, "quote": p[:400],
                           "tier": "A" if whole else "B"}


# ---------------------------------------------------------------- descr_ref
DESCR_RX = re.compile(r"\b(?P<what>zakon\w*|propis\w*|posebn\w+\s+zakon\w*)\s+(?:koj\w+\s+)?(?:kojim|kojima)\s+se\s+(?:uređuj\w+|propisuj\w+)\s+"
                      r"(?P<x>(?:(?!\b(?:zakon|propis)\w*\s+kojim)[^,.;:()»«\n]){3,90})", re.I)
STOP = {"i", "u", "o", "na", "za", "od", "do", "s", "sa", "te", "ili", "se", "koji", "koja", "koje", "kojim", "njihov",
        "republici", "republike", "hrvatskoj", "hrvatske", "područje", "području", "pitanja", "pitanje", "sustav", "sustava",
        "način", "uvjeti", "uvjete", "ovoga", "ovog", "zakona", "zakonom", "posebnim", "propisom", "odnosno", "drugih", "druge", "drugi"}
CUT = re.compile(r"\s+(?:a|ako|osim|kao|kada|kad|dok|te|odnosno|ili|u\s+roku|u\s+skladu|na\s+odgovarajući|primjenjuj|propisan|"
                 r"i\s+odredb\w*|zakon\w*|propis\w*|uredb\w*|pravilnik\w*)\b.*$", re.I)


GENERIC = {"poslovanje", "poslovanja", "obavljanje", "obavljanja", "djelatnost", "djelatnosti", "provedba", "provedbe", "provedbu",
           "organizacija", "organizacije", "ustroj", "ustrojstvo", "postupak", "postupka", "postupku", "institucija", "institucije",
           "zaštita", "zaštite", "pravila", "pravo", "prava", "obveze", "mjere", "mjera", "određene", "određena", "vezana", "vezane"}


def stems(text: str) -> set[str]:
    return {w[:4] for w in re.findall(r"[a-zčćđšž]+", text.lower()) if len(w) > 3 and w not in STOP and w not in GENERIC}


def descr_ref(act: dict, titles_in_force: list[set[str]], titles_gone: list[tuple[set[str], str]]):
    for a in act.get("articles", []):
        for st, _, p in labelled(a.get("paras", [])):
            for m in DESCR_RX.finditer(p):
                x = CUT.sub("", m.group("x")).strip()
                xs = stems(x)
                if not xs:
                    continue

                def cover(ts: set[str]) -> float:
                    return len(xs & ts) / len(xs)
                best_live = max((cover(t) for t in titles_in_force), default=0)
                if best_live >= 0.75:
                    continue
                gone = sorted(((cover(t), title) for t, title in titles_gone if cover(t) >= max(0.75, best_live + 0.25)), reverse=True)[:3]
                yield {"detector": "descr_ref", "art": a["num"], "stavak": st, "subject": x,
                       "quote": m.group(0)[:200], "context": p[:400], "best_live_cover": round(best_live, 2),
                       "repealed_matches": [t for _, t in gone], "tier": "A" if gone else "C"}
