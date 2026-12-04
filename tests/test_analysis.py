from unittest.mock import MagicMock

import pandas as pd
import pytest

from ucdp_toolkit import events_near, fatalities_per_100k, monthly_fatalities, top_actors


@pytest.fixture
def events():
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4],
            "date_start": pd.to_datetime(["2020-01-05", "2020-01-20", "2020-03-02", "2021-02-10"]),
            "year": [2020, 2020, 2020, 2021],
            "best": [5, 2, 10, 1],
            "violence_label": ["state-based", "one-sided", "state-based", "state-based"],
            "side_a": ["Govt of Kenya", "Al-Shabaab", "Govt of Kenya", "Govt of Kenya"],
            "side_b": ["Al-Shabaab", "Civilians", "Al-Shabaab", "Al-Shabaab"],
            # Nairobi, Nairobi, Mombasa, Garissa
            "latitude": [-1.286, -1.30, -4.043, -0.453],
            "longitude": [36.817, 36.80, 39.668, 39.646],
        }
    )


def test_monthly_totals_fill_empty_months(events):
    out = monthly_fatalities(events, by=None)
    assert len(out) == 14  # Jan 2020 .. Feb 2021 inclusive
    feb_2020 = out[out["month"] == "2020-02-01"].iloc[0]
    assert feb_2020["events"] == 0 and feb_2020["fatalities"] == 0
    assert out["fatalities"].sum() == events["best"].sum()


def test_monthly_split_by_violence(events):
    out = monthly_fatalities(events)
    jan = out[out["month"] == "2020-01-01"].set_index("violence_label")
    assert jan.loc["state-based", "fatalities"] == 5
    assert jan.loc["one-sided", "fatalities"] == 2


def test_fatalities_per_100k_joins_world_bank(events):
    wb_payload = [
        {"page": 1},
        [{"date": "2021", "value": 50_000_000}, {"date": "2020", "value": 40_000_000}],
    ]
    session = MagicMock()
    session.get.return_value.json.return_value = wb_payload
    out = fatalities_per_100k(events, "KEN", session=session).set_index("year")
    assert out.loc[2020, "fatalities"] == 17
    assert out.loc[2020, "per_100k"] == pytest.approx(17 / 40_000_000 * 1e5)
    assert "KEN/indicator/SP.POP.TOTL" in session.get.call_args.args[0]


def test_top_actors_counts_both_sides(events):
    out = top_actors(events, n=2).set_index("actor")
    assert out.loc["Al-Shabaab", "fatalities"] == 18  # party to all four events
    assert out.loc["Al-Shabaab", "events"] == 4


def test_events_near_filters_by_distance(events):
    out = events_near(events, lat=-1.286, lon=36.817, radius_km=10)  # central Nairobi
    assert set(out["id"]) == {1, 2}
    assert out["distance_km"].is_monotonic_increasing
