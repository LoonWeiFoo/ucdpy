# ucdpy (ucdp toolkit for python)
[![tests](https://github.com/LoonWeiFoo/ucdpy/actions/workflows/ci.yml/badge.svg)](https://github.com/LoonWeiFoo/ucdpy/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
[![PyPI](https://img.shields.io/pypi/v/ucdpy?style=flat-square)](https://pypi.org/project/ucdpy/)
**A Python client for the Uppsala Conflict Data Program (UCDP) API that returns tidy pandas DataFrames, with a small analysis layer on top.**


UCDP publishes some of the most widely used data on organised violence, including the Georeferenced Event Dataset (GED), with more than 400,000 events since 1989. Its REST API has needed an access token since 2025, and it had no Python client. `ucdpy` handles the token, pagination, filter checking and JSON flattening, so a single function call returns a DataFrame.

> Final project for Modern Data Structures (QMSS G5072), Columbia University, Fall 2026.

## Installation

From PyPI:

```bash
pip install ucdpy
```

Or, in a uv project (adds `ucdpy` to your `pyproject.toml` and `uv.lock`):

```bash
uv add ucdpy
```

For the optional DuckDB export, install the extra with `pip install "ucdpy[duckdb]"` or `uv add "ucdpy[duckdb]"`.

Development version from GitHub:

```bash
pip install git+https://github.com/LoonWeiFoo/ucdpy
```

From TestPyPI. Add PyPI as an extra index so that `pandas` and `requests` can be found:

```bash
pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ ucdpy
```

Requires Python 3.10 or later.

## Getting a UCDP access token

Every request to the UCDP API needs a free access token.

1. Email the API maintainer listed on the [UCDP API page](https://ucdp.uu.se/apidocs/). Give your name, your affiliation and a short description of how you plan to use the data. Requests are answered within 3–5 working days.
2. Store the token in an environment variable, never in code. On macOS or Linux, add this line to `~/.zshrc` or `~/.bashrc`, then open a new terminal:

   ```bash
   export UCDP_TOKEN="your-token-here"
   ```

3. To check that it is set without printing it, run `echo ${#UCDP_TOKEN}`. It prints the token's length, or 0 if the variable is not set.

`UCDPClient()` reads `UCDP_TOKEN` automatically. If the variable is missing, it raises `UCDPAuthError` with instructions. If a token leaks, ask the maintainer to revoke it and issue a new one.

## 🚀 Quickstart

```python
from ucdpy import UCDPClient, monthly_fatalities, fatalities_per_100k

client = UCDPClient()                                    # picks up UCDP_TOKEN
events = client.get_events(country=501, start="2010-01-01")   # 501 = Kenya (Gleditsch & Ward code)

monthly = monthly_fatalities(events)                     # month × type of violence
rates = fatalities_per_100k(events, iso3="KEN")          # joined to World Bank population
```

UCDP identifies countries by **Gleditsch & Ward codes**, not by names or ISO codes. For example, Sudan is 625 and Kenya is 501.

## ✨ Features

### Client (`UCDPClient`)
- **Authenticated access**: reads your UCDP token from `UCDP_TOKEN` and sends it in the `x-ucdp-access-token` header, so it never sits in code
- **Automatic pagination**: follows `NextPageUrl` until the last page and returns one DataFrame

- **Typed, documented endpoints**:
| Method | UCDP resource | Unit |
| --- | --- | --- |
| `get_events()` | `gedevents` (GED) | event |
| `get_conflicts()` | `ucdpprioconflict` (UCDP/PRIO Armed Conflict) | conflict-year |
| `get_battle_deaths()` | `battledeaths` | dyad-year |
| `get_nonstate()` | `nonstate` | conflict-year |
| `get_onesided()` | `onesided` | actor-year |
| `fetch(resource, **filters)` | any resource, including `dyadic` and `organizedviolencecy` | as published |

- **Pagination:** follows UCDP's `NextPageUrl` until the last page and returns one DataFrame.
- **Filter validation:** UCDP silently ignores a misspelt filter and returns the whole dataset. In testing, `Countryy=625` returned all 417,968 GED events. `ucdpy` checks every filter name, type and value against UCDP's documented filters before sending a request, and suggests the closest name for a typo. See [`docs/filters.md`](https://ucdpy.readthedocs.io/en/latest/filters.html).
- **Tidy output:** dates are parsed, and GED rows get a readable `violence_label` (state-based, non-state or one-sided).
- **Versions:** UCDP requires a dataset version on every call. The default is `26.1`; pass `version=` per client or per call to pin an analysis. Candidate releases such as `26.0.10` also work.
- **Quota-aware:** UCDP allows 5,000 requests a day, and failed requests count too. Only server errors (5xx) are retried, at most twice, with exponential backoff. 401, 403 and 429 responses raise immediately, and `client.requests_made` counts every request sent.
- **Errors:** `UCDPAuthError` (token missing or rejected), `UCDPRateLimitError` (quota reached) and `UCDPRequestError` (anything else) all inherit from `UCDPError`.
- **DuckDB export** (optional): save_to_duckdb() keeps several pulls in one local file; query_duckdb() runs SQL across them

### Analysis layer

All of these are plain pandas and NumPy arithmetic on fields that UCDP publishes, so every number can be traced back to UCDP records.

- `monthly_fatalities(events)`: events and best-estimate deaths per month, split by type of violence, with empty months filled with zeros.
- `top_actors(events, n)`: actors ranked by fatalities in the events they took part in, on either side.
- `events_near(events, lat, lon, radius_km)`: events within a great-circle radius of a point.
- `fatalities_per_100k(events, iso3)`: annual deaths per 100,000 people, joined to World Bank population (`SP.POP.TOTL`).
- `world_bank_indicator(iso3, indicator)`: any World Bank indicator for one country.

## Testing

```bash
uv sync
uv run pytest -v
```

The tests use saved API responses and mocked HTTP, so they run offline and without a token.

## Examples

- [`examples/kenya_monthly_fatalities.py`](https://github.com/LoonWeiFoo/ucdpy/blob/main/examples/kenya_monthly_fatalities.py): GED events for Kenya since 2010, the monthly series, the annual rate per 100,000 and the five deadliest actors, with a chart.
- Vignette notebook: [docs/vignette.ipynb](https://github.com/LoonWeiFoo/ucdpy/blob/main/docs/vignette.ipynb), also rendered on the [documentation site](https://ucdpy.readthedocs.io/en/latest/vignette.html).
- Documentation site: https://ucdpy.readthedocs.io
<p align="center"><img src="https://raw.githubusercontent.com/LoonWeiFoo/ucdpy/main/docs/img/kenya_monthly_fatalities.png" alt="Kenya monthly conflict fatalities by type of violence" width="85%"></p>

## 🧠 Design decisions
- **Why UCDP.** UCDP's event data is hand-coded from news and NGO sources and published with uncertainty bounds (`low`, `best`, `high` death estimates). That makes it a standard input for conflict research, yet there was no Python client.
- **Deterministic, not LLM-based.** The analysis layer only aggregates, joins and measures distances on fields UCDP publishes. Every number can be traced back to UCDP records and reproduced exactly, which matters for policy work, where an analyst has to defend each figure.
- **Respecting the quota.** UCDP allows 5,000 requests a day, and failed requests count. So retries are capped at two and only cover server errors, pagination follows UCDP's own `NextPageUrl` rather than guessing page counts, and the client tracks the requests it has made.
- **Versions are explicit.** UCDP republishes its datasets every year, and figures can change between releases. The version is a parameter, so analyses can be pinned and reproduced.
- **Caching, with expiry only for candidate data.** Caching is optional (`UCDPClient(cache=True)`): each response is saved as a JSON file named by a hash of its URL, so repeating a query costs no quota. Yearly releases such as `26.1` never change, so they are kept until `clear_cache()`. Candidate releases such as `26.0.10` expire after seven days (`candidate_ttl`). Because the version is part of the URL, a new release never collides with an old one; the expiry is a safety net in case UCDP revises a candidate release in place. I chose this over never expiring (risks stale candidate data), never caching candidates (spends quota on every rerun) and expiring everything (re-downloads data that cannot change).
- **No built-in scheduler.** `ucdpy` runs only when you call it. To refresh data regularly, schedule your own script with cron, e.g. `0 6 1 * * cd ~/project && uv run python update.py` runs on the 1st of each month at 6am; with `cache=True`, unchanged yearly data costs no quota.
- **World Bank for population, for now.** Per-capita rates need yearly population figures. The World Bank API is free, needs no key, and covers every country-year, so `fatalities_per_100k` uses `SP.POP.TOTL`. The geoBoundaries (subnational) and UNHCR (displacement) extensions in my proposal need more design and are planned for later releases (see Roadmap).

## 🔭 Roadmap

- [ ] Accept country names or ISO3 codes, converted to Gleditsch & Ward codes automatically
- [x] On-disk response caching to save quota during repeat analyses
- [x] Publish to PyPI
- [ ] 0.2.0: subnational panel joining UCDP events to geoBoundaries admin areas
- [ ] 0.3.0: displacement profile joining UCDP data to UNHCR refugee statistics
- [ ] Reuse the collection pipeline for a study of conflict exposure and political attitudes in Kenya (Afrobarometer + `events_near`)

## Prior art

[`ucdp.api`](https://github.com/guyschvitz/ucdp.api) is an R client for the same API. It downloads complete datasets only. `ucdpy` adds server-side filtering with validation, pandas output, quota-aware retries and the analysis functions.

## 📄 Data License & Citation

Data retrieved with `ucdpy` comes from the Uppsala Conflict Data Program and is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You may reuse it with attribution. Cite the publications listed for each dataset on the [UCDP Download Center](https://ucdp.uu.se/downloads/):

| Resource | Cite |
| --- | --- |
| All v26.1 datasets | Davies, Pettersson & Öberg (2026). Organized violence 1989–2025, and violent political protests. *Journal of Peace Research*. doi:10.1093/jopres/xjag046 |
| `gedevents`, `organizedviolencecy` | also Sundberg & Melander (2013). Introducing the UCDP Georeferenced Event Dataset. *Journal of Peace Research* 50(4). |
| `ucdpprioconflict` | also Gleditsch et al. (2002). Armed Conflict 1946–2001: A New Dataset. *Journal of Peace Research* 39(5). |
| `dyadic` | also Harbom, Melander & Wallensteen (2008). Dyadic Dimensions of Armed Conflict, 1946–2007. *Journal of Peace Research* 45(5). |
| `onesided` | also Eck & Hultman (2007). Violence Against Civilians in War. *Journal of Peace Research* 44(2). |
| `nonstate` | also Sundberg, Eck & Kreutz (2012). Introducing the UCDP Non-State Conflict Dataset. *Journal of Peace Research* 49(2). |
| `battledeaths` | Davies, Pettersson & Öberg (2026) only |
| GED candidate versions (e.g. 26.0.10) | Hegre et al. (2020). Introducing the UCDP Candidate Events Dataset. *Research & Politics*. |

World Bank data used by `fatalities_per_100k` and `world_bank_indicator` is licensed under CC BY 4.0. Source: World Bank, World Development Indicators.

The saved API responses in `tests/fixtures/` are small extracts of UCDP data, included under the same licence.

`ucdpy` is not affiliated with or endorsed by UCDP or the World Bank.

## License

[MIT License](https://github.com/LoonWeiFoo/ucdpy/blob/main/LICENSE). Data downloaded through `ucdpy` remains under its providers' licences.

---
<sub>Part of [Loon Wei Foo's portfolio](https://github.com/YOUR-HANDLE) · conflict data, political economy, defence policy</sub>
