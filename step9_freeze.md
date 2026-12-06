STEP 9 FREEZE - written before TEST is opened
Written 2026-12-06. Code at commit f3fcee02c0bb067e6b11628d6b5060c0d4239fc9.
TEST per-row expectations were committed earlier at 35d4c31.

1. WHAT IS FROZEN
   Candidate M3_Y_R1 (M3 level variant Y, order rule 1) and its exact implementation (section 2).
   Selected under rule 5g on V1-V5 (167,360 scored rows): the smallest worst SGD gap to the cheapest
   of the four candidates across x1.00 / x1.10 / x1.25. Worst gap 40,812 SGD (4.76% of the cheapest
   cost in its worst scenario, x1.00). M2_R2 is second at 47,809 SGD (3.38%, worst in x1.25).
   Margin 6,997 SGD.
   This is the rule's winner, not a proven best forecast of true demand. Rule 5g is SGD-first; in the
   percent view M2_R2 (3.38%) is lower than M3_Y_R1 (4.76%).
   The four candidates are M2_R1, M2_R2, M3_Y_R1, M3_Y_R2. No candidate is added.

2. EXACT RECIPE (code at the commit above; files and blob IDs in section 8)
   Entry point: src/final_lib.py, forecast_m3y_r1(history, calendar, window). It reproduced the saved
   V1-V5 levels, kappa, forecasts and Rule 1 trays with zero difference (Action 123).
   2.1 Rows. History = rows dated on or before the cut. A row is eligible unless it is a closure row
       (trays_received = 0) or an impossible keyed row (keyed_in = 1 and units_sold > 12 x trays_received).
       Closure and impossible rows are missing, not zero. Possible keyed rows (570) are kept.
       A sold-out row = eligible, trays_received > 0 and units_sold = 12 x trays_received.
   2.2 Baseline (baseline_lib.predict_baseline with skip_school_holiday = True). For each outlet x item x
       weekday cell: mean units_sold of the latest 4 valid days up to the cut. Valid = eligible, promo = 0,
       school_holiday = 0. Public-holiday days are valid. A cell with no valid day takes the mean of its
       location type x item x weekday; if that is missing too, the code stops with an error.
   2.3 Promo factor (baseline_lib.shared_promo_factor). Median, over promo weeks that ran all 7 days and
       ended on or before the cut, of: mean units_sold per eligible row of the promoted item in its promo
       week / mean units_sold per eligible row of the same item in the up to 28 days before the promo
       start (all eligible rows, whatever their holiday flags). One shared factor for all items. It
       multiplies rows with promo = 1. The code stops if no promo week is complete.
       TEST has no promo rows.
   2.4 School-holiday factor (baseline_lib.holiday_factors, predict_m2). For each school-holiday episode
       that ended strictly before the cut, and each location type: ratio = sum of units_sold on used
       holiday rows / sum of their matched baseline means. Valid rows: eligible, promo = 0,
       public_holiday = 0. Baseline = valid non-holiday rows in the 28 days before the episode (clipped to
       the first history date), matched on outlet x item x weekday. Holiday rows with no baseline or a
       zero baseline mean are dropped and counted. Factor per location type = median of its episode
       ratios. It multiplies rows with school_holiday = 1, promo = 0, public_holiday = 0.
       TEST has no school-holiday rows. There is no public-holiday factor: public-holiday rows get the
       plain baseline or level.
   2.5 M3_Y level (m3_real.select_observations, m3_level.fit_level, m3_real.level_variants). Same latest
       4 valid days per cell; cap = 12 x trays_received; a sold-out day is censored at its cap. Demand
       model: Normal(mu, (kappa x mu)^2) with one shared kappa. The level mu of each cell is the maximum
       likelihood level, searched on a 400-point log grid from max(0.25 x plain mean, 0.001) to
       min(8 x plain mean, 10 x largest cap). If the best point sits on a grid edge the range is widened by
       a factor of 4, up to 12 times. Then 6 zoom rounds of 41 points. Converged if the zoomed
       log-likelihood is at least the grid best minus 1e-9. A second local maximum within 0.01
       log-likelihood marks the cell ambiguous. A cell whose used days are all sold out is structural
       (no fit). A cell with only zero days gets level 0. Variant Y uses the fitted level only where the
       status is ok, ambiguous or zero AND the cell has at most 2 sold-out days among its used days;
       every other cell keeps the M2 baseline level.
       Fallbacks to the M2 level at V1..V5: 567, 715, 611, 596, 788 of 8,400 cells per cut. Fit statuses
       were only ok and structural (13, 36, 23, 24, 52 structural); none failed to converge.
   2.6 kappa A* (m3_real.kappa_a_star, m3_level._search_kappa). kappa A = the value maximizing the summed
       profile log-likelihood, with every cell's level refitted at each kappa. Search: 25 log-spaced
       points from 0.02 to 0.60; if the best point is the top one, extend to 2.0 with 12 more points; then
       4 zoom rounds of 9 points. kappa A* = kappa A x sqrt(4/3).
       sqrt(4/3) is a chosen heuristic degrees-of-freedom correction taken from the plain-Normal case
       (step7_m3_spec.md, section 4). It is not shown to be unbiased for censored data.
       Stop (no forecast) if the best kappa is at a search edge, or the implied probability of negative
       demand Phi(-1/kappa A*) is above 0.1%. kappa A* at V1..V5: 0.239873, 0.235140, 0.230501,
       0.232551, 0.236053. Rule 1 trays do not use kappa; kappa only sets the M3 levels.
   2.7 Forecast = level (Y level, else M2 baseline) x promo factor applied x school-holiday factor
       applied, multiplied in that order (as in rl_lib.make_fc).
   2.8 Order rule 1: trays = max(1, ceil(round(forecast / 12, 9))).
       The round(..., 9) is a numerical tolerance. Without it, a forecast that is only floating-point
       noise above an exact multiple of 12 would order one extra tray. It can change an order only when
       a forecast exceeds a multiple of 12 by less than about 6e-9 buns. On the saved V1-V5 forecasts,
       plain ceil(forecast / 12) and this rule give identical trays on all 167,360 rows for both M2 and
       M3_Y (0 rows differ). The disk implementation at the commit above reproduces all saved Rule 1
       trays (Action 123). Rule 2 (tray_lib.choose_trays) is not part of the frozen candidate.
   2.9 Cost per row: shortage = (price - cost) x max(D - 12 t, 0); leftover = cost x max(12 t - D, 0).
       Scenarios x1.00 / x1.10 / x1.25 multiply the demand of sold-out rows (what-ifs, not facts).
       check1 = non-sold-out rows only (known demand). x1.00 is the no-hidden-demand case, not a cost
       lower bound. x1.10 is a chosen intermediate scenario, not a midpoint, and closeness to break-even
       is not a justification.

3. ESTIMATE RULE 4g (holdout and TEST)
   Headline cost and WAPE under x1.10. Per-row values by exact day-type group, averaged with equal
   weight over the V1-V5 windows that contain the group (contributing windows and row counts are
   reported), then multiplied by the target's row counts per group. Totals first, metrics after
   (WAPE = sum |f - D| / sum D; bias = sum (f - D) / sum D). Day type x weekday and pooled-by-rows are
   sensitivities only. A group with no support is not set to zero: borrow the plain group's per-row
   values, log it, or stop and ask. Not triggered for the holdout or for TEST.
   Holdout mix (33,600 rows): plain 22,520, school only 10,800, promo only 280.
   Holdout headline for M3_Y_R1 at x1.10: 219,023 SGD, WAPE 18.44%, bias -0.24%.

4. HOW TEST IS READ
   - TEST forecasts are made with history through 2 Aug (cut 2 Aug) using final_lib.forecast_m3y_r1,
     which refits kappa A* and the levels at that cut with the same recipe. If the kappa search stops,
     stop and report. Forecasts and trays are saved and committed BEFORE any TEST actuals are read.
     get_window("TEST", allow_test=True) is called only after this file is committed.
   - Only M3_Y_R1 is scored on TEST, under x1.00, x1.10 (headline) and x1.25, plus check1 (no saved
     expectation exists for check1). The result is reported whatever it is.
   - TEST calendar: 33,600 rows = 28 days x 1,200. Plain 31,200 rows; public only 2,400 rows
     (Sun 9 Aug and Mon 10 Aug). No school-holiday days and no promo days, so TEST says nothing about
     promo or school-holiday handling. Headline = all 28 days; supporting view = the 26 plain days.
   - FROZEN NOW: the per-row estimation values, step9_test_expectations_groups.csv (plain from V1-V5,
     public only from V1-V3, equal window weights).
   - PROVISIONAL: the expected totals in step9_test_expectations.csv use CALENDAR row counts (33,600 and
     31,200). For M3_Y_R1 at x1.10: 223,294 SGD, WAPE 19.31%, bias +0.47% (28 days); 202,501 SGD,
     WAPE 18.43%, bias -0.47% (26 days). At scoring, the expected totals are recomputed from the frozen
     per-row values using the ACTUAL ELIGIBLE row counts per group, separately for the 28-day view and
     the 26-day view (TEST has 4 impossible keyed rows that are not scored). The scored results are
     compared with the recomputed expectations.
   - Comparison: realised minus expected, with the V1-V5 window-to-window per-row spread shown for
     context (M3_Y_R1, x1.10: plain 6.30 to 6.61 SGD per row; public only 8.14 to 9.15). There is no
     pass or fail line. These are scenario-based scores, not observed true-demand performance.
   - TEST cannot change the candidate, settings or estimation procedure. Only a demonstrable
     implementation bug (a wrong date shift, a row filter that does not match Steps 3 and 4, a feature
     that peeks past the cut) permits a fix and rerun; every fix is logged and both TEST results are
     reported. Anything that changes a setting, feature, model type, scenario or the saved per-row
     values is tuning and is not allowed once TEST has been seen.

5. CHECKS RUN BEFORE THE FREEZE (status)
   All of these were written by Claude, run by Jeeps in his notebook, and their outputs read by Claude.
   Jeeps has NOT independently verified their underlying code or outputs. "Action N" is the comment at
   the top of the notebook cell.
   - Leakage tests: post-cut data scrambled, levels and kappa unchanged; positive control detected a
     change (notebook cell with the scrambled-data test).
   - Scorer self-check against the old scorer for Rule 1 and the Step 7 record (Step 8 cell).
   - Promo factor 1.3 / 1.5 / 1.7 (outside selection): ranking unchanged; margin of M3_Y_R1 over M2_R2
     narrows from about 9.2k (1.3) to about 4.0k (1.7).
   - All-600 keyed-rows check. The first version (Action 116) restored the 26 impossible rows instead of
     dropping the hand-keyed rows; Jeeps caught this. The corrected version (Action 118) verified the
     training inputs: 0 eligible keyed rows left, 514 rows removed (= keyed and eligible before),
     840 closure and 26 impossible rows still excluded, scoring keys identical (167,360 rows).
     Winner unchanged; margin 6,997 -> 6,932 SGD; largest pooled cost change 474 SGD (about 0.03%);
     individual forecasts moved by up to 9.5 buns (M2) and 13.4 buns (M3_Y).
   - Estimator variants (Action 117): M3_Y_R1 wins in all 8; holdout-mix margin 777 to 2,610 SGD.
   - O11 / O29 closures kept missing with dates intact; lookbacks skip them. Official public-holiday
     dates compared with the official list (11 of 11 compared dates matched). Calendar flags uniform
     across outlets; one promo item per promo date.
   - rl reproducibility (Action 120): rl rebuilt from src/rl_lib.py equals the in-memory rl on all 49
     columns. final_lib parity (Action 123): exact on V1-V5.

6. LIMITATIONS AND UNVERIFIED EFFECTS
   A. Assumptions the results rest on
      - Hidden demand is assumed (x1.00 / x1.10 / x1.25); the cheapest candidate changes with the
        scenario (M2_R1 at x1.00, M2_R2 at x1.10, M3_Y_R2 at x1.25).
      - Normal demand with one shared kappa; the sqrt(4/3) correction is a chosen heuristic.
      - The I20 promo factor is borrowed (shared median; I20 has never been promoted). The holdout has
        280 such rows.
   B. Observed weaknesses
      - The margin is thin (about 7.0k pooled, about 2.0k on the holdout mix) and depends on V1
        (leave-V1-out holdout-mix margin 777 SGD).
      - M3_Y_R1 is not the cheapest in any single scenario. M2 has the lower WAPE at x1.00, x1.10 and
        on known-demand rows. Leaders differ by window (M3_Y_R1 leads V1 and V3) and location
        (M3_Y_R1 leads MRT; M2_R2 leads estate).
      - Public-holiday rows cost more per row (M3_Y_R1 x1.10: 8.66 vs 6.49 SGD for plain) and weeks 3-4
        have higher WAPE; causes not tested.
   C. Effects not verified
      - Public-holiday days count as valid baseline days; their effect is untested.
      - Validation evidence for public-only days is three single days (Fri 3 Apr in V1, Fri 1 May in
        V2, Wed 27 May in V3). TEST has two public-holiday dates, Sun 9 Aug and Mon 10 Aug. No Sunday
        or Monday public day exists in V1-V5, so no weekday-matched check is possible.
      - 60 keyed rows and 4 impossible rows after 2 Aug (in the TEST period) are untested.
      - Puasa and Haji dates were marked "subject to confirmation" in the source.
   D. Not established here (could be investigated further; the true-demand reading is unresolved)
      - The promo and school-holiday factors are sales-based; whether they measure true demand lift
        is not established.
      - The recorded cap (trays x 12) accuracy.
      - A 1-4% per-bun cost residual for MRT outlets (hypothesis: MRT sells out slightly more often).
      - Hidden demand itself.
   E. Not checked: weekly chain totals, repeated identical values, item-location differences.

7. READ-BACK BY JEEPS (his words, 2026-12-06)
   "We freeze M3_Y_R1 and its exact implementation, selected by the existing SGD rule. Headline
   estimates use the assumed 10% hidden-demand scenario and the fixed day-type weighting procedure.
   TEST remains separate and cannot change the candidate, settings or estimation procedure.
   We generate TEST forecasts using history through 2 August, then score the selected candidate under
   all three scenarios. We compare its scores with the saved expectations, show historical variation
   for context, and report the outcome without declaring an arbitrary pass or fail. Only demonstrable
   implementation bugs permit a documented correction and rerun."

8. FILES AT THE COMMIT ABOVE (git blob IDs)
   src/baseline_lib.py  d6182199db5da95d7ff39d29b07972271b3e8ffd
   src/m3_level.py  e1e3ebdd7d51ff6e1afe480579049d5a016ba666
   src/m3_real.py  ce4e45c8daf6654149c49312905dd9aa7840a20a
   src/tray_lib.py  840f0e08464b504f7e2460ed3faa49a17d3b4aa0
   src/rl_lib.py  ffabe4e5eefcb7aa1c8b9119a8a25e779cc62d47
   src/final_lib.py  9b1df4d2ea48d9affbedb7cc093393f0aae2845e
   step7_m3_real_levels.csv  3a51f0e0413070c20f302cb6ca1790893fde41ce
   step7_m3_real_kappa.csv  9376c559dcab55f2a4f70e04484892268ea62945
   step9_test_expectations.csv  55022f400af99d2626d49a51d275e77654f1e403
   step9_test_expectations_groups.csv  aec2ed04bb6fd95db5054db103078b6041f57b51

9. AI-USE FACT
   Claude wrote every notebook cell and module above. Jeeps ran each cell in his own Jupyter and ran
   every git command himself.
