# Quickstart

This page assumes you have installed `ucdpy` and set the `UCDP_TOKEN` environment
variable (see [Installation](installation.md)).

```python
from ucdpy import UCDPClient, monthly_fatalities

client = UCDPClient(cache=True)       # reads UCDP_TOKEN; cache=True makes repeat queries free
events = client.get_events(country=625, start="2025-01-01", end="2025-12-31")  # 625 = Sudan
monthly = monthly_fatalities(events)  # events and fatalities per month, by type of violence
print(f"{len(events)} events, {client.requests_made} requests used")
```

Every endpoint works the same way:

| Method | UCDP dataset |
| --- | --- |
| `get_events` | Georeferenced Event Dataset (GED) |
| `get_conflicts` | UCDP/PRIO Armed Conflict Dataset |
| `get_dyads` | Dyadic Dataset |
| `get_battle_deaths` | Battle-Related Deaths |
| `get_nonstate` | Non-State Conflict |
| `get_onesided` | One-Sided Violence |
| `get_organized_violence` | Organized Violence (country-year) |

A misspelt filter fails before any request is sent, so it costs no quota:

```python
client.fetch("gedevents", Countryy=625)
# InvalidFilterError: Invalid filter 'Countryy' for 'gedevents'. Did you mean 'Country'? ...
```

The [vignette](vignette.ipynb) walks through every feature on real data, and the
[API reference](api.md) documents each function.
