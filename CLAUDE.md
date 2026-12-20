# ihust

@OPENISSUES.md

## What this project is

- A **test bed**: teaching notebooks, a Streamlit app, Jupyter Book docs, and a place to try tools
  (e.g. T3 Code). It may be discontinued soon.
- **Nothing outside this repo may depend on it.** Never import from it, copy from it, or link to
  it from another project or from the global config.
- It may use other projects: read `D:\library`, and copy code from `D:\repos\strex-py`.

## Code from strex-py

- strex-py is not public, while this repo is public and deployed on Streamlit Cloud, so **copy**
  what is needed; never add strex-py as a dependency or import it.
- Copies go in `src/ihust_codes/<same path as in strex>`; each module docstring names the source
  file and the copy date. Never edit a copy here: re-copy it from strex-py.
- Every copy is listed in `STREX_COPIES.md`. Check it for updates as described there.
- Never change strex-py itself without asking.
- `src/streng/` is the old library, kept only for older notebooks. New code uses the copies.

## Environment

- uv, Python 3.12 (`requires-python = ">=3.12,<3.13"`; openseespy needs it on Linux).
- Streamlit app: `streamlit/app.py`. Docs: `docs/` (Jupyter Book 1.x).
- The book is published to GitHub Pages (`gh-pages`, https://panagop.github.io/ihust/) only by
  hand: `.\publish.ps1` (build, add `static/`, ghp-import). `-BuildOnly` to check locally first.
  It refuses to publish uncommitted or unpushed work. Publish only when asked.
