"""Tidy conversion, checked against the real saved API responses in tests/fixtures/."""

import json
from pathlib import Path

import pandas as pd

from ucdpy.tidy import snake_case, tidy

FIXTURES = Path(__file__).parent / "fixtures"


def records(resource):
    return json.loads((FIXTURES / f"{resource}.json").read_text())["Result"]


def test_snake_case_examples():
    assert snake_case("side_b_Id") == "side_b_id"
    assert snake_case("sideA") == "side_a"
    assert snake_case("Best Estimate") == "best_estimate"


def test_yearly_strings_become_nullable_integers():
    df = tidy(records("battledeaths"))  # UCDP sends year and bd_best as text here
    assert df["year"].dtype == "Int64"
    assert df["bd_best"].dtype == "Int64"
    assert "side_b_id" in df.columns and "side_b_Id" not in df.columns


def test_ged_dates_parsed_and_fatalities_integer():
    df = tidy(records("gedevents"))
    assert pd.api.types.is_datetime64_any_dtype(df["date_start"])
    assert df["best"].dtype == "Int64"


def test_blank_values_become_missing_not_errors():
    df = tidy([{"year": "2020", "best_fatality_estimate": ""}])
    assert df["best_fatality_estimate"].isna().all()
    assert df.loc[0, "year"] == 2020


def test_empty_input_gives_empty_frame():
    assert tidy([]).empty
