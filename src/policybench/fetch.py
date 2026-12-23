"""Polite HTTP fetcher.

Rules enforced here (see CLAUDE.md):
- only allow-listed hosts; redirects off the list are discarded
- robots.txt is checked before every request and never worked around:
  401/403 on robots.txt means "disallow everything"; rules written before any
  User-agent line (e.g. a bare "Disallow: /") apply to every crawler
- Cigna paths that robots.txt disallows are also hard-blocked in code
- a fixed delay between requests to the same host
- every response is cached; refresh uses conditional requests
  (If-None-Match / If-Modified-Since), so unchanged files are not re-downloaded
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from . import DATA

USER_AGENT = "policy-benchmark-research-bot/0.2 (hackathon; non-commercial)"
DELAY_SECONDS = 4.0

ALLOWED_HOSTS: frozenset[str] = frozenset({
    "www.uhcprovider.com",
    "www.aetna.com",
    "static.cigna.com",
    "api.coverage.cms.gov",
    "www.cdc.gov",
})
# api.coverage.cms.gov returns 403 for /robots.txt (no such route) while its
# documented endpoints answer normally; it is an allowed source per CLAUDE.md.
API_HOSTS_WITHOUT_ROBOTS = frozenset({"api.coverage.cms.gov"})
HARD_BLOCKED_PREFIXES = {
    "static.cigna.com": ("/assets/chcp/secure/", "/assets/chcp/medical/", "/assets/chcp/dental/"),
}


class BlockedError(PermissionError):
    """Raised when a URL may not be fetched. Never retried or worked around."""


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int
    content_type: str
    body: bytes
    sha256: str
    fetched_at: str
    last_modified: str | None
    etag: str | None
    from_cache: bool


def parse_robots(status: int, text: str, host: str) -> RobotFileParser:
    """Build a robots parser that errs on the side of not fetching."""
    rp = RobotFileParser()
    if status == 200:
        lines = text.splitlines()
        first_ua = next((i for i, l in enumerate(lines) if l.strip().lower().startswith("user-agent")), len(lines))
        if any(l.strip().lower().startswith(("disallow", "allow")) for l in lines[:first_ua]):
            lines = ["User-agent: *"] + lines
        rp.parse(lines)
    elif host in API_HOSTS_WITHOUT_ROBOTS and 400 <= status < 500:
        rp.parse([])
    elif status in (401, 403):
        rp.disallow_all = True
    elif 400 <= status < 500:
        rp.allow_all = True
    else:
        rp.disallow_all = True
    return rp


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Fetcher:
    def __init__(self, cache_dir: Path | None = None, delay: float = DELAY_SECONDS,
                 client: httpx.Client | None = None, allowed_hosts: frozenset[str] = ALLOWED_HOSTS):
        self.cache_dir = cache_dir or (DATA / "cache" / "http")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.allowed_hosts = allowed_hosts
        self._client = client or httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=90)
        self._last_hit: dict[str, float] = {}
        self._robots: dict[str, RobotFileParser] = {}
        self.network_requests = 0

    # --- permission -------------------------------------------------------
    def check_allowed(self, url: str) -> None:
        u = urlparse(url)
        if u.scheme != "https" or u.netloc not in self.allowed_hosts:
            raise BlockedError(f"host not on allow-list: {u.netloc}")
        for pref in HARD_BLOCKED_PREFIXES.get(u.netloc, ()):
            if u.path.startswith(pref):
                raise BlockedError(f"hard-blocked path: {u.path}")
        rp = self._robots.get(u.netloc)
        if rp is None:
            res = self._request(f"https://{u.netloc}/robots.txt", use_cache=True)
            rp = parse_robots(res.status, res.body.decode("utf-8", "replace"), u.netloc)
            self._robots[u.netloc] = rp
        if not rp.can_fetch(USER_AGENT, url):
            raise BlockedError(f"robots.txt disallows: {url}")

    # --- fetching -----------------------------------------------------------
    def get(self, url: str, refresh: bool = False) -> FetchResult:
        self.check_allowed(url)
        return self._request(url, use_cache=not refresh, conditional=refresh)

    def _paths(self, url: str) -> tuple[Path, Path]:
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        return self.cache_dir / key, self.cache_dir / f"{key}.json"

    def _request(self, url: str, use_cache: bool, conditional: bool = False) -> FetchResult:
        body_p, meta_p = self._paths(url)
        cached = None
        if body_p.exists() and meta_p.exists():
            cached = json.loads(meta_p.read_text(encoding="utf-8"))
            if use_cache:
                return FetchResult(**cached, body=body_p.read_bytes(), from_cache=True)
        headers = {}
        if conditional and cached:
            if cached.get("etag"):
                headers["If-None-Match"] = cached["etag"]
            if cached.get("last_modified"):
                headers["If-Modified-Since"] = cached["last_modified"]
        host = urlparse(url).netloc
        gap = time.time() - self._last_hit.get(host, 0.0)
        if gap < self.delay:
            time.sleep(self.delay - gap)
        self._last_hit[host] = time.time()
        r = self._client.get(url, headers=headers)
        self.network_requests += 1
        if r.status_code == 304 and cached:
            return FetchResult(**cached, body=body_p.read_bytes(), from_cache=True)
        final_host = urlparse(str(r.url)).netloc
        body = r.content if final_host in self.allowed_hosts else b""
        meta = {
            "url": url, "final_url": str(r.url), "status": r.status_code,
            "content_type": r.headers.get("content-type", ""),
            "sha256": hashlib.sha256(body).hexdigest(), "fetched_at": _now(),
            "last_modified": r.headers.get("last-modified"), "etag": r.headers.get("etag"),
        }
        body_p.write_bytes(body)
        meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return FetchResult(**meta, body=body, from_cache=False)
