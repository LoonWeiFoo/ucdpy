"""Deterministic analysis functions on top of UCDP GED events.

Everything here is plain pandas/NumPy arithmetic on fields UCDP publishes, plus one
join with the World Bank Indicators API (public, no key). No model classifies events,
so every number can be traced back to UCDP records.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import requests

WORLD_BANK_URL = "https://api.worldbank.org/v2/country/{iso3}/indicator/{indicator}"
EARTH_RADIUS_KM = 6371.0088


def monthly_fatalities(events: pd.DataFrame, by: str | None = "violence_label") -> pd.DataFrame:
    """Count events and sum best-estimate fatalities per calendar month.

    Months with no events are filled with zeros, so the series has no gaps and is
    ready to plot or model.

    Parameters
    ----------
    events : pandas.DataFrame
        GED events, e.g. from :meth:`UCDPClient.get_events`. Needs the columns
        ``id``, ``date_start`` and ``best``, plus the ``by`` column if given.
    by : str or None, default "violence_label"
        Column to split each month by. ``None`` gives one total per month.

    Returns
    -------
    pandas.DataFrame
        Columns ``month`` (first day of the month), the ``by`` column if given,
        ``events`` and ``fatalities``. Empty if ``events`` is empty.

    Raises
    ------
    KeyError
        If a required column is missing.

    Examples
    --------
    >>> events = UCDPClient().get_events(country=625, start="2025-01-01")
    >>> monthly_fatalities(events).head()
    >>> monthly_fatalities(events, by=None)  # one total per month
    """
    if events.empty:
        return pd.DataFrame(columns=["month", "events", "fatalities"])
    df = events.copy()
    df["month"] = pd.to_datetime(df["date_start"]).dt.to_period("M").dt.to_timestamp()
    keys = ["month"] + ([by] if by else [])
    out = (
        df.groupby(keys)
        .agg(events=("id", "size"), fatalities=("best", "sum"))
        .reset_index()
    )
    full_months = pd.date_range(out["month"].min(), out["month"].max(), freq="MS")
    if by:
        idx = pd.MultiIndex.from_product([full_months, out[by].unique()], names=keys)
    else:
        idx = pd.Index(full_months, name="month")
    return out.set_index(keys).reindex(idx, fill_value=0).reset_index()


def world_bank_indicator(
    iso3: str, indicator: str = "SP.POP.TOTL", start: int = 1989, end: int = 2030,
    session: requests.Session | None = None,
) -> pd.DataFrame:
    """Download one annual World Bank indicator for one country.

    Uses the public World Bank Indicators API, which needs no key. Years the World
    Bank reports as missing are left out.

    Parameters
    ----------
    iso3 : str
        ISO 3166 alpha-3 country code, e.g. ``"SDN"`` for Sudan.
    indicator : str, default "SP.POP.TOTL"
        World Bank indicator code. The default is total population.
    start, end : int, default 1989, 2030
        First and last year to request.
    session : requests.Session, optional
        Session to send the request with (lets tests pass a fake one).

    Returns
    -------
    pandas.DataFrame
        Columns ``year`` (int) and ``value``, sorted by year. Empty if there is no data.

    Raises
    ------
    requests.HTTPError
        If the World Bank API returns an error status.

    Examples
    --------
    >>> world_bank_indicator("SDN").tail(3)
    >>> world_bank_indicator("KEN", "NY.GDP.PCAP.CD", start=2010)
    """
    http = session or requests
    resp = http.get(
        WORLD_BANK_URL.format(iso3=iso3, indicator=indicator),
        params={"format": "json", "date": f"{start}:{end}", "per_page": 1000},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    records = payload[1] if len(payload) > 1 and payload[1] else []
    df = pd.DataFrame(
        {"year": int(r["date"]), "value": r["value"]} for r in records if r["value"] is not None
    )
    return df.sort_values("year").reset_index(drop=True) if not df.empty else df


def fatalities_per_100k(
    events: pd.DataFrame, iso3: str, session: requests.Session | None = None
) -> pd.DataFrame:
    """Annual fatality rate per 100,000 people: UCDP deaths joined to World Bank population.

    Years where the World Bank has no population figure are kept, with a missing rate,
    rather than silently dropped.

    Parameters
    ----------
    events : pandas.DataFrame
        GED events for one country. Needs the columns ``year``, ``id`` and ``best``.
    iso3 : str
        ISO 3166 alpha-3 code of the same country, e.g. ``"SDN"``. Note this is a
        different code system from UCDP's Gleditsch & Ward codes (Sudan is ``625``).
    session : requests.Session, optional
        Session for the World Bank request.

    Returns
    -------
    pandas.DataFrame
        One row per year: ``year``, ``events``, ``fatalities``, ``population`` and
        ``per_100k``.

    Raises
    ------
    KeyError
        If a required column is missing.
    requests.HTTPError
        If the World Bank API returns an error status.

    Examples
    --------
    >>> events = UCDPClient().get_events(country=625, start="2015-01-01")
    >>> fatalities_per_100k(events, iso3="SDN")
    """
    deaths = events.groupby("year", as_index=False).agg(
        events=("id", "size"), fatalities=("best", "sum")
    )
    pop = world_bank_indicator(iso3, "SP.POP.TOTL", session=session).rename(
        columns={"value": "population"}
    )
    out = deaths.merge(pop, on="year", how="left")
    out["per_100k"] = out["fatalities"] / out["population"] * 1e5
    return out


def top_actors(events: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Rank actors by the fatalities in events they took part in, on either side.

    Each event counts once for its side A actor and once for its side B actor, so the
    totals across actors add up to more than the total fatalities.

    Parameters
    ----------
    events : pandas.DataFrame
        GED events. Needs the columns ``side_a``, ``side_b``, ``id`` and ``best``.
    n : int, default 10
        How many actors to return.

    Returns
    -------
    pandas.DataFrame
        Columns ``actor``, ``events`` and ``fatalities``, highest fatalities first.

    Raises
    ------
    KeyError
        If a required column is missing.

    Examples
    --------
    >>> events = UCDPClient().get_events(country=625, start="2025-01-01")
    >>> top_actors(events, n=5)
    """
    long = pd.concat(
        [
            events[["side_a", "best", "id"]].rename(columns={"side_a": "actor"}),
            events[["side_b", "best", "id"]].rename(columns={"side_b": "actor"}),
        ]
    )
    return (
        long.groupby("actor")
        .agg(events=("id", "nunique"), fatalities=("best", "sum"))
        .sort_values("fatalities", ascending=False)
        .head(n)
        .reset_index()
    )


def events_near(
    events: pd.DataFrame, lat: float, lon: float, radius_km: float = 50
) -> pd.DataFrame:
    """Keep the events within ``radius_km`` of a point, nearest first.

    Distance is the great-circle (haversine) distance on a sphere of radius
    6,371 km. Useful for measuring conflict exposure around a place, such as a
    survey respondent's location.

    Parameters
    ----------
    events : pandas.DataFrame
        GED events. Needs the columns ``latitude`` and ``longitude``.
    lat, lon : float
        The point, in decimal degrees (latitude first).
    radius_km : float, default 50
        Maximum distance in kilometres, inclusive.

    Returns
    -------
    pandas.DataFrame
        The matching events with an added ``distance_km`` column, sorted by distance.

    Raises
    ------
    KeyError
        If ``latitude`` or ``longitude`` is missing.

    Examples
    --------
    >>> events = UCDPClient().get_events(country=625, start="2025-01-01")
    >>> events_near(events, lat=15.5007, lon=32.5599, radius_km=50)  # Khartoum
    """
    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(events["latitude"].astype(float)), np.radians(events["longitude"].astype(float))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    dist = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
    out = events.assign(distance_km=dist)
    return out[out["distance_km"] <= radius_km].sort_values("distance_km").reset_index(drop=True)
