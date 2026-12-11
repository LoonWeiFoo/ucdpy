# Changelog

All notable changes to this project are documented here.
The format follows Keep a Changelog, and the project uses Semantic Versioning.

## [0.1.0.post1] - 2026-12-11

### Changed
- README and documentation only: absolute links, install instructions, chart. No code changes.

## [0.1.0] - 2026-12-10

### Added
- `UCDPClient` with `fetch()` plus `get_events`, `get_conflicts`, `get_dyads`, `get_battle_deaths`, `get_nonstate`, `get_onesided` and `get_organized_violence`
- Automatic pagination via `NextPageUrl`
- Filter validation (`validate_filters`) run before every request, with a "did you mean" suggestion; `validate=False` to skip it
- Analysis helpers: `monthly_fatalities`, `fatalities_per_100k`, `top_actors`, `events_near`, `world_bank_indicator`
- Offline test suite using saved API responses, Sphinx docs and a vignette notebook
- `cite()` returns the references to cite for each UCDP resource and version
- `tidy()` converts records to analysis-ready DataFrames: snake_case names, parsed dates, and `Int64` year and fatality columns. Used by every endpoint
- `as_frame=False` on `fetch()` and every endpoint returns UCDP's raw records instead of a DataFrame
- Optional on-disk response cache (cache=True), max_requests budget, request_delay, timeout retries with Retry-After, UCDPNotFoundError
- Optional DuckDB export: save_to_duckdb() and query_duckdb() (install with ucdpy[duckdb])
- GitHub Actions CI running the offline test suite on every push and pull request
- Full numpy docstrings for all endpoints and analysis functions