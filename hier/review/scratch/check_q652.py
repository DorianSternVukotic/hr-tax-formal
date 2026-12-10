"""Check the quotes of J_G01q.json verbatim (whitespace-normalised) against the cached NN acts."""
import html
import json
import re
import sys

sys.path[:0] = ["ingest"]
import nn  # noqa: E402


def text(eli: str) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", " ", nn.html(eli)))
    return re.sub(r"\s+", " ", t)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


rows = json.load(open("hier/review/lawgroup_adjudicate/J_G01q.json", encoding="utf-8"))
for r in rows:
    a = r["a"]
    print(r["key"], "bylaw_quote", norm(a["bylaw_quote"]) in text(a["bylaw"]), len(a["bylaw_quote"]))
    print(r["key"], "law_quote", norm(a["law_quote"]) in text("2024/152/2517"), len(a["law_quote"]))
