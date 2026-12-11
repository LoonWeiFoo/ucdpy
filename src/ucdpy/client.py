"""Thin, typed client for the UCDP API (https://ucdp.uu.se/apidocs/)."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

from .cache import DEFAULT_CANDIDATE_TTL, ResponseCache
from .exceptions import UCDPAuthError, UCDPNotFoundError, UCDPRateLimitError, UCDPRequestError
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
        Retries for server errors (5xx) and timeouts. Kept low on purpose: failed
        requests count toward UCDP's 5,000-requests-per-day quota.
    timeout : float
        Seconds to wait for UCDP before giving up on a request.
    cache : bool, str or Path
        ``False`` (default) for no cache, ``True`` for the default folder
        (``~/.cache/ucdpy`` or ``$UCDP_CACHE_DIR``), or a folder path.
        Cached responses are returned without a request, so they cost no quota.
    candidate_ttl : float
        Seconds before cached candidate-version data expires. Yearly releases never expire.
    max_requests : int, optional
        Hard budget of real requests for this client. The client stops *before*
        going over it. ``None`` means no limit.
    request_delay : float
        Minimum seconds between two real requests (e.g. between pages), to be polite
        to UCDP's server. Cache hits don't wait.
    """

    def __init__(
        self,
        token: str | None = None,
        version: str = DEFAULT_VERSION,
        pagesize: int = 1000,
        max_retries: int = 2,
        timeout: float = 30.0,
        session: requests.Session | None = None,
        cache: bool | str | Path = False,
        candidate_ttl: float = DEFAULT_CANDIDATE_TTL,
        max_requests: int | None = None,
        request_delay: float = 0.2,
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
        self.max_requests = max_requests
        self.request_delay = request_delay
        self._last_request = 0.0  # time.monotonic() of the last real request
        if cache:
            folder = None if cache is True else cache
            self.cache: ResponseCache | None = ResponseCache(folder, candidate_ttl)
        else:
            self.cache = None

    def clear_cache(self) -> int:
        """Delete all cached responses. Returns the number of files removed (0 if caching is off)."""
        return self.cache.clear() if self.cache else 0

    # ------------------------------------------------------------------ core
    def _wait_before_retry(self, resp: requests.Response | None, attempt: int) -> float:
        """Seconds to wait: UCDP's Retry-After header if it sent one, else 1, 2, 4... capped at 30."""
        retry_after = resp.headers.get("Retry-After") if resp is not None else None
        if isinstance(retry_after, str) and retry_after.isdigit():
            return min(float(retry_after), 60.0)
        return float(min(2**attempt, 30))

    def _get(self, url: str, params: dict | None = None) -> dict:
        """Send one GET (with cache, budget, politeness delay and retries) and return the JSON."""
        if self.cache is not None:
            cached = self.cache.get(url, params)
            if cached is not None:
                return cached  # no request made, so no quota used

        for attempt in range(self.max_retries + 1):
            if self.max_requests is not None and self.requests_made >= self.max_requests:
                raise UCDPRateLimitError(
                    f"Stopped before going over max_requests={self.max_requests}. "
                    "Narrow the query, turn on the cache, or raise max_requests."
                )
            wait = self.request_delay - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)

            try:
                self._last_request = time.monotonic()
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except requests.Timeout as exc:
                self.requests_made += 1  # it may have reached UCDP, so count it to be safe
                if attempt < self.max_retries:
                    time.sleep(self._wait_before_retry(None, attempt))
                    continue
                raise UCDPRequestError(f"UCDP did not answer within {self.timeout}s: {url}") from exc
            except requests.RequestException as exc:
                raise UCDPRequestError(f"Network error calling {url}: {exc}") from exc
            self.requests_made += 1

            if resp.status_code in (401, 403):
                raise UCDPAuthError("UCDP rejected the token (HTTP %s)." % resp.status_code)
            if resp.status_code == 404:
                raise UCDPNotFoundError(
                    f"HTTP 404 from {resp.url}. Check the resource name and version.", status_code=404
                )
            if resp.status_code == 429:
                raise UCDPRateLimitError("UCDP daily request quota reached (HTTP 429).")
            if resp.status_code >= 500 and attempt < self.max_retries:
                time.sleep(self._wait_before_retry(resp, attempt))
                continue
            if not resp.ok:
                raise UCDPRequestError(
                    f"HTTP {resp.status_code} from {resp.url}: {resp.text[:200]}", status_code=resp.status_code
                )
            payload = resp.json()
            if self.cache is not None:
                self.cache.set(url, params, payload)
            return payload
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
        """Georeferenced events from the UCDP GED dataset (``gedevents``).

        Every argument is optional; ``None`` means "don't filter on this". A list, tuple,
        set or ``range`` means *any of* these values.

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan, ``501`` for Kenya.
            Sent as ``Country``.
        start, end : str or datetime.date, optional
            Date range as ``"YYYY-MM-DD"`` (or a ``datetime.date``). Sent as ``StartDate``
            and ``EndDate``. Both are checked to be real dates, and ``start`` must not be
            after ``end``. UCDP applies both to each event's ``date_end``, so an event that
            began before ``start`` can still appear.
        type_of_violence : int or iterable of int, optional
            ``1`` state-based, ``2`` non-state, ``3`` one-sided. Any other value is rejected.
        actor : int or iterable of int, optional
            UCDP actor ID(s). Sent as ``Actor``.
        dyad : int or iterable of int, optional
            UCDP dyad ID(s). Sent as ``Dyad``.
        version : str, optional
            Dataset version, e.g. ``"26.1"`` (yearly) or ``"26.0.10"`` (monthly candidate).
            Defaults to the client's ``version`` (``"26.1"`` unless set when the client
            was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame; ``False`` returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per event. The DataFrame has parsed ``date_start``/``date_end``,
            ``Int64`` fatality columns (``best``, ``low``, ``high``...) and a readable
            ``violence_label`` column. An empty DataFrame if nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> events = client.get_events(country=625, start="2025-01-01", end="2025-01-31")
        >>> events[["date_start", "violence_label", "best"]].head()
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
        """Conflict-years from the UCDP/PRIO Armed Conflict Dataset (``ucdpprioconflict``).

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as the
            ``Country`` filter. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``.
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per conflict-year.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_conflicts(country=625, year=[2022, 2023, 2024])
        """
        return self.fetch("ucdpprioconflict", version, as_frame=as_frame, Country=country, Year=year)

    def get_dyads(self, country=None, year=None, version=None, as_frame=True):
        """Dyad-years from the UCDP Dyadic Dataset (``dyadic``).

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as the
            ``Country`` filter. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``.
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per dyad-year.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_dyads(country=625, year=[2022, 2023, 2024])
        """
        return self.fetch("dyadic", version, as_frame=as_frame, Country=country, Year=year)

    def get_battle_deaths(self, country=None, year=None, version=None, as_frame=True):
        """Battle-related deaths per dyad-year (``battledeaths``).

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as the
            ``Country`` filter. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``.
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per dyad-year, with ``bd_best``, ``bd_low`` and ``bd_high`` deaths.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_battle_deaths(country=625, year=[2022, 2023, 2024])
        """
        return self.fetch("battledeaths", version, as_frame=as_frame, Country=country, Year=year)

    def get_nonstate(self, country=None, year=None, version=None, as_frame=True):
        """Non-state conflict-years: fighting where neither side is a government (``nonstate``).

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as the
            ``Country`` filter. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``.
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per conflict-year, with ``best_fatality_estimate`` and its low/high bounds.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_nonstate(country=625, year=[2022, 2023, 2024])
        """
        return self.fetch("nonstate", version, as_frame=as_frame, Country=country, Year=year)

    def get_onesided(self, country=None, year=None, version=None, as_frame=True):
        """One-sided violence against civilians, per actor-year (``onesided``).

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as the
            ``Country`` filter. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``.
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per actor-year, with ``best_fatality_estimate`` and its low/high bounds.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_onesided(country=625, year=[2022, 2023, 2024])
        """
        return self.fetch("onesided", version, as_frame=as_frame, Country=country, Year=year)

    def get_organized_violence(self, country=None, year=None, version=None, as_frame=True):
        """Country-year totals of all organized violence (``organizedviolencecy``).

        ``country`` takes Gleditsch & Ward codes like the other methods. This resource's
        ``Country`` filter takes country *names*, so the code is sent as ``Country_Id``.

        When both ``country`` and ``year`` are given, only ``Country_Id`` is sent to UCDP
        and the years are kept locally. UCDP's server returns an SQL error (HTTP 400) for
        this resource when a country is combined with a long list of years (tested
        10 December 2026: Sudan with 2015-2024 fails, with 2023-2024 works). A country has
        about 35 rows in total, so this costs the same single request.

        Parameters
        ----------
        country : int or iterable of int, optional
            Gleditsch & Ward country code(s), e.g. ``625`` for Sudan. Sent as
            ``Country_Id``. A list, tuple, set or ``range`` means *any of* these.
        year : int or iterable of int, optional
            Calendar year(s), e.g. ``2024`` or ``range(2015, 2025)``. Sent as ``Year``
            when no ``country`` is given; otherwise applied locally (see above).
        version : str, optional
            Dataset version, e.g. ``"26.1"``. Defaults to the client's ``version``
            (``"26.1"`` unless set when the client was created).
        as_frame : bool, default True
            ``True`` returns a tidy DataFrame (see :func:`ucdpy.tidy.tidy`); ``False``
            returns UCDP's raw records unchanged.

        Returns
        -------
        pandas.DataFrame or list of dict
            One row per country-year, with state-based, non-state and one-sided death totals.
            ``year`` and fatality columns are ``Int64``. An empty DataFrame if
            nothing matches.

        Raises
        ------
        InvalidFilterError
            If a filter value has the wrong type (e.g. a string for ``country``). Raised
            before any request is sent.
        UCDPAuthError
            If UCDP rejects the token (HTTP 401/403).
        UCDPNotFoundError
            If UCDP has no such version (HTTP 404).
        UCDPRateLimitError
            If the daily quota or the client's ``max_requests`` budget is used up.
        UCDPRequestError
            For any other failed request (timeouts, server errors after retries).

        Examples
        --------
        >>> client = UCDPClient()
        >>> df = client.get_organized_violence(country=625, year=[2022, 2023, 2024])
        """
        resource = "organizedviolencecy"
        if country is None or year is None:
            return self.fetch(resource, version, as_frame=as_frame, Country_Id=country, Year=year)

        # Workaround for UCDP's server bug: check the years, send only the country,
        # then keep the requested years ourselves.
        years = sorted(year) if isinstance(year, (range, set, frozenset)) else year
        checked = validate_filters(resource, {"Year": years})["Year"]
        wanted = set(checked) if isinstance(checked, list) else {checked}
        rows = self.fetch(resource, version, as_frame=as_frame, Country_Id=country)
        if not as_frame:
            return [r for r in rows if int(r["year"]) in wanted]
        if rows.empty:
            return rows
        return rows[rows["year"].isin(wanted)].reset_index(drop=True)
