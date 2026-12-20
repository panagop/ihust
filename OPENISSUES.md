# Open issues

- 2026-12-20: Check the strex-py copies for updates now and then (see `STREX_COPIES.md`).
- 2026-12-20: `src/streng/` is still used by older notebooks (homework 2021–25, `notebooks/csm`,
  `notebooks/aggelos-aggelina`). Leave them as they are unless one is reused, then switch it to the
  copies in `src/ihust_codes`.
- 2026-12-20: Jupyter Book is pinned to `<2` in `pyproject.toml`. Moving `docs/` to Jupyter Book 2
  (a different build system; `_config.yml` and `_toc.yml` must be converted) is a separate job.
