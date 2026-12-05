# ---------------------------------------------------------------------------
# M3 censor-aware level fit (Step 7). Stage P1: likelihood and level fit.
# Model: demand ~ Normal(mu, (kappa * mu)^2). A sold-out day is censored at its cap:
# demand was at least the cap. Exact days contribute the density at the units sold.
# ---------------------------------------------------------------------------
import numpy as np
from scipy.special import log_ndtr

M3_LEVEL_VERSION = "P2"

GRID_POINTS = 400
GRID_LO = 0.25
GRID_HI = 8.0
WIDEN = 4.0
MAX_WIDEN = 12
MU_FLOOR = 0.001
MU_CEIL_MULT = 10.0
ZOOM_POINTS = 41
ZOOM_ROUNDS = 6
AMBIGUOUS_TOL = 0.01
CHUNK = 400

S_OK, S_AMBIGUOUS, S_ZERO, S_STRUCTURAL, S_UNBOUNDED, S_FLOOR, S_TOO_FEW, S_NOT_CONVERGED = range(8)
STATUS_NAMES = ["ok", "ambiguous", "zero", "structural", "unbounded", "floor", "too_few", "not_converged"]


def plain_mean(x, use):
    """Plain mean of the used observations in each row (nan if none are used)."""
    x = np.asarray(x, float)
    use = np.asarray(use, bool)
    nu = use.sum(axis=1)
    s = np.where(use, x, 0.0).sum(axis=1)
    return np.where(nu > 0, s / np.maximum(nu, 1), np.nan)


def exact_only_level(x, kappa):
    """Closed-form maximum-likelihood level when every observation is exact (x: cells by days)."""
    x = np.asarray(x, float)
    xbar = x.mean(axis=1)
    m2 = (x ** 2).mean(axis=1)
    a = kappa ** 2
    return (-xbar + np.sqrt(xbar ** 2 + 4.0 * a * m2)) / (2.0 * a)


def loglik(mu, kappa, x, cap, sold, use):
    """Log-likelihood of each cell at each candidate level (constants dropped).

    mu: (cells, candidates). x, cap, sold, use: (cells, days).
    Exact day: -log(kappa*mu) - 0.5*((x-mu)/(kappa*mu))^2.
    Sold-out day: log P(demand >= cap) = log_ndtr(-(cap-mu)/(kappa*mu)).
    Days with use False contribute nothing."""
    m3 = mu[:, None, :]
    sd = kappa * m3
    xx = x[:, :, None]
    cc = cap[:, :, None]
    ll_exact = -np.log(sd) - 0.5 * ((xx - m3) / sd) ** 2
    ll_sold = log_ndtr(-((cc - m3) / sd))
    ll = np.where(sold[:, :, None], ll_sold, ll_exact)
    ll = np.where(use[:, :, None], ll, 0.0)
    return ll.sum(axis=1)


def _grid_eval(lo, hi, kappa, x, cap, sold, use, n_points):
    t = np.linspace(0.0, 1.0, n_points)
    mu = lo[:, None] * (hi / lo)[:, None] ** t[None, :]
    return mu, loglik(mu, kappa, x, cap, sold, use)


def _fit_block(x, cap, sold, use, m, kappa):
    n = len(m)
    ar = np.arange(n)
    maxcap = np.where(use, cap, 0.0).max(axis=1)
    ceil = MU_CEIL_MULT * maxcap
    lo = np.maximum(GRID_LO * m, MU_FLOOR)
    hi = np.minimum(GRID_HI * m, ceil)
    status = np.full(n, S_OK, dtype=int)

    mu_g, ll_g = _grid_eval(lo, hi, kappa, x, cap, sold, use, GRID_POINTS)
    j = ll_g.argmax(axis=1)
    for _ in range(MAX_WIDEN):
        low_edge = (j == 0) & (lo > MU_FLOOR * (1.0 + 1e-9))
        high_edge = (j == GRID_POINTS - 1) & (hi < ceil * (1.0 - 1e-9))
        redo = low_edge | high_edge
        if not redo.any():
            break
        lo = np.where(low_edge, np.maximum(lo / WIDEN, MU_FLOOR), lo)
        hi = np.where(high_edge, np.minimum(hi * WIDEN, ceil), hi)
        mu_g[redo], ll_g[redo] = _grid_eval(lo[redo], hi[redo], kappa, x[redo], cap[redo],
                                            sold[redo], use[redo], GRID_POINTS)
        j = ll_g.argmax(axis=1)

    status[j == 0] = S_FLOOR
    status[j == GRID_POINTS - 1] = S_UNBOUNDED
    ok = status == S_OK
    best = ll_g[ar, j]

    inner = ll_g[:, 1:-1]
    locmax = (inner > ll_g[:, :-2]) & (inner >= ll_g[:, 2:])
    locmax[ar, np.clip(j - 1, 0, GRID_POINTS - 3)] = False
    amb = (locmax & (inner >= (best - AMBIGUOUS_TOL)[:, None])).any(axis=1)

    lo_z = mu_g[ar, np.clip(j - 1, 0, GRID_POINTS - 1)]
    hi_z = mu_g[ar, np.clip(j + 1, 0, GRID_POINTS - 1)]
    mu_best = mu_g[ar, j]
    ll_best = best.copy()
    for _ in range(ZOOM_ROUNDS):
        zmu, zll = _grid_eval(lo_z, hi_z, kappa, x, cap, sold, use, ZOOM_POINTS)
        jz = zll.argmax(axis=1)
        jzc = np.clip(jz, 1, ZOOM_POINTS - 2)
        mu_best = zmu[ar, jz]
        ll_best = zll[ar, jz]
        lo_z = zmu[ar, jzc - 1]
        hi_z = zmu[ar, jzc + 1]

    conv = ll_best >= best - 1e-9
    status = np.where(ok & ~conv, S_NOT_CONVERGED, status)
    status = np.where(ok & conv & amb, S_AMBIGUOUS, status)
    usable = np.isin(status, [S_OK, S_AMBIGUOUS, S_NOT_CONVERGED])
    mu_out = np.where(usable, mu_best, np.nan)
    ll_out = np.where(usable, ll_best, np.nan)
    return mu_out, ll_out, status


def fit_level(x, cap, sold, use, kappa):
    """Fit one level per cell for a given kappa.

    x: units sold, cap: recorded cap (trays x 12), sold: sold-out flag, use: which days to use.
    All are (cells, days). Returns (level, log-likelihood at the level, status code per cell).
    Cells with no usable day are too_few; cells whose used days are all sold out are structural
    (no fit); cells whose used days are all exact zeros get level 0 (zero)."""
    x = np.asarray(x, float)
    cap = np.asarray(cap, float)
    sold = np.asarray(sold, bool)
    use = np.asarray(use, bool)
    n = x.shape[0]
    mu = np.full(n, np.nan)
    ll = np.full(n, np.nan)
    status = np.full(n, S_TOO_FEW, dtype=int)

    nu = use.sum(axis=1)
    n_exact = (use & ~sold).sum(axis=1)
    m = plain_mean(x, use)
    all_zero = (nu > 0) & (n_exact == nu) & (np.where(use, x, 0.0).sum(axis=1) == 0.0)
    structural = (nu > 0) & (n_exact == 0)
    status[structural] = S_STRUCTURAL
    status[all_zero] = S_ZERO
    mu[all_zero] = 0.0

    todo = np.where((nu > 0) & (n_exact > 0) & ~all_zero)[0]
    for s in range(0, len(todo), CHUNK):
        idx = todo[s:s + CHUNK]
        a, b, c = _fit_block(x[idx], cap[idx], sold[idx], use[idx], m[idx], kappa)
        mu[idx], ll[idx], status[idx] = a, b, c
    return mu, ll, status

# ===== P2 KAPPA =====

# ===== P2 KAPPA =====
# Shared spread (kappa) candidates. A: profile likelihood. A*: A x sqrt(4/3).
# B: leave-one-out (each held-out day is scored at a level fitted on the other used days).
from scipy.special import ndtr

KAPPA_LO = 0.02
KAPPA_HI = 0.60
KAPPA_WIDE_HI = 2.0
KAPPA_COARSE = 25
KAPPA_WIDE_POINTS = 12
KAPPA_ROUNDS = 4
KAPPA_ZOOM_POINTS = 9
NEG_MASS_STOP = 0.001
A_STAR_FACTOR = float(np.sqrt(4.0 / 3.0))


def neg_mass(kappa):
    """Share of the Normal model's mass below zero demand: Phi(-1/kappa)."""
    return float(ndtr(-1.0 / kappa))


def _usable(status):
    return np.isin(status, [S_OK, S_AMBIGUOUS])


def kappa_obj_A(x, cap, sold, use, kappa):
    """Total log-likelihood with every cell's level fitted at this kappa."""
    mu, ll, st = fit_level(x, cap, sold, use, kappa)
    good = _usable(st)
    info = {"n_fit": int(good.sum()),
            "n_fail": int(np.isin(st, [S_FLOOR, S_UNBOUNDED, S_NOT_CONVERGED]).sum())}
    return float(ll[good].sum()), info


def _loo_stack(x, cap, sold, use):
    n, d = x.shape
    xs = np.tile(x, (d, 1))
    cs = np.tile(cap, (d, 1))
    ss = np.tile(sold, (d, 1))
    us = np.tile(use, (d, 1)).copy()
    held = np.zeros_like(us)
    for j in range(d):
        rows = slice(j * n, (j + 1) * n)
        us[rows, j] = False
        held[rows, j] = use[:, j]
    return xs, cs, ss, us, held


def kappa_obj_B(x, cap, sold, use, kappa):
    """Leave-one-out score: held-out day scored at the level fitted on the other used days.
    Terms whose other used days are all sold out (or absent) are skipped and counted."""
    x = np.asarray(x, float)
    cap = np.asarray(cap, float)
    sold = np.asarray(sold, bool)
    use = np.asarray(use, bool)
    xs, cs, ss, us, held = _loo_stack(x, cap, sold, use)
    mu, _, st = fit_level(xs, cs, ss, us, kappa)
    has = held.any(axis=1)
    good = has & _usable(st) & (mu > 0)
    info = {"n_terms": int(good.sum()),
            "n_skip_structural": int((has & np.isin(st, [S_STRUCTURAL, S_TOO_FEW])).sum()),
            "n_skip_zero": int((has & (st == S_ZERO)).sum()),
            "n_fail": int((has & np.isin(st, [S_FLOOR, S_UNBOUNDED, S_NOT_CONVERGED])).sum())}
    idx = np.where(good)[0]
    ll = loglik(mu[idx, None], kappa, xs[idx], cs[idx], ss[idx], held[idx])
    return float(ll.sum()), info


def _search_kappa(obj, lo=None, hi=None):
    lo = KAPPA_LO if lo is None else lo
    hi = KAPPA_HI if hi is None else hi
    cache = {}

    def f(k):
        key = round(float(k), 12)
        if key not in cache:
            cache[key] = obj(float(k))
        return cache[key][0]

    grid = np.exp(np.linspace(np.log(lo), np.log(hi), KAPPA_COARSE))
    vals = np.array([f(k) for k in grid])
    j = int(vals.argmax())
    widened = False
    if j == len(grid) - 1:
        widened = True
        ext = np.exp(np.linspace(np.log(hi), np.log(KAPPA_WIDE_HI), KAPPA_WIDE_POINTS + 1))[1:]
        grid = np.concatenate([grid, ext])
        vals = np.concatenate([vals, [f(k) for k in ext]])
        j = int(vals.argmax())
    edge = None
    if j == 0:
        edge = "lower"
    elif j == len(grid) - 1:
        edge = "upper"
    if edge is None:
        a, b = grid[j - 1], grid[j + 1]
        for _ in range(KAPPA_ROUNDS):
            g = np.exp(np.linspace(np.log(a), np.log(b), KAPPA_ZOOM_POINTS))
            v = np.array([f(k) for k in g])
            i = int(v.argmax())
            ic = min(max(i, 1), len(g) - 2)
            a, b = g[ic - 1], g[ic + 1]
    best_key = max(cache, key=lambda k: cache[k][0])
    return {"kappa": float(best_key), "edge": edge, "widened": widened,
            "n_evals": len(cache), "info": cache[best_key][1], "value": cache[best_key][0]}


def fit_kappas(x, cap, sold, use):
    """Return kappa-A, kappa-A* and kappa-B with their stop flags.
    stop is True if the optimum sits on a search edge or the negative mass exceeds NEG_MASS_STOP."""
    x = np.asarray(x, float)
    cap = np.asarray(cap, float)
    sold = np.asarray(sold, bool)
    use = np.asarray(use, bool)
    out = {}
    t0 = time.perf_counter() if "time" in globals() else 0.0
    ra = _search_kappa(lambda k: kappa_obj_A(x, cap, sold, use, k))
    rb = _search_kappa(lambda k: kappa_obj_B(x, cap, sold, use, k))
    ras = dict(ra)
    ras["kappa"] = ra["kappa"] * A_STAR_FACTOR
    for name, r in (("A", ra), ("A*", ras), ("B", rb)):
        r["neg_mass"] = neg_mass(r["kappa"])
        r["stop_reasons"] = ([] if r["edge"] is None else ["edge:" + r["edge"]]) + \
                            ([] if r["neg_mass"] <= NEG_MASS_STOP else ["negative mass above 0.1%"])
        r["stop"] = len(r["stop_reasons"]) > 0
        out[name] = r
    return out
