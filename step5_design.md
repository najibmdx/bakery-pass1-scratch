# Step 5: Backtest design (Pass 1 sandbox)

Decisions 5a to 5g. Jeeps decided each one; Claude gave options and reasons first.

## 1. Windows (5a)

Rolling-origin backtest. Every window is 28 days, Monday to Sunday, forecast from the Sunday before it. Training history expands with each window. V1 to V5 are for validation (compare and improve methods). TEST is the final check of the frozen method.

| Window | Dates (2026) | Cut (Sunday) | Role | Public holiday days | School holiday days | Promo week | Closure outlet-days |
|---|---|---|---|---|---|---|---|
| V1 | 16 Mar - 12 Apr | 15 Mar | validation | 2 | 7 | Cream cheese | 0 |
| V2 | 13 Apr - 10 May | 12 Apr | validation | 1 | 0 | Red bean | 21 (O29 closure) |
| V3 | 11 May - 7 Jun | 10 May | validation | 3 | 9 | none | 0 |
| V4 | 8 Jun - 5 Jul | 7 Jun | validation | 0 | 21 | Pandan custard | 0 |
| V5 | 6 Jul - 2 Aug | 5 Jul | validation | 0 | 0 | Pork floss | 0 |
| TEST | 3 Aug - 30 Aug | 2 Aug | final test | 2 | 0 | none | 0 |

Real holdout: 31 Aug - 27 Sep. No public holidays, school holiday 5 - 13 Sep, Yam bun promo 14 - 20 Sep.
After the final test, the chosen method is retrained on all history through 30 Aug and forecasts the real holdout.

Notes on the windows:
- TEST is a period without promotions or school holidays. It has two public holidays (the real holdout has none).
- V1, V2, V4 and V5 each contain a promo of an item never promoted before the cut: a natural test of borrowing a shared promo lift (Step 3c).
- Promo weeks known before each cut (checked in the notebook): V1 4, V2 5, V3 6, V4 6, V5 7, TEST 8.

## 2. Rules for every window (5b, 5c)

- Train only on history up to the Sunday cut. Forecast all 28 days without using actual sales from inside the window.
- Same cleaning rules and same Step 4 scoring views in every window.
- Each fold learns only from its pre-cut history. Validation results may be used to choose the overall method and settings; those choices are frozen before TEST results are opened.
- TEST is looked at once. Rule B: a clear coding bug (a wrong date shift, a row filter that does not match Steps 3 and 4, a feature that peeks past the cut) may be fixed and rerun; every fix is logged and both sets of TEST numbers are reported. Anything that changes a setting, feature, model type or scenario counts as tuning and is not allowed after TEST has been seen.
- Scoring is a separate step: the prediction step gets only pre-cut history plus the window's calendar columns, writes predictions, and only then does scoring load the actuals.

## 3. Leakage rules (5c)

1. Everything learned (training rows, averages, promo lifts, noise estimates, tray-rule settings) comes from dates up to the cut.
2. Allowed for window days (also known in the real holdout): date and weekday, outlet and location type, item, price and cost, public holiday, school holiday, promo.
3. Not allowed for window days: trays_received, units_sold, keyed_in, or anything built from them. Future actual sales are forbidden; a method's own earlier predictions may be used (week-two forecasts may build on week-one predictions).
4. Closure days and the 30 impossible keyed rows count as missing, not zero, in any historical sales feature.
5. Promo lifts are learned only from promo weeks that finished before the cut.
6. Actuals are available only to the separate scoring step.

## 4. Missing values (5d)

- Average of the latest N usable same-weekday values: skip missing records and look further back (example: O29 Mondays at the V3 cut = 4 May, 6 Apr, 30 Mar, 23 Mar).
- Exactly seven days ago: keep the true calendar date. If missing, use a separately labelled fallback (latest usable same weekday); never present it as seven days ago.
- Last resort if an outlet-item has no usable value: the item's average for the same location type and weekday from valid pre-cut history. Every use is logged and the count is reported.
- A valid sell-out stays usable and is flagged "demand at least this much". Method A reads it as sales; method C reads it as a floor.
- Open: "valid" so far means not a closure and not one of the 30 rows. Whether promo days count as normal for plain averages is a Step 6 and 7 choice. For example, 4 May is day one of the Red bean promo and 23 Mar is day one of Cream cheese.
- Limit: older observations are a reasonable starting choice, not proven equally useful. Validation can test this only weakly because holes are rare (O29 in V3, the 30 rows).

## 5. Scoring and reporting (5e)

- Step 4 views on every window: WAPE and bias, tray mismatch cost, scenarios x1.00 / x1.10 / x1.25 on sell-out rows, Check 1 (non-sell-out rows), Check 2 (provable shortfall on sell-out rows). Scenarios are kept separate. They are stress tests, not limits on real demand.
- Pooled WAPE = all absolute errors / all demand (not an average of five percentages). Pooled bias the same way.
- Tray cost shown per window and as a total across the five validation windows, labelled "140 validation days", not a four-week cost.
- Weeks 1 to 4 shown separately with the same rules and exclusions.
- TEST is always separate from validation. TEST headline = all 28 days; supporting comparison without the two public-holiday days (26 days; still not September's conditions).
- Report eligible row counts for every score. Excluded rows depend only on the data, so every method is scored on the same rows.
- Check 1 is a diagnostic: its tilt towards lower forecasts is of unknown size. Check 2 cannot show a method is better (a huge forecast scores zero). Passing both is encouraging, not proof; the tray-cost views expose excess on sell-out rows and must be read with them.

## 6. Which methods get built (5f)

- Build and evaluate A and C under the same plan and report both on every view. Not committed to building B or D.
- Stop developing a candidate only if it cannot produce valid forecasts (a forecast for every holdout row, no negatives or gaps, from a rerunnable pipeline) or cannot meet the execution constraints (10 minutes, no GPU, reproducible; as read, these bind the final fit-and-predict run, not the backtest).
- No candidate is dropped for missing an accuracy tolerance. An earlier "paired-view" door rule was withdrawn: Check 1 and Check 2 each see only half the picture, and its 1-point tolerance had no basis.

## 7. Selection rule (5g), fixed before any comparison

- Candidate = a forecast method plus its tray-order rule, judged together.
- In each of the three scenarios: subtract the cheapest candidate's pooled validation cost from each candidate's cost. Choose the candidate with the smallest worst SGD gap across all three scenarios. Show percentages alongside (undefined if the cheapest cost is zero). The middle scenario can decide the winner, so all three are calculated.
- Ties: only an exact tie in the calculated score. Then lower non-sell-out WAPE, then fewer fitted settings. Report the winning margin and the per-window results even without a tie.
- Cost-first selection, with WAPE and bias reported alongside. The brief does not say cost outweighs forecast accuracy; this is our chosen priority.
- TEST is kept out of selection.

## 8. Still open

- The report's main-estimate rule (4g): to be fixed before the final scoring run, using hidden-demand evidence from Step 7.
- Whether promo days count as normal for plain averages (Step 6 and 7).
- The Yam bun lift range 1.3 to 1.7 (form decided in Step 7).
- All-600 keyed-rows sensitivity check; O11 and O29 lag treatment in code; the fallback-use log.
- Claim-check items still unchecked: public-holiday date list against an official calendar (including the two TEST holiday dates), item critical ratios, repeated identical values, item-level location differences.
