"""Optional on-disk cache of UCDP responses: one JSON file per request.

Stable yearly releases (e.g. ``26.1``) never change, so their files are kept until
you clear the cache. Candidate releases (e.g. ``26.0.10``) expire after
``candidate_ttl`` seconds as a safety net, in case UCDP revises one in place.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlencode, urlparse

DEFAULT_CANDIDATE_TTL = 7 * 24 * 60 * 60  # one week, in seconds
STABLE_VERSION = re.compile(r"\d{2}\.1")  # yearly releases: "25.1", "26.1"


def default_cache_dir() -> Path:
    """``$UCDP_CACHE_DIR`` if set, otherwise ``~/.cache/ucdpy`` (outside any project folder)."""
    return Path(os.environ.get("UCDP_CACHE_DIR", Path.home() / ".cache" / "ucdpy"))


class ResponseCache:
    """Store and look up UCDP JSON responses by request URL.

    Parameters
    ----------
    folder : str or Path, optional
        Where to keep the files. Defaults to :func:`default_cache_dir`.
    candidate_ttl : float
        Seconds before a cached candidate-version response expires.
    """

    def __init__(self, folder: str | Path | None = None, candidate_ttl: float = DEFAULT_CANDIDATE_TTL):
        self.folder = Path(folder) if folder else default_cache_dir()
        self.candidate_ttl = candidate_ttl

    @staticmethod
    def key(url: str, params: dict | None = None) -> str:
        """SHA-256 of the full request URL. The token is a header, so it is never part of the key."""
        full = f"{url}?{urlencode(sorted(params.items()))}" if params else url
        return hashlib.sha256(full.encode("utf-8")).hexdigest()

    @staticmethod
    def is_stable(url: str) -> bool:
        """True for a yearly release, read from the last part of the URL path (``/api/<resource>/<version>``)."""
        version = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
        return bool(STABLE_VERSION.fullmatch(version))

    def _path(self, url: str, params: dict | None) -> Path:
        return self.folder / f"{self.key(url, params)}.json"

    def get(self, url: str, params: dict | None = None) -> dict | None:
        """Return the cached response, or ``None`` if there is none or it has expired."""
        path = self._path(url, params)
        if not path.exists():
            return None
        age = time.time() - path.stat().st_mtime
        if not self.is_stable(url) and age > self.candidate_ttl:
            path.unlink(missing_ok=True)
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def set(self, url: str, params: dict | None, payload: dict) -> None:
        """Save a response. Written to a temporary file first, so a crash never leaves half a file."""
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self._path(url, params)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        tmp.replace(path)

    def clear(self) -> int:
        """Delete every cached response and return how many files were removed."""
        if not self.folder.exists():
            return 0
        files = list(self.folder.glob("*.json"))
        for f in files:
            f.unlink(missing_ok=True)
        return len(files)
