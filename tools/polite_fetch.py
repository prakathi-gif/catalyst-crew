"""Phase 1 source-verification fetcher.

Rules enforced here (see CLAUDE.md):
- only allow-listed hosts
- robots.txt checked before every request; disallowed URLs are never fetched
- Cigna /assets/chcp/secure/ is blocked even if robots.txt changes
- fixed delay between requests to the same host
- every response cached under .cache/ (git-ignored); cached copies are reused

Usage:
    python tools/polite_fetch.py robots
    python tools/polite_fetch.py get <url> [--text]
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "phase1"
CACHE.mkdir(parents=True, exist_ok=True)

USER_AGENT = "policy-benchmark-research-bot/0.1 (hackathon; non-commercial)"
DELAY_SECONDS = 4.0

ALLOWED_HOSTS = {
    "www.uhcprovider.com",
    "www.aetna.com",
    "static.cigna.com",
    "www.cms.gov",
    "cms.gov",
    "api.coverage.cms.gov",
    # backup payers: only used if a core payer has a gap
    "www.anthem.com",
    "www.humana.com",
    "provider.humana.com",   # official Humana provider site (index redirects here)
    "assets.humana.com",     # official Humana document host (no robots.txt: 404)
    # official replacements because www.cms.gov is blocked on our network
    # (approved by the owner 2026-12-23):
    # Checked 2026-12-23:
    #   ftp.cdc.gov       robots.txt "Disallow: /" -> script never downloads;
    #                     the owner downloads ICD-10-CM by hand in a browser
    #   www.cdc.gov       allowed (landing page only)
    #   clinicaltables.nlm.nih.gov  DNS fails on our network -> not used
    #   data.cms.gov      Access Denied (same block as www.cms.gov) -> not used
    "ftp.cdc.gov",
    "www.cdc.gov",
}
# api.coverage.cms.gov answers 403 for robots.txt (no such route) but its
# documented endpoints answer 200; it is an allowed source per CLAUDE.md.
API_HOSTS_WITHOUT_ROBOTS = {"api.coverage.cms.gov"}
HARD_BLOCKED_PREFIXES = {"static.cigna.com": ["/assets/chcp/secure/"]}

_last_hit: dict[str, float] = {}
_robots: dict[str, RobotFileParser] = {}


def _cache_path(url: str) -> Path:
    return CACHE / hashlib.sha256(url.encode()).hexdigest()[:24]


def _wait(host: str) -> None:
    gap = time.time() - _last_hit.get(host, 0)
    if gap < DELAY_SECONDS:
        time.sleep(DELAY_SECONDS - gap)
    _last_hit[host] = time.time()


def robots_for(host: str) -> tuple[RobotFileParser, str, int]:
    url = f"https://{host}/robots.txt"
    meta, body = _raw_get(url)
    rp = RobotFileParser()
    status = meta["status"]
    if status == 200:
        lines = body.decode("utf-8", "replace").splitlines()
        # Rules written before any User-agent line (e.g. ftp.cdc.gov's bare
        # "Disallow: /") are ignored by the stdlib parser. Honour their
        # intent by applying them to every crawler.
        first_ua = next((i for i, l in enumerate(lines) if l.strip().lower().startswith("user-agent")), len(lines))
        if any(l.strip().lower().startswith(("disallow", "allow")) for l in lines[:first_ua]):
            lines = ["User-agent: *"] + lines
        rp.parse(lines)
    elif host in API_HOSTS_WITHOUT_ROBOTS and 400 <= status < 500:
        rp.parse([])  # API gateway serves no robots.txt; endpoints verified to answer
    elif status in (401, 403):
        rp.disallow_all = True  # blocked: treat as disallow everything, never work around
    elif 400 <= status < 500:
        rp.allow_all = True  # no robots.txt (e.g. 404) means no restrictions
    else:
        rp.disallow_all = True  # 5xx or unknown: be safe
    _robots[host] = rp
    return rp, body.decode("utf-8", "replace"), meta["status"]


def _raw_get(url: str) -> tuple[dict, bytes]:
    p = _cache_path(url)
    meta_p = p.with_suffix(".json")
    if p.exists() and meta_p.exists():
        return json.loads(meta_p.read_text()), p.read_bytes()
    host = urlparse(url).netloc
    _wait(host)
    with httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=60) as c:
        r = c.get(url)
    final_host = urlparse(str(r.url)).netloc
    meta = {
        "url": url,
        "final_url": str(r.url),
        "status": r.status_code,
        "content_type": r.headers.get("content-type", ""),
        "last_modified": r.headers.get("last-modified"),
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sha256": hashlib.sha256(r.content).hexdigest(),
    }
    if final_host not in ALLOWED_HOSTS:
        meta["note"] = f"redirected off allow-list to {final_host}; body discarded"
        body = b""
    else:
        body = r.content
    p.write_bytes(body)
    meta_p.write_text(json.dumps(meta, indent=2))
    return meta, body


def get(url: str) -> tuple[dict, bytes]:
    u = urlparse(url)
    if u.scheme != "https" or u.netloc not in ALLOWED_HOSTS:
        raise PermissionError(f"host not on allow-list: {u.netloc}")
    for pref in HARD_BLOCKED_PREFIXES.get(u.netloc, []):
        if u.path.startswith(pref):
            raise PermissionError(f"hard-blocked path: {u.path}")
    rp = _robots.get(u.netloc) or robots_for(u.netloc)[0]
    if not rp.can_fetch(USER_AGENT, url):
        raise PermissionError(f"robots.txt disallows: {url}")
    return _raw_get(url)


def to_text(meta: dict, body: bytes) -> str:
    ct = meta.get("content_type", "")
    if "pdf" in ct or body[:4] == b"%PDF":
        import pymupdf
        doc = pymupdf.open(stream=body, filetype="pdf")
        return "\n".join(f"\n=== PAGE {i+1} ===\n" + pg.get_text() for i, pg in enumerate(doc))
    if "json" in ct:
        return body.decode("utf-8", "replace")
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(body, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    return soup.get_text("\n", strip=True)


if __name__ == "__main__":
    if sys.argv[1] == "robots":
        for h in sorted(ALLOWED_HOSTS):
            try:
                _, txt, st = robots_for(h)
                print(f"##### {h}  status={st}\n{txt[:3000]}\n")
            except Exception as e:  # noqa: BLE001
                print(f"##### {h}  ERROR {e!r}\n")
    elif sys.argv[1] == "get":
        m, b = get(sys.argv[2])
        print(json.dumps(m, indent=2))
        if "--text" in sys.argv:
            print(to_text(m, b)[:int(sys.argv[sys.argv.index("--text") + 1]) if len(sys.argv) > sys.argv.index("--text") + 1 else 20000])
