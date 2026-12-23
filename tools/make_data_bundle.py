"""Izrađuje javne podatkovne pakete (samo voditelj projekta) i upisuje ih u tools/data_manifest.json.

    python -I -X utf8 tools/make_data_bundle.py TAG [OUT_DIR]      npr. data-2026-12-10 dist

nn-cache.zip  data/raw/ (akti i metapodaci Narodnih novina kako su preuzeti, uključujući godišnja kazala u
              data/raw/kazalo/), data/nn_index.jsonl, data/nn_kazalo.jsonl (službena vrsta, donositelj i status po
              ELI-ju, izrađuje ingest/kazalo.py), data/eurlex/
corpora.zip   tekstovi i katalozi izrađeni iz predmemorije: sweep/corpus/, hier/bylaw_corpus/, corpus/, hier/out/*.json

Namjerno izostavljeno: data/zakonhr/ i druge tuđe kopije, zapisi preuzimanja, sigurnosne kopije te slike ugrađene u
tekstove EU-a (data/eurlex/text/; bez njih je paket višestruko manji, a skripte čitaju samo tekst). Putanje u zipovima
polaze od korijena repozitorija, pa ih tools/get_data.py raspakira na mjesto. Zatim objavite s
    gh release create TAG OUT_DIR/nn-cache.zip OUT_DIR/corpora.zip --title ... --notes ...
i spremite tools/data_manifest.json u git.
"""
import gzip
import hashlib
import json
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = {
    "nn-cache.zip": [("data/raw", "*"), ("data", "nn_index.jsonl"), ("data", "nn_kazalo.jsonl"), ("data/eurlex", "*")],
    "corpora.zip": [("sweep/corpus", "*"), ("hier/bylaw_corpus", "*"), ("corpus", "*"), ("hier/out", "*.json")],
}
SKIP_NAMES = {"token_usage.json"}          # already in git
SKIP_SUFFIXES = {".log", ".bak", ".pyc"}


def files_for(spec):
    out = []
    for folder, pattern in spec:
        base = ROOT / folder
        it = base.rglob(pattern) if pattern == "*" else base.glob(pattern)
        out += [p for p in it if p.is_file() and p.name not in SKIP_NAMES and p.suffix not in SKIP_SUFFIXES]
    return sorted(set(out))


INLINE_IMAGE = re.compile(rb"data:image/[a-z.+-]+;base64,[A-Za-z0-9+/=\s]+")


def content(p):
    b = p.read_bytes()
    if p.parent.name == "text" and p.name.endswith(".html.gz"):
        b = gzip.compress(INLINE_IMAGE.sub(b"", gzip.decompress(b)), mtime=0)
    return b


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    tag = sys.argv[1]
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "dist")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"tag": tag, "repo": "DorianSternVukotic/pregled-hrvatskog-zakonodavstva",
                "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                "source": "Narodne novine (narodne-novine.nn.hr), official texts; EUR-Lex SPARQL results (c) European Union",
                "bundles": {}}
    for name, spec in BUNDLES.items():
        fs = files_for(spec)
        z = out / name
        raw = 0
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf, ThreadPoolExecutor(8) as pool:
            for i in range(0, len(fs), 200):                      # many small files: read 8 at a time, write in order
                for p, b in zip(fs[i:i + 200], pool.map(content, fs[i:i + 200])):
                    info = zipfile.ZipInfo.from_file(p, p.relative_to(ROOT).as_posix())
                    zf.writestr(info, b, zipfile.ZIP_DEFLATED, 6)
                    raw += len(b)
                if i % 5000 == 0:
                    print(name, i, "/", len(fs), flush=True)
        manifest["bundles"][name] = {"sha256": sha256(z), "bytes": z.stat().st_size, "files": len(fs),
                                     "unpacked_bytes": raw, "folders": [f for f, _ in spec]}
        print(name, len(fs), "files", f"{raw / 1e9:.2f} GB ->", f"{z.stat().st_size / 1e9:.2f} GB", flush=True)
    (ROOT / "tools" / "data_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8", newline="\n")
    print("manifest written")


if __name__ == "__main__":
    main()
