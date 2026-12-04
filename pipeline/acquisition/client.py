"""Throttled, retrying HTTP GET client with a gzip raw-page store (stdlib only).

Every successful page is stored as ``<raw_dir>/<name>.json.gz`` wrapping the
response body with the request URL, UTC timestamp, HTTP status and the number of
429 retries. The gzip header uses mtime 0 so a stored file's sha256 is stable.
If the file already exists it is reused (no network call), which makes a same-day
re-run free and idempotent. No credential is ever added to a URL or logged.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

USER_AGENT = "eduintel-acquisition/1.0 (research map; keyless)"
RETRYABLE = {429, 500, 502, 503, 504}
FATAL_429_REASONS = {"daily_budget", "first_dollar"}


class FatalAPIError(RuntimeError):
    """Non-retryable API failure (client error or exhausted budget)."""


class BudgetExhausted(FatalAPIError):
    """OpenAlex answered 429 with a budget reason; stop and report, do not loop."""


@dataclass(frozen=True)
class Page:
    """One fetched (or cached) API page."""

    name: str
    url: str
    retrieved_at: str
    http_status: int
    retries_429: int
    body: Any
    stored_path: str
    sha256: str
    from_cache: bool


def utc_now_iso() -> str:
    """Current UTC time as ``YYYY-MM-DDTHH:MM:SSZ``."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    """sha256 hex digest of a file's bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_gz_json(path: Path, obj: Any) -> None:
    """Write ``obj`` as deterministic gzip JSON (mtime 0, sorted keys)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with open(path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=6) as gz:
            gz.write(data)


def _default_transport(url: str) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


class Fetcher:
    """Serial fetcher: ~1 request/s, exponential backoff, ``Retry-After`` honoured."""

    def __init__(
        self,
        raw_dir: Path,
        *,
        min_interval: float = 1.0,
        max_attempts: int = 6,
        transport: Callable[[str], tuple[int, dict[str, str], bytes]] = _default_transport,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.raw_dir = raw_dir
        self.min_interval = min_interval
        self.max_attempts = max_attempts
        self._transport = transport
        self._sleep = sleep
        self._clock = clock
        self._last = -1e9
        self.network_calls = 0

    def _throttle(self) -> None:
        wait = self.min_interval - (self._clock() - self._last)
        if wait > 0:
            self._sleep(wait)
        self._last = self._clock()

    def get_json(self, name: str, url: str) -> Page:
        """GET ``url`` and store it as ``<raw_dir>/<name>.json.gz`` (cached if present)."""
        path = self.raw_dir / f"{name}.json.gz"
        if path.exists():
            with gzip.open(path, "rb") as f:
                env = json.loads(f.read().decode("utf-8"))
            return Page(name, env["url"], env["retrieved_at"], env["http_status"], env["retries_429"],
                        env["body"], str(path), sha256_file(path), True)
        retries_429 = 0
        for attempt in range(self.max_attempts):
            self._throttle()
            self.network_calls += 1
            status, headers, raw = self._transport(url)
            if status == 200:
                body = json.loads(raw.decode("utf-8"))
                retrieved_at = utc_now_iso()
                write_gz_json(path, {"url": url, "retrieved_at": retrieved_at, "http_status": status,
                                     "retries_429": retries_429, "body": body})
                return Page(name, url, retrieved_at, status, retries_429, body, str(path),
                            sha256_file(path), False)
            detail: Any = raw[:300].decode("utf-8", "replace")
            if status == 429:
                retries_429 += 1
                try:
                    reason = json.loads(raw.decode("utf-8")).get("reason")
                except (ValueError, AttributeError):
                    reason = None
                if reason in FATAL_429_REASONS:
                    raise BudgetExhausted(f"HTTP 429 reason={reason}: {detail}")
            if status not in RETRYABLE:
                raise FatalAPIError(f"HTTP {status} for {name}: {detail}")
            ra = headers.get("Retry-After") or headers.get("retry-after")
            try:
                delay = float(ra) if ra else min(60.0, 2.0 ** attempt)
            except ValueError:
                delay = min(60.0, 2.0 ** attempt)
            self._sleep(max(delay, 1.0))
        raise FatalAPIError(f"gave up after {self.max_attempts} attempts for {name}")
