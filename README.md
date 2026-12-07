<!--
  Replace "ucdp-toolkit" / "ucdp_toolkit" with your package's real name if it differs.
  Remaining TODOs: course code, and the chart (run examples/kenya_monthly_fatalities.py with your token).
-->

# ucdpy (ucdp toolkit for python)

**A Python client for the Uppsala Conflict Data Program (UCDP) API, plus a deterministic analysis layer for conflict data.**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Tests](https://github.com/YOUR-HANDLE/ucdp-toolkit/actions/workflows/ci.yml/badge.svg)
<!-- After publishing to PyPI: ![PyPI](https://img.shields.io/pypi/v/ucdp-toolkit?style=flat-square) -->

UCDP is one of the most widely used sources of data on organised violence, but its API had no Python client. Researchers ended up writing the same authentication, pagination and JSON-flattening code over and over. `ucdp-toolkit` handles that and returns tidy `pandas` DataFrames. On top of the client sits an analysis layer that joins UCDP events with World Bank data. Every output is plain arithmetic on published fields; no model classifies events.

> Built as the final project for Modern Data Structures, Columbia University, Fall 2026.

---

## ✨ Features

- **Authenticated access**: reads your UCDP token from `UCDP_API_TOKEN` and sends it in the `x-ucdp-access-token` header, so it never sits in code
- **Automatic pagination**: follows `NextPageUrl` until the last page and returns one DataFrame
- **Typed, documented endpoints**:
  - `get_events()`: UCDP Georeferenced Event Dataset (GED); filters by country, date range, type of violence, actor or dyad. Dates are parsed and violence types labelled.
  - `get_conflicts()`: UCDP/PRIO Armed Conflict Dataset (conflict-years)
  - `get_battle_deaths()`: battle-related deaths (dyad-years)
  - `get_nonstate()` and `get_onesided()`: non-state conflict and one-sided violence
  - `fetch()`: any other UCDP resource, with filters passed through as UCDP spells them
- **Analysis layer**:
  - `monthly_fatalities()`: events and best-estimate deaths per month, split by type of violence, with zero-filled months ready for plotting or time-series models
  - `fatalities_per_100k()`: joins annual UCDP deaths with World Bank population (`SP.POP.TOTL`) to give a comparable fatality rate
  - `top_actors()`: actors ranked by fatalities in events they were party to, on either side
  - `events_near()`: events within a radius of a point (great-circle distance), a building block for measuring conflict exposure around survey respondents
  - `world_bank_indicator()`: any World Bank indicator for one country, for your own joins
- **Quota-aware**: a dataset version can be set per call (UCDP publishes a new release every year), retries for server errors are capped, and `client.requests_made` tracks usage against UCDP's daily limit of 5,000 requests, which counts failed requests too
- **Tested**: 15 unit tests with mocked HTTP responses run in CI on Python 3.10 and 3.12, offline and without using any quota

## 🚀 Quickstart

```bash
pip install git+https://github.com/YOUR-HANDLE/ucdp-toolkit
export UCDP_API_TOKEN="your-token"   # request one by email from UCDP (see their API docs)
```

```python
from ucdp_toolkit import UCDPClient, monthly_fatalities, fatalities_per_100k

client = UCDPClient()                                    # picks up UCDP_API_TOKEN
events = client.get_events(country=501, start="2010-01-01")   # 501 = Kenya (Gleditsch & Ward code)

monthly = monthly_fatalities(events)                     # month × type of violence
rates = fatalities_per_100k(events, iso3="KEN")          # joined to World Bank population
```

UCDP filters countries by **Gleditsch & Ward codes**, not names. For example, Kenya is 501.

### Example: Kenya, 2010 onward

[`examples/kenya_monthly_fatalities.py`](examples/kenya_monthly_fatalities.py) fetches every GED event for Kenya since 2010, then produces the monthly series by type of violence, the annual rate per 100,000 and the five deadliest actors, and plots the chart below.

<!-- TODO: run the example with your token, commit docs/img/kenya_monthly_fatalities.png, then uncomment:
<p align="center"><img src="docs/img/kenya_monthly_fatalities.png" alt="Kenya monthly conflict fatalities by type of violence" width="85%"></p>
-->

## 🗂️ Repository structure

```
ucdp-toolkit/
├── src/ucdp_toolkit/
│   ├── __init__.py
│   ├── client.py          # auth, retries, pagination, typed endpoints
│   ├── analysis.py        # monthly series, World Bank join, actor ranking, distance filter
│   └── exceptions.py      # auth / rate-limit / request errors
├── tests/
│   ├── test_client.py     # pagination, filters, versioning, error handling (mocked HTTP)
│   └── test_analysis.py   # every analysis function against a small fixture
├── examples/
│   └── kenya_monthly_fatalities.py
├── docs/img/
├── .github/workflows/ci.yml
├── pyproject.toml
└── LICENSE
```

## 🧠 Design decisions

<!-- Draft from the code. Rewrite in your own words, and add anything from your proposal that's missing. -->
- **Why UCDP.** UCDP's event data is hand-coded from news and NGO sources and published with uncertainty bounds (`low`, `best`, `high` death estimates). That makes it a standard input for conflict research, yet there was no Python client.
- **Deterministic, not LLM-based.** The analysis layer only aggregates, joins and measures distances on fields UCDP publishes. Every number can be traced back to UCDP records and reproduced exactly, which matters for policy work, where an analyst has to defend each figure.
- **Respecting the quota.** UCDP allows 5,000 requests a day, and failed requests count. So retries are capped at two and only cover server errors, pagination follows UCDP's own `NextPageUrl` rather than guessing page counts, and the client tracks the requests it has made.
- **Versions are explicit.** UCDP republishes its datasets every year, and figures can change between releases. The version is a parameter, so analyses can be pinned and reproduced.
- **Next with more time:** accept country names as well as Gleditsch & Ward codes, cache responses on disk to save quota, and validate columns with a schema so changes in UCDP's output fail loudly.

## 🔭 Roadmap

- [ ] Accept country names or ISO3 codes, converted to Gleditsch & Ward codes automatically
- [ ] On-disk response caching to save quota during repeat analyses
- [ ] Publish to PyPI
- [ ] Reuse the collection pipeline for a study of conflict exposure and political attitudes in Kenya (Afrobarometer + `events_near`)

## 📄 Citation & data

Data are provided by the Uppsala Conflict Data Program (UCDP) and the World Bank. If you use UCDP data, cite the relevant UCDP dataset papers as UCDP's terms require. This package is not affiliated with UCDP or the World Bank.

## License

MIT © Loon Wei Foo

---
<sub>Part of [Loon Wei Foo's portfolio](https://github.com/YOUR-HANDLE) · conflict data, political economy, defence policy</sub>
