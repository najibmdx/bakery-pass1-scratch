"""rl_lib.py - builds the row-level scoring frame `rl` (validation windows V1-V5 only).
Same recipe as the Step 8 / Step 9 notebook cells. Never touches TEST."""
import numpy as np
import pandas as pd
from src import baseline_lib as bl
from src import tray_lib as tl

KEYS = ["outlet_id", "item_id", "weekday"]
CUTS = ["V1", "V2", "V3", "V4", "V5"]
SCEN = {"x1.00": 1.00, "x1.10": 1.10, "x1.25": 1.25}
MAIN = ["M2_R1", "M2_R2", "M3_Y_R1", "M3_Y_R2"]
DAYTYPE = {"000": "plain", "001": "promo only", "010": "school only", "011": "school + promo",
           "100": "public only", "110": "public + school"}


def make_fc(m, var):
    lvl = m["base_forecast"] if var == "M2" else m["level_Y"].fillna(m["base_forecast"])
    return (lvl * m["factor_applied"] * m["holiday_factor_applied"]).to_numpy()


def build_rl(history, levels, kappa, cuts=CUTS):
    """history: frame from bl.load_history() (or a variant with a changed eligible flag).
    levels: table with columns cut, outlet_id, item_id, weekday, level_X, level_Y, n_sold.
    kappa: Series indexed by cut name with the kappa A* used for rule 2."""
    bad = [c for c in cuts if c not in CUTS]
    if bad:
        raise ValueError("build_rl only builds validation windows V1-V5; refused: " + str(bad))
    parts = []
    for name in cuts:
        w = bl.get_window(name)
        hist = bl.history_before_cut(history, w)
        cal = bl.window_calendar(history, w)
        out, info = bl.predict_m2(hist, cal, w)
        lv = levels[levels["cut"] == name][KEYS + ["level_X", "level_Y", "n_sold"]]
        m = out.merge(lv, on=KEYS, how="left")
        assert len(m) == len(out) == 33600 and m["n_sold"].notna().all(), "level table did not line up"

        base = m[["date", "outlet_id", "item_id", "location_type", "weekday"]].copy()
        base["fc_M2"] = make_fc(m, "M2")
        base["fc_M3_Y"] = make_fc(m, "Y")
        px = cal[["date", "outlet_id", "item_id", "price_sgd", "unit_cost_sgd",
                  "public_holiday", "school_holiday", "promo"]]
        base = base.merge(px, on=["date", "outlet_id", "item_id"], how="left")
        assert len(base) == 33600 and base["price_sgd"].notna().all() and base["unit_cost_sgd"].notna().all()

        # Trays are chosen before any actuals are loaded.
        k0 = float(kappa[name])
        for var in ("M2", "M3_Y"):
            fc = base["fc_" + var].to_numpy()
            base["tr_" + var + "_R1"] = np.asarray(bl.tray_rule(fc)).astype(int)
            r2, edge = tl.choose_trays(fc, k0 * fc, base["price_sgd"], base["unit_cost_sgd"])
            base["tr_" + var + "_R2"] = r2

        # Only now are the actuals loaded.
        actuals = bl.window_actuals(history, w)
        a = actuals[actuals["eligible"].astype(bool)][["date", "outlet_id", "item_id", "units_sold", "stock_limited"]]
        n_elig = len(a)
        a = a.merge(base, on=["date", "outlet_id", "item_id"], how="left")
        assert len(a) == n_elig and a["fc_M2"].notna().all(), "actuals did not line up with predictions"
        a["window"] = name
        a["week"] = ((a["date"] - pd.Timestamp(w["cut"])).dt.days - 1) // 7 + 1
        a["sellout"] = a["stock_limited"].astype(float) > 0
        parts.append(a)

    rl = pd.concat(parts, ignore_index=True)

    units = rl["units_sold"].to_numpy(float)
    so = rl["sellout"].to_numpy()
    for v, k in SCEN.items():
        rl["dem_" + v] = np.where(so, k * units, units)
        for cand in MAIN:
            s, l = tl.known_demand_costs(rl["dem_" + v], rl["tr_" + cand], rl["price_sgd"], rl["unit_cost_sgd"])
            rl["s_" + cand + "_" + v] = s
            rl["l_" + cand + "_" + v] = l

    rl["daytype_exact"] = (rl["public_holiday"].astype(int).astype(str)
                           + rl["school_holiday"].astype(int).astype(str)
                           + rl["promo"].astype(int).astype(str)).map(DAYTYPE)
    assert rl["daytype_exact"].notna().all(), "unexpected flag combination"
    return rl
