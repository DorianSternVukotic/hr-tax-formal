"""Build the consolidated, dated history of an act.

Usage: python -I -X utf8 ingest/build.py <slug> <base-eli> [extra-amending-eli ...]
Writes corpus/<slug>/versions/<date>.json + .md, corpus/<slug>/log.json,
corpus/<slug>/sources.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consolidate as C  # noqa: E402
import nn  # noqa: E402
import parse  # noqa: E402

CORPUS = nn.ROOT / "corpus"


def amending_list(base_eli: str, extra: list[str]) -> list[str]:
    md = nn.metadata(base_eli)
    rel = md.get("rel", {})
    ams = set(rel.get("amended_by", [])) | set(rel.get("changed_by", [])) | set(extra)
    idx = nn.ROOT / "data" / "nn_index.jsonl"
    title = clean_title(md.get("title", ""))
    if idx.exists() and title:
        # also catch amendments whose metadata link is missing or wrong:
        # 'Zakon o X' is amended by '... Zakona o X'
        gen = genitive_title(title).lower()
        base_key = tuple(int(x) for x in base_eli.split("/"))
        kind = title.split()[0].lower()  # 'zakon' / 'pravilnik' / 'opći'
        kind = "zakon" if kind == "opći" else kind
        rx = re.compile(r"^" + kind + r"\s+o\s+(?:izmjen\w*|dopun\w*)(?:\s+i\s+(?:izmjen\w*|dopun\w*))?\s+" + re.escape(gen) + r"$")
        for line in idx.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            t = clean_title(r["title"]).lower()
            if rx.match(t) and tuple(int(x) for x in r["eli"].split("/")) > base_key:
                ams.add(r["eli"])
    return sorted(ams, key=lambda e: tuple(int(x) for x in e.split("/")))


def clean_title(t: str | None) -> str:
    """NN titles sometimes carry zero-width spaces or stray whitespace."""
    return re.sub(r"\s+", " ", (t or "").replace("​", "").replace("﻿", "")).strip()


def genitive_title(title: str) -> str:
    """'Zakon o porezu na dohodak' -> 'Zakona o porezu na dohodak'."""
    for nom, gen in (("Opći porezni zakon", "Općeg poreznog zakona"), ("Zakon ", "Zakona "),
                     ("Pravilnik ", "Pravilnika "), ("Uredba ", "Uredbe "), ("Odluka ", "Odluke "),
                     ("Naredba ", "Naredbe "), ("Naputak ", "Naputka ")):
        if title.startswith(nom):
            return gen + title[len(nom):]
    return title


def render_md(act: dict, date: str) -> str:
    out = [f"# {act['title']}", "", f"*Consolidated as in force from {date}. Source: Narodne novine {act['eli']}.*", ""]
    part = chap = None
    for a in act["articles"]:
        if a.get("part") and a["part"] != part:
            part = a["part"]
            out += [f"## {part}", ""]
        if a.get("chapter") and a["chapter"] != chap:
            chap = a["chapter"]
            out += [f"### {chap}", ""]
        if a.get("heading"):
            out += [f"*{a['heading']}*", ""]
        out += [f"#### Članak {a['num']}.", ""]
        for p in a["paras"]:
            out += [p if not p.startswith("[TABLE]") else "```\n" + p[8:] + "\n```", ""]
    return "\n".join(out)


def build(slug: str, base_eli: str, extra: list[str]) -> dict:
    d = CORPUS / slug
    (d / "versions").mkdir(parents=True, exist_ok=True)
    for old in (d / "versions").glob("*.*"):  # stale versions from earlier builds
        old.unlink()
    base_md = nn.metadata(base_eli)
    base = parse.parse_act(nn.html(base_eli), base_eli)
    eif0 = C.entry_into_force({"articles": [{"items": [{"text": p} for p in a["paras"]]} for a in base["articles"]]},
                              base_md["date_publication"])
    ams = []
    sources = [{"eli": base_eli, "title": base_md.get("title"), "published": base_md.get("date_publication"),
                "in_force": eif0["date"], "role": "base"}]
    excluded = []
    gen = genitive_title(clean_title(base_md.get("title", ""))).lower()
    loc_name = ("u " + gen.replace("zakona ", "zakonu ", 1).replace("pravilnika ", "pravilniku ", 1)
                .replace("općeg poreznog zakona", "općem poreznom zakonu"))
    for e in amending_list(base_eli, extra):
        md = nn.metadata(e)
        if not md.get("date_publication"):
            continue
        am = parse.parse_amending(nn.html(e), e)
        first = next((it["text"] for a in am["articles"] for it in a["items"]), "")
        if gen not in clean_title(md.get("title")).lower() and loc_name not in clean_title(first).lower():
            excluded.append({"eli": e, "title": md.get("title"), "first_instruction": first[:200],
                             "reason": "NN metadata links it to this act, but it amends a different act"})
            continue
        ams.append((am, md))
        sources.append({"eli": e, "title": md.get("title"), "published": md["date_publication"],
                        "amends_in_metadata": md["rel"].get("amends", []), "parse_warnings": am.get("warnings", [])})
    v0 = C.Act.from_parsed(base).to_json()
    (d / "versions" / f"{eif0['date']}.json").write_text(json.dumps(v0, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "versions" / f"{eif0['date']}.md").write_text(render_md(v0, eif0["date"]), encoding="utf-8")
    log = []
    for eff, eli, snap, res, eif in C.consolidate(base, ams):
        for s in sources:
            if s["eli"] == eli:
                if eif.get("part_of"):
                    s.setdefault("parts_in_force", []).append(eff)
                else:
                    s["in_force"] = eff
                    s["entry_into_force"] = eif
        js = snap.to_json()
        (d / "versions" / f"{eff}.json").write_text(json.dumps(js, ensure_ascii=False, indent=1), encoding="utf-8")
        (d / "versions" / f"{eff}.md").write_text(render_md(js, eff), encoding="utf-8")
        log.extend(res)
    (d / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "excluded.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=1), encoding="utf-8")
    stats: dict = {}
    for r in log:
        stats[r["status"]] = stats.get(r["status"], 0) + 1
    return {"slug": slug, "versions": len(ams) + 1, "instructions": len(log), "stats": stats}


if __name__ == "__main__":
    print(json.dumps(build(sys.argv[1], sys.argv[2], sys.argv[3:]), ensure_ascii=False))
