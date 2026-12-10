"""Download and unpack the data bundles listed in tools/data_manifest.json (the NN cache and the corpora built from
it), so the pipeline can run. Standard library only.

    python -I -X utf8 tools/get_data.py                 both bundles (0.75 GB download, 6.4 GB unpacked)
    python -I -X utf8 tools/get_data.py nn-cache.zip    only the Narodne novine cache
    python -I -X utf8 tools/get_data.py --force ...     overwrite files that already exist

Each zip is checked against its SHA-256 before anything is unpacked, and only paths under the folders the manifest
names are written. Existing files are kept unless --force. The zips are stored in .data_download/ (ignored by git);
delete that folder afterwards if you like.
"""
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MAN = json.loads((ROOT / "tools" / "data_manifest.json").read_text(encoding="utf-8"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(name, info, dest):
    if dest.exists() and dest.stat().st_size == info["bytes"] and sha256(dest) == info["sha256"]:
        print(name, "already downloaded")
        return
    url = f"https://github.com/{MAN['repo']}/releases/download/{MAN['tag']}/{name}"
    print("downloading", url, f"({info['bytes'] / 1e6:.0f} MB)", flush=True)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
        done = 0
        while block := r.read(1 << 20):
            f.write(block)
            done += len(block)
            if done % (50 << 20) < (1 << 20):
                print(f"  {done / 1e6:.0f} MB", flush=True)
    if sha256(tmp) != info["sha256"]:
        tmp.unlink()
        sys.exit(f"{name}: checksum mismatch, download discarded")
    tmp.replace(dest)


def unpack(name, info, src, force):
    allowed = [PurePosixPath(f) for f in info["folders"]]
    new = kept = 0
    with zipfile.ZipFile(src) as zf:
        for m in zf.infolist():
            p = PurePosixPath(m.filename)
            if m.is_dir():
                continue
            if p.is_absolute() or ".." in p.parts or not any(p.parent == a or a in p.parents for a in allowed):
                sys.exit(f"{name}: unexpected path {m.filename!r}, stopping")
            target = ROOT.joinpath(*p.parts)
            if target.exists() and not force:
                kept += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(m) as s, open(target, "wb") as d:
                while block := s.read(1 << 20):
                    d.write(block)
            new += 1
    print(f"{name}: {new} files written, {kept} existing kept")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    names = args or list(MAN["bundles"])
    store = ROOT / ".data_download"
    store.mkdir(exist_ok=True)
    for name in names:
        info = MAN["bundles"].get(name) or sys.exit(f"unknown bundle {name}; have {list(MAN['bundles'])}")
        dest = store / name
        download(name, info, dest)
        unpack(name, info, dest, force)
    print("done. Source:", MAN["source"])


if __name__ == "__main__":
    main()
