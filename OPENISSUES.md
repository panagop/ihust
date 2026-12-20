# Open issues

- 2026-12-20: Check the strex-py copies for updates now and then (see `STREX_COPIES.md`).
- 2026-12-20: `src/streng/` is still used by older notebooks (homework 2021–25, `notebooks/csm`,
  `notebooks/aggelos-aggelina`). Leave them as they are unless one is reused, then switch it to the
  copies in `src/ihust_codes`.
- 2026-12-20: Jupyter Book is pinned to `<2` in `pyproject.toml`. Moving `docs/` to Jupyter Book 2
  (a different build system; `_config.yml` and `_toc.yml` must be converted) is a separate job.
- 2026-12-20: `docs/rc1/enal_loads.md` (~line 55, "σύμφωνα με το σχήμα:") shows no figure. Candidates
  already exist but are unused: `images/enal/enallaktes.png` (commented out at ~line 66) and
  `images/enal/moment_beam_middle.png`.
- 2026-12-20: `README.md` is a placeholder.
- 2026-12-20: Clutter to remove or rename: `notebooks/Untitled.ipynb`,
  `ihu-courses-jupyters/teicm/analysis/test4_dual-Copy1.ipynb`.
