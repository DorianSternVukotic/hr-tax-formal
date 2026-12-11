"""Print articles of a consolidated law as of a date (default: latest version).

  python -I -X utf8 hier/review/scratch/show_art.py slug art [art ...] [--date YYYY-MM-DD] [--grep text]
"""
import json
import sys
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[3] / "sweep" / "corpus"


def version(slug: str, date: str | None) -> tuple[str, dict]:
    vs = sorted((CORPUS / slug / "versions").glob("*.json"))
    if date:
        vs = [v for v in vs if v.stem <= date]
    v = vs[-1]
    return v.stem, json.loads(v.read_text(encoding="utf-8"))


def main(argv: list[str]) -> None:
    date = argv[argv.index("--date") + 1] if "--date" in argv else None
    grep = argv[argv.index("--grep") + 1] if "--grep" in argv else None
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--date", "--grep"))]
    slug, arts = args[0], args[1:]
    stem, v = version(slug, date)
    print(f"# {slug} version {stem}")
    for a in v["articles"]:
        body = "\n".join(a["paras"])
        if a["num"] in arts or (grep and grep in body):
            print(f"--- Članak {a['num']}. [{a.get('heading') or ''}]")
            print(body)


if __name__ == "__main__":
    main(sys.argv[1:])
