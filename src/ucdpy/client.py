"""Thin, typed client for the UCDP API (https://ucdp.uu.se/apidocs/)."""

from __future__ import annotations

import os
import time
from typing import Iterable

import pandas as pd
import requests

from .exceptions import UCDPAuthError, UCDPRateLimitError, UCDPRequestError
from .filters import validate_filters
from .tidy import tidy

BASE_URL = "https://ucdpapi.pcr.uu.se/api"
DEFAULT_VERSION = "26.1"  # UCDP releases a new version every year; override per client or per call
TOKEN_ENV_VAR = "UCDP_TOKEN"

TYPE_OF_VIOLENCE = {1: "state-based", 2: "non-state", 3: "one-sided"}


def _join(values: int | str | Iterable[int | str] | None) -> str | None:
    """UCDP takes comma-separated values (OR) for multi-value filters."""
    if values is None:
        return None
    if isinstance(values, (int, str)):
        return str(values)
    return ",".join(str(v) for v in values)


class UCDPClient:
    """Client for the UCDP API.

    Parameters
    ----------
    token : str, optional
        UCDP access token. Defaults to the ``UCDP_TOKEN`` environment variable.
    version : str
        Dataset version used when a method isn't given one (e.g. ``"26.1"``).
    pagesize : int
        Rows requested per page. Pagination follows ``NextPageUrl``, so this only
        trades off request count against response size.
    max_retries : int
        Retries for transient server errors. Kept low on purpose: failed requests
        count toward UCDP's 5,000-requests-per-day quota.
    """

    def __init__(
        self,
        token: str | None = None,
        version: str = DEFAULT_VERSION,
        pagesize: int = 1000,
        max_retries: int = 2,
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ) -> None:
        self.token = token or os.environ.get(TOKEN_ENV_VAR)
        if not self.token:
            raise UCDPAuthError(
                f"No UCDP token found. Pass token=... or set the {TOKEN_ENV_VAR} environment variable."
            )
        self.version = version
        self.pagesize = pagesize
        self.max_retries = max_retries
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"x-ucdp-access-token": self.token})
        self.requests_made = 0  # handy for tracking quota use in a session

    # ------------------------------------------------------------------ core
    def _get(self, url: str, params: dict | None = None) -> dict:
        for attempt in range(self.max_retries + 1):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                raise UCDPRequestError(f"Network error calling {url}: {exc}") from exc
            self.requests_made += 1

            if resp.status_code in (401, 403):
                raise UCDPAuthError("UCDP rejected the token (HTTP %s)." % resp.status_code)
            if resp.status_code == 429:
                raise UCDPRateLimitError("UCDP daily request quota reached (HTTP 429).")
            if resp.status_code >= 500 and attempt < self.max_retries:
                time.sleep(2**attempt)
                continue
            if not resp.ok:
                raise UCDPRequestError(f"HTTP {resp.status_code} from {resp.url}: {resp.text[:200]}")
            return resp.json()
        raise UCDPRequestError(f"Gave up on {url} after {self.max_retries + 1} attempts.")

    def fetch(
        self,
        resource: str,
        version: str | None = None,
        validate: bool = True,
        as_frame: bool = True,
        **filters,
    ) -> pd.DataFrame | list[dict]:
        """Fetch every page of ``resource`` matching ``filters`` as one DataFrame.

        Filters use UCDP's names (e.g. ``Country``, ``StartDate``, ``TypeOfViolence``),
        in any letter case. ``None`` values are dropped. Before any request is sent,
        the filters are checked with :func:`ucdpy.filters.validate_filters`, because
        UCDP silently ignores a misspelt filter and returns unfiltered data. Pass
        ``validate=False`` to send filters unchecked (e.g. a filter UCDP added after
        this release).

        By default the rows are returned as a tidy DataFrame (see :func:`ucdpy.tidy.tidy`).
        Pass ``as_frame=False`` to get UCDP's raw records, a list of dicts, unchanged.

        Raises
        ------
        InvalidFilterError
            If a filter name or value is not valid for ``resource``. No request is made.
        """
        url = f"{BASE_URL}/{resource}/{version or self.version}"
        supplied = {}
        for name, value in filters.items():
            if value is None:
                continue
            if isinstance(value, (range, set, frozenset)):
                value = sorted(value)  # the validator accepts lists and tuples
            supplied[name] = value
        if validate:
            supplied = validate_filters(resource, supplied)
        params = {k: _join(v) for k, v in supplied.items()}
        params.update(pagesize=self.pagesize, page=0)

        rows: list[dict] = []
        payload = self._get(url, params)
        rows.extend(payload.get("Result", []))
        # NextPageUrl already carries every query parameter, so later pages need none.
        while payload.get("NextPageUrl"):
            payload = self._get(payload["NextPageUrl"])
            rows.extend(payload.get("Result", []))

        return tidy(rows) if as_frame else rows

    # ------------------------------------------------------- typed endpoints
    def get_events(
        self,
        country: int | Iterable[int] | None = None,
        start: str | None = None,
        end: str | None = None,
        type_of_violence: int | Iterable[int] | None = None,
        actor: int | Iterable[int] | None = None,
        dyad: int | Iterable[int] | None = None,
        version: str | None = None,
        as_frame: bool = True,
    ) -> pd.DataFrame | list[dict]:
        """Georeferenced events from UCDP GED (``gedevents``).

        ``country`` takes Gleditsch & Ward codes (e.g. Kenya = 501).
        ``start``/``end`` are ``"YYYY-MM-DD"``. ``type_of_violence``: 1 state-based,
        2 non-state, 3 one-sided. The DataFrame is tidied and gets a readable
        ``violence_label`` column. ``as_frame=False`` returns the raw records instead.
        """
        df = self.fetch(
            "gedevents",
            version,
            as_frame=as_frame,
            Country=country,
            StartDate=start,
            EndDate=end,
            TypeOfViolence=type_of_violence,
            Actor=actor,
            Dyad=dyad,
        )
        if not as_frame or df.empty:
            return df
        if "type_of_violence" in df:
            df["violence_label"] = df["type_of_violence"].map(TYPE_OF_VIOLENCE)
        return df

    def get_conflicts(self, country=None, year=None, version=None, as_frame=True):
        """Conflict-years from the UCDP/PRIO Armed Conflict Dataset (``ucdpprioconflict``)."""
        return self.fetch("ucdpprioconflict", version, as_frame=as_frame, Country=country, Year=year)

    def get_dyads(self, country=None, year=None, version=None, as_frame=True):
        """Dyad-years from the UCDP Dyadic Dataset (``dyadic``)."""
        return self.fetch("dyadic", version, as_frame=as_frame, Country=country, Year=year)

    def get_battle_deaths(self, country=None, year=None, version=None, as_frame=True):
        """Dyad-year battle-related deaths (``battledeaths``)."""
        return self.fetch("battledeaths", version, as_frame=as_frame, Country=country, Year=year)

    def get_nonstate(self, country=None, year=None, version=None, as_frame=True):
        """Non-state conflict-years (``nonstate``)."""
        return self.fetch("nonstate", version, as_frame=as_frame, Country=country, Year=year)

    def get_onesided(self, country=None, year=None, version=None, as_frame=True):
        """One-sided violence dyad-years (``onesided``)."""
        return self.fetch("onesided", version, as_frame=as_frame, Country=country, Year=year)

    def get_organized_violence(self, country=None, year=None, version=None, as_frame=True):
        """Country-year totals of all organized violence (``organizedviolencecy``).

        ``country`` takes Gleditsch & Ward codes like the other methods. This resource
        filters codes with ``Country_Id`` (its ``Country`` filter takes names), so the
        code is sent as ``Country_Id``.
        """
        return self.fetch("organizedviolencecy", version, as_frame=as_frame, Country_Id=country, Year=year)
