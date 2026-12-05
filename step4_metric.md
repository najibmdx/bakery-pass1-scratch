# Step 4 - Forecast metric and scoring ruler (Pass 1 sandbox)

## Forecast metric
WAPE = sum over rows of |forecast - actual| / sum over rows of actual
Bias = sum over rows of (forecast - actual) / sum over rows of actual
WAPE is the headline. Bias is reported next to it, because under-ordering costs more than over-ordering.
Rows scored exclude the 28 closure days and the 30 impossible keyed rows (Step 3 decisions).

## Tray mismatch cost (separate score)
Per row, with D = assumed demand and t = trays ordered:
cost = (price - unit_cost) x max(D - 12t, 0) + unit_cost x max(12t - D, 0)
Summed over rows. Computed exactly where demand is known.

## Assumed demand (what-if scenarios, fixed in advance, same for every method)
Non-sell-out rows: D = units_sold (demand is known).
Sell-out rows: D = k x units_sold, with k = 1.00, 1.10, 1.25.
Used for both WAPE and tray mismatch cost. These are what-ifs, not discoveries about demand.
The lowest and highest scenario results are NOT a range for the true value.

## Extra checks, kept separate from WAPE
1. Known-answer check: score only non-sell-out rows (demand = sales). This subset is biased towards
   low-demand days, so it favours low forecasters. Use it as a check, not to pick a winner or to read bias.
2. Provable shortfall on sell-out rows: sum of max(0, units_sold - forecast) / sum of units_sold on those rows.
   Over-forecasts on sell-out rows are NOT scored (unknown, not zero error). Never read alone:
   a huge forecast scores zero, so read it next to the over-forecast cost on other rows.

## Report estimate
One justified main estimate with scenario results alongside. The rule for choosing the main estimate
is OPEN. It must be fixed before the final scoring run, using evidence about hidden demand (Step 7).
x1.00 is the floor case (assumes no hidden demand, likely optimistic on cost). It is not the headline by default.

## Still open
- Rule for when a door closes (set after this ruler is agreed).
- Backtest design (Step 5).
- Rule for choosing the main estimate (see above).
