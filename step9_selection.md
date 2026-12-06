STEP 9 SELECTION RECORD
Written 2026-12-06 after TEST was scored. Code and data commit at writing: 0638e86784dae5c6360c1e43ce2a5ee2ec7cb1db.
Companion to step9_freeze.md, which was committed before TEST was opened.
Commit trail: 35d4c31 TEST per-row expectations (from V1-V5, before TEST) | f3fcee0 final_lib.py |
46124a3 freeze | 50bd303 TEST forecasts and trays (before any TEST actual was read) | 0638e86 TEST results | 0bd511d this record | 3b76619 final refit and holdout forecast.

1. DECISION
   Chosen complete setup: M3_Y_R1 (recipe in step9_freeze.md section 2; code in src/final_lib.py).
   It is the winner under rule 5g (smallest worst SGD gap to the cheapest candidate across x1.00 / x1.10 /
   x1.25, pooled V1-V5). It is the rule's winner, not a proven best forecast of true demand.
   Plain words: M3_Y_R1 is not the cheapest in any single scenario, but its worst shortfall against the
   cheapest is the smallest of the four. The percent view (worst gap as a share of the cheapest cost)
   would favour M2_R2; rule 5g is SGD-first.
   Four candidates only, fixed before scoring: M2_R1, M2_R2, M3_Y_R1, M3_Y_R2. None was added.

2. COMPARISON (pooled V1-V5, 167,360 scored rows; SGD; scenarios are what-ifs on sold-out rows)
   Rule 5g ranking:
            total_x1.00  total_x1.10  total_x1.25  gap_x1.00  gap_x1.10  gap_x1.25  worst_gap worst_in  worst_gap_pct_of_cheapest  rank_5g
   cand                                                                                                                                   
   M2_R1       858107.0    1110475.0    1513130.0        0.0    19405.0    98175.0    98175.0    x1.25                       6.94        4
   M2_R2       875266.0    1091070.0    1462764.0    17158.0        0.0    47809.0    47809.0    x1.25                       3.38        2
   M3_Y_R1     898919.0    1103651.0    1450823.0    40812.0    12581.0    35868.0    40812.0    x1.00                       4.76        1
   M3_Y_R2     935912.0    1102523.0    1414955.0    77805.0    11453.0        0.0    77805.0    x1.00                       9.07        3
   Forecast quality (WAPE and bias; check1 = rows that did not sell out, known demand):
            WAPE_x1.00  WAPE_x1.10  WAPE_x1.25  WAPE_check1
   cand                                                    
   M2_R1        0.1673      0.1874      0.2241       0.1803
   M2_R2        0.1673      0.1874      0.2241       0.1803
   M3_Y_R1      0.1736      0.1889      0.2227       0.1969
   M3_Y_R2      0.1736      0.1889      0.2227       0.1969
            bias_x1.00  bias_x1.10  bias_x1.25  bias_check1
   cand                                                    
   M2_R1       -0.0023     -0.0383     -0.0876       0.0546
   M2_R2       -0.0023     -0.0383     -0.0876       0.0546
   M3_Y_R1      0.0394      0.0020     -0.0494       0.0995
   M3_Y_R2      0.0394      0.0020     -0.0494       0.0995
   Reading: M2 has the lower WAPE at x1.00, x1.10 and on check1; M3_Y is only barely better at x1.25.
   The M3_Y_R1 advantage is a cost advantage under the worst-case rule, not better accuracy.

3. WHERE THE WINNER WINS AND LOSES (consistency checks, read-only)
   - Cheapest candidate by scenario: M2_R1 at x1.00, M2_R2 at x1.10, M3_Y_R2 at x1.25.
   - By window: M3_Y_R1 leads V1 and V3; M2_R2 leads V2, V5 and (near tie) V4.
   - By location: M3_Y_R1 leads MRT outlets; M2_R2 leads estate outlets.
   - By holdout day-type group (plain, school only, promo only): M3_Y_R1 leads all three.
   - Public-holiday rows cost more per row than plain rows, and weeks 3-4 of a window have higher WAPE;
     causes were not tested.

4. HOLDOUT ESTIMATES (rule 4g; 31 Aug to 27 Sep; 33,600 rows: plain 22,520, school only 10,800, promo only 280)
   Headline = x1.10, weighted to the holdout's day-type row counts, equal window weights within each group.
   These are scenario-based what-ifs, not forecasts of observed true-demand performance.
   M3_Y_R1 under the three scenarios:
          cost_SGD    WAPE    bias
   scen                           
   x1.00  178730.0  0.1695  0.0347
   x1.10  219023.0  0.1844 -0.0024
   x1.25  287691.0  0.2180 -0.0533
   All four candidates at the headline scenario x1.10:
            cost_SGD    WAPE    bias
   cand                             
   M2_R1    220687.0  0.1832 -0.0426
   M2_R2    216617.0  0.1832 -0.0426
   M3_Y_R1  219023.0  0.1844 -0.0024
   M3_Y_R2  218622.0  0.1844 -0.0024
   Selection under 5g at the holdout mix: M3_Y_R1 wins; margin over the runner-up 2,009 SGD (about 0.9% of
   its x1.10 cost). The estimate comes from V1-V5 only. TEST is reported separately and is not blended in.
   Final refit and holdout forecast (Step 9; commit 3b76619). M3_Y_R1 was refit on all history through
   30 Aug 2026 (436800 rows) with the frozen recipe (final_lib F1, cut 2026-08-30) and used to forecast 31 Aug to 27 Sep.
   kappa A 0.2073, A* 0.2393 (not on a search edge; negative-demand mass 1.47e-05 against the 0.1% limit; 49 evaluations).
   Promo factor 1.4234 from 8 promo weeks (borrowed for I20, never promoted before); school-holiday factors
   estate 1.0533, MRT 0.9454 (learned from history; no reason for the direction was tested). 582 of 8400 cells use the
   M2 level; 31272 of 33600 rows come from the M3 level. Forecasts: 33,600 unique keys equal to the holdout keys, all
   finite and non-negative; trays are integers 1 to 15 and equal the frozen rounding; 135775 trays and about 1.43M
   forecast buns over the 28 days. Files: step9_final_forecasts.csv, step9_final_levels.csv,
   step9_final_kappa.csv (diagnostics and runtime: fit 72 s, forecast 1.2 s).
   These are forecasts, not scores: the holdout has no actuals. The TEST score stays historical evidence and
   does not become an observed holdout score.

5. SENSITIVITY (kept outside selection; the winner did not change in any of them)
   - Promo factor 1.3 / 1.5 / 1.7: ranking unchanged; margin over M2_R2 narrows from about 9.2k (1.3) to
     about 4.0k (1.7).
   - All-600 (all hand-keyed rows out of training, scoring rows unchanged; Action 118): winner unchanged;
     margin 6,997 -> 6,932 SGD; largest pooled cost change 474 SGD (about 0.03%).
   - Impossible rows restored to training (Action 116): winner unchanged; margin 6,997 -> 6,802 SGD.
   - Estimator variants (8; leave out each window; day type x weekday; pooled by rows): winner in all 8;
     holdout-mix margin 777 to 2,610 SGD; smallest when V1 is left out (777 SGD).

6. TEST (separate from validation; opened once; M3_Y_R1 only; no pass/fail line)
   Realised against the expectation recomputed at the actual eligible counts (33,596 of 33,600 rows
   eligible: plain 31,196, public only 2,400; 4 impossible keyed rows excluded; no closures).
                                              eligible_rows  real_total  exp_total_eligible    diff  diff_pct  real_wape  exp_wape  real_bias  exp_bias
   view                             scenario                                                                                                           
   28 days (headline)               x1.00             33596    177232.0            182478.0 -5246.0     -2.87     0.1720    0.1775     0.0438    0.0414
   26 days (plain only, supporting) x1.00             31196    161184.0            164420.0 -3237.0     -1.97     0.1646    0.1684     0.0364    0.0317
   28 days (headline)               x1.10             33596    220918.0            223268.0 -2350.0     -1.05     0.1897    0.1931     0.0068    0.0047
   26 days (plain only, supporting) x1.10             31196    201225.0            202475.0 -1250.0     -0.62     0.1820    0.1843    -0.0001   -0.0047
   28 days (headline)               x1.25             33596    294485.0            292143.0  2342.0      0.80     0.2247    0.2266    -0.0440   -0.0458
   26 days (plain only, supporting) x1.25             31196    269012.0            266954.0  2057.0      0.77     0.2169    0.2183    -0.0503   -0.0548
   check1 (rows that did not sell out; realised only):
                                     eligible_rows  real_total  real_wape  real_bias
   view                                                                             
   28 days (headline)                        23114    139897.0     0.1980     0.1085
   26 days (plain only, supporting)          21455    125630.0     0.1859     0.0952
   Per-row cost by day type, with the V1-V5 window-to-window range:
                         eligible_rows  real_cost_per_row  exp_cost_per_row  V1V5_min_per_row  V1V5_max_per_row
   scenario group                                                                                              
   x1.00    plain                31196              5.167             5.271             4.949             5.591
            public only           2400              6.687             7.524             7.073             7.896
   x1.10    plain                31196              6.450             6.490             6.301             6.613
            public only           2400              8.206             8.664             8.139             9.155
   x1.25    plain                31196              8.623             8.557             8.453             8.668
            public only           2400             10.614            10.495             9.915            11.140
   Reading: every headline difference is within about 3%, and the sign changes with the scenario.
   At x1.10 the 28-day total was 1.05% below expectation. All day-type and scenario cells are inside the
   V1-V5 range except public-only rows at x1.00 (below it; two days of data).
   What TEST does not show: that M3_Y_R1 is better than the other candidates (only it was scored); which
   hidden-demand scenario is true (the expectations move with the scenario too); anything about promo,
   school-holiday handling or the I20 borrowing (TEST has none of those days). It is one window with two
   public-holiday days (Sun 9 Aug, Mon 10 Aug), and V1-V5 has no Sunday or Monday public day.
   All 60 keyed rows after 2 Aug fall in TEST (56 scored, 4 excluded); their effect was not separated.

7. LIMITATIONS AND UNVERIFIED EFFECTS
   A. Assumptions: hidden demand is assumed (x1.00 / x1.10 / x1.25); Normal demand with one shared kappa;
      sqrt(4/3) is a chosen heuristic correction; x1.10 is a chosen scenario; the I20 promo factor is
      borrowed (I20 never promoted; 280 holdout rows).
   B. Observed weaknesses: thin margin (about 7.0k pooled, 2.0k on the holdout mix) that depends on V1;
      M3_Y_R1 is never cheapest in any single scenario; M2 has lower WAPE; leaders split by window and
      location; the percent view favours M2_R2.
   C. Effects not verified: public-holiday days count as valid baseline days (effect untested);
      validation public-only evidence is three single days (Fri 3 Apr, Fri 1 May, Wed 27 May);
      Puasa and Haji dates were marked "subject to confirmation" in the source; the effect of the 56
      keyed rows on TEST.
   D. Not established here (could be investigated further; the true-demand reading is unresolved):
      sales-based promo and school-holiday factors; recorded cap accuracy; a 1-4% MRT per-bun cost
      residual; hidden demand itself.
   E. Not checked: weekly chain totals, repeated identical values, item-location differences.

8. AUDIT
   - Identical evaluation rules: every candidate is scored by the same rl_lib.build_rl / tray_lib
     known-demand cost on the same 167,360 rows; scenarios and check1 are the same for all four.
   - No cherry-picking: the four candidates, the 5g rule, the scenarios and the 4g estimate rule were fixed
     before selection and TEST; all four candidates are reported in every table; sensitivities stay outside
     selection; TEST was opened once, after the freeze and after the forecasts were committed.
   - No unsupported causal claims: causes of the public-holiday, weeks 3-4, window and location patterns are
     recorded as untested.
   - Leakage: scrambled post-cut data left levels and kappa unchanged and a positive control detected change
     (Step 7); TEST forecasts used history through 2 Aug and calendar columns only, saved and committed
     before the actuals were read.
   - Reproducibility: rl rebuilt from src/rl_lib.py equals the in-memory rl on all 49 columns (Action 120);
     src/final_lib.py reproduces the saved V1-V5 levels, kappa, forecasts and trays exactly (Action 123).
   - Runtime: kappa and level fit about 72-77 s per cut; V1-V5 parity run about 6 min; rl rebuild about
     10 s from saved levels; TEST forecast cell 77 s; TEST scoring 4 s.
   - Status of the checks: written by Claude, run by Jeeps, outputs read by Claude; Jeeps has not
     independently verified the underlying code or outputs.

9. OPEN ITEMS (status after the final refit)
   - RESOLVED: the final refit and the holdout forecast were done in Step 9 (commit 3b76619), where the guide
     places the final refit. submission.csv and the run.sh pipeline are built in later steps.
   - NOT PERFORMED: the handover's "M1b-vs-M1 comparison at holdout once the method is frozen". Decision by
     Jeeps, 6 Dec: omitted. The holdout has no actuals, so it cannot measure accuracy, and it is not needed to
     complete the frozen approach. It would also add a variant, and sensitivity stays outside selection.
   - The holdout estimate stays derived from V1-V5 only (rule 4g); blending TEST in would be a new
     decision.

10. AI-USE FACTS (for the report)
   Claude wrote every notebook cell and module; Jeeps ran them and ran every git command.
   Jeeps's corrections this step: the first all-600 check restored the impossible rows instead of dropping
   all hand-keyed rows (caught and redone); "every forecast changed slightly" was too loose and was restated
   as small aggregate cost impact with individual changes up to 13 buns; the "three public days" wording
   referred to validation, not TEST; the freeze needed the exact recipe, not "learned from history";
   "not testable" became "not established here"; the notebook's rl needed to be reproducible from saved code.
   Claude's own correction: its count of forecasts "just above a boundary" was loosely defined (it
   included exact multiples); the decisive number is that plain ceil would differ on 0 rows.
