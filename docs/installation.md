# Installation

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
