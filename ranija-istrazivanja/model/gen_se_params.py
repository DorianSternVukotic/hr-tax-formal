"""Generate lean/HrTax/Model/ParamsSE.lean: parameters of the self-employment
and company regimes (paušal obrt, obrt on real income, d.o.o. owner-director),
each extracted from the text it comes from and tied to it by a kernel-checked
provenance theorem, as in gen_params.py:

    anyContains <source> <literal> = true  ∧  parseDec <literal> s = some <value>

Sources: the consolidated corpus (ZPD, Zakon o doprinosima, Pravilnik o
paušalnom oporezivanju), the yearly Naredba on contribution bases, and — for
acts not consolidated here (Zakon o porezu na dobit, Zakon o PDV-u) — the text
of the amending provision that last set the value.

Usage: python -I -X utf8 ranija-istrazivanja/model/gen_se_params.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402
import parse  # noqa: E402

OUT = ROOT / "ranija-istrazivanja" / "lean" / "HrTax" / "Model" / "ParamsSE.lean"
ACT = {"zpd": ("Zakon o porezu na dohodak", "2016/115/2525", "2025-01-01"),
       "doprinosi": ("Zakon o doprinosima", "2008/84/2716", "2025-01-01"),
       "pausal": ("Pravilnik o paušalnom oporezivanju samostalnih djelatnosti", "2020/1/1", "2025-01-31")}
AMT = r"(\d{1,3}(?:\.\d{3})*,\d\d)"
RATE = r"(\d+(?:,\d+)?) ?%"

srcs: dict[str, str] = {}


def lit(s: str) -> str:
    return "txt! \"" + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + "\""


def ident(*p: str) -> str:
    return "_".join(re.sub(r"[^A-Za-z0-9]", "_", x) for x in p)


def stavak(paras: list[str], st: str | None) -> list[str]:
    if st is None:
        return paras
    out, on = [], False
    for p in paras:
        m = re.match(r"^\((\d+)\)", p)
        if m:
            on = m.group(1) == st
        if on:
            out.append(p)
    return out


def corpus(act: str, art: str, st: str | None = None) -> tuple[str, list[str]]:
    title, base, date = ACT[act]
    d = json.loads((ROOT / "corpus" / act / "versions" / f"{date}.json").read_text(encoding="utf-8"))
    a = next(x for x in d["articles"] if x["num"] == art)
    ps = stavak(a["paras"], st)
    name = ident("src", act, date, "c" + art, "st" + (st or "0"))
    if name not in srcs:
        where = f"članak {art}." + (f" stavak {st}." if st else "")
        srcs[name] = (f"/-- {title}, {where}, as in force from {date} (consolidated; base NN {base}). -/\n"
                      f"def {name} : List Text := [\n" + ",\n".join("  " + lit(p) for p in ps) + "]\n")
    return name, ps


def gazette(eli: str, what: str, pat: str, lines: bool = False) -> tuple[str, list[str]]:
    """Paragraphs (or table rows, if `lines`) of NN act `eli` matching `pat`."""
    ps = []
    for _, t in parse.blocks(nn.html(eli)):
        for x in (t.split("\n") if lines else [t]):
            if re.search(pat, x):
                ps.append(x.strip())
    if not ps:
        raise SystemExit(f"{eli}: nothing matches {pat!r}")
    y, n, _ = eli.split("/")
    name = ident("src_nn", y, n, what)
    if name not in srcs:
        srcs[name] = (f"/-- NN {n}/{y} (ELI {eli}), {what}: the {'table rows' if lines else 'paragraphs'} cited. -/\n"
                      f"def {name} : List Text := [\n" + ",\n".join("  " + lit(p) for p in ps) + "]\n")
    return name, ps


def amending(eli: str, art: str, what: str) -> tuple[str, list[str]]:
    """Instruction text and payload of article `art` of amending act `eli`."""
    am = parse.parse_amending(nn.html(eli), eli)
    a = next(x for x in am["articles"] if x["num"] == art)
    ps = [t for it in a["items"] for t in [it["text"]] + [p for _, p in it["payload"]]]
    y, n, _ = eli.split("/")
    name = ident("src_nn", y, n, "c" + art)
    if name not in srcs:
        srcs[name] = (f"/-- NN {n}/{y} (ELI {eli}) članak {art}.: {what}. -/\n"
                      f"def {name} : List Text := [\n" + ",\n".join("  " + lit(p) for p in ps) + "]\n")
    return name, ps


def to_int(lit_: str, scale: int) -> int:
    s = lit_.replace(".", "")
    ip, _, fp = s.partition(",")
    return int(ip) * 10 ** scale + (int(fp) * 10 ** (scale - len(fp)) if fp else 0)


NAREDBA = {"se2025": "2024/137/2266", "se2026": "2025/150/2237"}


def spec(year: str):
    nar = NAREDBA[year]
    S = [
        ("avgWage", lambda: gazette(nar, "prosjecna_placa", r"^Prosječna plaća, u skladu"), r"iznosi " + AMT + " eura", 2, 0),
        ("kObrt", lambda: corpus("doprinosi", "66", "1"), r"koeficijenta (\d,\d+) za osiguranika po osnovi obrta", 2, 0),
        ("kPausal", lambda: corpus("doprinosi", "70"), r"koeficijenta (\d,\d+)\.", 2, 0),
        ("kDirector", lambda: corpus("doprinosi", "21", "2"), r"i koeficijenta (\d,\d+)\.", 2, 0),
        ("kMax", lambda: corpus("doprinosi", "205"), r"koeficijenta (\d,\d+)\.", 2, 0),
        ("pensSecond", lambda: corpus("doprinosi", "13", "3"), r"po stopi od " + RATE, 2, 0),
        ("healthSecond", lambda: corpus("doprinosi", "14", "2"), r"po stopi od " + RATE, 2, 0),
        ("pausalRate", lambda: corpus("zpd", "82", "6"), r"po stopi od " + RATE, 2, 0),
        ("pausalAssisted", lambda: corpus("pausal", "5"), r"u visini od " + RATE, 2, 0),
    ]
    for k in range(7):
        S.append((f"top{k + 1}", lambda: corpus("pausal", "3", "1"),
                  r"godišnji primitak (?:iznad \S+ eura )?do " + AMT + " eura", 2, k))
        S.append((f"base{k + 1}", lambda: corpus("pausal", "3", "1"), r"^\d\. u iznosu " + AMT + " eura", 2, k))
    S += [
        ("vatThreshold", lambda: amending("2024/152/2508", "17", "Zakon o PDV-u, članak 90. as replaced from 1.1.2025"),
         r"nije bio veći od " + AMT + " eura oslobođen", 2, 0),
        ("vatRate", lambda: gazette("2013/73/1451", "ZPDV_c38_st1", r"^\(1\) PDV se obračunava i plaća po stopi"),
         r"po stopi " + RATE, 2, 0),
        ("profitLow", lambda: amending("2020/138/2627", "4", "Zakon o porezu na dobit, članak 28. točka 1. (rate)"),
         r"riječima: »" + RATE + "«", 2, 0),
        ("profitHigh", lambda: amending("2016/115/2527", "9", "Zakon o porezu na dobit, članak 28. as replaced"),
         r"^2\. " + RATE + " ako", 2, 0),
        ("profitThreshold", lambda: amending("2023/114/1613", "8", "Zakon o porezu na dobit, članak 28. (threshold)"),
         r"riječima: »?" + AMT + " eura«", 2, 0),
        ("dividendRate", lambda: corpus("zpd", "70", "19"), r"po stopi od " + RATE, 2, 0),
    ]
    return S


ORACLES = [  # (name, what, pattern, lines?) — Naredba rows used as oracle values
    ("obrt_row", r"\| 0101 \| djelatnost obrta", True),
    ("pausal_row", r"\| 0102 \| djelatnost obrta od koje se porez plaća prema paušalnom", True),
    ("max_monthly", r"^Najviša mjesečna osnovica, prema članku 205", False),
    ("director_min", r"^\(1\) Mjesečna osnovica, prema članku 21\. stavku 2", False),
]


def main() -> None:
    years, thms = {}, []
    for y in NAREDBA:
        vals = {}
        for field, src, rx, scale, occ in spec(y):
            name, ps = src()
            ms = [m for p in ps for m in re.finditer(rx, p)]
            if len(ms) <= occ:
                raise SystemExit(f"{y} {field}: pattern {rx!r} not found in {name}")
            lit_ = ms[occ].group(1)
            vals[field] = to_int(lit_, scale)
            thms.append(f"theorem prov_{y}_{field} :\n    anyContains {name} ({lit(lit_)}) = true ∧\n"
                        f"    parseDec ({lit(lit_)}) {scale} = some {y}.{field} := by decide +kernel\n")
        for what, pat, lines in ORACLES:
            gazette(NAREDBA[y], what, pat, lines)
        years[y] = vals
    fields = [s[0] for s in spec("se2025")]
    out = ["import HrTax.Model.SEBasic", "",
           "/-!", "# Self-employment and company parameters, extracted from the text",
           "", "Generated by `model/gen_se_params.py`; do not edit. Each `prov_*` theorem checks, in the",
           "kernel, that the value's literal occurs in the cited text and parses to the value.",
           "Amounts in eurocents, rates in basis points, contribution coefficients ×100.", "",
           "Not consolidated here: the Zakon o porezu na dobit and the Zakon o PDV-u.  Their values",
           "are taken from the amending provision that last set them; later amendments (NN 151/2025",
           "for profit tax; NN 52/2025, 151/2025, 32/2026, 48/2026 for VAT) do not touch these provisions.",
           "-/", "",
           "set_option maxRecDepth 100000", "", "namespace HrTax.Model", "open HrTax", ""]
    out += list(srcs.values())
    for y, vals in years.items():
        out.append(f"/-- Parameters for {y[2:]} (contribution bases from the Naredba in NN {NAREDBA[y]}). -/")
        out.append(f"def {y} : SEParams where")
        for f in fields:
            out.append(f"  {f} := {vals[f]}")
        out.append("")
    out += thms
    out.append("end HrTax.Model")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    for y, vals in years.items():
        print(y, vals)


if __name__ == "__main__":
    main()
