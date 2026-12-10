"""Live checkpoint: every endpoint returns a non-empty, typed DataFrame for Sudan.

Needs UCDP_TOKEN set. Uses about 7 requests of the 5,000/day quota.
Run from ~/ucdpy with:  uv run python examples/check_endpoints.py
"""

from ucdpy import UCDPClient

SUDAN = 625  # Gleditsch & Ward code
YEAR = 2024

client = UCDPClient()

results = {
    "get_events (Jan 2025)": client.get_events(country=SUDAN, start="2025-01-01", end="2025-01-31"),
    "get_conflicts": client.get_conflicts(country=SUDAN, year=YEAR),
    "get_dyads": client.get_dyads(country=SUDAN, year=YEAR),
    "get_battle_deaths": client.get_battle_deaths(country=SUDAN, year=YEAR),
    "get_nonstate": client.get_nonstate(country=SUDAN, year=YEAR),
    "get_onesided": client.get_onesided(country=SUDAN, year=YEAR),
    "get_organized_violence": client.get_organized_violence(country=SUDAN, year=YEAR),
}

for name, df in results.items():
    status = "OK   " if not df.empty else "EMPTY"
    typed = {
        col: str(dtype)
        for col, dtype in df.dtypes.items()
        if str(dtype) == "Int64" or str(dtype).startswith("datetime64")
    }
    print(f"{status} {name}: {len(df)} rows")
    print(f"      typed columns: {typed}\n")

print(f"Requests used: {client.requests_made}")
