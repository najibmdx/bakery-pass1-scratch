# ---------------------------------------------------------------------------
# M3 on real data (Step 7, Stage P6): observation selection and per-cut fit.
# Reads pre-cut history only. No scoring here.
# ---------------------------------------------------------------------------
import numpy as np
import pandas as pd
from src import m3_level as m3

M3_REAL_VERSION = "P6"
KEYS = ["outlet_id", "item_id", "weekday"]
N_LATEST = 4


def select_observations(history, cut, n_latest=N_LATEST, skip_school_holiday=True):
    """For every outlet x item x weekday cell, the latest valid same-weekday days up to the cut.
    Valid = eligible, not a promo day, and (by default) not a school-holiday day. Same rule as M1b."""
    cut = pd.Timestamp(cut)
    h = history[history["date"] <= cut]
    cells = (h[KEYS + ["location_type"]].drop_duplicates(KEYS)
             .sort_values(KEYS).reset_index(drop=True))
    valid = h["eligible"].astype(bool) & (h["promo"] == 0)
    if skip_school_holiday:
        valid = valid & (h["school_holiday"] == 0)
    v = h.loc[valid, KEYS + ["date", "units_sold", "trays_received", "stock_limited"]].copy()
    v = v.sort_values(KEYS + ["date"], ascending=[True, True, True, False])
    v["rank"] = v.groupby(KEYS).cumcount()
    v = v[v["rank"] < n_latest]
    idx = pd.MultiIndex.from_frame(cells[KEYS])
    cols = list(range(n_latest))

    def grid(col):
        return v.set_index(KEYS + ["rank"])[col].unstack("rank").reindex(index=idx, columns=cols)

    x = grid("units_sold").to_numpy(float)
    use = ~np.isnan(x)
    x = np.where(use, x, 0.0)
    cap = np.nan_to_num(grid("trays_received").to_numpy(float), nan=0.0) * 12.0
    sold = np.nan_to_num(grid("stock_limited").astype(float).to_numpy(float), nan=0.0) > 0
    sold = sold & use
    return {"cells": cells, "x": x, "cap": cap, "sold": sold, "use": use,
            "n_used": use.sum(axis=1), "n_sold": sold.sum(axis=1),
            "max_date_used": v["date"].max()}


def kappa_a_star(x, cap, sold, use):
    """kappa-A by profile likelihood, then A* = A x sqrt(4/3). Reports edge and negative-mass stop flags."""
    ra = m3._search_kappa(lambda k: m3.kappa_obj_A(x, cap, sold, use, k))
    ra["kappa_star"] = ra["kappa"] * m3.A_STAR_FACTOR
    mass = m3.neg_mass(ra["kappa_star"])
    reasons = []
    if ra["edge"]:
        reasons.append("edge:" + ra["edge"])
    if mass > m3.NEG_MASS_STOP:
        reasons.append("negative mass above 0.1%")
    ra["neg_mass"] = mass
    ra["stop_reasons"] = reasons
    ra["stop"] = len(reasons) > 0
    return ra


def level_variants(mu, st, n_sold):
    """X: M3 level wherever a fit exists. Y: M3 level only on cells with at most 2 sold-out days.
    nan means the cell keeps the M2 level (flagged)."""
    good = np.isin(st, [m3.S_OK, m3.S_AMBIGUOUS, m3.S_ZERO])
    return np.where(good, mu, np.nan), np.where(good & (n_sold <= 2), mu, np.nan)
