# Report

## 1. Forecast metric
The metric I chose for my forecast, defined exactly: WAPE (weighted absolute
percentage error), pooled over all scored rows:

    WAPE = sum(|forecast - demand|) / sum(demand)

summed over every scored row. One row is one item at one outlet on one date.
`forecast` is `predicted_demand` in pieces. It is computed from totals, not as an
average of row percentages or of per-window WAPEs. I report bias next to it:
sum(forecast - demand) / sum(demand).

Scored rows exclude the 28 suspected-closure outlet-days (840 rows) and the 30
hand-keyed rows whose sales exceed the delivered pieces (see Section 3).

Demand is not fully observed. On a normal row I take demand to be the recorded
units sold. On a sell-out row (units sold = trays received x 12) the sales are
only a floor under demand, so I score those rows under assumed demand of
k x units sold, with k = 1.00, 1.10 and 1.25. These are what-if scenarios, not
measurements.

Why it suits the kitchen: the kitchen buys ingredients by total pieces, and WAPE
states how many pieces I miss as a share of the pieces customers want. Absolute
errors do not cancel between items, which matters because a surplus bun cannot
cover another item's shortfall. Busy items count for more, in line with the
ingredients they use.

My estimate of its value over the four weeks in `holdout`: about 18.44% under my
headline scenario k = 1.10, with bias -0.24%. Under k = 1.00 it is 16.95% (bias
+3.47%) and under k = 1.25 it is 21.80% (bias -5.33%). The headline scenario is a
what-if I chose. It is not a measured truth, and the three values are not a range
for the true figure.

## 2. Mismatch cost
My estimate of the total mismatch cost of my trays
over the four weeks in `holdout`, all outlets and items: SGD 219,023

This is the cost over all 33,600 outlet-item-days in the 28 holdout days. Per
row, cost = (price - unit cost) x pieces of unmet demand + unit cost x leftover
pieces. It is not per day, per outlet, or the bakery's operating expense. It
assumes my headline scenario (k = 1.10 on sell-out rows) and the trays in
`submission.csv`. Under k = 1.00 the estimate is SGD 178,730 and under k = 1.25 it
is SGD 287,691. It is a what-if estimate, not an observed cost. Section 4 gives
the derivation.

## 3. Data problems
A data problem is a recorded value that does not mean what it appears to mean.

**1. Recorded sales are not demand on sell-out days.**
- Evidence: on 136,514 of 436,800 rows (31.3%), units sold equals trays received
  x 12, so the outlet sold everything it had. On those rows the true demand was at
  least the recorded sales, but we cannot see how much more. The sell-out share
  rose from 28.4% in Sep 2025 to about 31 to 32% from Nov 2025, then stayed flat.
  After a sell-out, supervisors mostly repeat the same order (delivered / sold the
  same weekday last week: median 1.00), but after a non-sell-out they add about a
  quarter (median 1.26). So the cap and the order feed each other.
- Effect: a model trained on recorded sales learns demand that is too low.
  Promotion lifts measured from sales are also floors.
- Treatment: I did not raise sell-out sales by a guess. I forecast observed sales
  as the baseline, fitted a censor-aware method that treats a sell-out as "at
  least this much", and scored every method under three fixed what-if assumptions
  about demand on sell-out rows (x1.00, x1.10, x1.25).
- Remaining uncertainty: true demand is never seen. The scenarios are assumptions,
  not measurements, and the recorded stock level is assumed to be accurate.

**2. Hand-keyed rows (`keyed_in = 1`) include impossible values.**
- Evidence: 600 rows (20 whole outlet-days). 30 of them sold more than was
  delivered (by 2 to 60 buns, 891 extra buns in all), which the operating rules do
  not allow. None of the 436,200 other rows does. These 30 sold about twice the
  usual level for that outlet, item and weekday (median ratio 2.01). The other 570
  look normal (median ratio 1.01).
- Treatment: I dropped the 30 impossible rows and kept the 570. As a check, I
  re-ran the comparison with all 600 dropped from training. The selected method did
  not change, and the pooled cost moved by at most 474 SGD (about 0.03%).
- Remaining uncertainty: I cannot tell which number on those rows is wrong (sales,
  trays or an unrecorded delivery). Bad rows may also sit among the 570. The
  holdout has no `keyed_in` flag, so nothing can be done there.

**3. Suspected outlet closures appear as zeros.**
- Evidence: 28 outlet-days (840 rows, 0.19%) where all 30 items have zero trays
  received and zero sold: O11 from 10 to 16 Nov 2025 (1 week) and O29 from 13 Apr
  to 3 May 2026 (3 weeks). Sales after reopening matched the weeks before, with no
  ramp-up, in both cases.
- Treatment: I flagged these days and left them out of learning and scoring, and
  treated them as missing, not zero, when a method looks back at "last week".
- Remaining uncertainty: "closure" is an explanation from the pattern, not a
  recorded fact. The holdout has no field showing closures, so I forecast as if
  every outlet is open.

## 4. How I got my estimates

### 4.1 How I tested
I imitated the real weekly routine: stand on a Sunday, see only what was known by
then, and forecast the next 28 days (Monday to Sunday). I repeated this from five
Sundays, V1 to V5 (history ends on the cut date each time and grows):

| Window | Forecast days (2026) | Cut (Sunday) |
|---|---|---|
| V1 | 16 Mar to 12 Apr | 15 Mar |
| V2 | 13 Apr to 10 May | 12 Apr |
| V3 | 11 May to 7 Jun | 10 May |
| V4 | 8 Jun to 5 Jul | 7 Jun |
| V5 | 6 Jul to 2 Aug | 5 Jul |

I kept one last window, TEST (3 to 30 Aug, cut 2 Aug), unopened until the method
was frozen. In every window, anything learned (averages, promotion and
school-holiday effects, the demand spread) came only from dates up to the cut. For
the days being forecast, a method saw only the calendar columns: date, weekday,
outlet, item, price, cost and the holiday and promotion flags. It never saw trays
received or units sold for those days. Predictions and trays were written before
the actuals were loaded. Closure days and the 30 impossible keyed rows count as
missing, not zero, in any look-back. All windows and methods were scored on the
same rows: 167,360 over V1 to V5 after exclusions.

### 4.2 Methods compared
- **B0 (baseline):** for each outlet, item and weekday, the mean of the latest 4
  valid same-weekday values up to the cut.
- **M1:** B0 times one shared promotion factor on promotion days (learned from the
  8 promotions in history; it is also what I use for the Yam bun, which has never
  been promoted). On the 1,120 promotion rows in V1 to V5, this cut WAPE from
  27.9% (B0) to 13.7% (M1) at x1.00.
- **M1b:** M1 with school-holiday days left out of the averages.
- **M2:** M1b times a school-holiday factor per location type (estate or MRT),
  applied only on school-holiday days that are not promotion or public-holiday
  days.
- **M3 (censor-aware level, variant Y):** treats a sell-out day as "demand was at
  least the cap" rather than as the exact demand. It models demand as Normal with a
  spread of kappa x level, with one shared kappa per cut (about 0.23 to 0.24). It
  is used only where at most 2 of the 4 days used were sell-outs; elsewhere the M2
  level is kept. The M2 promotion and school-holiday factors are then applied.

Two tray rules: **R1** = max(1, round up forecast / 12). **R2** = the tray count
(1 to 30) with the lowest expected cost under Normal(forecast, kappa x forecast).
A candidate is a forecast plus a tray rule, judged together. Four were fixed before
scoring: M2_R1, M2_R2, M3_Y_R1 and M3_Y_R2.

**Comparison with the simple baseline (pooled V1 to V5, same rows, R1 trays):**

| Method | WAPE at x1.00 | Cost x1.00 | Cost x1.10 | Cost x1.25 |
|---|---:|---:|---:|---:|
| B0 (baseline) | 16.91% | 864,033 | 1,137,303 | 1,563,401 |
| M1 (+ promotion factor) | 16.76% | 852,154 | 1,120,074 | 1,541,197 |
| M1b (+ school days out of averages) | 16.82% | 861,183 | 1,116,994 | 1,523,967 |
| M2 (+ school-holiday factor) | 16.73% | 858,107 | 1,110,475 | 1,513,130 |
| M3_Y (censor-aware) | 17.36% | 898,919 | 1,103,651 | 1,450,823 |

The simple baseline is hard to beat. M2 improves on it by 0.7% (x1.00), 2.4%
(x1.10) and 3.2% (x1.25) in cost, and by 0.18 points of WAPE at x1.00. M3_Y costs
4.0% more than the baseline at x1.00 but 3.0% and 7.2% less at x1.10 and x1.25. So
its value depends entirely on how much demand the sell-out rows hid.

### 4.3 How I chose
Because recorded sales undercount demand, no single scoring is neutral. So I
scored every candidate under three fixed assumptions about demand on sell-out rows
(x1.00, x1.10, x1.25), set before seeing results. My rule: in each scenario, take
each candidate's extra cost over the cheapest candidate, and choose the candidate
whose worst such extra cost (in SGD) is smallest. Pooled over V1 to V5:

| Candidate | x1.00 | x1.10 | x1.25 | worst extra cost |
|---|---:|---:|---:|---:|
| M2_R1 | 858,107 | 1,110,475 | 1,513,130 | 98,175 |
| M2_R2 | 875,266 | 1,091,070 | 1,462,764 | 47,809 |
| **M3_Y_R1** | 898,919 | 1,103,651 | 1,450,823 | **40,812** |
| M3_Y_R2 | 935,912 | 1,102,523 | 1,414,955 | 77,805 |

M3_Y_R1 won, but it is never the cheapest in any single scenario, and its margin
over the runner-up (M2_R2) is small: 6,997 SGD pooled. M2 has the lower forecast
error (WAPE 16.73% against 17.36% at x1.00). M3_Y_R1 wins on worst-case cost, not
on accuracy, and its advantage is a bet that sell-out rows hid extra demand.

### 4.4 The reserved test (TEST, 3 to 30 Aug)
I opened it once, after freezing the method, and scored only the chosen candidate
(M3_Y_R1). I set no pass line in advance and report the result as it came. 33,596
of 33,600 rows were scored (4 impossible keyed rows excluded). Realised against
what V1 to V5 predicted for that mix of days:

| Scenario | Realised cost (SGD) | Expected from V1 to V5 | Difference |
|---|---:|---:|---:|
| x1.00 | 177,232 | 182,478 | -2.87% |
| x1.10 | 220,918 | 223,268 | -1.05% |
| x1.25 | 294,485 | 292,143 | +0.80% |

Realised WAPE at x1.10 was 18.97% against 19.31% expected. The sign of the
difference changes with the scenario, so TEST does not tell me which scenario is
right. It also does not show that M3_Y_R1 beats the other candidates (only it was
scored), and it contains no promotion or school-holiday days, so it says nothing
about those parts of the method.

### 4.5 How the holdout estimates were derived
1. Method and tray rule are the selected M3_Y_R1, frozen before TEST.
2. The holdout has three kinds of days: plain (22,520 rows), school holiday only
   (10,800 rows) and Yam bun promotion (280 rows). For each kind I took the per-row
   cost and WAPE from V1 to V5 (equal weight to each window), and scaled them to
   the holdout's row counts.
3. Headline scenario: x1.10, fixed before the final scoring run. It is a chosen
   intermediate what-if, not a midpoint and not a measured truth.
4. Result, M3_Y_R1: cost SGD 219,023, WAPE 18.44%, bias -0.24%. At x1.00: SGD
   178,730 and 16.95%. At x1.25: SGD 287,691 and 21.80%. These are three
   what-ifs, not a range for the truth.
5. TEST was not blended in, and no window's best result was copied.

### 4.6 Final fit
I refit M3_Y_R1 on all history through 30 Aug 2026 (436,800 rows) with the frozen
recipe: kappa 0.2393, promotion factor 1.4234 (from the 8 past promotions, also
used for the Yam bun), school-holiday factors 1.0533 (estate) and 0.9454 (MRT).
Forecasts exist for all 33,600 holdout rows, all finite and non-negative, with
whole trays from 1 to 15. The fit took 72 s and the forecast 1.2 s in my notebook.
From a fresh clone of the repository, `uv run bash run.sh` (run through Git for
Windows' bash) printed a run time of 77 s on Windows 11 with 28 logical processors and
no GPU, and wrote a `submission.csv` identical to the committed one.
The holdout has no actuals, so these are forecasts, not scores.

### 4.7 Why I trust the estimates, and where they are fragile
Why: same rules for every candidate; everything fixed before it could be tuned;
forecasts committed before TEST actuals were read; TEST within about 3% of
expectation under every scenario. My WAPE of about 17 to 18% is not suspiciously
low: a perfect same-weekday average would still miss by roughly 15% from daily
noise.

Fragile:
- Hidden demand is assumed, not measured. The cost estimate moves from 178,730 to
  287,691 SGD across the three scenarios, and the headline is my choice.
- The winner's margin over the runner-up is small (6,997 SGD pooled, about 2,009 on
  the holdout mix), M3_Y_R1 is never cheapest in a single scenario, and M2 has the
  lower WAPE.
- The Yam bun (280 holdout rows, 0.83%) has never been promoted; I borrowed a
  shared lift from the 8 other promotions. Those lifts come from sales, so they are
  floors. Re-running the comparison with the lift fixed at 1.3, 1.5 and 1.7 left
  the winner unchanged; its margin over the runner-up ranged from about 9.2k SGD
  (1.3) to about 4.0k SGD (1.7).
- The promotion and school-holiday factors come from one year of sales.
- Public-holiday days forecast much worse (WAPE about 29% against 16% on plain
  days at x1.00, for B0 and M1) and I made no public-holiday adjustment. The
  holdout has no public holidays. The 13 public-holiday dates in history and the
  two in TEST were not checked against an official calendar.
- The recorded tray counts are assumed accurate, and the sqrt(4/3) correction in
  the kappa estimate is a chosen heuristic, not shown to be unbiased.

## 5. How I used AI tools
I used Claude (Anthropic's AI assistant) as a planning and coding partner,
working step by step. Claude proposed options, wrote the code and drafted the
records and this report. I ran everything in my own notebook, made the design
decisions, and set the rules for scoring, selection and the one-time final test
before any results existed.

I reviewed Claude's work critically throughout. I rejected proposals I found
unsound (for example, a rule for dropping one method that favoured whichever
method forecast higher), corrected claims that overstated what the data could
show, and caught an error in one of its checks, which was then redone. Claude
also caught and fixed one of its own mistakes before it was used.

Claude wrote the code and I did not re-derive it line by line. My checks were on
design, results and wording, plus the code's own self-checks that I ran.

Claude also wrote the pipeline entry point (`src/make_submission.py`), `run.sh`
and the code that assembled the clean `eda.ipynb` from cells of my working
notebook, with the cells themselves copied unchanged. I ran all of it myself:
the checks on `submission.csv`, the comparison with the earlier forecast file,
and a run from a fresh clone of the repository, which exposed a line-ending
problem in `run.sh` that was then fixed.
