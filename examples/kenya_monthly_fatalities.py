"""Kenya, 2010 onward: monthly fatalities by type of violence, plus the annual rate per 100k.

Run with your token set:
    export UCDP_API_TOKEN="..."
    python examples/kenya_monthly_fatalities.py
Writes docs/img/kenya_monthly_fatalities.png, the chart shown in the README.
"""

from pathlib import Path

import matplotlib.pyplot as plt

from ucdp_toolkit import UCDPClient, fatalities_per_100k, monthly_fatalities, top_actors

KENYA_GW = 501  # Gleditsch & Ward code

client = UCDPClient()
events = client.get_events(country=KENYA_GW, start="2010-01-01")
print(f"{len(events):,} events fetched in {client.requests_made} requests")

monthly = monthly_fatalities(events)
print(fatalities_per_100k(events, iso3="KEN").tail())
print(top_actors(events, n=5))

wide = monthly.pivot(index="month", columns="violence_label", values="fatalities").fillna(0)
ax = wide.plot(figsize=(10, 4), linewidth=1.2)
ax.set(title="Kenya: monthly conflict fatalities (UCDP GED, best estimate)", xlabel="", ylabel="Fatalities")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(title=None, frameon=False)

out = Path(__file__).resolve().parents[1] / "docs" / "img" / "kenya_monthly_fatalities.png"
out.parent.mkdir(parents=True, exist_ok=True)
plt.tight_layout()
plt.savefig(out, dpi=150)
print(f"Saved {out}")
