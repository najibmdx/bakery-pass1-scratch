"""final_lib.py - the frozen M3_Y_R1 recipe as one entry point (Step 9, version F1).
Same steps as notebook cell 79 and the Step 8 forecast builder (rl_lib.make_fc).
Reads only the history it is given (must end on or before the cut) and a calendar with calendar columns only."""
import numpy as np
import pandas as pd
from src import baseline_lib as bl
from src import m3_level as m3
from src import m3_real as mr

FINAL_VERSION = "F1"
KEYS = ["outlet_id", "item_id", "weekday"]


def fit_cut(history, cut):
    """Select the latest 4 valid days per cell, fit kappa A* (profile likelihood x sqrt(4/3)),
    fit one level per cell at that kappa, keep the Y variant. Stops (raises) if the kappa search
    ends on an edge or the negative-mass check fails."""
    cut = pd.Timestamp(cut)
    if history["date"].max() > cut:
        raise ValueError("History contains dates after the cut.")
    obs = mr.select_observations(history, cut)
    x, cap, sold, use = obs["x"], obs["cap"], obs["sold"], obs["use"]
    ra = mr.kappa_a_star(x, cap, sold, use)
    if ra["stop"]:
        raise RuntimeError("kappa search stopped: " + "; ".join(ra["stop_reasons"]))
    mu, ll, st = m3.fit_level(x, cap, sold, use, ra["kappa_star"])
    lx, ly = mr.level_variants(mu, st, obs["n_sold"])
    cells = obs["cells"]
    levels = pd.DataFrame({"outlet_id": cells["outlet_id"].to_numpy(), "item_id": cells["item_id"].to_numpy(),
                           "weekday": cells["weekday"].to_numpy(), "n_sold": obs["n_sold"], "n_used": obs["n_used"],
                           "m1b": m3.plain_mean(x, use), "level_X": lx, "level_Y": ly,
                           "status": [m3.STATUS_NAMES[s] for s in st]})
    kinfo = {"kappa_A": float(ra["kappa"]), "kappa_Astar": float(ra["kappa_star"]), "neg_mass": float(ra["neg_mass"]),
             "edge": ra["edge"] or "", "n_evals": int(ra["n_evals"])}
    return levels, kinfo


def forecast_m3y_r1(history, calendar, window, levels=None, kinfo=None):
    """Forecast and Rule 1 trays for the window: M2 factors x (level_Y where it exists, else the M2 baseline)."""
    out, info = bl.predict_m2(history, calendar, window)
    if levels is None:
        levels, kinfo = fit_cut(history, window["cut"])
    m = out.merge(levels[KEYS + ["level_Y", "n_sold"]], on=KEYS, how="left")
    if len(m) != len(out) or m["n_sold"].isna().any():
        raise ValueError("level table did not line up")
    lvl = m["level_Y"].fillna(m["base_forecast"])
    fc = (lvl * m["factor_applied"] * m["holiday_factor_applied"]).to_numpy()
    res = m[["date", "outlet_id", "item_id", "location_type", "weekday"]].copy()
    res["fc_M3_Y"] = fc
    res["tr_M3_Y_R1"] = np.asarray(bl.tray_rule(fc)).astype(int)
    res["m3_level_used"] = m["level_Y"].notna().to_numpy()
    return res, levels, kinfo, info
