"""Pass 1 baseline library.
Part 1: loader (row flags) and the window table.
Weekday convention in this file: pandas dayofweek, 0 = Monday ... 6 = Sunday.
"""
import sqlite3
import numpy as np
import pandas as pd

DB_PATH = "data/bakery.db"
TRAY = 12  # buns per tray

# name: (cut, first day, last day). The cut is the Sunday before the window.
WINDOWS = {
    "V1": ("2026-03-15", "2026-03-16", "2026-04-12"),
    "V2": ("2026-04-12", "2026-04-13", "2026-05-10"),
    "V3": ("2026-05-10", "2026-05-11", "2026-06-07"),
    "V4": ("2026-06-07", "2026-06-08", "2026-07-05"),
    "V5": ("2026-07-05", "2026-07-06", "2026-08-02"),
    "TEST": ("2026-08-02", "2026-08-03", "2026-08-30"),
}

# The only columns the predictor may see for window days (also known in the real holdout).
CALENDAR_COLUMNS = [
    "date", "outlet_id", "location_type", "item_id",
    "price_sgd", "unit_cost_sgd", "public_holiday", "school_holiday", "promo",
]


def load_history(db_path=DB_PATH):
    """Read the sales table (read-only) and add row flags."""
    con = sqlite3.connect("file:" + db_path + "?mode=ro", uri=True)
    df = pd.read_sql("SELECT * FROM sales", con)
    con.close()
    df["date"] = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.dayofweek
    df["is_closure"] = df["trays_received"] == 0
    df["is_impossible"] = (df["keyed_in"] == 1) & (df["units_sold"] > df["trays_received"] * TRAY)
    df["eligible"] = ~(df["is_closure"] | df["is_impossible"])
    df["stock_limited"] = (
        df["eligible"] & (df["trays_received"] > 0) & (df["units_sold"] == df["trays_received"] * TRAY)
    )
    return df


def get_window(name, allow_test=False):
    """Return the cut, start and end of a window. TEST is blocked unless allowed."""
    if name == "TEST" and not allow_test:
        raise ValueError("TEST is opened once, for the frozen method. Not allowed in Step 6.")
    if name not in WINDOWS:
        raise KeyError("Unknown window: " + str(name))
    cut, start, end = WINDOWS[name]
    return {"name": name, "cut": pd.Timestamp(cut), "start": pd.Timestamp(start), "end": pd.Timestamp(end)}


def history_before_cut(df, window):
    """Rows dated on or before the cut. This is all the predictor may learn from."""
    return df[df["date"] <= window["cut"]].copy()


def window_calendar(df, window):
    """Window days with calendar columns only. No trays, no sales, no keyed_in."""
    rows = df[(df["date"] >= window["start"]) & (df["date"] <= window["end"])]
    return rows[CALENDAR_COLUMNS].copy()


def window_actuals(df, window):
    """Window rows with everything, including actuals. For the scorer only."""
    return df[(df["date"] >= window["start"]) & (df["date"] <= window["end"])].copy()


LATEST_N = 4


def tray_rule(forecast):
    """Trays = max(1, ceiling(forecast / 12)). The rounding step avoids float noise at exact multiples."""
    f = np.asarray(forecast, dtype=float)
    return np.maximum(1, np.ceil(np.round(f / TRAY, 9))).astype(int)


def predict_baseline(history, calendar, window, n_latest=LATEST_N, skip_school_holiday=False):
    """Baseline B0: average sales of the latest n valid, non-promo, same-weekday days before the cut.

    skip_school_holiday=True (M1b) also leaves school-holiday days out of the level and of the
    fallback average. The default False keeps B0 exactly as before.

    history  : rows up to the cut (from history_before_cut)
    calendar : window days with calendar columns only (from window_calendar)
    """
    extra = set(calendar.columns) - set(CALENDAR_COLUMNS)
    if extra:
        raise ValueError("Calendar has columns the predictor may not see: " + str(sorted(extra)))
    if history["date"].max() > window["cut"]:
        raise ValueError("History contains dates after the cut.")
    if calendar["date"].min() < window["start"] or calendar["date"].max() > window["end"]:
        raise ValueError("Calendar dates are outside the window.")

    valid = history[history["eligible"] & (history["promo"] == 0)]
    if skip_school_holiday:
        # M1b: school-holiday days are left out of the level and of the fallback average.
        valid = valid[valid["school_holiday"] == 0]
    keys = ["outlet_id", "item_id", "weekday"]

    latest = (
        valid.sort_values("date", ascending=False)
        .groupby(keys, sort=False)
        .head(n_latest)
        .groupby(keys)
        .agg(forecast=("units_sold", "mean"),
             n_used=("units_sold", "size"),
             oldest_date_used=("date", "min"))
        .reset_index()
    )

    out = calendar[["date", "outlet_id", "location_type", "item_id"]].copy()
    out["weekday"] = out["date"].dt.dayofweek
    out = out.merge(latest, on=keys, how="left")

    # Last resort: no usable value for this outlet, item and weekday.
    if out["n_used"].isna().any():
        loc = (valid.groupby(["location_type", "item_id", "weekday"])["units_sold"]
               .mean().rename("loc_forecast").reset_index())
        out = out.merge(loc, on=["location_type", "item_id", "weekday"], how="left")
        miss = out["n_used"].isna()
        out.loc[miss, "forecast"] = out.loc[miss, "loc_forecast"]
        out = out.drop(columns="loc_forecast")

    if out["forecast"].isna().any():
        raise ValueError("No forecast possible for some rows, even with the fallback.")

    out["level"] = np.where(out["n_used"] == n_latest, "own_full",
                            np.where(out["n_used"] > 0, "own_short", "fallback"))
    out["n_used"] = out["n_used"].fillna(0).astype(int)
    out["trays"] = tray_rule(out["forecast"])
    return out


# ---- Scorer (Step 4 definitions). It may read actuals; the predictor may not. ----
SCENARIOS = {"x1.00": 1.00, "x1.10": 1.10, "x1.25": 1.25}
SUM_COLUMNS = ["rows", "abs_err", "signed_err", "demand", "tray_cost", "shortfall"]
FLAG_COLUMNS = ["promo", "school_holiday", "public_holiday"]


def score_components(pred, actuals, window):
    """Sums per (week, view) for one window. Sums, not ratios, so they can be pooled later.

    Views: x1.00, x1.10, x1.25 (sell-out rows assumed k times what sold),
    check1 (non-sell-out rows only), check2 (sell-out rows only, provable shortfall).
    Rows scored = eligible rows only (no closure days, no impossible keyed rows).
    """
    keys = ["date", "outlet_id", "item_id"]
    if pred.duplicated(keys).any():
        raise ValueError("Predictions contain duplicate keys.")
    if len(pred) != len(actuals):
        raise ValueError("Predictions and window rows differ in count.")

    act = actuals[actuals["eligible"]]
    m = pred[keys + ["forecast", "trays"]].merge(act, on=keys, how="inner")
    if len(m) != len(act):
        raise ValueError("Some eligible rows have no prediction.")

    m["week"] = (m["date"] - window["start"]).dt.days // 7 + 1
    cap = m["trays"] * TRAY
    margin = m["price_sgd"] - m["unit_cost_sgd"]
    sold = m["units_sold"].astype(float)
    sellout = m["stock_limited"]

    def block(D, mask, view):
        d = D[mask]
        f = m.loc[mask, "forecast"]
        c = cap[mask]
        t = pd.DataFrame({
            "week": m.loc[mask, "week"],
            **{c: m.loc[mask, c] for c in FLAG_COLUMNS},
            "rows": 1,
            "abs_err": (f - d).abs(),
            "signed_err": f - d,
            "demand": d,
            "tray_cost": margin[mask] * (d - c).clip(lower=0) + m.loc[mask, "unit_cost_sgd"] * (c - d).clip(lower=0),
        })
        g = t.groupby(["week"] + FLAG_COLUMNS).sum().reset_index()
        g["view"] = view
        return g

    parts = []
    for view, k in SCENARIOS.items():
        D = sold.where(~sellout, sold * k)
        parts.append(block(D, sold.notna(), view))
    parts.append(block(sold, ~sellout, "check1"))

    s = m[sellout]
    short = pd.DataFrame({
        "week": s["week"],
        **{c: s[c] for c in FLAG_COLUMNS},
        "rows": 1,
        "demand": s["units_sold"].astype(float),
        "shortfall": (s["units_sold"] - s["forecast"]).clip(lower=0),
    })
    g2 = short.groupby(["week"] + FLAG_COLUMNS).sum().reset_index()
    g2["view"] = "check2"
    parts.append(g2)

    out = pd.concat(parts, ignore_index=True)
    for col in SUM_COLUMNS:
        if col not in out:
            out[col] = np.nan
    out["window"] = window["name"]
    return out[["window", "week", "view"] + FLAG_COLUMNS + SUM_COLUMNS]


def summarize(components, by):
    """Add ratios to summed components. Pooled WAPE = all abs errors / all demand."""
    g = components.groupby(by, sort=False)[SUM_COLUMNS].sum(min_count=1).reset_index()
    g["wape"] = g["abs_err"] / g["demand"]
    g["bias"] = g["signed_err"] / g["demand"]
    g["mae"] = g["abs_err"] / g["rows"]
    g["shortfall_share"] = g["shortfall"] / g["demand"]
    return g


def daytype_views(components, by=("view",)):
    """Four views built from whole exact-flag groups: promo, school_holiday, public_holiday, plain.

    The first three overlap (a row can be both promo and school holiday), so their totals
    must never be added together. Each view recomputes its ratios from its own totals.
    """
    c = components
    masks = {
        "promo": c["promo"] == 1,
        "school_holiday": c["school_holiday"] == 1,
        "public_holiday": c["public_holiday"] == 1,
        "plain": (c["promo"] == 0) & (c["school_holiday"] == 0) & (c["public_holiday"] == 0),
    }
    parts = []
    for name, mask in masks.items():
        g = summarize(c[mask], list(by))
        g.insert(0, "daytype", name)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


# ---- M1: B0 plus one shared promo factor (the only change from B0) ----
def promo_ratios(history):
    """Observed-sales ratio for each promo week found in the history given.

    ratio = average units_sold per eligible row for the promoted item in its promo week
            / average units_sold per eligible row for the same item in the (up to) 28 days before.
    base_days records how many baseline days actually exist (it can be under 28 early on).
    complete = the promo ran 7 days; only complete weeks may feed a shared factor.
    """
    rows = []
    for item_id, grp in history[history["promo"] == 1].groupby("item_id"):
        start, end = grp["date"].min(), grp["date"].max()
        item = history[history["item_id"] == item_id]
        base_start = start - pd.Timedelta(days=28)
        in_promo = (item["date"] >= start) & (item["date"] <= end)
        in_base = (item["date"] >= base_start) & (item["date"] < start)
        prom = item[in_promo & item["eligible"]]
        base = item[in_base & item["eligible"]]
        rows.append({
            "item_id": item_id,
            "promo_start": start,
            "promo_end": end,
            "promo_days": grp["date"].nunique(),
            "complete": grp["date"].nunique() == 7,
            "ratio": prom["units_sold"].mean() / base["units_sold"].mean() if len(base) else np.nan,
            "base_days": item[in_base]["date"].nunique(),
            "promo_rows": len(prom),
            "base_rows": len(base),
        })
    return pd.DataFrame(rows).sort_values("promo_start").reset_index(drop=True)


def shared_promo_factor(history, cut):
    """Median observed-sales ratio over promo weeks completed on or before the cut."""
    if history["date"].max() > cut:
        raise ValueError("History contains dates after the cut.")
    table = promo_ratios(history)
    done = table[table["complete"] & (table["promo_end"] <= cut)]
    if done.empty:
        raise ValueError("No completed promo weeks before the cut: no shared factor.")
    if done["ratio"].isna().any():
        raise ValueError("A completed promo week has no baseline rows.")
    return float(done["ratio"].median()), done.reset_index(drop=True)


def predict_m1(history, calendar, window, factor=None, n_latest=LATEST_N, skip_school_holiday=False):
    """M1 = B0 forecast, multiplied by one shared factor on rows where promo = 1.

    factor=None: use the learned median (the real M1). A number forces a fixed factor
    (sensitivity runs only). Returns (predictions, info); info logs what was used.
    """
    base = predict_baseline(history, calendar, window, n_latest, skip_school_holiday)
    learned, used = shared_promo_factor(history, window["cut"])
    f = learned if factor is None else float(factor)

    keys = ["date", "outlet_id", "item_id"]
    out = base.merge(calendar[keys + ["promo"]], on=keys, how="left")
    if len(out) != len(base) or out["promo"].isna().any():
        raise ValueError("Promo flags did not line up with the baseline rows.")

    out = out.rename(columns={"forecast": "base_forecast"})
    out["factor_applied"] = np.where(out["promo"] == 1, f, 1.0)
    out["forecast"] = out["base_forecast"] * out["factor_applied"]
    out["trays"] = tray_rule(out["forecast"])

    info = {
        "factor_learned": learned,
        "factor_used": f,
        "skip_school_holiday": bool(skip_school_holiday),
        "n_promos": len(used),
        "promos_used": used,
        "short_baselines": used[used["base_days"] < 28][["item_id", "base_days"]].values.tolist(),
    }
    return out, info


# ---------------------------------------------------------------------------
# Part 6: M2 = M1b + a school-holiday factor by location type
# ---------------------------------------------------------------------------
BASELINE_DAYS = 28
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def holiday_episodes(history, cut):
    """School-holiday episodes (runs of consecutive school-holiday dates) completed before the cut.

    An episode counts as complete only if its last date is strictly before the cut, so that a
    non-holiday day after it is present in the history. Returns a list of (start, end) dates."""
    cut = pd.Timestamp(cut)
    d = history[["date", "school_holiday"]].copy()
    d["date"] = pd.to_datetime(d["date"])
    if d["date"].max() > cut:
        raise ValueError("History contains dates after the cut.")
    flags = d.groupby("date")["school_holiday"].agg(["min", "max"])
    if (flags["min"] != flags["max"]).any():
        raise ValueError("The school-holiday flag differs between outlets on some date.")
    s = flags["max"].astype(int).sort_index()
    run_id = (s != s.shift()).cumsum()
    episodes = []
    for _, g in s.groupby(run_id):
        if int(g.iloc[0]) == 1 and g.index.max() < cut:
            episodes.append((g.index.min(), g.index.max()))
    return episodes


def holiday_ratios(history, cut):
    """One ratio per completed episode and location type (plus 'all' for the shared diagnostic).

    Valid rows: eligible, promo = 0, public_holiday = 0.
    Holiday rows: valid rows with school_holiday = 1 inside the episode.
    Baseline rows: valid rows with school_holiday = 0 in the 28 days before the episode starts
    (clipped to the first history date).
    Each holiday row takes the baseline mean units sold of the same outlet, item and weekday;
    holiday rows with no baseline, or a baseline mean of 0, are dropped and counted.
    ratio = sum of units sold on used holiday rows / sum of their matched baseline means."""
    cut = pd.Timestamp(cut)
    d = history.copy()
    d["date"] = pd.to_datetime(d["date"])
    if d["date"].max() > cut:
        raise ValueError("History contains dates after the cut.")
    ok = d["eligible"].eq(True) & (d["promo"] == 0) & (d["public_holiday"] == 0)
    first = d["date"].min()
    cell = ["outlet_id", "item_id", "weekday"]
    rows = []
    for start, end in holiday_episodes(d, cut):
        b0 = max(start - pd.Timedelta(days=BASELINE_DAYS), first)
        b1 = start - pd.Timedelta(days=1)
        hol = d[ok & (d["school_holiday"] == 1) & d["date"].between(start, end)]
        base = d[ok & (d["school_holiday"] == 0) & d["date"].between(b0, b1)]
        if len(hol) == 0:
            continue
        if len(base) == 0:
            h = hol.assign(base_mean=np.nan)
        else:
            bm = base.groupby(cell).agg(base_mean=("units_sold", "mean")).reset_index()
            h = hol.merge(bm, on=cell, how="left")
        h["used"] = h["base_mean"] > 0
        groups = [(t, g) for t, g in h.groupby("location_type")] + [("all", h)]
        for t, g in groups:
            u = g[g["used"]]
            base_t = base if t == "all" else base[base["location_type"] == t]
            rows.append({
                "episode_start": start, "episode_end": end, "location_type": t,
                "baseline_from": b0, "baseline_to": b1, "baseline_rows": len(base_t),
                "holiday_rows": len(g), "used_rows": len(u), "dropped_rows": len(g) - len(u),
                "weekdays_matched": ",".join(DAY_NAMES[int(w)] for w in sorted(u["weekday"].unique())),
                "ratio": (u["units_sold"].sum() / u["base_mean"].sum()) if len(u) else np.nan,
            })
    return pd.DataFrame(rows)


def holiday_factors(history, cut):
    """Median episode ratio per location type, and for 'all' (shared diagnostic only).

    Returns (factors, table): factors is a dict, table is the per-episode table."""
    table = holiday_ratios(history, cut)
    if table.empty:
        raise ValueError("No completed school-holiday episode before the cut.")
    good = table.dropna(subset=["ratio"])
    factors = good.groupby("location_type")["ratio"].median().to_dict()
    for t in list(history["location_type"].unique()) + ["all"]:
        if t not in factors or not factors[t] > 0:
            raise ValueError("No usable holiday ratio for location type: " + str(t))
    return factors, table


def predict_m2(history, calendar, window, factors=None, shared=False, n_latest=LATEST_N):
    """M2 = M1b forecast, multiplied by a school-holiday factor on rows where
    school_holiday = 1, promo = 0 and public_holiday = 0.

    factors=None learns the factor per location type from completed pre-cut episodes (the real M2).
    shared=True uses the pooled 'all' factor for every type (diagnostic reference only).
    factors as a dict {location_type: value} or a number forces the factor (tests and sensitivity
    only). Returns (predictions, info)."""
    base, info = predict_m1(history, calendar, window, n_latest=n_latest, skip_school_holiday=True)
    learned, table = holiday_factors(history, window["cut"])

    keys = ["date", "outlet_id", "item_id"]
    out = base.merge(calendar[keys + ["school_holiday", "public_holiday"]], on=keys, how="left")
    if len(out) != len(base) or out["school_holiday"].isna().any() or out["public_holiday"].isna().any():
        raise ValueError("Holiday flags did not line up with the forecast rows.")

    types = sorted(out["location_type"].unique())
    if factors is None:
        fmap = {t: (learned["all"] if shared else learned[t]) for t in types}
    elif isinstance(factors, dict):
        fmap = {t: float(factors[t]) for t in types}
    else:
        fmap = {t: float(factors) for t in types}

    allowed = (out["school_holiday"] == 1) & (out["promo"] == 0) & (out["public_holiday"] == 0)
    out["forecast_m1b"] = out["forecast"]
    out["holiday_factor_applied"] = np.where(allowed, out["location_type"].map(fmap), 1.0)
    out["forecast"] = out["forecast_m1b"] * out["holiday_factor_applied"]
    out["trays"] = tray_rule(out["forecast"])

    info = dict(info)
    info.update({"holiday_factors_learned": learned, "holiday_factors_used": fmap,
                 "holiday_episodes": table, "holiday_rows_adjusted": int(allowed.sum()),
                 "shared_diagnostic": bool(shared)})
    return out, info
