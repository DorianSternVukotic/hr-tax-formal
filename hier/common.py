"""Shared helpers for the hierarchy sweep (hier/).

Laws in force come from sweep/laws.json minus sweep/out/in_force_corrections.json
(the second repeal scan); their text is our consolidated version in force on
TODAY from sweep/corpus/<slug>/versions/.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "sweep"))
OUT = ROOT / "hier" / "out"
OUT.mkdir(parents=True, exist_ok=True)
TODAY = "2026-12-04"

STAVAK_RE = re.compile(r"^\((\d+)\)\s")
TOCKA_RE = re.compile(r"^(\d+)\.\s")
MONTHS = {"siječnja": 1, "veljače": 2, "ožujka": 3, "travnja": 4, "svibnja": 5, "lipnja": 6, "srpnja": 7,
          "kolovoza": 8, "rujna": 9, "listopada": 10, "studenoga": 11, "studenog": 11, "prosinca": 12}
DATE_RE = re.compile(r"\b(\d{1,2})\.\s*(" + "|".join(MONTHS) + r")\s+(\d{4})\.?", re.I)


def load_laws() -> list[dict]:
    return json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]


def in_force_laws() -> list[dict]:
    corr = json.loads((ROOT / "sweep" / "out" / "in_force_corrections.json").read_text(encoding="utf-8"))
    zp = OUT / "zombies.json"   # repealed by name in a later act (hier/zombies.py)
    zomb = {z["slug"] for z in json.loads(zp.read_text(encoding="utf-8")) if not z["partial"]} if zp.exists() else set()
    ov = json.loads((ROOT / "hier" / "catalog_overrides.json").read_text(encoding="utf-8"))
    return [l for l in load_laws() if l["slug"] in ov["in_force"] or
            (l["in_force"] and l["slug"] not in corr and l["slug"] not in zomb and l["slug"] not in ov["not_in_force"])]


def version_path(slug: str, date: str = TODAY) -> Path | None:
    vs = sorted((ROOT / "sweep" / "corpus" / slug / "versions").glob("*.json"))
    c = [f for f in vs if f.stem <= date]
    return c[-1] if c else None


def law_text(slug: str, date: str = TODAY) -> dict | None:
    p = version_path(slug, date)
    if not p:
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    d["version"] = p.stem
    return d


def sources(slug: str) -> list[dict]:
    p = ROOT / "sweep" / "corpus" / slug / "sources.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def labelled(paras: list[str]) -> list[tuple[str, str, str]]:
    """(stavak, točka, text) for each paragraph of an article; '' when unlabelled."""
    out, st, tk = [], "", ""
    for p in paras:
        m = STAVAK_RE.match(p)
        if m:
            st, tk = m.group(1), ""
        else:
            m2 = TOCKA_RE.match(p)
            if m2:
                tk = m2.group(1)
        out.append((st, tk, p))
    return out


def unit_text(art: dict, stavak: str | None = None, tocka: str | None = None) -> str | None:
    """Text of an article, one of its stavci, or a točka in it (None if absent).
    An article without numbered stavci counts as having one stavak only when
    stavak == '1'."""
    lab = labelled(art.get("paras", []))
    if stavak is None:
        return (art.get("heading", "") + "\n" + "\n".join(p for _, _, p in lab)).strip()
    has_st = any(s for s, _, _ in lab)
    if not has_st:
        if stavak != "1":
            return None
        rows = lab
    else:
        rows = [r for r in lab if r[0] == stavak]
        if not rows:
            return None
    if tocka is None:
        return "\n".join(p for _, _, p in rows)
    pts = [p for _, t, p in rows if t == tocka]
    return "\n".join(pts) if pts else None


def parse_date(s: str) -> str | None:
    m = DATE_RE.search(s)
    if not m:
        return None
    return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"


def write(name: str, obj) -> Path:
    p = OUT / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    return p
