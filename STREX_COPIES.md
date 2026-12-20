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
