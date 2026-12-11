"""Phase 5: cache, request budget, retries and errors. Offline: every request is mocked."""

import os
import time
from unittest.mock import MagicMock

import pytest
import requests

from ucdpy import (
    InvalidFilterError,
    ResponseCache,
    UCDPClient,
    UCDPNotFoundError,
    UCDPRateLimitError,
    UCDPRequestError,
)
from ucdpy.filters import validate_filters

EMPTY = {"NextPageUrl": "", "Result": []}


def fake_response(status=200, payload=None, headers=None):
    resp = MagicMock()
    resp.status_code = status
    resp.ok = status < 400
    resp.json.return_value = payload or {}
    resp.text = ""
    resp.url = "https://ucdpapi.pcr.uu.se/api/test"
    resp.headers = headers or {}
    return resp


def make_client(responses, **kwargs):
    session = MagicMock()
    session.headers = {}
    session.get.side_effect = responses
    kwargs.setdefault("request_delay", 0)
    return UCDPClient(token="test-token", session=session, **kwargs), session


# ------------------------------------------------------------------ cache
def test_same_query_twice_makes_no_new_request(tmp_path):
    payload = {"NextPageUrl": "", "Result": [{"id": 1, "year": 2020}]}
    client, session = make_client([fake_response(payload=payload)], cache=tmp_path)
    first = client.get_conflicts(country=625, year=2020)
    second = client.get_conflicts(country=625, year=2020)
    assert session.get.call_count == 1
    assert client.requests_made == 1
    assert first.equals(second)


def test_token_is_not_in_cache_files(tmp_path):
    client, _ = make_client([fake_response(payload=EMPTY)], cache=tmp_path)
    client.get_conflicts(country=625)
    for f in tmp_path.iterdir():
        assert "test-token" not in f.name and "test-token" not in f.read_text()


def test_clear_cache_removes_files(tmp_path):
    client, _ = make_client([fake_response(payload=EMPTY)], cache=tmp_path)
    client.get_conflicts(country=625)
    assert client.clear_cache() == 1
    assert list(tmp_path.glob("*.json")) == []


def test_candidate_versions_expire_but_yearly_ones_do_not(tmp_path):
    cache = ResponseCache(tmp_path, candidate_ttl=60)
    stable = "https://ucdpapi.pcr.uu.se/api/gedevents/26.1"
    candidate = "https://ucdpapi.pcr.uu.se/api/gedevents/26.0.10"
    for url in (stable, candidate):
        cache.set(url, {"Country": "625"}, EMPTY)
    two_hours_ago = time.time() - 7200
    for f in tmp_path.glob("*.json"):
        os.utime(f, (two_hours_ago, two_hours_ago))
    assert cache.get(stable, {"Country": "625"}) == EMPTY
    assert cache.get(candidate, {"Country": "625"}) is None


def test_cache_off_by_default():
    client, _ = make_client([])
    assert client.cache is None and client.clear_cache() == 0


# ------------------------------------------------------- budget and retries
def test_max_requests_stops_before_going_over():
    page1 = {"NextPageUrl": "https://next", "Result": [{"id": 1}]}
    client, session = make_client([fake_response(payload=page1)], max_requests=1)
    with pytest.raises(UCDPRateLimitError, match="max_requests=1"):
        client.get_conflicts()
    assert session.get.call_count == 1


def test_timeout_is_retried(monkeypatch):
    monkeypatch.setattr("ucdpy.client.time.sleep", lambda s: None)
    client, _ = make_client([requests.Timeout(), fake_response(payload=EMPTY)])
    client.get_conflicts()
    assert client.requests_made == 2


def test_retry_after_header_is_honoured(monkeypatch):
    waits = []
    monkeypatch.setattr("ucdpy.client.time.sleep", waits.append)
    busy = fake_response(status=503, headers={"Retry-After": "3"})
    client, _ = make_client([busy, fake_response(payload=EMPTY)])
    client.get_conflicts()
    assert waits == [3.0]


def test_bad_request_is_not_retried():
    client, session = make_client([fake_response(status=400)])
    with pytest.raises(UCDPRequestError) as excinfo:
        client.get_conflicts()
    assert excinfo.value.status_code == 400
    assert session.get.call_count == 1


def test_404_raises_not_found_with_status_code():
    client, _ = make_client([fake_response(status=404)])
    with pytest.raises(UCDPNotFoundError, match="resource name and version") as excinfo:
        client.get_conflicts(version="99.9")
    assert excinfo.value.status_code == 404


# ------------------------------------------------------------- filters
def test_start_date_after_end_date_is_rejected():
    with pytest.raises(InvalidFilterError, match="after EndDate"):
        validate_filters("gedevents", {"StartDate": "2025-12-31", "EndDate": "2025-01-01"})


def test_repeated_server_errors_give_up_after_max_retries(monkeypatch):
    monkeypatch.setattr("ucdpy.client.time.sleep", lambda s: None)
    client, session = make_client([fake_response(status=500)] * 3, max_retries=2)
    with pytest.raises(UCDPRequestError) as excinfo:
        client.get_conflicts()
    assert session.get.call_count == 3  # the first try plus 2 retries, then it stops
    assert excinfo.value.status_code == 500


# ------------------------------------------- organizedviolencecy workaround
OV_ROWS = {"NextPageUrl": "", "Result": [{"country_id": 625, "year": y} for y in range(2013, 2026)]}


def test_organized_violence_sends_only_country_and_filters_years_locally():
    client, session = make_client([fake_response(payload=OV_ROWS)])
    df = client.get_organized_violence(country=625, year=range(2015, 2025))
    params = session.get.call_args.kwargs["params"]
    assert params["Country_Id"] == "625" and "Year" not in params
    assert df["year"].tolist() == list(range(2015, 2025))


def test_organized_violence_raw_records_are_filtered_too():
    client, _ = make_client([fake_response(payload=OV_ROWS)])
    raw = client.get_organized_violence(country=625, year=2020, as_frame=False)
    assert raw == [{"country_id": 625, "year": 2020}]


def test_organized_violence_year_only_is_sent_to_ucdp():
    client, session = make_client([fake_response(payload=EMPTY)])
    client.get_organized_violence(year=2024)
    params = session.get.call_args.kwargs["params"]
    assert params["Year"] == "2024" and "Country_Id" not in params


def test_organized_violence_bad_year_type_is_rejected_before_any_request():
    client, session = make_client([])
    with pytest.raises(InvalidFilterError):
        client.get_organized_violence(country=625, year="2024")
    session.get.assert_not_called()
