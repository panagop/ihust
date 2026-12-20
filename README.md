# ihust

Teaching material for structural engineering courses (reinforced concrete, matrix
structural analysis, repairs and strengthening) at IHU Civil Engineering, in Greek.

- **Book:** https://panagop.github.io/ihust/ (Jupyter Book, source in `docs/`)
- **Streamlit app:** course tools for students, such as the Σκυρόδεμα ΙΙ assignment checker
  (`streamlit/app.py`)

This is an experimental project and may be discontinued. Do not depend on it from other projects.

## Contents

| Folder | What it holds |
| --- | --- |
| `docs/` | The book: matrix statics examples, RC I–III, repairs (moment–rotation per ΚΑΝ.ΕΠΕ.) |
| `streamlit/` | The Streamlit app (`app.py`, pages in `views/`) |
| `ihu-courses-jupyters/` | Course notebooks and homework (`ihu/`, older `teicm/`) |
| `notebooks/` | Loose notebooks and experiments |
| `src/ihust_codes/` | Code-rule modules (EC2, EC8, concrete sections) |
| `src/statics/` | Matrix statics helpers |
| `src/streng/` | Older library, kept only for the older notebooks |
| `static/` | Standalone HTML pages, published with the book |
| `tools/grading/` | Scripts used for grading |
| `marimo/` | marimo notebooks |

## Setup

Needs [uv](https://docs.astral.sh/uv/). Python 3.12 is required (openseespy needs it on Linux).

```powershell
uv sync
```

## Run

```powershell
uv run streamlit run streamlit/app.py     # the app
uv run jupyter lab                        # the notebooks
uv run jupyter-book build docs            # the book, into docs/_build/html
```

## Publish the book

```powershell
.\publish.ps1 -BuildOnly    # build and add static/, without publishing
.\publish.ps1               # build and push to gh-pages
```

`publish.ps1` refuses to publish uncommitted or unpushed work (`-Force` overrides this).
