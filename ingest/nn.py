"""Narodne novine (Croatian Official Gazette) client.

Standard library only. Caches every response under data/raw/ and stays under
the documented limit of 3 requests per second.
"""
from __future__ import annotations

import hashlib
import os
import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://narodne-novine.nn.hr"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = "hr-tax-formal research crawler (python-urllib)"
_MIN_INTERVAL = 0.4  # seconds between live requests (< 3/s)
_last = 0.0
_lock = threading.Lock()  # one shared slot clock for all fetch threads

ELI = "http://data.europa.eu/eli/ontology#"


def _cache_path(key: str, suffix: str) -> Path:
    h = hashlib.sha1(key.encode()).hexdigest()[:16]
    safe = re.sub(r"[^A-Za-z0-9]+", "_", key.replace(BASE, ""))[-80:]
    return RAW / f"{safe}_{h}{suffix}"


OFFLINE = os.environ.get("NN_OFFLINE") == "1"  # analysis runs: never touch the network


def _request(url: str, data: bytes | None = None, ctype: str | None = None) -> bytes:
    global _last
    if OFFLINE:
        raise FileNotFoundError(f"NN_OFFLINE=1 and not cached: {url}")
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    if ctype:
        req.add_header("Content-Type", ctype)
    for attempt in range(4):
        with _lock:   # reserve the next start slot: request starts are >= _MIN_INTERVAL apart across threads
            now = time.monotonic()
            slot = max(now, _last + _MIN_INTERVAL)
            _last = slot
        if slot > now:
            time.sleep(slot - now)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException):
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def get(url: str, suffix: str = ".html") -> bytes:
    p = _cache_path(url, suffix)
    if p.exists():
        return p.read_bytes()
    body = _request(url)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{threading.get_ident()}.part")
    tmp.write_bytes(body)
    os.replace(tmp, p)   # atomic: readers never see a half-written cache file
    return body


def post_json(path: str, payload: dict):
    key = BASE + path + "?" + json.dumps(payload, sort_keys=True)
    p = _cache_path(key, ".json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    body = _request(BASE + path, json.dumps(payload).encode(), "application/json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(body)
    return json.loads(body.decode("utf-8"))


def norm_eli(uri: str) -> str:
    """Return 'YYYY/issue/act' from any NN ELI URI (fixes the 'https:/' bug)."""
    m = re.search(r"eli/sluzbeni/(\d{4})/(\d+)/(\d+)", uri)
    if not m:
        raise ValueError(uri)
    return f"{m.group(1)}/{int(m.group(2))}/{int(m.group(3))}"


def eli_url(eid: str) -> str:
    return f"{BASE}/eli/sluzbeni/{eid}"


def metadata(eid: str) -> dict:
    """Parsed ELI JSON-LD: title, dates, type and relation lists.
    Acts published before 2015 have no ELI metadata; fall back to the HTML."""
    neg = _cache_path(eli_url(eid) + "/json-ld", ".jsonld404")
    if neg.exists():
        return metadata_from_html(eid)
    try:
        body = get(eli_url(eid) + "/json-ld", ".jsonld")
    except FileNotFoundError:   # offline and not cached: the HTML still gives title and date
        return metadata_from_html(eid)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        neg.parent.mkdir(parents=True, exist_ok=True)
        neg.write_bytes(b"")  # remember the 404: acts before 2015 have no ELI metadata
        return metadata_from_html(eid)
    raw = json.loads(body.decode("utf-8"))
    nodes = raw if isinstance(raw, list) else raw.get("@graph", [raw])
    out: dict = {"eli": eid, "rel": {}}
    for n in nodes:
        nid = n.get("@id", "")
        if not nid or "eli/sluzbeni" not in nid:
            continue
        try:
            if norm_eli(nid) != eid:
                continue
        except ValueError:
            continue
        for k, vals in n.items():
            if not k.startswith(ELI):
                continue
            name = k[len(ELI):]
            items = []
            for v in vals:
                if "@id" in v:
                    items.append(v["@id"])
                elif "@value" in v:
                    items.append(v["@value"])
            if name in ("title",):
                out["title"] = items[0]
            elif name in ("date_document", "date_publication", "number",
                          "first_date_entry_in_force", "date_no_longer_in_force"):
                out[name] = items[0]
            elif name == "type_document":
                out["type"] = items[0].rsplit("/", 1)[-1]
            else:
                rel = []
                for it in items:
                    try:
                        rel.append(norm_eli(it))
                    except ValueError:
                        rel.append(it)
                out["rel"][name] = sorted(set(rel))
    return out


def metadata_from_html(eid: str) -> dict:
    h = html(eid)
    out: dict = {"eli": eid, "rel": {}, "source": "html"}
    m = re.search(r"Datum tiskanog izdanja:\s*(?:<[^>]+>\s*)*(\d{1,2})\.(\d{1,2})\.(\d{4})", h)
    if m:
        out["date_publication"] = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    t = re.search(r"<title>(.*?)</title>", h, re.S)
    if t:
        out["title"] = re.sub(r"\s+", " ", re.sub(r"^.*?-\s*", "", t.group(1)).strip())
    global _TITLES
    if _TITLES is None:
        _TITLES = {}
        idx = ROOT / "data" / "nn_index.jsonl"
        if idx.exists():
            for line in idx.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                _TITLES[r["eli"]] = r["title"]
    if eid in _TITLES:
        out["title"] = _TITLES[eid]
    return out


_TITLES: dict | None = None


def html(eid: str) -> str:
    return get(eli_url(eid) + "/hrv/html", ".html").decode("utf-8")


def editions(year: int) -> list[int]:
    return post_json("/api/editions", {"part": "SL", "year": year})


def acts(year: int, number: int) -> list[str]:
    return post_json("/api/acts", {"part": "SL", "year": year, "number": number})


def find_in_issue(year: int, number: int, title_re: str) -> list[dict]:
    """Scan one gazette issue and return acts whose title matches."""
    found = []
    for a in acts(year, number):
        md = metadata(f"{year}/{number}/{a}")
        if re.search(title_re, md.get("title", ""), re.I):
            found.append(md)
    return found
