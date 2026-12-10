"""Optional DuckDB export: keep UCDP pulls in one local database file and query them with SQL.

Needs the optional dependency: ``pip install "ucdpy[duckdb]"`` (or ``uv add duckdb``).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

TABLE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")  # letters, digits, underscores; no spaces or quotes


def _connect(path: str | Path, read_only: bool = False):
    try:
        import duckdb  # imported here so ucdpy works without DuckDB installed
    except ImportError as exc:
        raise ImportError(
            'DuckDB export needs the optional dependency: pip install "ucdpy[duckdb]"'
        ) from exc
    return duckdb.connect(str(path), read_only=read_only)


def save_to_duckdb(df: pd.DataFrame, path: str | Path, table: str, mode: str = "replace") -> int:
    """Save a DataFrame as a table in a local DuckDB file.

    Parameters
    ----------
    df : pandas.DataFrame
        Usually the output of a ``UCDPClient`` method.
    path : str or Path
        The database file, e.g. ``"ucdp.duckdb"``. Created if it doesn't exist.
    table : str
        Table name: letters, digits and underscores only, e.g. ``"ged_sudan"``.
    mode : {"replace", "append"}
        ``"replace"`` overwrites the table; ``"append"`` adds rows, matching columns by name.

    Returns
    -------
    int
        Number of rows in the table after saving.

    Raises
    ------
    ValueError
        If ``table`` is not a plain name or ``mode`` is not ``"replace"`` or ``"append"``.
    """
    if not TABLE_NAME.fullmatch(table):
        raise ValueError(f"Table name {table!r} must use only letters, digits and underscores.")
    if mode not in ("replace", "append"):
        raise ValueError(f"mode must be 'replace' or 'append', not {mode!r}.")

    con = _connect(path)
    try:
        con.register("incoming", df)
        if mode == "replace":
            con.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM incoming')
        else:
            con.execute(f'CREATE TABLE IF NOT EXISTS "{table}" AS SELECT * FROM incoming LIMIT 0')
            con.execute(f'INSERT INTO "{table}" BY NAME SELECT * FROM incoming')
        return con.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
    finally:
        con.close()


def query_duckdb(path: str | Path, sql: str) -> pd.DataFrame:
    """Run a SQL query against a DuckDB file (opened read-only) and return a DataFrame."""
    con = _connect(path, read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()
