"""Offline tests: every HTTP call is mocked, so no token or quota is needed."""

from unittest.mock import MagicMock

import pandas as pd
import pytest

from ucdpy import InvalidFilterError, UCDPAuthError, UCDPClient, UCDPError, UCDPRateLimitError, UCDPRequestError


def fake_response(status=200, payload=None):
    resp = MagicMock()
    resp.status_code = status
    resp.ok = status < 400
    resp.json.return_value = payload or {}
    resp.text = ""
    resp.url = "https://ucdpapi.pcr.uu.se/api/test"
    return resp


def event(i, date="2020-01-15", best=3, tov=1):
    return {"id": i, "date_start": date, "date_end": date, "best": best, "type_of_violence": tov,
            "year": int(date[:4]), "country": "Kenya", "country_id": 501}


def make_client(responses):
    session = MagicMock()
    session.headers = {}
    session.get.side_effect = responses
    return UCDPClient(token="test-token", session=session), session


def test_missing_token_raises(monkeypatch):
    monkeypatch.delenv("UCDP_TOKEN", raising=False)
    with pytest.raises(UCDPAuthError):
        UCDPClient()


def test_token_read_from_env(monkeypatch):
    monkeypatch.setenv("UCDP_TOKEN", "env-token")
    client = UCDPClient(session=MagicMock(headers={}))
    assert client.session.headers["x-ucdp-access-token"] == "env-token"


def test_pagination_follows_next_page_url():
    page1 = {"TotalCount": 3, "TotalPages": 2, "NextPageUrl": "https://next", "Result": [event(1), event(2)]}
    page2 = {"TotalCount": 3, "TotalPages": 2, "NextPageUrl": "", "Result": [event(3)]}
    client, session = make_client([fake_response(payload=page1), fake_response(payload=page2)])

    df = client.get_events(country=501, start="2020-01-01")

    assert len(df) == 3
    assert session.get.call_count == 2
    first_params = session.get.call_args_list[0].kwargs["params"]
    assert first_params["Country"] == "501" and first_params["StartDate"] == "2020-01-01"
    assert session.get.call_args_list[1].args[0] == "https://next"


def test_events_are_typed_and_labelled():
    payload = {"NextPageUrl": "", "Result": [event(1, tov=3)]}
    client, _ = make_client([fake_response(payload=payload)])
    df = client.get_events(country=[501, 520])
    assert pd.api.types.is_datetime64_any_dtype(df["date_start"])
    assert df.loc[0, "violence_label"] == "one-sided"


def test_multi_value_filters_are_comma_joined():
    client, session = make_client([fake_response(payload={"NextPageUrl": "", "Result": []})])
    client.get_events(country=[501, 520], type_of_violence=[1, 3])
    params = session.get.call_args.kwargs["params"]
    assert params["Country"] == "501,520" and params["TypeOfViolence"] == "1,3"


def test_version_in_url_is_overridable():
    client, session = make_client([fake_response(payload={"NextPageUrl": "", "Result": []})])
    client.get_conflicts(year=2020, version="25.1")
    assert session.get.call_args.args[0].endswith("/ucdpprioconflict/25.1")


@pytest.mark.parametrize("status, exc", [(401, UCDPAuthError), (429, UCDPRateLimitError), (400, UCDPRequestError)])
def test_http_errors_map_to_exceptions(status, exc):
    client, _ = make_client([fake_response(status=status)])
    with pytest.raises(exc):
        client.get_events()


def test_server_error_is_retried_then_succeeds(monkeypatch):
    monkeypatch.setattr("ucdpy.client.time.sleep", lambda s: None)
    ok = fake_response(payload={"NextPageUrl": "", "Result": [event(1)]})
    client, session = make_client([fake_response(status=503), ok])
    assert len(client.get_events()) == 1
    assert client.requests_made == 2


def test_bad_filter_is_rejected_before_any_request():
    client, session = make_client([])
    with pytest.raises(InvalidFilterError, match="Did you mean 'Country'"):
        client.fetch("gedevents", Countryy=625)
    session.get.assert_not_called()
    assert client.requests_made == 0


def test_filter_names_are_sent_in_official_spelling():
    client, session = make_client([fake_response(payload={"NextPageUrl": "", "Result": []})])
    client.fetch("ucdpprioconflict", country=625, year=range(2020, 2023))
    params = session.get.call_args.kwargs["params"]
    assert params["Country"] == "625" and params["Year"] == "2020,2021,2022"


def test_validate_false_sends_filters_unchecked():
    client, session = make_client([fake_response(payload={"NextPageUrl": "", "Result": []})])
    client.fetch("gedevents", validate=False, NewFilter=1)
    assert session.get.call_args.kwargs["params"]["NewFilter"] == "1"


def test_invalid_filter_error_is_a_ucdp_error():
    assert issubclass(InvalidFilterError, UCDPError)
    assert issubclass(InvalidFilterError, ValueError)

#For the endpoints

def test_new_endpoints_hit_the_right_resources():
    empty = {"NextPageUrl": "", "Result": []}
    client, session = make_client([fake_response(payload=empty), fake_response(payload=empty)])
    client.get_dyads(country=625)
    assert "/dyadic/" in session.get.call_args_list[0].args[0]
    client.get_organized_violence(country=625, year=2020)
    assert "/organizedviolencecy/" in session.get.call_args_list[1].args[0]
    assert session.get.call_args_list[1].kwargs["params"]["Country_Id"] == "625"


def test_as_frame_false_returns_raw_records():
    payload = {"NextPageUrl": "", "Result": [event(1)]}
    client, _ = make_client([fake_response(payload=payload)])
    raw = client.get_events(as_frame=False)
    assert raw == [event(1)]  # untouched: dates still strings, no violence_label
