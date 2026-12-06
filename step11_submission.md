# Step 11: generate submission.csv

## What was decided (Jeeps)
- Mapping: predicted_demand = fc_M3_Y (the plain forecast, no x1.10 scaling; the scenarios are for scoring only) and trays = tr_M3_Y_R1 (Rule 1).

## What was done
1. Read step9_final_forecasts.csv (33,600 rows, 8 columns, 0 duplicate keys, 0 nulls).
2. Wrote a first valid submission.csv from it (kept date, outlet_id, item_id; renamed fc_M3_Y to predicted_demand and tr_M3_Y_R1 to trays). Output audit: 10 of 10 checks passed.
3. Wrote src/make_submission.py (new file, outside the freeze list): build_submission() reads data/bakery.db read-only, takes history through 30 Aug 2026 and the holdout calendar columns only, runs the frozen final_lib.fit_cut and final_lib.forecast_m3y_r1, runs 11 internal checks (stops with an error if any fails), and returns the table; main() writes submission.csv.
4. Test in the notebook: build_submission() compared in memory with the audited submission.csv. Same columns, same keys in the same order, largest forecast difference 0, tray differences 0, kappa A* 0.2393, total trays 135,775. 76 s.
5. Real entry point: `uv run python -m src.make_submission` wrote submission.csv (33,600 rows, kappa A* 0.2393, total trays 135,775, 78 s) and exited with code 0.
6. Output audit repeated on the file written by step 5: 10 of 10 checks passed; mean forecast 42.45 per row, mean trays 4.041 per row, total trays 135,775 (all equal to Step 9).

## Audit (Check, Evidence, Issue, Consequence, Decision)
| Check | Evidence | Issue | Consequence | Decision |
|---|---|---|---|---|
| Required format | columns date, outlet_id, item_id, predicted_demand, trays; 33,600 rows | none | file has the required shape | proceed |
| Keys match the holdout | key set equals the holdout table: 0 missing, 0 extra, 0 duplicates; 1,200 rows per date, 28 dates | none | every holdout outlet-item-date has one row | proceed |
| Values | forecasts finite, minimum 6.265, none negative; trays whole, 1 to 15; trays equal the frozen rounding rule on all rows | none | no invalid values | proceed |
| Same method as Step 9 | totals equal Step 9 (42.45, 4.041, 135,775); pipeline output identical to the saved forecasts | none | submission comes from the frozen M3_Y_R1 | proceed |
| Pipeline reproduces the file | in-memory comparison and the command-line run, exit code 0 | run in Jeeps's own environment only | file can be regenerated from the database | Step 12 to rehearse on a fresh clone |
| Not checked here | fresh clone, run.sh, pyproject.toml and uv.lock contents, wall-clock time in a clean environment | none yet | Step 12 | carry forward |

## Notes and limits
- Valid formatting does not show predictive quality. The estimates are the what-if estimates in report.md.
- The pipeline does not run the git freeze-hash check used in the notebook (it needs git history). The frozen files are unchanged.
- The fallback-use log for the final run (location-type fallback) has still not been logged separately.
- No number in report.md changed in Step 11. The report's timings (fit 72 s, forecast 1.2 s) are notebook timings; the command-line run took 78 s in total.
