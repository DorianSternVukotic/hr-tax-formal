"""Narodne novine (Croatian Official Gazette) client.

Standard library only. Caches responses under data/raw/ and stays under the
documented limit of 3 requests per second.

Not cached, so that a later live run fetches them again:
- an empty response: an issue listing with no acts, or an act page without
  text (NN publishes the PDF before the HTML);
- the current year's list of issues (it grows with every issue).
With NN_OFFLINE=1 every call reads the cache as before (whatever is there, empty
or stale) and raises FileNotFoundError for anything not cached.
"""
from __future__ import annotations

import datetime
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
from typing import Callable

BASE = "https://narodne-novine.nn.hr"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = "Croatian legislation research crawler (python-urllib)"
_MIN_INTERVAL = 0.4  # seconds between live requests (< 3/s)
_last = 0.0
_lock = threading.Lock()  # one shared slot clock for all fetch threads

ELI = "http://data.europa.eu/eli/ontology#"


def _cache_path(key: str, suffix: str) -> Path:
    h = hashlib.sha1(key.encode()).hexdigest()[:16]
    safe = re.sub(r"[^A-Za-z0-9]+", "_", key.replace(BASE, ""))[-80:]
    return RAW / f"{safe}_{h}{suffix}"


OFFLINE = os.environ.get("NN_OFFLINE") == "1"  # analysis runs: never touch the network
RETRIES = 3   # retries after a 429/5xx or network error; a fetch script may set 0 to stop at the first refusal


def _request(url: str, data: bytes | None = None, ctype: str | None = None) -> bytes:
    global _last
    if OFFLINE:
        raise FileNotFoundError(f"NN_OFFLINE=1 and not cached: {url}")
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    if ctype:
        req.add_header("Content-Type", ctype)
    for attempt in range(RETRIES + 1):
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
            if e.code in (429, 500, 502, 503, 504) and attempt < RETRIES:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.HTTPException):
            if attempt < RETRIES:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def _write_cache(p: Path, body: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{threading.get_ident()}.part")
    tmp.write_bytes(body)
    os.replace(tmp, p)   # atomic: readers never see a half-written cache file


Check = Callable[[bytes], bool]


def get(url: str, suffix: str = ".html", ok: Check | None = None) -> bytes:
    """Cached GET. `ok(body)` says whether a response is worth keeping: a body that
    fails it is returned but not cached, and a cached body that fails it (written
    before this check existed) is fetched again, unless NN_OFFLINE=1."""
    p = _cache_path(url, suffix)
    if p.exists():
        body = p.read_bytes()
        if OFFLINE or ok is None or ok(body):
            return body
    body = _request(url)
    if ok is None or ok(body):
        _write_cache(p, body)
    return body


def post_json(path: str, payload: dict, ok: Callable[[object], bool] | None = None):
    """Cached POST of a JSON payload; `ok(parsed)` as in get()."""
    key = BASE + path + "?" + json.dumps(payload, sort_keys=True)
    p = _cache_path(key, ".json")
    if p.exists():
        out = json.loads(p.read_text(encoding="utf-8"))
        if OFFLINE or ok is None or ok(out):
            return out
    body = _request(BASE + path, json.dumps(payload).encode(), "application/json")
    out = json.loads(body.decode("utf-8"))
    if ok is None or ok(out):
        _write_cache(p, body)
    return out


def _nonempty_list(x) -> bool:
    return isinstance(x, list) and len(x) > 0


_SCRIPT_STYLE = re.compile(r"<(script|style)\b.*?</\1>|<!--.*?-->", re.S | re.I)
_TAG = re.compile(r"<[^>]+>|&[a-z#0-9]+;", re.I)


def has_text(body: bytes) -> bool:
    """True if an act page carries the act's text (at least 20 letters in the
    sl-content block). Pages without it, e.g. while only the PDF is out, have no
    sl-content block (NN shows 'Greška u prikazu.': 5 of 32,402 cached pages in
    Dec 2026) or an empty one."""
    t = body.decode("utf-8", "replace")
    i = t.find('class="sl-content"')
    if i < 0:
        return False
    seg = t[i:]
    for end_mark in ("Dio NN:", 'id="footer"'):   # metadata box, then footer, follow the text
        j = seg.find(end_mark)
        if j > 0:
            seg = seg[:j]
    seg = _TAG.sub(" ", _SCRIPT_STYLE.sub(" ", seg[seg.find(">") + 1:]))
    return len(re.findall(r"\w", seg)) >= 20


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
    old = int(eid.split("/", 1)[0]) < 2015
    if neg.exists() and (OFFLINE or old):
        return metadata_from_html(eid)
    try:
        body = get(eli_url(eid) + "/json-ld", ".jsonld")
    except FileNotFoundError:   # offline and not cached: the HTML still gives title and date
        return metadata_from_html(eid)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        if old:   # remember the 404 only where it is final: acts before 2015 have no ELI metadata
            neg.parent.mkdir(parents=True, exist_ok=True)
            neg.write_bytes(b"")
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
    """The act page. A page without the act's text yet is returned but not cached."""
    return get(eli_url(eid) + "/hrv/html", ".html", ok=has_text).decode("utf-8")


def _this_year() -> int:
    return datetime.date.today().year


def editions(year: int) -> list[int]:
    """Issue numbers of the official part (SL) for `year`, from the NN API (2015 on;
    the list can have gaps).

    The current year's list is always fetched live and never cached. A past year's
    list is cached under its own name (.final.json), written only once the year is
    over, so a list cached while its year was still running (the old .json file) is
    not trusted online. NN_OFFLINE=1 reads the cache as before: the .final.json file,
    else the old .json file (which may be stale), else FileNotFoundError."""
    payload = {"part": "SL", "year": year}
    key = BASE + "/api/editions?" + json.dumps(payload, sort_keys=True)
    final, legacy = _cache_path(key, ".final.json"), _cache_path(key, ".json")
    closed = year < _this_year()
    if final.exists() and (closed or OFFLINE):
        return json.loads(final.read_text(encoding="utf-8"))
    if OFFLINE:
        if legacy.exists():
            return json.loads(legacy.read_text(encoding="utf-8"))
        raise FileNotFoundError(f"NN_OFFLINE=1 and not cached: editions {year}")
    body = _request(BASE + "/api/editions", json.dumps(payload).encode(), "application/json")
    out = json.loads(body.decode("utf-8"))
    if closed and _nonempty_list(out):
        _write_cache(final, body)
    return out


def last_issue(year: int) -> int:
    """Number of the last issue of the official part (category 1) in `year`, live from
    /ajax/getEditionMaxNumber.aspx; never cached. Fallback when editions() fails."""
    if OFFLINE:
        raise FileNotFoundError(f"NN_OFFLINE=1: last_issue {year} is never cached")
    body = _request(f"{BASE}/ajax/getEditionMaxNumber.aspx?category=1&year={int(year)}")
    m = re.search(r"\d+", body.decode("utf-8", "replace"))
    if not m:
        raise ValueError(f"getEditionMaxNumber {year}: no number in {body[:80]!r}")
    return int(m.group(0))


def acts(year: int, number: int) -> list[str]:
    """Act numbers in one issue (2015 on). An empty answer is not cached."""
    return post_json("/api/acts", {"part": "SL", "year": year, "number": number}, ok=_nonempty_list)


def find_in_issue(year: int, number: int, title_re: str) -> list[dict]:
    """Scan one gazette issue and return acts whose title matches."""
    found = []
    for a in acts(year, number):
        md = metadata(f"{year}/{number}/{a}")
        if re.search(title_re, md.get("title", ""), re.I):
            found.append(md)
    return found
