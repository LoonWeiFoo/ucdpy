"""DuckDB export. Skipped automatically if DuckDB isn't installed."""

import pandas as pd
import pytest

pytest.importorskip("duckdb")

from ucdpy.storage import query_duckdb, save_to_duckdb  # noqa: E402


@pytest.fixture
def events():
    return pd.DataFrame(
        {
            "id": [1, 2],
            "year": pd.array([2024, 2025], dtype="Int64"),
            "best": pd.array([10, None], dtype="Int64"),
            "date_start": pd.to_datetime(["2024-05-01", "2025-01-15"]),
        }
    )


def test_save_and_query_round_trip(tmp_path, events):
    db = tmp_path / "ucdp.duckdb"
    assert save_to_duckdb(events, db, "ged_sudan") == 2
    out = query_duckdb(db, "SELECT year, best FROM ged_sudan ORDER BY year")
    assert out["year"].tolist() == [2024, 2025]
    assert pd.isna(out.loc[1, "best"])  # missing stays missing


def test_append_adds_rows_and_replace_overwrites(tmp_path, events):
    db = tmp_path / "ucdp.duckdb"
    save_to_duckdb(events, db, "ged")
    assert save_to_duckdb(events, db, "ged", mode="append") == 4
    assert save_to_duckdb(events.head(1), db, "ged", mode="replace") == 1


def test_unsafe_table_name_is_rejected(tmp_path, events):
    with pytest.raises(ValueError, match="letters, digits and underscores"):
        save_to_duckdb(events, tmp_path / "x.duckdb", "ged; DROP TABLE ged")


def test_bad_mode_is_rejected(tmp_path, events):
    with pytest.raises(ValueError, match="mode"):
        save_to_duckdb(events, tmp_path / "x.duckdb", "ged", mode="upsert")
