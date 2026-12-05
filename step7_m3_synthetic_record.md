# Step 7, M3: synthetic results and development decisions (6 Dec)

Status: development evidence on generated data. It checks the implementation under the
model's own assumptions. It is not evidence about real bakery demand.

## 1. What was run
- Code: src/m3_level.py (level fit, kappa candidates A, A*, B), src/m3_synthetic.py (generator).
- Matrix: true kappa 0.15, 0.25, 0.35 x five settings (R, AD1, AD2, MISSPEC_KAPPA, MISSPEC_DRIFT),
  2,000 cells per run, seeds 7 (generation) and 11 (stock rules), true levels from the 8,400 V1-cut plain means.
- Saved: step7_m3_synthetic_kappa.csv, step7_m3_synthetic_levels.csv.
- Pre-registered expectations: step7_m3_spec.md section 6 (committed d379e4c before any run).

## 2. Verdicts against the pre-registered expectations
- E1 PASS: exact-only cells match the closed form (largest relative error 1.5e-08).
- E2 FAIL: the level shift on cells with no sold-out day is outside tolerance of -kappa^2/4 in 7 of the 9 R, AD1, AD2 runs.
- E3 holds in 9 of 9 runs: kappa-A is 8.5 to 14.8% below truth; kappa-A* is -1.7% to +5.6%; kappa-B is +14.3 to +23.5%.
- E4 PASS (random stock): oracle M3 has smaller absolute bias than the plain mean at all three kappa.
- E5 PASS (AD1, AD2): same direction. Under AD1 a large residual bias remains (-6.7% at kappa 0.25, -13.3% at 0.35).
- E6 read only: M3 level RMSE is much larger on cells with 3 sold-out days (29.9 vs 10.2 plain at kappa 0.25, rule R).
- E7 sensitivity only: spread varying by cell and a drifting level are in the CSVs; no verdict.
- E8 PASS: 0.00% failed and 0.00% ambiguous fits in every run.
- E9 PASS: the negative-mass stop triggers at true kappa 0.35 for kappa-B and kappa-A*.

## 3. E2 diagnosis (the verdict stays FAIL; the model is unchanged)
- On all 2,000 cells, uncensored, the measured shift is -0.51%, -1.22%, -1.91% at kappa 0.15, 0.25, 0.35.
  The formula -kappa^2/4 gives -0.56%, -1.56%, -3.06%: it over-predicts by about 9%, 22%, 38%.
  The formula is a second-order approximation used beyond its range.
- "No sold-out day" is a selected subset. Under R the selection effect is small. Under AD1 and AD2 the subset sits
  about 2 points lower than the uncensored cells (kappa 0.25: AD1 -3.26%, AD2 -2.95%; AD1 subsets are small).

## 4. Pooled level error (cells with 0 to 3 sold-out days, percent of true level)
- Under R at kappa 0.25: plain mean bias -5.82, RMSE 12.04; full M3 bias +0.98, RMSE 14.89; M3 on cells with at most 2 sold-out days bias -1.63, RMSE 12.25.
- Under R at kappa 0.35: plain -8.66 / 16.16; full M3 +1.99 / 21.47; at most 2: -2.78 / 15.85.
- Under AD1 at kappa 0.25: plain -17.09 / 22.60; full M3 -4.68 / 16.42; at most 2: -14.03 / 21.18.
  Under AD1, 510 to 734 of 2,000 cells are sold out on all four days and cannot be fitted.
- Under misspecified spread, full M3 is worse than the plain mean on RMSE; the at-most-2 version beats the plain mean.
- No single threshold wins in every setting. Real sell-out shares resemble R at kappa 0.25 more than AD1.
- kappa-B has the highest or near-highest level RMSE in nearly every run. kappa-A scores slightly better than the oracle kappa,
  which is partly cancellation of the fit's small downward level shift, not evidence that kappa-A is right.

## 5. Decisions (accepted by Jeeps, 6 Dec, before any real-data fit or scoring)
- Decision 1, kappa: kappa-A* is the primary kappa (kappa-A x sqrt(4/3)). kappa-A is reported alongside, not scored.
  kappa-B is a diagnostic only. This reverses the provisional choice of kappa-B in F1.
  Reason: A* was closest to the truth in all 9 main runs and its level error is within a few tenths of the oracle's.
- Decision 2, treatment of cells with many sold-out days (Option W):
  Variant Y (primary): M3 on cells with at most 2 sold-out days; cells with 3 or 4 sold-out days, and cells with no exact day,
  keep the M2 level and are flagged. Variant X (declared variant): M3 on every cell with at least one exact day;
  only all-sold-out cells keep the M2 level.
  Both variants are declared before scoring; Step 9 selects under rule 5g. Scoring two variants adds one comparison.
- The kappa fit still uses all cells with at least one exact day, as tested. One shared kappa per cut;
  estimates by location type are labelled diagnostic fits.
- Promo and holiday factors stay unchanged and sales-based (D3).
- Stop rules stay: kappa on a search edge, or negative mass above 0.1%, stops the run and is reported.

## 6. Limits of this evidence
- The generator is my model of demand (Normal, proportional spread) and my guesses at stock rules; the real stock rule is unknown.
- The thresholds were judged on the same synthetic runs that motivated them.
- Sell-out share is not hidden demand. The recorded cap (trays x 12) is treated as accurate; its real accuracy is unproven.
- These results do not show that M3 improves real forecasts or costs; that is decided only by the V1 to V5 scoring and Step 9.
- TEST stays closed.
