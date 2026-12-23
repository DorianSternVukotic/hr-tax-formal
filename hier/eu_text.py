"""Read cached EU act texts (data/eurlex/text/, fetched by hier/eu_fetch.py) as articles, like parse.parse_act for NN acts.

    import eu_text
    eu_text.act("32011L0083")  -> {celex, version, lang, title, articles: [{num, heading, paras}], recitals, annexes}
    eu_text.plain("32011L0083") -> readable text, "Članak 5." headings, recitals and annexes at the end

`version` is the text actually read: a CELEX starting with 0 is the consolidated version (informal, prepared by the
Publications Office), one starting with 3 is the act as published. English is used only when no Croatian text exists.

Usage:  python -I -X utf8 hier/eu_text.py CELEX [--art 5] [--grep WORD]      prints to the screen
        python -I -X utf8 hier/eu_text.py --check                          parse every cached text, print the odd ones
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "data" / "eurlex" / "text"
OUT = ROOT / "hier" / "out"
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "br", "hr", "dt", "dd"}
ART = re.compile(r"^(?:Članak|Article)\s+(\d+\s?[a-z]{0,3}|[IVXL]+)\s*\.?\s*$", re.I)
ANNEX = re.compile(r"^(?:PRILOG|DODATAK|ANNEX|PRILOZI)\b[\s.:IVXLCDM0-9A-Z–-]{0,20}$")
LABEL = re.compile(r"^(?:\(?[a-zčćđšž]{1,4}\)|\(?[ivxl]{1,6}[.)]|\(?\d{1,3}\.?[a-z]?\)|\d{1,3}\.\s?[a-z]?\.?|—|–|-|•)$")
MARK = re.compile(r"[►▼][ABCM]\d*|◄|▬+")       # amendment marks of consolidated versions, not part of the text
END = re.compile(r"^(?:Sastavljeno u|Done at)\b")


class Blocks(HTMLParser):
    """Text blocks in reading order; a table row whose first cell is only a label joins the text that follows it."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.buf: list[str] = []
        self.skip = 0
        self.label = ""

    def flush(self) -> None:
        t = re.sub(r"\s+", " ", MARK.sub(" ", "".join(self.buf))).strip()
        self.buf = []
        if not t:
            return
        if LABEL.match(t):
            self.label = f"{self.label} {t}".strip()
            return
        self.out.append(f"{self.label} {t}".strip())
        self.label = ""

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip += 1
        elif tag in BLOCK or tag in ("td", "th"):
            self.flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK or tag in ("td", "th"):
            self.flush()

    def handle_data(self, d):
        if not self.skip:
            self.buf.append(d)


def blocks(html: str) -> list[str]:
    p = Blocks()
    p.feed(re.sub(r"^\s*<\?xml[^>]*\?>", "", html))
    p.flush()
    return p.out


def file_of(celex: str) -> tuple[Path, str, str] | None:
    """(file, version, language) of the best cached text: latest consolidated, else as published; Croatian first."""
    base = celex[1:]
    cons = sorted(TEXT.glob(f"0{base}-*.hrv.html.gz"))
    for p in (cons[-1:] + [TEXT / f"{celex}.hrv.html.gz", TEXT / f"{celex}.eng.html.gz"]):
        if p.exists():
            v, lang = p.name.split(".")[:2]
            return p, v, lang
    return None


def recitals_of(bl: list[str]) -> list[str]:
    end = next((i for i, b in enumerate(bl) if ART.match(b)), len(bl))
    return [b for b in bl[:end] if re.match(r"^\(?\d{1,3}\)\s", b)]


def act(celex: str) -> dict | None:
    f = file_of(celex)
    if not f:
        return None
    bl = blocks(gzip.decompress(f[0].read_bytes()).decode("utf-8", "replace"))
    arts, pre, annexes = [], [], []
    cur, where = None, "pre"
    for i, b in enumerate(bl):
        m = ART.match(b)
        if m and m.group(1) == "1" and len(arts) > 3 and max(sum(map(len, x["paras"])) for x in arts) < 400:
            arts, annexes, where = [], [], "pre"      # everything so far was a contents page; the act starts here
        if m and where != "annex":
            cur = {"num": re.sub(r"\s+", "", m.group(1)).lower(), "heading": "", "paras": []}
            arts.append(cur)
            where = "art"
            continue
        if arts and ANNEX.match(b):
            cur = {"num": b.strip(" ."), "heading": "", "paras": []}
            annexes.append(cur)
            where = "annex"
            continue
        if where == "pre":
            pre.append(b)
        elif cur is not None:
            if where == "art" and not cur["heading"] and not cur["paras"] and len(b) < 220 and not re.match(r"^(?:\(?\d+[.)]|[a-z]\))\s", b) \
                    and not b.endswith((".", ";", ":")):
                cur["heading"] = b
            else:
                cur["paras"].append(b)
    rec = [b for b in pre if re.match(r"^\(?\d{1,3}\)\s", b)]
    if not rec and f[1][0] == "0":        # consolidated versions carry no recitals: take them from the text as published
        for p in (TEXT / f"{celex}.hrv.html.gz", TEXT / f"{celex}.eng.html.gz"):
            if p.exists():
                rec = recitals_of(blocks(gzip.decompress(p.read_bytes()).decode("utf-8", "replace")))
                break
    acts = json.loads((OUT / "eu_acts.json").read_text(encoding="utf-8")) if (OUT / "eu_acts.json").exists() else {}
    title = (acts.get(celex) or {}).get("title") or " ".join(pre[:6])[:300]
    return {"celex": celex, "version": f[1], "lang": f[2], "title": title, "articles": arts, "recitals": rec,
            "annexes": annexes, "pre": pre}


def plain(celex: str, recitals: bool = True, annexes: bool = True, max_annex: int = 60_000) -> str | None:
    a = act(celex)
    if not a:
        return None
    out = [a["title"], f"[CELEX {celex}; text read: {a['version']} ({a['lang']})]", ""]
    if not a["articles"]:
        out += a["pre"]
    for x in a["articles"]:
        out += ["", f"Članak {x['num']}." + (f" {x['heading']}" if x["heading"] else "")] + x["paras"]
    if annexes and a["annexes"]:
        t = "\n".join("\n".join(["", x["num"]] + x["paras"]) for x in a["annexes"])
        out += [t if len(t) <= max_annex else t[:max_annex] + "\n[... annexes cut here; read them with hier/eu_text.py]"]
    if recitals and a["recitals"]:
        out += ["", "=== UVODNE IZJAVE ==="] + a["recitals"]
    return "\n".join(out)


def check() -> None:
    n = odd = 0
    for c in sorted({"3" + p.name.split(".")[0].split("-")[0][1:] for p in TEXT.glob("*.html.gz")}):
        a = act(c)
        n += 1
        size = sum(len(p) for x in a["articles"] for p in x["paras"])
        empty = [x["num"] for x in a["articles"] if not x["paras"] and not x["heading"]]
        nums = [x["num"] for x in a["articles"]]
        dup = sorted({x for x in nums if nums.count(x) > 1})
        if not a["articles"] or size < 300 or dup or len(empty) > 2:
            odd += 1
            print(c, a["version"], a["lang"], f"{len(nums)} articles, {size} chars", f"dup {dup[:6]}" if dup else "", f"empty {empty[:6]}" if empty else "", a["title"][:90])
    print(n, "texts,", odd, "to look at")


def main() -> None:
    if sys.argv[1] == "--check":
        return check()
    c = sys.argv[1]
    if "--art" in sys.argv:
        a = act(c)
        w = sys.argv[sys.argv.index("--art") + 1].lower()
        for x in a["articles"] + a["annexes"]:
            if x["num"].lower() == w:
                print(f"[{a['version']} {a['lang']}] Članak {x['num']}. {x['heading']}", *x["paras"], sep="\n")
        return
    t = plain(c, max_annex=10 ** 9)
    if t is None:
        return print("not cached:", c)
    if "--grep" in sys.argv:
        w = sys.argv[sys.argv.index("--grep") + 1].lower()
        cur = ""
        for l in t.split("\n"):
            if l.startswith("Članak "):
                cur = l
            if w in l.lower():
                print(f"{cur[:60]} | {l[:600]}")
        return
    print(t)


if __name__ == "__main__":
    main()
