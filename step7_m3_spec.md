# Step 7, M3: censor-aware level. Specification v2 (written before any fitting)

Status: approved by Jeeps. Nothing has been fitted or run. TEST stays closed.

## 0. Decisions and limits already recorded

- M2 is kept unchanged (choice A). The cost behaviour of the MRT adjustment is unexplained.
- Limits to preserve: (1) the 160 outlet-episode readings are not independent trials; outlets share the
  same holiday periods, so the evidence is four episodes. (2) The claim that M1b's level was roughly 3%
  low is withdrawn; E3's ratio uses a different baseline from M1b, so their difference does not show
  M1b's error against an ordinary-day demand level. (3) Sell-out share shows how often sales hit stock
  limits, not how much demand was hidden or which way it distorts ratios. (4) The bias identity
  (M2 bias = (1 + M1b bias) x factor - 1) holds when one factor applies to every row compared; it
  explains the arithmetic, not the cause.
- Ruler notes: Check 1 scores only days that did not sell out; whether that tilts rankings, and by how
  much, is unmeasured. The x1.10 and x1.25 scenarios help a higher forecast only up to the assumed
  target; beyond it a forecast overshoots. The cap is the recorded stock (trays x 12) after eligibility
  checks; its real-world accuracy is unproven.
- D1: Normal demand with spread proportional to the level is a candidate assumption, conditional on
  this fitting design. D2: cells with all four observations sold out fall back to M2's level, flagged;
  this is an operational fallback, not an estimate of hidden demand. D3: promo and holiday factors are
  unchanged in M3 and remain sales-based; M3b is undecided. D4: recovery checks on generated data.
- F1: kappa-B is provisional, not "unbiased"; kappa-A is reported beside it. F2: cells with 3 of 4
  sold out are report-only at first; any new handling rule is a recorded development change before
  scoring. F3: search limits are numerical, not justified demand bounds; an optimum at a limit means
  widen and re-check, not fall back. F4: order of work: (1) expectations and failure checks before
  fitting, (2) synthetic recovery tests, (3) real-data fits without validation scoring, (4) freeze the
  implementation, then score V1 to V5.
- Clarifications: the 0.1% negative-demand threshold is a modelling tolerance, not a verified business
  threshold. One shared kappa gives one overall estimate; estimates by location type are separate
  diagnostic fits and are never used.

## 1. Selection facts from the read-only count (Action 50)

- 8,400 cells (40 outlets x 30 items x 7 weekdays) at every cut V1 to V5; each has four observations
  (latest four valid days: eligible, promo 0, school holiday 0). No short-history or fallback cells.
- Cells with at least one sold-out day among the four: 76% to 79%. None sold out: 21% to 24%.
- All four sold out: 13, 36, 23, 24, 52 cells at V1 to V5 (0.2% to 0.6%).
- Three of four sold out: 554, 679, 588, 572, 736 cells (6.6% to 8.8%).
- Median span of the four observations: 21 days at V1, V3, V4; 28 at V2; 49 at V5.

## 2. Model

Demand D in a cell is Normal(mu, (kappa x mu)^2). Levels differ by cell. Kappa is shared by all cells
at a cut. Days are independent. An exact day (not sold out) contributes the density at the units sold.
A sold-out day contributes the probability that D is at least its cap (trays x 12). Whole-unit counting
is ignored.

## 3. Level fit for one cell, given kappa

- Parametrize by log mu. Evaluate the log-likelihood on about 400 log-spaced points from 0.25x to 8x
  the plain mean of the four values, then refine around the best point to a tolerance of 1e-6 in
  log mu.
- If the best point is on the edge, widen by 4x on that side and repeat.
- Hard numerical limits: mu between 0.001 and 10x the cell's largest cap. Only an optimum at a hard
  limit counts as a failed fit.
- Convergence check: the refined value must be at least the best grid value, and the optimum must be
  interior. If a second local maximum lies within 0.01 log-likelihood of the best, flag "ambiguous".
- A cell whose four values are all exact zeros has plain mean 0; its level is 0, flagged "zero cell";
  no multiplicative search is used.
- A cell with all four days sold out is flagged "structural"; it has no fit.
- Failed fits are counted by reason (unbounded, floor, ambiguous); none is silent. In the real
  pipeline each falls back to M2's plain-mean level (D2). In kappa fitting they are excluded and
  counted.

## 4. Shared kappa: three candidates, measured against known truth

- kappa-A: each cell's level is fitted on its own four days; kappa maximizes the summed profile
  likelihood.
- kappa-A*: kappa-A multiplied by sqrt(4/3), a heuristic degrees-of-freedom correction taken from the
  plain-Normal case.
- kappa-B: each cell's level is fitted on three days and scored on the fourth; kappa maximizes the sum
  of held-out terms. Held-out terms whose other three days are all sold out are skipped and counted.
- Search: a log-spaced grid from 0.02 to 0.60, refined; if the optimum is at an edge, widen to 2.0;
  if still at an edge, stop and report.
- Negative demand: untruncated Normal. Report the implied probability of demand below zero,
  Phi(-1/kappa). The 0.1% tolerance corresponds to kappa of about 0.32; above it, stop.
- Estimates by location type are separate diagnostic fits and are not used.

## 5. Synthetic design (seeded)

- 2,000 cells per run. True levels are drawn from the 8,400 plain-mean levels at the V1 cut so the
  scale is realistic. True kappa: 0.15, 0.25, 0.35.
- Each cell has 8 weekly days: the first four warm up the stock rule, the last four are the selected
  observations. Demand is rounded and floored at zero.
- Stock rules: (R) random: trays = ceil(mu x u / 12), u uniform on 0.7 to 1.3. (AD1) adaptive: repeat
  the same trays after a sell-out, otherwise order ceil(last sales / 12). (AD2) as AD1 with 1.2 x last
  sales. The adaptive rules are invented stress tests, not calibrated to real supervisors; their
  sell-out shares are reported.
- Misspecification runs: kappa varying by cell (0.5x to 1.5x the true value) with random caps; and a
  level that grows 1% a week with random caps.
- Deterministic unit tests: fully exact cells against the closed-form solution; one all-sold-out cell;
  one mixed cell against brute-force search; one all-zero cell.
- Measured: level bias and RMSE for M3, the plain mean, and an oracle M3 that uses the true kappa,
  overall and by number of sold-out days; kappa estimates against truth for A, A* and B; failed fits
  by reason; implied negative mass; runtime.

## 6. Pre-registered expectations and failure checks

- E1: exact-only cells match the closed form to a relative 1e-6. Otherwise it is a bug.
- E2: on exact-only data at the true kappa, the mean of (fitted level / plain mean - 1) is near
  -kappa^2/4, a second-order result for ordinary data (-kappa^2 holds only for four identical
  observations). That is about -0.6%, -1.6%, -3.1% at kappa 0.15, 0.25, 0.35. Tolerance 0.3 points at
  0.15 and 0.25, and 0.6 points at 0.35.
- E3: the plain-Normal analogy suggests kappa-A about 13% below truth, kappa-A* near truth and kappa-B
  about 15% above. Not established for this model; measure. If kappa-A comes out above truth or
  kappa-B below it, the analogy fails and no real-data kappa is used until understood.
- E4: under random caps, among cells with 1 or 2 sold-out days, the oracle M3's absolute level bias is
  below the plain mean's at all three true kappa; fitted-kappa versions are shown beside it.
- E5: the same direction holds under the adaptive caps. The likelihood stays valid when caps depend
  only on earlier days.
- E6: cells with 3 sold-out days may show larger RMSE than the plain mean. No pass or fail.
- E7: the misspecification runs are sensitivity only. If M3's bias is worse than the plain mean's
  there, record it as a limitation.
- E8: failed fits among cells with at least one exact day: expect at most 1%. Above 5% means the fit
  is not acceptable. These are modelling tolerances.
- E9: at true kappa 0.35 the negative-mass stop should trigger; this tests the rule.

## 7. Not claimed

Success on generated data checks the implementation under these assumptions. It does not show that real
bakery demand follows them. Proportional spread, independence and a steady level over the four days are
assumptions; at V5 the four observations reach back a median of 49 days.

## 8. Unchanged in M3

Promo factor, holiday factor, holiday exclusion from the level, selection of the latest four valid days,
the fallback average and the tray rule are as in M2. Only the level calculation changes.

## 9. Open item

Accurate log-probabilities in the Normal tails need a function such as scipy.special.log_ndtr. Whether to
add scipy as a dependency is Jeeps's decision.
