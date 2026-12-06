# Step 8 record: tray rules, scoring and Step 8 audit (Pass 1 sandbox)

Status: development evidence only. Windows V1 to V5 (140 validation days), eligible rows 167,360 (Check 1: 114,259). TEST untouched and closed until Step 9 freezes the selection and its settings.
Scope of this file: Step 8 (convert demand estimates into tray orders). Forecast views (WAPE, bias, Check 2) depend only on the forecast, are identical for Rule 1 and Rule 2, and are in the Step 7 record. They were not recomputed here.

## 1. What was built and tested
- src/tray_lib.py (version T1): for each row, tries 1 to 30 trays and picks the lowest expected cost under demand ~ Normal(forecast, kappa x forecast). Ties go to fewer trays; minimum 1 tray; negative or missing forecasts are rejected. It also splits cost into missed-sale cost and leftover cost.
- Hand-worked tests (run in Jeeps's notebook, all passed): known demand 50 gives 1.80 for 4 trays and 4.00 for 5 trays; forecast 46 with spread 23% gives expected cost 5.085 for 4 trays and 6.196 for 5 trays; same tray count as an independent brute-force calculation at 31 of 31 forecast levels (largest cost difference 0.0055 SGD); forecasts 0 and 14 give 1 tray.
- Correction to an earlier note: the shortcut "smallest t with P(D <= 12t) >= (price - cost) / price" is wrong on a 12-bun tray grid (it picked 5 trays where 4 was cheaper). It is not used. The exact search over tray counts is.
- Limits of the module: demand treated as a smooth bell curve (whole buns and the cut at zero ignored); the spread is an assumption.

## 2. The four frozen candidates (a forecast plus a tray rule)
- M2 with Rule 1, M2 with Rule 2, M3_Y with Rule 1, M3_Y with Rule 2.
- Rule 1 = max(1, ceil(forecast / 12)). Rule 2 = cheapest expected cost, spread = the kappa A* fitted for that cut (0.2399, 0.2351, 0.2305, 0.2326, 0.2361 for V1 to V5), one shared value per cut.
- Trays were chosen before any actuals were loaded. Sensitivity variants (spread x0.8 and x1.25) were run once and are NOT candidates and not part of selection.
- Self-check: the new scorer reproduces the old scorer for Rule 1 (largest difference 5.8e-11) and the pooled Step 7 totals. Passed.
- No row reached the 30-tray search limit in these runs; this supports the range as adequate for these runs, not universally.

## 3. Results, pooled V1 to V5 (SGD)
Missed-sale cost / leftover cost / total.

x1.00 (recorded sales counted as demand, also on sell-out rows; a floor case, not known demand)
| candidate | missed sales | leftover | total |
|---|---|---|---|
| M2 Rule 1 | 294,579 | 563,528 | 858,107 |
| M2 Rule 2 | 266,315 | 608,951 | 875,266 |
| M3_Y Rule 1 | 199,717 | 699,202 | 898,919 |
| M3_Y Rule 2 | 189,460 | 746,452 | 935,912 |

x1.10 (sell-out rows assumed 10% higher demand)
| candidate | missed sales | leftover | total |
|---|---|---|---|
| M2 Rule 1 | 571,627 | 538,849 | 1,110,475 |
| M2 Rule 2 | 516,214 | 574,856 | 1,091,070 |
| M3_Y Rule 1 | 441,796 | 661,855 | 1,103,651 |
| M3_Y Rule 2 | 403,193 | 699,330 | 1,102,523 |

x1.25 (sell-out rows assumed 25% higher demand)
| candidate | missed sales | leftover | total |
|---|---|---|---|
| M2 Rule 1 | 1,004,803 | 508,327 | 1,513,130 |
| M2 Rule 2 | 926,277 | 536,487 | 1,462,764 |
| M3_Y Rule 1 | 834,225 | 616,599 | 1,450,823 |
| M3_Y Rule 2 | 769,635 | 645,321 | 1,414,955 |

Check 1 (rows that did not sell out; recorded sales are reliable here, but these rows favour low forecasters)
| candidate | missed sales | leftover | total |
|---|---|---|---|
| M2 Rule 1 | 148,058 | 486,167 | 634,225 |
| M2 Rule 2 | 145,726 | 514,784 | 660,510 |
| M3_Y Rule 1 | 100,828 | 584,224 | 685,052 |
| M3_Y Rule 2 | 106,595 | 611,979 | 718,575 |

Rule 2 minus Rule 1, total cost: M2 +17.2k (+2.0%) at x1.00, -19.4k (-1.7%) at x1.10, -50.4k (-3.3%) at x1.25, +26.3k (+4.1%) on Check 1. M3_Y +37.0k (+4.1%), -1.1k (-0.1%), -35.9k (-2.5%), +33.5k (+4.9%).
Rule 2 changed the tray count on 16.3% of M2 rows and 18.8% of M3_Y rows (rows counted over all 33,600 rows per window), almost always by one tray; it ordered about 1.5% (M2) and 1.3% (M3_Y) more trays in total.

## 4. Selection layout under rule 5g (provisional; selection is made at Step 9)
Gap to the cheapest of the four, SGD, by scenario (x1.00 / x1.10 / x1.25) and worst gap:
| candidate | x1.00 | x1.10 | x1.25 | worst gap SGD | worst gap % of that scenario's cheapest |
|---|---|---|---|---|---|
| M2 Rule 1 | 0 | 19,405 | 98,175 | 98,175 | 6.9 |
| M2 Rule 2 | 17,159 | 0 | 47,809 | 47,809 | 3.4 |
| M3_Y Rule 1 | 40,812 | 12,581 | 35,868 | 40,812 | 4.8 |
| M3_Y Rule 2 | 77,805 | 11,453 | 0 | 77,805 | 9.1 |
- Rule 5g is in SGD: the provisional leader is M3_Y with Rule 1. The percent ranking differs (M2 with Rule 2 is lowest at 3.4%); percentages are supporting information only. The agreed rule is not changed because the rankings differ.
- The ranking depends on the x1.25 scenario, which is assumed, not measured.

## 5. Reading
- Rule 2 changes the total as well as the balance. For M2 at x1.00 it removes about 28k of missed-sale cost and adds about 45k of leftover cost, a net +17k.
- Rule 2 and M3 are the same kind of bet: both order more, and both pay off only if sell-out rows hid extra demand. Stacking them (M3_Y with Rule 2) is the most expensive at x1.00 and the cheapest at x1.25.
- x1.00 is not known demand: it counts recorded sales as demand on sell-out rows. Only Check 1 uses rows where recorded sales are reliable, and it favours low forecasters. Neither view measures hidden demand.
- The hypothesis from handover 33 that the tray rule is the bigger lever is not supported by these runs: Rule 2 costs more at x1.00 and on Check 1 for both forecasts, in all five windows at x1.00.
- Rough break-evens for Rule 2 against Rule 1 (straight-line guesses between scenarios, not measurements): M2 near x1.05, M3_Y near x1.10.
- Sensitivity (not selection), total cost SGD at x1.00 / x1.10 / x1.25: M2 Rule 2 spread x0.8: 869,748 / 1,111,028 / 1,509,764; spread x1.25: 903,463 / 1,081,715 / 1,411,462. M3_Y Rule 2 spread x0.8: 905,875 / 1,102,528 / 1,451,148; spread x1.25: 991,059 / 1,119,826 / 1,384,948. The spread works as a dial for how much extra to order. A narrower spread being cheaper at x1.00 does not establish the correct spread, because x1.00 counts recorded sales as demand and favours lower forecasts; the sensitivity variants were not scored on Check 1.

## 6. MRT questions (Actions 80 and 81)
- MRT against estate (M2, x1.00): cost per row 5.57 against 4.83 (+15%), buns demanded per row 43.2 against 38.3 (+13%); cost per bun +2.1% (x1.00), +3.0% (x1.10), +4.4% (x1.25), +1.0% (Check 1). Mostly volume; a residual of 1% to 4% is unexplained. MRT rows sell out a little more often (32.9% against 30.9%), a hypothesis only. In total, estate costs more because it has 24 outlets to MRT's 16.
- School-holiday factor, M2 against M1b, by location (rows where M2 differs): net effect small (-3.1k SGD at x1.00, -0.36%). Estate: cheaper under all three scenarios (-2.7% to -8.1%), dearer on Check 1 (+2.3%). MRT: neutral at x1.00 (+0.3%), dearer at x1.10 and x1.25 (+3.4%, +5.4%), cheaper on Check 1 (-3.6%). The sign follows the direction of the forecast shift; not separable with our rulers. No change to M2.

## 7. Step 8 audit (Check, Evidence, Issue, Consequence, Decision)
| Check | Evidence | Issue | Consequence | Decision |
|---|---|---|---|---|
| Tray module | 6 hand-worked tests passed; 31 of 31 tray counts match brute force | bell-curve approximation | adequate for the spread used | proceed |
| New scorer against old | largest difference 5.8e-11; pooled totals match Step 7 | none | Rule 2 results are comparable | proceed |
| Search range | 0 rows at the 30-tray limit in these runs | applies to these runs only | range adequate here | proceed |
| Rule 2 value | worse at x1.00 and Check 1; better only under assumed hidden demand | scenarios assumed | Rule 2 is a hedge, not a proven gain | record plainly |
| Spread assumption | sensitivity moves cost like a dial | correct spread unknown | keep kappa A*; no basis to widen | keep, sensitivity out of selection |
| MRT questions | Actions 80 and 81 | residual 1% to 4% unexplained; sign flips with the ruler | no method change | M2 unchanged |
| Candidates | four frozen, one scoring run | none | none | all four go to Step 9 unchanged |

## 8. Limits
- Development evidence only; V1 to V5 were used to build and compare methods. TEST is closed.
- The three scenarios are assumed what-ifs; the lowest and highest results are not a range for the truth.
- Recorded cap (trays x 12) is treated as accurate; accuracy is unproven.
- Demand around the forecast is assumed bell-shaped with spread kappa A*; the spread is not verified.
- Promo and holiday factors are sales-based; public-holiday dates are unverified against an official calendar.

## 9. Carried to Step 9 and later
- Selection under rule 5g (SGD, percent alongside); TEST opened once for the frozen choice; final refit through 30 Aug 2026.
- Main-estimate rule 4g for the report (open; to be fixed before the final scoring run).
- All-600 keyed-rows sensitivity check; fallback-use log (zero uses so far); O11 and O29 lag treatment.
- 10-minute pipeline limit: the M3 kappa fit takes about 1 minute per cut; the tray step takes seconds.

## 10. Files from this stage
src/tray_lib.py, step8_scoring.csv, this record.
