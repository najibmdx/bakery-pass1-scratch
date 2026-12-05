# Step 6 - Simple baseline (B0), Pass 1 sandbox

Run on validation windows V1 to V5 only. TEST was not run (the code blocks it).

## Decisions (Jeeps)
- Forecast: average units_sold of the latest four valid, non-promo, same-weekday days for the same outlet and item, dated on or before the cut. History is searched back until four are found.
- Valid = not a closure day and not one of the 30 impossible keyed rows. The 570 other keyed rows are kept.
- Promo days are skipped using the row-level promo flag. Checked: each promo date flags exactly one item in all 40 outlets (history: 56 dates, 8 items x 7 days; holdout: 7 dates, I20).
- Valid sell-out rows are kept and labelled stock-limited (valid, trays above 0, units_sold = trays x 12). The baseline forecasts observed sales.
- Short history: average the 1 to 3 values found. If none: item average for the same location type and weekday from valid non-promo pre-cut history, logged. If that is empty too: stop with an error.
- Trays = max(1, ceiling(forecast / 12)). A simple reference rule, not claimed cost-optimal.
- Matching weekdays get the same forecast in all four weeks of a window.
- Ignored on purpose: promos, school holidays, public holidays in the forecast window.
- F1 (copy the latest same weekday) left optional, not built.
- Day-type breakdown (promo, school holiday, public holiday, plain days) moved to the start of Step 7.

## Code
src/baseline_lib.py: loader and row flags, window table (TEST blocked), history_before_cut, window_calendar (nine allowed columns only), window_actuals (scorer only), predict_baseline, tray_rule, score_components, summarize.
Raw totals: step6_b0_components.csv.

## Checks done
- Predictor refused calendar columns outside the nine allowed and history dated after the cut.
- Tray rule on 10, 24, 34, 49 gave 1, 2, 3, 5; O29, I05, Mondays at the V3 cut used 6 Apr, 30 Mar, 23 Mar, 16 Mar (average 70.5, 6 trays).
- Short-history, fallback and stop-with-error branches tested on made-up cases.
- Scorer: hand-worked rows exact; perfect forecast WAPE 0; doubled forecast WAPE 1.0; a missing prediction is refused.
- Rerun gave identical totals (largest difference 0.0).

## Results, V1 to V5 pooled (140 validation days, 167,360 scored rows)
| view | WAPE | bias | tray cost SGD |
|---|---|---|---|
| x1.00 | 0.1691 | -0.0078 | 864,033 |
| x1.10 | 0.1916 | -0.0435 | 1,137,303 |
| x1.25 | 0.2294 | -0.0926 | 1,563,401 |
| Check 1 (non-sell-out rows, 114,259) | 0.1805 | +0.0558 | 635,347 |

Check 2 (sell-out rows, 53,101): provable shortfall = 13.2% of units sold on those rows.
WAPE at x1.00 by window: V1 0.1746, V2 0.1666, V3 0.1756, V4 0.1628, V5 0.1663.
Tray cost at x1.00 by window: V1 177,908; V2 167,714; V3 173,963; V4 170,262; V5 174,187.
By week (all windows), WAPE x1.00: 0.1593, 0.1624, 0.1779, 0.1770. Tray cost x1.00: 194,994; 210,588; 225,628; 232,823.
Eligible rows: V1 33,600; V2 32,968 (630 closure + 2 impossible removed); V3 33,595; V4 33,598; V5 33,599.
Forecast levels: all 33,600 per window were own_full; the fallback and short-history branches never fired on real data.

## Limits
- Forecasts observed sales; stock-limited sales sit inside the averages; true demand is never seen.
- The x1.10 and x1.25 rows are what-ifs, not a range for the truth.
- Check 1 favours low-demand days; Check 2 is never read alone.
- The rise in error from week 1 to week 4 is not attributed to forecast age: weeks also differ in holidays and promos.
- The tray cost total is for 140 validation days, not a four-week cost.
- Whole-tray rounding alone cost SGD 57,906.25 in V2 at x1.00 even with a perfect forecast of sales.
- B0 is a candidate-defined baseline. Nothing here says how real supervisors perform.
- Hypothesis for Step 7 (not a finding): with a noise estimate of about 0.19, B0 may already be close to the ordinary-day floor at x1.00, so gains may come mainly from promos, holidays and the cost side.

## Carry forward
Day-type breakdown (Step 7 start); main-estimate rule (4g); F1 optional; all-600 keyed sensitivity check; log any fallback use (none in V1 to V5); public-holiday date list still unchecked against an official calendar.
