project = "ucdpy"
author = "Loon Wei Foo"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",    # pulls docstrings from your code
    "sphinx.ext.napoleon",   # understands numpy-style docstrings
    "myst_nb",               # Markdown + notebooks
]
nb_execution_mode = "off"    # use saved outputs: no token needed on Read the Docs
exclude_patterns = ["_build", ".ipynb_checkpoints"]
html_theme = "furo"
