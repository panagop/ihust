# Code copied from strex-py

strex-py (`D:\repos\strex-py`) is not public, so this repo keeps copies of the modules it needs.
Never edit a copy: re-copy it from strex-py, change its doctest imports from `strex` to
`ihust_codes` (the only intended difference besides the docstring header), and update its date
here and in its docstring.

| Copy in ihust | Source in strex-py | Copied | Last checked |
|---|---|---|---|
| `src/ihust_codes/en1992_1_1_2004/effective_width.py` | `src/strex/codes/en1992_1_1_2004/effective_width.py` | 2026-11-28 | 2026-12-20 |
| `src/ihust_codes/en1998_1_2004/seismic_action.py` | `src/strex/codes/en1998_1_2004/seismic_action.py` | 2026-11-28 | 2026-12-20 |
| `src/ihust_codes/concrete/t_section.py` | `src/strex/concrete/t_section.py` | 2026-11-28 | 2026-12-20 |

## Check for updates

From the strex-py repo, list commits to a source file since its copy date:

```powershell
git -C D:\repos\strex-py log --oneline --since=<Copied> -- <Source>
```

No output means the copy is current: update "Last checked". Otherwise re-copy the file, run the
doctests (`uv run python -m doctest -v <copy>` or `uv run pytest --doctest-modules src/ihust_codes`),
and update both dates.

## Copied from the teaching repo

Notebooks taken from `D:\repos\teaching` (also not public). Same rule: re-copy rather than edit,
then reapply these ihust changes (2026-12-20):

- first cell: link to the older ihust notebook (`moment_rotation_beams.ipynb` / `..._columns.ipynb`);
- section images moved out of cell attachments to `docs/repairs/images/` (Jupyter Book does not
  render `attachment:` images);
- (Α.6α) written as display math (inline, its `[...](...)` was read as a link);
- `VRccalc`, (Σ.3): σc = N/Ac without a zero floor, negative in tension, as in the code text (PDF
  p. 217, printed 7-11) and strex-py. The teaching source still floors it at zero; affects only
  axial tension, not the examples.

| Copy in ihust | Source in teaching | Copied | Last checked |
|---|---|---|---|
| `docs/repairs/moment_rotation_beams_kanepe2022.ipynb` | `courses/episkeves/notebooks/mtheta-beam.ipynb` | 2026-12-20 | 2026-12-20 |
| `docs/repairs/moment_rotation_columns_kanepe2022.ipynb` | `courses/episkeves/notebooks/mtheta-column.ipynb` | 2026-12-20 | 2026-12-20 |

Check with `git -C D:\repos\teaching log --oneline --since=<Copied> -- <Source>`.
