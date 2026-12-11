"""Live smoke test against the real UCDP API.

Deselected by default (see addopts in pyproject.toml), so `uv run pytest` and CI never
call UCDP. Run it on purpose with:  uv run pytest -m live   (uses 1 request)
"""

import os

import pytest

from ucdpy import UCDPClient

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not os.environ.get("UCDP_TOKEN"), reason="needs UCDP_TOKEN"),
]


def test_live_conflicts_for_sudan():
    client = UCDPClient()
    df = client.get_conflicts(country=625, year=2024)
    assert not df.empty
    assert df["year"].dtype == "Int64"
    assert client.requests_made == 1
