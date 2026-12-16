"""Build the public data bundles (maintainer only) and record them in tools/data_manifest.json.

    python -I -X utf8 tools/make_data_bundle.py TAG [OUT_DIR]      e.g. data-2026-12-10 dist

nn-cache.zip  data/raw/ (Narodne novine acts and metadata as fetched, including the yearly Kazalo files in
              data/raw/kazalo/), data/nn_index.jsonl, data/nn_kazalo.jsonl (official type, issuer and status per
              ELI, built by ingest/kazalo.py), data/eurlex/
corpora.zip   texts and catalogues built from the cache: sweep/corpus/, hier/bylaw_corpus/, corpus/, hier/out/*.json

Left out on purpose: data/zakonhr/ and other third-party copies, fetch logs, backups. Paths inside the zips are
relative to the repository root, so tools/get_data.py unpacks them in place. Then publish with
    gh release create TAG OUT_DIR/nn-cache.zip OUT_DIR/corpora.zip --title ... --notes ...
and commit tools/data_manifest.json.
"""
import hashlib
import json
import sys
import zipfile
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
    manifest = {"tag": tag, "repo": "DorianSternVukotic/hr-tax-formal",
                "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                "source": "Narodne novine (narodne-novine.nn.hr), official texts; EUR-Lex SPARQL results (c) European Union",
                "bundles": {}}
    for name, spec in BUNDLES.items():
        fs = files_for(spec)
        z = out / name
        raw = 0
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for i, p in enumerate(fs, 1):
                rel = p.relative_to(ROOT).as_posix()
                zf.write(p, rel)
                raw += p.stat().st_size
                if i % 5000 == 0:
                    print(name, i, "/", len(fs), flush=True)
        manifest["bundles"][name] = {"sha256": sha256(z), "bytes": z.stat().st_size, "files": len(fs),
                                     "unpacked_bytes": raw, "folders": [f for f, _ in spec]}
        print(name, len(fs), "files", f"{raw / 1e9:.2f} GB ->", f"{z.stat().st_size / 1e9:.2f} GB", flush=True)
    (ROOT / "tools" / "data_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8", newline="\n")
    print("manifest written")


if __name__ == "__main__":
    main()
