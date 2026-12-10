"""Polite stdlib fetcher for the cross-check (zakon.hr etc.).

  python -I -X utf8 crosscheck/fetch.py <url>        -> prints cache path

* Caches every body under crosscheck/web/ (untrusted data; never executed).
* Reads and obeys robots.txt of each host before any other fetch.
* At most one request per 2.5 s per host; hard cap of 120 requests in total
  (counted in crosscheck/web/requests.log).
* Refuses narodne-novine.nn.hr and government hosts we must not contact.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
LOG = WEB / "requests.log"
STATE = WEB / "last_hit.json"
UA = "Mozilla/5.0 (compatible; generic-research-script/1.0)"
MIN_GAP = 2.5
CAP = 120
BANNED = ("narodne-novine.nn.hr", "nn.hr", "mfin.gov.hr", "porezna-uprava.gov.hr",
          "porezna.gov.hr", "sabor.hr")


def _count() -> int:
    return len(LOG.read_text(encoding="utf-8").splitlines()) if LOG.exists() else 0


def _raw(url: str) -> tuple[int, bytes]:
    host = urllib.parse.urlsplit(url).hostname or ""
    if any(host == b or host.endswith("." + b) for b in BANNED):
        sys.exit(f"refused: {host} is on the do-not-contact list")
    if _count() >= CAP:
        sys.exit("refused: request cap reached")
    st = json.loads(STATE.read_text()) if STATE.exists() else {}
    wait = MIN_GAP - (time.time() - st.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "hr,en"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            code, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read() or b""
    st[host] = time.time()
    STATE.write_text(json.dumps(st))
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')}\t{code}\t{len(body)}\t{url}\n")
    return code, body


def _path(url: str) -> Path:
    h = hashlib.sha1(url.encode()).hexdigest()[:16]
    return WEB / f"{h}.body"


def get(url: str) -> Path:
    p = _path(url)
    if p.exists():
        return p
    parts = urllib.parse.urlsplit(url)
    rob_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    rp_path = _path(rob_url)
    if not rp_path.exists():
        code, body = _raw(rob_url)
        rp_path.write_bytes(body if code == 200 else b"")
        (WEB / "index.tsv").open("a", encoding="utf-8").write(f"{rp_path.name}\t{code}\t{rob_url}\n")
    if url != rob_url:
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(rp_path.read_text(encoding="utf-8", errors="replace").splitlines())
        if not rp.can_fetch(UA, url):
            sys.exit(f"refused by robots.txt: {url}")
        code, body = _raw(url)
        if code != 200:
            sys.exit(f"HTTP {code}: {url}")
        p.write_bytes(body)
        (WEB / "index.tsv").open("a", encoding="utf-8").write(f"{p.name}\t{code}\t{url}\n")
    return p


if __name__ == "__main__":
    print(get(sys.argv[1]))
