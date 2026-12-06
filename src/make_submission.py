"""make_submission.py - database to submission.csv for the frozen M3_Y_R1 setup (Step 11).
Run from the repo root:  python -m src.make_submission
Reads history through 30 Aug 2026 and the holdout calendar columns only, never any holdout sales."""
import sqlite3
import sys
import time

import numpy as np
import pandas as pd

from src import baseline_lib as bl
from src import final_lib as fl
from src import m3_level

DB_PATH = "data/bakery.db"
OUT_PATH = "submission.csv"
CUT = pd.Timestamp("2026-08-30")
WINDOW = {"name": "FINAL", "cut": CUT, "start": pd.Timestamp("2026-08-31"), "end": pd.Timestamp("2026-09-27")}
KEYS = ["date", "outlet_id", "item_id"]
COLUMNS = ["date", "outlet_id", "item_id", "predicted_demand", "trays"]


def build_submission(db_path=DB_PATH):
    """Fit the frozen recipe on history through the cut and forecast the holdout. Writes nothing.
    Raises RuntimeError if any check fails. Returns (submission table, kappa info, level table)."""
    hist = bl.load_history(db_path)
    hist = hist[hist["date"] <= CUT].copy()
    con = sqlite3.connect("file:" + db_path + "?mode=ro", uri=True)
    cal = pd.read_sql("SELECT " + ", ".join(bl.CALENDAR_COLUMNS) + " FROM holdout", con)
    con.close()
    cal["date"] = pd.to_datetime(cal["date"])

    levels, kinfo = fl.fit_cut(hist, CUT)
    res, levels, kinfo, info = fl.forecast_m3y_r1(hist, cal, WINDOW, levels=levels, kinfo=kinfo)
    res = res.sort_values(KEYS).reset_index(drop=True)

    sub = res[KEYS].copy()
    sub["date"] = sub["date"].dt.strftime("%Y-%m-%d")
    sub["predicted_demand"] = res["fc_M3_Y"].to_numpy(float)
    sub["trays"] = res["tr_M3_Y_R1"].to_numpy().astype(int)
    sub = sub[COLUMNS]

    fc = sub["predicted_demand"].to_numpy(float)
    tr = sub["trays"].to_numpy()
    tr_ref = np.maximum(1, np.ceil(np.round(fc / 12.0, 9))).astype(int)
    cal_keys = set(map(tuple, cal[KEYS].itertuples(index=False, name=None)))
    res_keys = set(map(tuple, res[KEYS].itertuples(index=False, name=None)))
    checks = {
        "holdout calendar has 33,600 unique keys": len(cal) == 33600 and len(cal_keys) == 33600,
        "submission has 33,600 rows and unique keys": len(sub) == 33600 and len(res_keys) == 33600,
        "submission keys equal holdout keys": res_keys == cal_keys,
        "28 days, 31 Aug to 27 Sep": cal["date"].nunique() == 28
            and cal["date"].min() == WINDOW["start"] and cal["date"].max() == WINDOW["end"],
        "history ends on 30 Aug and not later": hist["date"].max() == CUT,
        "forecasts finite and non-negative": bool(np.isfinite(fc).all() and (fc >= 0).all()),
        "trays are whole numbers at least 1": bool((tr >= 1).all()),
        "trays equal the frozen rounding rule": bool((tr == tr_ref).all()),
        "kappa search not on an edge": kinfo["edge"] == "",
        "negative-demand mass within limit": kinfo["neg_mass"] <= m3_level.NEG_MASS_STOP,
        "level table has 8,400 cells": len(levels) == 8400,
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise RuntimeError("checks failed: " + "; ".join(failed))
    return sub, kinfo, levels


def main():
    t0 = time.perf_counter()
    sub, kinfo, levels = build_submission()
    sub.to_csv(OUT_PATH, index=False)
    print("wrote", OUT_PATH, "|", len(sub), "rows | kappa A* %.4f | total trays %d | %.0f s" % (
        kinfo["kappa_Astar"], int(sub["trays"].sum()), time.perf_counter() - t0))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED:", exc, file=sys.stderr)
        sys.exit(1)
