"""Synthetic weekly service-event panel. No external records or data downloads."""

import numpy as np
from scipy.special import expit
from ..contracts import FEATURES, Panel, Scenario, fingerprint


def generate(c: Scenario) -> Panel:
    rng = np.random.default_rng(c.seed)
    unit = np.tile(np.arange(c.units), c.weeks)
    week = np.repeat(np.arange(c.weeks), c.units)
    day = 7 * week
    seasonal = np.sin(2 * np.pi * week / 12)
    cosine = np.cos(2 * np.pi * week / 12)
    frailty = rng.normal(0, 1.55, c.units)
    sensor = rng.normal(0, 1, len(unit)) + 0.35 * seasonal
    duty = rng.normal(0, 1, len(unit)) + 0.3 * (week >= c.shift_week)
    post = week >= c.shift_week
    logit = (
        c.event_intercept
        + frailty[unit]
        + np.where(post, -1.35, 1.65) * sensor
        + 0.65 * duty
        + 0.35 * seasonal
        - 0.35 * post
    )
    y = rng.binomial(1, expit(logit)).astype(np.int64)
    missing = rng.random(len(unit)) < (0.05 + 0.07 * post)
    sensor[missing] = np.nan
    # The receipt is deliberately present for leakage tests. It arrives only at horizon close.
    X = np.column_stack([np.arange(len(unit)), sensor, duty, seasonal, cosine, unit, y])
    availability = {name: day.copy() for name in FEATURES}
    availability["event_receipt"] = day + 7
    # Hash the complete input panel, including missingness, timestamps, labels and feature clocks.
    rows = [
        [
            int(i),
            int(day[i]),
            int(unit[i]),
            *(None if np.isnan(v) else float(v).hex() for v in X[i, 1:]),
            int(y[i]),
        ]
        for i in range(len(unit))
    ]
    digest = fingerprint(
        {
            "generator": 1,
            "columns": list((*FEATURES, "event_receipt")),
            "rows": rows,
            "label_days": (day + 7).tolist(),
            "available_days": {k: v.tolist() for k, v in availability.items()},
        }
    )
    return Panel(X, y, unit, day, day + 7, availability, digest)
