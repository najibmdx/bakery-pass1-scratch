"""Step 8: choose trays by expected cost under a normal demand spread; split-cost scoring.
Version T1. Demand is treated as Normal(mu, sd); integer demand and the cut at zero
are ignored (zero cut is negligible when sd/mu is about 0.25)."""
import math
import numpy as np

VERSION = "T1"
_erf = np.vectorize(math.erf, otypes=[float])


def _pdf(z):
    return np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)


def _cdf(z):
    return 0.5 * (1.0 + _erf(z / math.sqrt(2.0)))


def known_demand_costs(demand, trays, price, cost):
    """Cost split when demand is assumed known: (shortage cost, leftover cost) per row."""
    q = 12.0 * np.asarray(trays, dtype=float)
    d = np.asarray(demand, dtype=float)
    short = (price - cost) * np.maximum(d - q, 0.0)
    left = cost * np.maximum(q - d, 0.0)
    return short, left


def expected_costs(q, mu, sd, price, cost):
    """Expected (shortage cost, leftover cost) for an order of q pieces, demand ~ Normal(mu, sd)."""
    z = (q - mu) / sd
    e_short = sd * (_pdf(z) - z * (1.0 - _cdf(z)))
    e_short = np.maximum(e_short, 0.0)
    e_left = np.maximum(e_short + (q - mu), 0.0)
    return (price - cost) * e_short, cost * e_left


def choose_trays(mu, sd, price, cost, t_max=30):
    """Tray count (1..t_max) with the lowest expected total cost. Ties go to fewer trays.
    Returns (trays, at_edge) where at_edge marks rows whose best choice is t_max."""
    mu = np.asarray(mu, dtype=float).reshape(-1, 1)
    if not np.all(np.isfinite(mu)) or np.any(mu < 0):
        raise ValueError("forecast must be finite and non-negative")
    sd = np.maximum(np.asarray(sd, dtype=float).reshape(-1, 1), 1e-6)
    price = np.asarray(price, dtype=float).reshape(-1, 1)
    cost = np.asarray(cost, dtype=float).reshape(-1, 1)
    t = np.arange(1, t_max + 1, dtype=float).reshape(1, -1)
    s, l = expected_costs(12.0 * t, mu, sd, price, cost)
    total = np.round(s + l, 9)
    trays = np.argmin(total, axis=1) + 1
    return trays.astype(int), trays == t_max
