"""Allowed filters for each UCDP API resource
Versions: 26.1 for each resource
Filter names are case-insensitive in the API from testing
Reused official spelling from docs

One function takes a resource name and the user's filters and loops over them. 
For each filter it asks: is this name in the table for this resource? 
Is the value the right type? 
If it's a list, is a list allowed? It raises your own error if not. 
"""
import datetime
import difflib
import re

from .exceptions import InvalidFilterError

FILTERS = {
    "gedevents": {
        "Id": {"type": int, "multiple": True},
        "Country": {"type": int, "multiple": True},
        "Geography": {"type": str, "multiple": False},
        "StartDate": {"type": str, "multiple": False, "format": "YYYY-MM-DD", "pattern": r"\d{4}-\d{2}-\d{2}"}, #Add regex for format
        "EndDate": {"type": str, "multiple": False, "format": "YYYY-MM-DD", "pattern": r"\d{4}-\d{2}-\d{2}"}, # Add regex for format
        "TypeOfViolence": {"type": int, "multiple": True, "allowed": {1, 2, 3}},
        "Dyad": {"type": int, "multiple": True},
        "Actor": {"type": int, "multiple": True},

    },
    "ucdpprioconflict": {
        "Country": {"type": int, "multiple": True},
        "Conflict": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
        "ConflictIncompatibility": {"type": int, "multiple": True},
        "ConflictType": {"type": int, "multiple": True},
    },
    "dyadic": {
        "Dyad": {"type": int, "multiple": True},
        "Country": {"type": int, "multiple": True},
        "Conflict": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
        "ConflictIncompatibility": {"type": int, "multiple": True},
        "ConflictType": {"type": int, "multiple": True},
    },
    "battledeaths": {
        "Dyad": {"type": int, "multiple": True},
        "Country": {"type": int, "multiple": True},
        "Conflict": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
        "ConflictIncompatibility": {"type": int, "multiple": True},
        "ConflictType": {"type": int, "multiple": True},
    },
    "nonstate": {
        "Country": {"type": int, "multiple": True},
        "Conflict": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
        "org": {"type": int, "multiple": True},
    },
    "onesided": {
        "Dyad": {"type": int, "multiple": True},
        "Country": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
    },
    "organizedviolencecy": {
        "Country": {"type": str, "multiple": True},
        "Country_Id": {"type": int, "multiple": True},
        "Year": {"type": int, "multiple": True},
        "Region": {"type": str, "multiple": True},
        "Govt_name": {"type": str, "multiple": False},
        "Sb_exist": {"type": int, "multiple": False},
        "Sb_intrastate_exist": {"type": int, "multiple": False},
        "Sb_interstate_exist": {"type": int, "multiple": False},
        "Ns_exist": {"type": int, "multiple": False},
        "Os_exist": {"type": int, "multiple": False},
    },

}



def validate_filters(resource, filters) -> dict:
    """Check user filters against the allowed-filter table.
    Parameters
    ----------
    resource : str
        UCDP resource name, e.g. "gedevents".
    filters : dict
        Filter name -> value (or list of values), as given by the user.

    Raises
    ------
    InvalidFilterError
        If the resource, a filter name, or a value is not allowed.
    """
    # 1. Is `resource` a key in your table? If not, raise, listing the valid resources.
    if resource not in FILTERS:
        valid = ", ".join(sorted(FILTERS))
        raise InvalidFilterError(f"Unknown resource {resource!r}. Valid resources: {valid}")
    # 2. Build a lookup of the allowed names for this resource in lowercase,
    #    so "year", "Year" and "YEAR" all match (the API is case-insensitive).
    resource_specs = FILTERS[resource]
    lookup = {k.lower(): (k, spec) for k, spec in resource_specs.items()}
    normalized = {}
    # 3. Loop over each name, value in filters.items():
    for raw_name, raw_val in filters.items():
        key = raw_name.lower()
        #    3a. Unknown name? Raise, listing the allowed names and fuzzy suggestion with closest match
        if key not in lookup:
            matches = difflib.get_close_matches(key, lookup.keys(), n=1)
            hint = f" Did you mean {lookup[matches[0]][0]!r}?" if matches else ""
            allowed_names = ", ".join(sorted(resource_specs))
            raise InvalidFilterError(
                f"Invalid filter {raw_name!r} for {resource!r}.{hint} Allowed: {allowed_names}"
            )
        #    3b. Get this filter's spec (type, multiple, maybe format / allowed).
        official_name, spec = lookup[key]
        #Reject duplicate keys passed with different casing
        if official_name in normalized:
            raise InvalidFilterError(
                f"Duplicate filter {official_name!r} specified multiple times with different casing."
            )
        #    3c. If value is a list: is "multiple" True? If not, raise.
        #        Then treat every item in the list the same way below.
        if isinstance(raw_val, (list,tuple)): #Accept both list and tuples
            if not spec.get("multiple", False):
                raise InvalidFilterError(f"Filter {official_name!r} does not accept multiple values.")
            if len(raw_val) == 0:
                raise InvalidFilterError(f"Filter {official_name!r} cannot be an empty list or tuple.") #Reject empty collections
            items = raw_val
        else:
            items = [raw_val]
        #3d. Validate each item
        expected_type = spec["type"]
        cleaned_items = []

        for item in items:
            #Coerce datetime.date / datetime.datetime to ISO string inside validation
            if spec.get("format") == "YYYY-MM-DD" and isinstance(item, datetime.date):
                # Note: datetime.datetime is a subclass of datetime.date, so .strftime handles both safely
                item = item.strftime("%Y-%m-%d")
            # 3d. Type check (explicitly reject bool when int is expected)
            if not isinstance(item, expected_type) or (expected_type is int and isinstance(item, bool)):
                raise InvalidFilterError(
                    f"Filter {official_name!r} expects {expected_type.__name__}, got {type(item).__name__}."
                )
            #Allowed values check
            if "allowed" in spec and item not in spec["allowed"]:
                raise InvalidFilterError(
                    f"Invalid value {item!r} for {official_name!r}. Allowed: {sorted(spec['allowed'])}"
                )
            # Match against regex `pattern`, report human-readable `format` on failure
            if "pattern" in spec and not re.fullmatch(spec["pattern"], str(item)):
                fmt_label = spec.get("format", spec["pattern"])
                raise InvalidFilterError(
                    f"Value {item!r} for {official_name!r} does not match format {fmt_label!r}."
                )
            #Catch any invalid dates
            if spec.get("format") == "YYYY-MM-DD":
                try:
                    datetime.date.fromisoformat(item)
                except ValueError:
                    raise InvalidFilterError(
                        f"Value {item!r} for {official_name!r} is not a real calendar date."
                    ) from None
            cleaned_items.append(item)
        #Preserve single value vs list of normalized values
        normalized[official_name] = cleaned_items if isinstance(raw_val, (list, tuple)) else cleaned_items[0]

    #4. Cross-filter check: a date range must not run backwards.
    #   ISO dates (YYYY-MM-DD) sort correctly as plain strings.
    start, end = normalized.get("StartDate"), normalized.get("EndDate")
    if start and end and start > end:
        raise InvalidFilterError(f"StartDate {start!r} is after EndDate {end!r}.")

    #5. Return filters with official key casing
    return normalized
