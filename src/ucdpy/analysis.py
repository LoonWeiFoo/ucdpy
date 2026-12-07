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
    """Events and best-estimate fatalities per calendar month.

    Months with no events are filled with zeros, so the series is ready to plot or model.
    ``by`` splits the counts (default: type of violence); pass ``None`` for totals.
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
    """Annual World Bank indicator for one country, as columns ``year`` and ``value``."""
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
    """Actors ranked by the fatalities in events they were party to (side A or side B)."""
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
    """Events within ``radius_km`` of a point (great-circle distance), with a ``distance_km`` column.

    Useful for measuring conflict exposure around a survey respondent's location.
    """
    lat1, lon1 = np.radians(lat), np.radians(lon)
    lat2, lon2 = np.radians(events["latitude"].astype(float)), np.radians(events["longitude"].astype(float))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    dist = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
    out = events.assign(distance_km=dist)
    return out[out["distance_km"] <= radius_km].sort_values("distance_km").reset_index(drop=True)
