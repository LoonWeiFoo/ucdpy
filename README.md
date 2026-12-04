<!--
  Replace "ucdp-toolkit" / "ucdp_toolkit" with your package's real name everywhere.
  Every <!-- TODO --> marks a fact only you have (function names, the APIs you combined, results). Don't publish with TODOs left in.
-->

# ucdp-toolkit

**A Python client for the Uppsala Conflict Data Program (UCDP) API, plus an analysis layer for conflict data.**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
<!-- After publishing: ![PyPI](https://img.shields.io/pypi/v/ucdp-toolkit?style=flat-square) -->
<!-- After adding CI:  ![Tests](https://github.com/YOUR-HANDLE/ucdp-toolkit/actions/workflows/ci.yml/badge.svg) -->

UCDP is one of the most widely used sources of data on organised violence, but its API had no Python client. Researchers ended up writing the same pagination, authentication and JSON-flattening code over and over. `ucdp-toolkit` handles that and returns tidy `pandas` DataFrames. On top of the client sits an analysis layer that joins UCDP events with other public APIs. That layer is deterministic and inspectable; it uses no LLM classification.

> Built as the final project for <!-- TODO: course name/code -->, Columbia University, Fall 2026.

---

## ✨ Features

- **Authenticated access**: reads your UCDP API token from an environment variable, so it never sits in code
- **Automatic pagination**: fetches every page of a query and returns one DataFrame
- **Typed, documented endpoints**: <!-- TODO: list the UCDP datasets you wrap, e.g. GED events, UCDP/PRIO armed conflict, battle-related deaths -->
- **Analysis layer**: <!-- TODO: one line per function, e.g. "event counts by country-month", "join with <API> to add <variable>" -->
- **Tested**: unit tests with mocked responses, so the suite runs offline and never uses up API quota

## 🚀 Quickstart

```bash
pip install ucdp-toolkit          # or: pip install git+https://github.com/YOUR-HANDLE/ucdp-toolkit
export UCDP_API_TOKEN="your-token"   # request one from UCDP
```

```python
from ucdp_toolkit import UCDPClient

client = UCDPClient()                       # picks up UCDP_API_TOKEN
events = client.get_events(country="Kenya", start="2015-01-01")   # TODO: match your real signature
events.head()
```

<!-- TODO: add one analysis-layer example and, ideally, a chart it produces saved to docs/img/ -->

## 🗂️ Repository structure

```
ucdp-toolkit/
├── src/ucdp_toolkit/
│   ├── __init__.py
│   ├── client.py          # auth, session, retries, pagination
│   ├── endpoints.py       # one method per UCDP dataset
│   ├── models.py          # response → DataFrame schemas
│   └── analysis/          # higher-level functions combining UCDP with other APIs
├── tests/                 # pytest; mocked HTTP responses in tests/fixtures/
├── examples/
│   └── kenya_walkthrough.ipynb
├── docs/
│   ├── img/
│   └── proposal.md        # condensed project proposal (problem, design, scope)
├── .github/workflows/ci.yml
├── pyproject.toml
├── CHANGELOG.md
└── LICENSE
```

## 🧠 Design decisions

<!-- This section is what turns a wrapper into a portfolio piece. 3–5 bullets, in your words. Prompts:
     - Why UCDP, and why no Python client existed
     - Why the analysis layer combines APIs deterministically instead of using an LLM to classify events
     - How you handled rate limits, versioned datasets, or schema changes
     - What you'd change with more time -->

## 🔭 Roadmap

- [ ] <!-- TODO --> 
- [ ] Reuse the collection pipeline for a study of conflict exposure and political attitudes in Kenya

## 📄 Citation & data

Data are provided by the Uppsala Conflict Data Program. If you use UCDP data, cite the relevant UCDP dataset papers as UCDP's terms require. This package is not affiliated with UCDP.

## License

MIT © Shon

---
<sub>Part of [Shon's portfolio](https://github.com/YOUR-HANDLE) · conflict data, political economy, defence policy</sub>
