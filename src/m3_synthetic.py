# ---------------------------------------------------------------------------
# M3 synthetic data (Step 7, Stage P3). Known demand, known kappa, several stock rules.
# Demand ~ Normal(level, (kappa * level)^2), floored at 0, rounded to whole units.
# Days: 8 weekly days per cell. The first 4 only warm up the adaptive stock rules;
# the last 4 are the "selected" observations a method gets to see.
# ---------------------------------------------------------------------------
import numpy as np

SYN_VERSION = "P3"
GEN_SEED = 7
STOCK_SEED = 11
N_DAYS = 8
N_WARM = 4
U_LO = 0.7
U_HI = 1.3
KAPPA_MULT_LO = 0.5
KAPPA_MULT_HI = 1.5
DRIFT_PER_WEEK = 0.01
SETTINGS = ["R", "AD1", "AD2", "MISSPEC_KAPPA", "MISSPEC_DRIFT"]


def levels_from_prediction(pred):
    """One plain-mean level per outlet x item x weekday cell from a B0 prediction table.
    Returns (levels, n_cells, n_positive, n_not_own_full)."""
    cells = pred.drop_duplicates(["outlet_id", "item_id", "weekday"])
    lv = cells["forecast"].to_numpy(float)
    own = (cells["level"] == "own_full").to_numpy()
    pos = lv > 0
    return lv[pos], len(cells), int(pos.sum()), int((~own).sum())


def _tray_count(sales_like):
    return np.maximum(np.ceil(np.round(sales_like / 12.0, 9)), 1.0)


def make_run(levels, kappa, setting, n_cells=2000):
    """Generate one synthetic run. Same seeds and draw order in every run (common random numbers)."""
    if setting not in SETTINGS:
        raise ValueError("unknown setting " + str(setting))
    rg = np.random.default_rng(GEN_SEED)
    rs = np.random.default_rng(STOCK_SEED)
    idx = rg.choice(len(levels), size=n_cells, replace=False)
    mu0 = np.asarray(levels, float)[idx]
    z = rg.standard_normal((n_cells, N_DAYS))
    kmult = rg.uniform(KAPPA_MULT_LO, KAPPA_MULT_HI, n_cells)
    u = rs.uniform(U_LO, U_HI, (n_cells, N_DAYS))

    drift = DRIFT_PER_WEEK if setting == "MISSPEC_DRIFT" else 0.0
    k_cell = np.full(n_cells, float(kappa)) * (kmult if setting == "MISSPEC_KAPPA" else 1.0)
    week = np.arange(N_DAYS)
    mu_t = mu0[:, None] * (1.0 + drift * week[None, :])
    demand = np.round(np.maximum(0.0, mu_t + k_cell[:, None] * mu_t * z))

    rule = "R" if setting.startswith("MISSPEC") else setting
    cap = np.zeros((n_cells, N_DAYS))
    x = np.zeros((n_cells, N_DAYS))
    sold = np.zeros((n_cells, N_DAYS), dtype=bool)
    trays_prev = np.ones(n_cells)
    for t in range(N_DAYS):
        if rule == "R" or t == 0:
            trays = _tray_count(mu_t[:, t] * u[:, t])
        elif rule == "AD1":
            trays = np.where(sold[:, t - 1], trays_prev, _tray_count(x[:, t - 1]))
        else:
            trays = _tray_count(1.2 * x[:, t - 1])
        cap[:, t] = trays * 12.0
        sold[:, t] = demand[:, t] >= cap[:, t]
        x[:, t] = np.minimum(demand[:, t], cap[:, t])
        trays_prev = trays

    sl = slice(N_WARM, N_DAYS)
    return {
        "setting": setting, "kappa": float(kappa), "idx": idx,
        "x": x[:, sl], "cap": cap[:, sl], "sold": sold[:, sl], "demand": demand[:, sl],
        "use": np.ones((n_cells, N_DAYS - N_WARM), dtype=bool),
        "level_true": mu0 * (1.0 + drift * N_DAYS),
        "kappa_cell": k_cell,
        "x_all": x, "cap_all": cap, "sold_all": sold, "demand_all": demand,
    }


def sellout_summary(run):
    """Share of selected days sold out, and the share of cells with k sold-out days out of 4."""
    s = run["sold"]
    k = s.sum(axis=1)
    out = {"day_share": float(s.mean())}
    for j in range(5):
        out["k" + str(j)] = float((k == j).mean())
    out["some"] = float((k >= 1).mean())
    return out
