# Step 13: final verification (Pass 1 sandbox)

Tested commit: `875f8e9` (pushed, local main equal to origin/main at the start of Step 13).
The Step 13 commit adds only this record and the read-only check cells in `pass1_eda.ipynb`.
No file the pipeline uses was changed in Step 13.

## What was checked, and the evidence

| # | Check | Evidence | Result |
|---|---|---|---|
| 1 | Git state | `git status`: branch up to date with origin/main; only `pass1_eda.ipynb` modified (read-only cells from Actions 186, 187). `git log`: HEAD = origin/main = 875f8e9 | Pass |
| 2 | Inventory on pushed main | `git ls-tree` of origin/main lists src/, run.sh, submission.csv, report.md, eda.ipynb, pyproject.toml, uv.lock; `data/` not present; src/ holds all pipeline modules | Pass |
| 3 | Report against sources | Six headings exact. 18.44%, 219,023 (x1.10 headline), 40,812 (worst gap), 6,997 (margin) traced to `step9_selection.md`; 136,514 to `step3_handling.md`; kappa A* 0.2393, promo factor 1.4234 (8 promo weeks), school factors 1.0533 and 0.9454 and the 72 s / 1.2 s notebook timings to `step9_final_kappa.csv` and the selection record; 77 s to `step12_packaging.md`. The total of 135,775 trays is not quoted in the report | Pass |
| 4 | submission.csv | 10 of 10 checks passed: exact columns, 33,600 rows, no duplicate keys, keys equal the holdout table both ways, forecasts and trays equal the Step 9 file, forecasts finite and non-negative, trays whole and at least 1, 1,200 rows on each of 28 dates. Mean forecast 42.45, mean trays 4.041, total trays 135,775 | Pass |
| 5 | Fresh pull and run | `rehearsal-clone` pulled 75bb931 to 875f8e9 (docs and notebooks only, nothing in src/, run.sh, pyproject.toml or uv.lock changed). `uv run "C:\Program Files\Git\bin\bash.exe" run.sh` wrote 33,600 rows, kappa A* 0.2393, total trays 135,775, printed a run time of 80 s, exit code 0. `git status` clean, so the regenerated submission.csv is identical to the committed file | Pass |

## Timing record

- Step 12 fresh-clone run at 75bb931: printed run time 77 s (the figure in report.md).
- Step 13 run at 875f8e9: printed run time 80 s.
- Both are the pipeline's own timer: they exclude uv start-up and package installation.
- Machine: Windows 11, 28 logical processors, Python 3.12.16, no GPU.

## Audit

| Check | Evidence | Issue | Consequence | Decision |
|---|---|---|---|---|
| Files on pushed main | ls-tree of origin/main | none | required files present remotely | done |
| Report matches records | Actions 193 and 194 | three numbers stored in other formats in the record (0.1844, 219023.0, 40812.0) | no mismatch | done |
| Output file valid | Action 195, 10 of 10 pass | valid format does not show predictive quality | estimates stay what-if estimates in report.md | done |
| Reproduces from pushed commit | fresh pull and run, exit 0, git status clean | tested on Windows only | not shown on Linux or with plain `bash` on PATH | recorded as a limit |
| Code or dependency change since last rehearsal | pull listed only docs and notebooks | none | full re-evaluation not needed | done |

## Limits and open items (unchanged, none changes a reported number)

- Windows 11 only; plain `uv run bash run.sh` fails on this machine (no bash on PATH) and was not run; the Git-bash route was used.
- Public-holiday dates (13 in history, two in TEST) not checked against an official calendar.
- Claim-check items not checked by anyone: flags uniform across outlets per date, one promo item per promo date, chain weekly totals, item critical ratios, repeated identical values, item-level location differences. None is quoted in the report.
- `step9_selection.md` sections 3 and 5 are typed prose and unverified; not quoted in the report.
- Fallback-use log for the final run not recorded separately.
- Hidden demand is assumed, not measured; recorded cap accuracy unproven; the sqrt(4/3) correction is a chosen heuristic.
- Several earlier commits lack the attribution lines. Harmless; left as is.
