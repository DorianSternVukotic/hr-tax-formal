"""Read a cached zakon.hr law page (crosscheck/web/*.body) offline.

  python -I -X utf8 crosscheck/zh.py <body> --head
  python -I -X utf8 crosscheck/zh.py <body> --art N [--art M ...]
  python -I -X utf8 crosscheck/zh.py <body> --grep TEXT

Prints the page's 'Baza je ažurirana' line, the NN list, and for each article
its text and the NN pills zakon.hr shows as having changed that article.
"""
from __future__ import annotations

import html as H
import re
import sys

NBSP = " "


def text(s: str) -> str:
    s = re.sub(r"<(p|tr|br|li|div)\b[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = H.unescape(s).replace(NBSP, " ")
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in s.splitlines() if l.strip())


def head(h: str) -> str:
    i = h.find('class="cms-zakon-clanak"')
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", h[:i], flags=re.S)
    t = H.unescape(re.sub(r"<[^>]+>", "\n", t)).replace(NBSP, " ")
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    out = [l for l in lines if "ažurirana" in l]
    j = max(k for k, l in enumerate(lines) if l == "NN")
    out.append(" ".join(lines[j - 2:j + 60]).split("Uživajte")[0])
    return "\n".join(out)


def articles(h: str):
    blocks = re.split(r'<div class="cms-block" id="', h)
    for b in blocks[1:]:
        m = re.search(r'(?:class="[^"]*cms-zakon-clanak[^"]*"[^>]*>|class="cms-block-title-text">\s*<p[^>]*>)\s*Članak\s+([^<]+?)\s*</p>', b)
        if not m:
            continue
        num = re.sub(r"[.\s]", "", H.unescape(m.group(1)).replace(NBSP, " ")).lower()
        pills = re.findall(r'class="cms-block-nn-pill">\s*<a [^>]*title="([^"]+)"', b)
        content = b.split('<div class="cms-block-content">', 1)
        body = content[1] if len(content) > 1 else ""
        body = re.split(r'class="cms-block-(?:related|links|propisi)', body)[0]
        yield num, pills, text(body)


def main() -> None:
    h = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    a = sys.argv[2:]
    if "--head" in a:
        print(head(h))
    want = [a[i + 1].lower() for i, x in enumerate(a) if x == "--art"]
    g = a[a.index("--grep") + 1].lower() if "--grep" in a else None
    seen: dict[str, int] = {}
    for num, pills, body in articles(h):
        seen[num] = seen.get(num, 0) + 1
        if (want and num in want) or (g and g in body.lower()):
            print(f"=== Članak {num}. (block #{seen[num]})  NN pills: {'; '.join(pills)}")
            print(body)


if __name__ == "__main__":
    main()
