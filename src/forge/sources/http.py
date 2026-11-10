"""Polite HTTP fetching: robots.txt, per-host rate limit, on-disk cache, conditional refresh, backoff.

The cache lives under <cache>/http/ (never committed). Each entry stores the body and a small
metadata file with the URL, retrieval date, ETag and Last-Modified. A cached page is reused
without touching the network unless refresh=True, in which case it is revalidated with a
conditional request and only re-downloaded if it changed.
"""
from __future__ import annotations

import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse

import requests

from ..util import now_iso, read_json, sha256_text, write_json

USER_AGENT = "olympiad-forge/0.1 (private research tool; low request rate)"


class FetchRefused(Exception):
    """robots.txt or source configuration does not allow this request."""


class FetchFailed(Exception):
    pass


class Fetcher:
    def __init__(self, cache_dir: Path, min_interval_s: float = 3.0, max_tries: int = 4,
                 session: requests.Session | None = None, sleep=time.sleep, clock=time.monotonic):
        self.cache = Path(cache_dir) / "http"
        self.min_interval = float(min_interval_s)
        self.max_tries = max_tries
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.sleep, self.clock = sleep, clock
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.network_requests = 0

    # --- robots ------------------------------------------------------------------------------
    def allowed(self, url: str) -> bool:
        parts = urlparse(url)
        host = f"{parts.scheme}://{parts.netloc}"
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._wait(parts.netloc)
                resp = self.session.get(host + "/robots.txt", timeout=30)
                self.network_requests += 1
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                    self._robots[host] = rp
                elif resp.status_code in (401, 403):
                    self._robots[host] = None           # access to robots denied: treat as disallow
                else:
                    rp.parse([])
                    self._robots[host] = rp
            except requests.RequestException:
                self._robots[host] = None
        rp = self._robots[host]
        return rp is not None and rp.can_fetch(USER_AGENT, url)

    # --- cache -------------------------------------------------------------------------------
    def _paths(self, url: str) -> tuple[Path, Path]:
        key = sha256_text(url)[:32]
        return self.cache / f"{key}.body", self.cache / f"{key}.json"

    def _wait(self, host: str) -> None:
        last = self._last.get(host)
        if last is not None:
            delay = self.min_interval - (self.clock() - last)
            if delay > 0:
                self.sleep(delay)
        self._last[host] = self.clock()

    def get(self, url: str, refresh: bool = False, binary: bool = False) -> dict:
        """Return {"content": bytes|str, "meta": {...}, "from_cache": bool, "changed": bool}."""
        body_path, meta_path = self._paths(url)
        meta = read_json(meta_path)
        if meta and body_path.exists() and not refresh:
            return self._result(body_path, meta, binary, from_cache=True, changed=False)
        if not self.allowed(url):
            raise FetchRefused(f"robots.txt does not allow fetching {url}")
        headers = {}
        if meta and body_path.exists():
            if meta.get("etag"):
                headers["If-None-Match"] = meta["etag"]
            if meta.get("last_modified"):
                headers["If-Modified-Since"] = meta["last_modified"]
        host = urlparse(url).netloc
        backoff = max(self.min_interval, 2.0)
        last_error = ""
        for attempt in range(1, self.max_tries + 1):
            self._wait(host)
            try:
                resp = self.session.get(url, headers=headers, timeout=60)
                self.network_requests += 1
            except requests.RequestException as e:
                last_error = f"{type(e).__name__}: {e}"
                self.sleep(backoff)
                backoff *= 2
                continue
            if resp.status_code == 304 and meta:
                meta["checked"] = now_iso()
                write_json(meta_path, meta)
                return self._result(body_path, meta, binary, from_cache=True, changed=False)
            if resp.status_code == 200:
                old_sha = (meta or {}).get("sha256")
                body_path.parent.mkdir(parents=True, exist_ok=True)
                body_path.write_bytes(resp.content)
                import hashlib
                sha = hashlib.sha256(resp.content).hexdigest()
                meta = {"url": url, "final_url": resp.url, "retrieved": now_iso(), "checked": now_iso(),
                        "etag": resp.headers.get("ETag", ""), "last_modified": resp.headers.get("Last-Modified", ""),
                        "content_type": resp.headers.get("Content-Type", ""), "sha256": sha, "bytes": len(resp.content)}
                write_json(meta_path, meta)
                return self._result(body_path, meta, binary, from_cache=False, changed=sha != old_sha)
            if resp.status_code in (429, 500, 502, 503, 504):
                retry_after = resp.headers.get("Retry-After", "")
                wait = float(retry_after) if retry_after.isdigit() else backoff
                last_error = f"HTTP {resp.status_code}"
                self.sleep(min(wait, 300))
                backoff *= 2
                continue
            raise FetchFailed(f"HTTP {resp.status_code} for {url}")
        raise FetchFailed(f"gave up on {url} after {self.max_tries} tries ({last_error})")

    def _result(self, body_path: Path, meta: dict, binary: bool, from_cache: bool, changed: bool) -> dict:
        raw = body_path.read_bytes()
        content = raw if binary else raw.decode("utf-8", errors="replace")
        return {"content": content, "meta": meta, "from_cache": from_cache, "changed": changed}
