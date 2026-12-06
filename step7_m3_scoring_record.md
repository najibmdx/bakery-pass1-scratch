# Step 7 record: M3 scoring and Step 7 audit (Pass 1 sandbox)

Status: development evidence only. Windows V1 to V5 (140 validation days), eligible rows 167,360. TEST untouched and closed.
Scope of this file: the M3 scoring stage and the Step 7 audit. Earlier ladder results (B0, M1, M1b, M2) are in their own committed CSVs.
Not covered here: wording of earlier Step 7 notes (D5, the September baseline); they are not rewritten in this file.

## 1. What was scored
- M2 (rebuilt), M3_Y (primary: M3 level on cells with at most 2 sold-out days; other cells keep the M2 level) and M3_X (declared variant: M3 level on every cell with an exact day; only all-sold-out cells keep the M2 level).
- Same eligible rows, same views, same scorer as earlier rungs. Promo and holiday factors unchanged and sales-based.
- Self-check 1: rebuilt M2 equals predict_m2 forecasts and trays in V1 to V5. Self-check 2: rebuilt M2 components equal the committed step7_m2_components_by_flags.csv (largest difference 5.8e-11). Both passed.
- B0 reference was not loaded (its CSV has no model column); B0 was scored earlier and committed. M1b was loaded.

## 2. Pooled results (V1 to V5)
Tray cost SGD, 140 validation days:

| model | x1.00 | x1.10 | x1.25 | worst gap SGD | worst gap % of that scenario's cheapest |
|---|---|---|---|---|---|
| M1b | 861,183 | 1,116,994 | 1,523,967 | 79,833 | 5.53 |
| M2 | 858,107 | 1,110,475 | 1,513,130 | 68,996 | 4.78 |
| M3_Y | 898,919 | 1,103,651 | 1,450,823 | 40,812 | 4.76 |
| M3_X | 934,127 | 1,118,905 | 1,444,134 | 76,020 | 8.86 |

- WAPE and bias at x1.00: M1b 0.1682 / -0.0042; M2 0.1673 / -0.0023; M3_Y 0.1736 / +0.0394; M3_X 0.1833 / +0.0632.
- M3_Y against M2: +40.8k (+4.8%) at x1.00, -6.8k (-0.6%) at x1.10, -62.3k (-4.1%) at x1.25. Rough straight-line break-even near x1.09 (a guess, not a measurement).
- Correction: the notebook printed worst-gap percent with the wrong denominator (2.83 for M3_Y, 5.26 for M3_X). The table above has the right values. SGD gaps and saved CSVs were not affected. In SGD M3_Y looks clearly ahead; in percent it ties M2.
- Check 1 (rows that did not sell out, 114,259): WAPE M2 0.1803, M3_Y 0.1969, M3_X 0.2123; bias +0.0546, +0.0995, +0.1272; tray cost 634,225, 685,052, 720,862. These rows favour low forecasters; read as a comparison between models only.
- Check 2 (sell-out rows, 53,101): provable-shortfall share M1b 0.1237, M2 0.1215, M3_Y 0.0980, M3_X 0.0894.
- By window at x1.00: M3_Y has worse WAPE than M2 in all five windows (by 0.004 to 0.008), bias +0.028 to +0.049.

## 3. Where the M3 effect comes from (number of sold-out days among the four observations)
Cost change of M3_Y against M2, SGD (rows in brackets):

| sold-out days | x1.00 | x1.25 |
|---|---|---|
| 0 (38,373) | +1,808 | +9,328 |
| 1 (62,112) | +3,257 | -18,366 |
| 2 (53,818) | +35,747 | -53,269 |
| 3 (12,468) | 0 (keeps M2 level) | 0 |
| 4 (589) | 0 | 0 |

- Cells with no sold-out day lose in both scenarios: M3 lowers their level about 2.4% of demand (bias -0.0303 against M2 -0.0059) where M2 is nearly unbiased. The synthetic E2 failure predicted this.
- The whole x1.25 gain comes from cells with 1 or 2 sold-out days.
- M3_X on cells with 3 sold-out days: bias +0.2463, tray cost +42% at x1.00 (118,703 against 83,495).
- Location type (x1.00, M3_Y against M2): estate +6.0%, MRT +3.1%. Day type: effect similar in plain, school-holiday and public-holiday rows. M3 does not explain the MRT cost behaviour of M2.

## 4. Reading
- M3 is a bet on hidden demand. It costs money if sell-out rows hid little and pays if they hid roughly 10% or more.
- The scenarios x1.10 and x1.25 are assumed what-ifs from Step 4, not measured demand.
- M3 does reduce provable shortfall on sell-out rows (about 19% lower for M3_Y, 26% for M3_X, relative to M2), at the price of over-forecasting rows with known demand.
- Variant Z (keep the M2 level for cells with no sold-out day) was not built: worth about 0.1% to 0.6%, chosen after looking at V1 to V5, and no clean window remains to test it. M3 stays frozen as specified.
- M3_X is dominated by M3_Y except at x1.25.

## 5. Step 7 audit (Check, Evidence, Issue, Consequence, Decision)

| Check | Evidence | Issue | Consequence | Decision |
|---|---|---|---|---|
| Scoring replays M2 | 5 of 5 windows identical; largest component difference 5.8e-11 | none | M3 vs M2 is like for like | proceed |
| Rows with known demand | M3 bias +9.95% (Y), +12.7% (X) vs M2 +5.5%; tray cost +8.0%, +13.7% | non-sell-out rows favour low forecasters | M3 has a real cost if there is no hidden demand | record plainly |
| Sell-out rows | shortfall share 12.15% to 9.80% (Y), 8.94% (X) | gain is modest | M3 works as designed, in part | record |
| Scenario costs | M3_Y vs M2: +40.8k, -6.8k, -62.3k | scenarios assumed, not measured; break-even rough | M3 value hinges on an unmeasured quantity | M2 and M3_Y go to Step 9 under rule 5g; percent view reported too |
| Printed percent line | 2.83 and 5.26 printed; correct 4.76 and 8.86 | Claude's bug (wrong denominator) | SGD looks decisive, percent is a tie | corrected; rule 5g unchanged |
| Source of the effect | 0 sold-out days lose in both scenarios; 2 sold-out days drive most of the swing | shrinkage on no-sold-out cells unsupported | fix worth 0.1% to 0.6%, testable only in-sample | M3 frozen; Z not built |

## 6. Limits
- Development evidence only; V1 to V5 were used to build and compare methods. TEST is closed.
- Recorded cap (trays x 12) is treated as accurate; accuracy is unproven.
- Sell-out share is not hidden demand.
- Promo and holiday factors are sales-based; public-holiday dates are unverified against an official calendar.
- M1b against M1 can only be compared at holdout once the method is frozen.

## 7. Carried to Step 8 and later
- Cause of the M2 MRT cost behaviour (unexplained; candidates: cost asymmetry between shortage and waste, stock-limited levels).
- Tray rule is not cost-aware yet; a newsvendor-style quantile is an untested hypothesis.
- Main-estimate rule 4g (to be fixed before final scoring, using hidden-demand evidence from Step 7).
- Selection under rule 5g (Step 9), SGD gaps and percent view side by side.
- All-600 keyed-rows sensitivity check; fallback-use log (zero uses so far).
- 10-minute pipeline limit: kappa-A* real fit takes about 1 minute per cut on 8,400 cells.

## 8. Files from this stage
src/m3_real.py, step7_m3_real_kappa.csv, step7_m3_real_levels.csv, step7_m3_components_by_flags.csv, step7_m3_components_by_type.csv, step7_m3_components_by_k.csv, this record.
