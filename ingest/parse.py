"""Parse an NN act's HTML into a flat list of typed paragraphs, then into a
tree of articles (članak) -> paragraphs (stavak) -> points (točka) ...

Output schema (JSON-serialisable):
  {"eli": "2016/115/2525", "title": "...", "preamble": [...],
   "articles": [{"num": "1", "heading": "...", "part": "...", "chapter": "...",
                 "paras": ["(1) ...", "1. ...", ...]}],
   "tables": n}
"""
from __future__ import annotations

import html as htmllib
import re

P_RE = re.compile(r"<(p|table)\b([^>]*)>(.*?)</\1>", re.S | re.I)
CLASS_RE = re.compile(r'class="([^"]*)"')
TAG_RE = re.compile(r"<[^>]+>")
BR_RE = re.compile(r"<br\s*/?>", re.I)
# "Član N." is the pre-1991 (SFRJ-era) form
ART_RE = re.compile(r"^Član(?:ak)?\s+(\d+\.?\s*(?:lj|nj|dž|[a-zšđčćž])?)\s*\.?\s*$", re.I)
# pročišćeni tekst: 'Članak 38. brisan', 'Članci 468a. do 487. prestali važiti'
GONE_RE = re.compile(r"^(?:(?:Pod)?[Gg]lava\s+[\w.]+\s+i\s+|Odjeljak\s+[\w.]+\s+i\s+)?[Čč]lan(?:ak|ci)\s+(?:od\s+)?(\d[\d.,a-zšđčćž\s]*?(?:\s+(?:do|i)\s+\d+\.?\s*[a-zšđčćž]{0,2}\.?)*)\s+"
                     r"(?:je\s+|su\s+)?(?:brisan[aoi]?|presta(?:o|la|lo|li|le)\s+(?:je\s+|su\s+)?važiti)\b", re.I)


def gone_list(s: str) -> list[str]:
    """'28. do 32.' / '489.a, 490. i 491.' / '468a. do 487.' -> article numbers."""
    out: list[str] = []
    toks = re.findall(r"(do)|(\d+)\.?((?:lj|nj|dž|[a-zšđčćž])(?![a-zšđčćž]))?", s)
    rng = False
    for d, n, l in toks:
        if d:
            rng = True
            continue
        if rng and out and not l:
            lo = int(re.match(r"\d+", out[-1]).group()) + 1
            out += [str(x) for x in range(lo, int(n) + 1)]
        else:
            out.append(n + (l or ""))
        rng = False
    return out


PARA_SEP = "\x01"


def clean(s: str) -> str:
    """Tags out; <br> -> newline; raw source newlines are hard wraps -> spaces,
    except blank lines, which separate paragraphs (marked with PARA_SEP)."""
    s = BR_RE.sub("\x02", s)
    s = TAG_RE.sub("", s)
    s = htmllib.unescape(s).replace("\xa0", " ").replace("\r", "").replace("\xad", "")  # soft hyphens
    s = re.sub(r"\n[ \t]*\n\s*", PARA_SEP, s)
    s = re.sub(r"\s*\n\s*", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = s.replace("\x02", "\n")
    s = "\n".join(x.strip() for x in s.split("\n"))
    return PARA_SEP.join(x.strip() for x in s.split(PARA_SEP)).strip(PARA_SEP + " ")


def norm_artnum(s: str) -> str:
    """'12.a' / '12. a' / '12a' -> '12a'."""
    s = s.strip().rstrip(".").replace(" ", "").replace(".", "")
    return s.lower()


def blocks(doc: str) -> list[tuple[str, str]]:
    """Return (kind, text) for each paragraph or table in the act body."""
    start = doc.find('class="sl-content"')
    body = doc[start:] if start >= 0 else doc
    end = body.find('id="footer"')
    if end > 0:
        body = body[:end]
    tables: list[str] = []

    def _tab(m: re.Match) -> str:
        rows = re.findall(r"<tr\b.*?</tr>", m.group(0), re.S | re.I)
        cells = [[clean(c).replace("\n", " ") for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", r, re.S | re.I)] for r in rows]
        tables.append("\n".join(" | ".join(c) for c in cells))
        return f"</p><p class=\"__table\">\x00T{len(tables) - 1}\x00</p><p>"

    body = re.sub(r"<table\b.*?</table>", _tab, body, flags=re.S | re.I)
    out = []
    # tolerant tokenizer: a block runs from a <p>/<hN> opening tag to its closing
    # tag or to the next block opening tag (pre-2013 NN HTML leaves <p> unclosed)
    opens = list(re.finditer(r"<(p|h[1-6])\b([^>]*)>", body, re.I))
    tokens = []
    for k, m in enumerate(opens):
        end = opens[k + 1].start() if k + 1 < len(opens) else len(body)
        seg = body[m.end():end]
        close = re.search(r"</(?:p|h[1-6])>", seg, re.I)
        if close:
            seg = seg[:close.start()]
        tag = m.group(1).lower()
        attrs = m.group(2)
        if tag.startswith("h") or re.search(r'align="center"', attrs, re.I):
            attrs = attrs + ' class="__center sred"'
        tokens.append((tag, attrs, seg))
    for tag, attrs, inner in tokens:
        tm = re.fullmatch(r"\s*\x00T(\d+)\x00\s*", inner)
        if tm:
            out.append(("table", tables[int(tm.group(1))]))
            continue
        cm = CLASS_RE.search(attrs)
        cls = cm.group(1) if cm else ""
        full = clean(inner)
        if not full:
            continue
        pieces = [x.strip() for x in full.split(PARA_SEP) if x.strip()]
        lines = [x.strip() for x in full.replace(PARA_SEP, "\n").split("\n") if x.strip()]
        if (len(lines) >= 3 and any(ART_RE.match(x) or re.match(r"^\(\d+\)\s", x) for x in lines)) or (
                len(lines) >= 2 and any(ART_RE.match(x) for x in lines)):  # 'Naslov<br>Članak 2.' in one <p>
            pieces = lines  # old-style HTML: <br> separates paragraphs
        if len(pieces) > 1:
            # old-style HTML: one <p> holding many paragraphs
            for txt in pieces:
                if ART_RE.match(txt):
                    out.append(("art", txt))
                elif (txt.isupper() and len(txt) < 200) or re.match(r"^[IVXL]+\.\s+[A-ZČĆĐŠŽ ,]+$", txt):
                    out.append(("title", txt))
                else:
                    out.append(("text", txt))
            continue
        txt = pieces[0]
        if ART_RE.match(txt) or ("Clanak" in cls and not re.search(
                r"\s(?:mijenja|mijenjaju|briše|brišu|dodaje|dodaju|glasi|glase|zamjenjuj\w+|postaje|postaju)\b", txt)):
            # an instruction set in the article-number style ('Članak 142. mijenja se i glasi:',
            # NN 70/17 čl. 47) is text, not a header
            kind = "art"
        elif "kurz" in cls:
            kind = "heading"
        elif "sred" in cls or "fett" in cls or "TB-NA" in cls:
            kind = "title"
        else:
            kind = "text"
        if kind == "text" and "\n" in txt:
            # old-style HTML: <br> separates paragraphs (stavci, dash items) in one <p>
            out.extend(("text", x.strip()) for x in txt.split("\n") if x.strip())
            continue
        out.append((kind, txt))
    return out


FOOTER_RE = re.compile(r"^(Klasa|KLASA|Vrsta dokumenta)\s*:")
INSTR_START = re.compile(
    r"^(U (dosadašnj\w+ )?(članku|stavku|stavcima|točki|točkama|podstavku|podtočki|naslovu|uvodnoj)\b"
    r"|Dosadašnj\w+ (članak|članci|stavak|stavci|točka|točke|podstavak|podstavci|podtočka)\b"
    r"|Iza (članka|stavka|točke|podstavka|podtočke|naslova)\b|Ispred (članka|stavka|točke|naslova)\b"
    r"|(Članak|Članci|Stavak|Stavci|Točka|Točke|Podstavak|Podtočka|Naslov)\b[^»]{0,60}\b(briš\w+|mijenja\w*|postaj\w+) se?)")


def body_blocks(doc: str) -> list[tuple[str, str]]:
    """Blocks of the act proper: drops the promulgation decision before the
    act's own title and the signature/metadata footer after the last article."""
    bl = blocks(doc)
    # promulgation decision ends with the President's signature block
    start = 0
    for i, (k, t) in enumerate(bl):
        if k == "title" and t.strip().upper() in ("ZAKON", "PRAVILNIK", "UREDBU", "UREDBA", "ODLUKU", "ODLUKA", "NAREDBU"):
            start = i
    seen_art = False
    out = []
    depth = 0
    for k, t in bl[start:]:
        if k == "art" and depth == 0:
            seen_art = True
        if seen_art and depth == 0 and FOOTER_RE.match(t):
            break
        depth = max(0, depth + t.count("»") - t.count("«"))
        out.append((k, t))
    return out


def _heading_like(p: str) -> bool:
    p = p.strip()
    return (len(p) < 250 and not p.startswith("[TABLE]") and not re.match(r"^\(\d+\)", p)
            and not re.search(r"[.,;:»«]$", p) and not p.startswith("–") and not p.startswith("-"))


def parse_act(doc: str, eli: str = "") -> dict:
    bl = body_blocks(doc)
    act = {"eli": eli, "title": "", "preamble": [], "articles": []}
    titles = [t for k, t in bl if k == "title"]
    act["title"] = " ".join(titles[:2])
    part = chapter = ""
    pending_heading = ""
    cur = None
    appendix = False
    for kind, txt in bl:
        if appendix:
            act.setdefault("appendix", []).append(txt)
            continue
        if cur is not None and len(act["articles"]) >= 5 and (
                (kind != "art" and re.match(r"^Iz\s+(?:Zakona|Odluke|Uredbe)\b", txt))
                or (kind == "art" and ART_RE.match(txt) and norm_artnum(ART_RE.match(txt).group(1)) == "1")):
            # pročišćeni tekst: the provisions of the amending acts printed after
            # the consolidated text ("Iz Zakona o izmjenama ...") are not articles of the law
            appendix = True
            act.setdefault("appendix", []).append(txt)
            continue
        gm = GONE_RE.match(txt) if kind in ("text", "heading") and cur is not None else None
        if gm:
            have = {a["num"] for a in act["articles"]}
            for n in gone_list(gm.group(1)):
                if n not in have:
                    cur = {"num": n, "heading": "", "part": part, "chapter": chapter, "paras": ["Brisan."]}
                    act["articles"].append(cur)
            continue
        if kind == "art":
            m = ART_RE.match(txt)
            num = norm_artnum(m.group(1)) if m else txt
            if (not pending_heading and cur is not None and cur["paras"]
                    and _heading_like(cur["paras"][-1])):
                # old-style HTML: the heading above an article is a plain paragraph
                pending_heading = cur["paras"].pop()
            cur = {"num": num, "heading": pending_heading, "part": part,
                   "chapter": chapter, "paras": []}
            act["articles"].append(cur)
            pending_heading = ""
        elif kind == "heading":
            pending_heading = txt
        elif kind == "title":
            up = txt.upper()
            if up.startswith("DIO "):
                part, chapter = txt.replace("\n", " "), ""
            elif (up.startswith("POGLAVLJE") or up.startswith("GLAVA") or up.startswith("ODJELJAK")
                  or re.match(r"^[IVXL]+\.\s", txt)):
                chapter = txt.replace("\n", " ")
            elif cur is not None:
                # a centred title inside an act body (e.g. quoted article title)
                cur["paras"].append(txt)
            else:
                act["preamble"].append(txt)
        else:  # text / table
            if cur is None:
                act["preamble"].append(txt)
            else:
                cur["paras"].append(txt if kind == "text" else "[TABLE]\n" + txt)
    return act


def norm_quotes(bl: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Older acts quote with "…", „…“ or “…” instead of »…«.  Outside a »…«
    quotation, turn those marks into » / « (alternating across blocks, since a
    quoted payload spans several paragraphs); marks inside »…« are left as
    they are (inner quotations)."""
    if not any(c in t for _, t in bl for c in '"„“”'):
        return bl
    g = 0          # depth of »…«
    a = False      # inside a converted quotation
    out = []
    for k, t in bl:
        buf = []
        for ch in t:
            if ch == "»" and not a:
                g += 1
            elif ch == "«" and not a and g:
                g -= 1
            elif ch in '"„“”' and g == 0:
                if ch == "„" or (ch in '"“' and not a):
                    ch, a = "»", True
                elif a:
                    ch, a = "«", False
            buf.append(ch)
        out.append((k, "".join(buf)))
    return out


def _missing_announced(item: dict) -> set[str]:
    """Article numbers an instruction announces ("članci 126.a i 126.b koji
    glase") that its payload does not contain."""
    m = re.search(r"\bčlan(?:ci|ke)\s+(.+?)\s+(?:koji|koje|kako)\s+glase", item["text"])
    if not m:
        return set()
    ann = {norm_artnum(x) for x in re.findall(r"\b\d+\.?\s*(?:lj|nj|dž|[a-zšđčćž])?\b\.?", m.group(1))}
    have = set()
    for k, t in item["payload"]:
        mm = ART_RE.match(t.lstrip("»").strip()) if k in ("art", "text") else None
        if mm:
            have.add(norm_artnum(mm.group(1)))
    return ann - have if have else set()


def parse_amending(doc: str, eli: str = "") -> dict:
    """Quote-aware parse of an amending act.

    Returns {"eli", "title", "articles": [{"num", "heading", "items": [
        {"text": instruction sentence, "payload": [(kind, text), ...]}]}]}
    Blocks inside »...« belong to the payload of the preceding instruction,
    even when they look like article headers or headings.
    """
    bl = norm_quotes(body_blocks(doc))
    act = {"eli": eli, "title": " ".join(t for k, t in bl if k == "title")[:300],
           "articles": [], "warnings": []}
    cur = None
    depth = 0
    pending_heading = ""
    prev_kind = ""
    reopen = False   # inside a quotation we reopened; the act may reopen it explicitly
    for i, (kind, txt) in enumerate(bl):
        opens, closes = txt.count("»"), txt.count("«")
        if (depth == 0 and kind in ("art", "heading") and cur is not None and cur["items"]
                and cur["items"][-1]["payload"]):
            # "članci 126.a i 126.b koji glase:" with the quotation closed after
            # 126.a and 126.b printed outside it (closed again at its end)
            miss = _missing_announced(cur["items"][-1])
            nxt = txt if kind == "art" else next((t for k, t in bl[i + 1:i + 3] if k == "art"), "")
            m = ART_RE.match(nxt)
            if miss and m and norm_artnum(m.group(1)) in miss:
                act["warnings"].append({"type": "reopened_quote", "article": cur["num"], "before": txt[:120]})
                pl = cur["items"][-1]["payload"]
                # the stray closing mark belongs to no provision: drop it from the payload text
                pl[-1] = (pl[-1][0], re.sub(r"«\.?\s*$", "", pl[-1][1]))
                pl.append((kind, txt))
                depth = max(0, 1 + opens - closes)
                reopen = depth > 0
                prev_kind = kind
                continue
        if (depth > 0 and kind == "art" and cur is not None and cur["items"]
                and not re.search(r"\bčlan(?:ak|ci|ka|ke)\b[^»]*\b(?:glasi|glase)\s*:?\s*$", cur["items"][-1]["text"])
                and not any(k == "art" for k, _ in cur["items"][-1]["payload"])):
            # an article header inside a quotation that inserts no articles:
            # the quotation was never closed (e.g. it ends with a table)
            act["warnings"].append({"type": "unclosed_quote", "article": cur["num"],
                                    "before": txt[:120], "prev_kind": prev_kind})
            depth = 0
        if depth > 0 and kind == "text" and INSTR_START.match(txt):
            # a quotation was never closed in the published text
            act["warnings"].append({"type": "unclosed_quote", "article": cur["num"],
                                    "before": txt[:120], "prev_kind": prev_kind})
            depth = 0
        if depth > 0:
            if reopen and txt.startswith("»"):
                opens -= 1   # the act reopens the quotation we already reopened
                cur["items"][-1]["payload"].append((kind, txt[1:]))
            else:
                cur["items"][-1]["payload"].append((kind, txt))
            reopen = reopen and not closes and not txt.startswith("»")
            depth = max(0, depth + opens - closes)
            prev_kind = kind
            continue
        prev_kind = kind
        if (cur is not None and txt.startswith("»") and cur["items"]
                and re.search(r"(glasi|glase)\s*:\s*$", cur["items"][-1]["text"])):
            cur["items"][-1]["payload"].append((kind, txt))
            depth = max(0, opens - closes)
            continue
        if kind == "art":
            m = ART_RE.match(txt)
            cur = {"num": norm_artnum(m.group(1)) if m else txt, "heading": pending_heading, "items": []}
            pending_heading = ""
            act["articles"].append(cur)
            continue
        if cur is None:
            continue
        if kind in ("heading", "title"):
            pending_heading = txt
            continue
        cur["items"].append({"text": txt, "payload": []})
        # an instruction whose own sentence leaves a quote open continues
        depth = max(0, opens - closes)
    return act
