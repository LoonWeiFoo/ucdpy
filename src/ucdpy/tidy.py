"""Turn UCDP records into tidy DataFrames with the same names and types across resources."""

from __future__ import annotations

import re

import pandas as pd

# Columns that hold dates in at least one UCDP resource.
DATE_COLUMNS = {"date_start", "date_end", "start_date", "start_date2", "ep_end_date"}

# Fatality counts: "best", "low", "high" or "deaths" as a whole word inside the name, e.g.
# best (GED), bd_best (battledeaths), best_fatality_estimate (nonstate, onesided),
# deaths_a (GED), sb_total_deaths_best (organizedviolencecy).
FATALITY_PATTERN = re.compile(r"(?:^|_)(?:best|low|high|deaths)(?:_|$)")


def snake_case(name: str) -> str:
    """Lowercase a column name and join words with underscores (``side_b_Id`` -> ``side_b_id``)."""
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)  # camelCase -> camel_Case
    name = re.sub(r"[^0-9a-zA-Z]+", "_", name)  # spaces, dashes etc. -> _
    return name.strip("_").lower()


def tidy(records: list[dict]) -> pd.DataFrame:
    """Convert a list of UCDP records into a tidy DataFrame.

    - Column names are snake_case, so the same field is spelt the same way in every resource.
    - Date columns become ``datetime64`` (unparseable or blank values become ``NaT``).
    - ``year`` and every fatality column become the nullable integer dtype ``Int64``.
      UCDP returns these as strings in the yearly datasets; blanks become ``<NA>``.

    Parameters
    ----------
    records : list of dict
        The ``Result`` rows from one or more UCDP pages.

    Returns
    -------
    pandas.DataFrame
        One row per record. An empty list gives an empty DataFrame.
    """
    df = pd.DataFrame(records)
    if df.empty:
        return df
    df = df.rename(columns=snake_case)
    for col in df.columns:
        if col in DATE_COLUMNS:
            df[col] = pd.to_datetime(df[col], errors="coerce")
        elif col == "year" or FATALITY_PATTERN.search(col):
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    return df
