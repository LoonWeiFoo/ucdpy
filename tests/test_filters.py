import pytest
import datetime

from ucdpy.filters import validate_filters, InvalidFilterError


# Pattern A: the input should be ACCEPTED -> compare the result
def test_lowercase_name_returns_official_spelling():
    result = validate_filters("gedevents", {"country": [625, 626]})
    assert result == {"Country": [625, 626]}

def test_good_date_format_accepted():
    result = validate_filters("gedevents", {"StartDate": "2024-01-15"})
    assert result == {"StartDate": "2024-01-15"}

def test_date_object_converted_to_string():
    # Adjust "start_date" to match your resource's date filter name if needed
    result = validate_filters("gedevents", {"StartDate": datetime.date(2025, 1, 15)})
    assert result == {"StartDate": "2025-01-15"}

# Pattern B: the input should be REJECTED -> expect your error
#It searches your error message, so it must match the wording your validator really uses.
def test_unknown_resource_raises():
    with pytest.raises(InvalidFilterError, match="Unknown resource"):
        validate_filters("unknown_resource", {"Country": 625})


def test_unknown_filter_suggests_closest_name():
    with pytest.raises(InvalidFilterError, match="Did you mean 'Country'"):
        validate_filters("gedevents", {"Countryy": 625})

def test_list_on_single_value_filter_raises():
    # Adjust "StartDate" to a single-value filter defined in your schema
    with pytest.raises(InvalidFilterError, match = "does not accept multiple values"):
        validate_filters("gedevents", {"StartDate": ["2024-01-01", "2024-02-01"]})


def test_wrong_type_raises():
    # Country expects integer IDs rather than plain strings
    with pytest.raises(InvalidFilterError, match = "expects int"):
        validate_filters("gedevents", {"Country": "not-an-int"})


def test_bool_true_rejected_for_int_filter():
    # In Python, isinstance(True, int) is True; ensure booleans are rejected
    with pytest.raises(InvalidFilterError,match = "expects int"):
        validate_filters("gedevents", {"Country": True})

def test_value_outside_allowed_raises():
    # Adjust "TypeOfViolence" to a constrained/enum filter in your schema
    with pytest.raises(InvalidFilterError, match = "Allowed"):
        validate_filters("gedevents", {"TypeOfViolence": 999})


def test_bad_date_format_raises():
    # Adjust "StartDate" to a date filter in your schema
    with pytest.raises(InvalidFilterError, match = "does not match format"):
        validate_filters("gedevents", {"StartDate": "15/01/2024"})

def test_invalid_calendar_date_rejected():
    #February 30 does not exist on the calendar even in YYYY-MM-DD format
    with pytest.raises(InvalidFilterError, match="real calendar date"):
        validate_filters("gedevents", {"StartDate": "2025-02-30"})


def test_duplicate_filter_names_different_case_rejected():
    # Both keys normalize to the same filter name and should be rejected rather than silently overwritten
    with pytest.raises(InvalidFilterError, match="Duplicate"):
        validate_filters("gedevents", {"country": [625], "COUNTRY": [626]})

def test_filter_from_different_resource_rejected():
    with pytest.raises(InvalidFilterError, match="Invalid filter"):
        validate_filters("onesided", {"Geography": "x"})

# Parameterized conversion tests

@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"country": 625}, {"Country": 625}),
        ({"COUNTRY": [625, 626]}, {"Country": [625, 626]}),
        ({"typeofviolence": (1, 3)}, {"TypeOfViolence": [1, 3]}),
        ({"StartDate": datetime.date(2025, 1, 15)}, {"StartDate": "2025-01-15"}),
    ],
)
def test_filters_are_normalised(filters, expected):
    assert validate_filters("gedevents", filters) == expected


@pytest.mark.parametrize(
    "value, expected",
    [(625, "625"), ([625, 626], "625,626"), ("2025-01-01", "2025-01-01"), (None, None)],
)
def test_values_become_query_strings(value, expected):
    from ucdpy.client import _join

    assert _join(value) == expected
