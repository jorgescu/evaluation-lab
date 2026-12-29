"""Binary scores with ties, a fixed-bin reliability table and a device bootstrap."""

from __future__ import annotations
import numpy as np
from .contracts import Array, Json

NAMES = ("brier", "log_loss", "roc_auc", "average_precision")
BINS = 8


def validate(y: Array, p: Array) -> None:
    if (
        y.ndim != 1
        or y.shape != p.shape
        or not len(y)
        or not np.isin(y, [0, 1]).all()
        or not np.isfinite(p).all()
        or ((p < 0) | (p > 1)).any()
    ):
        raise ValueError("Expected finite probabilities and observed binary labels")


class Scorer:
    """Precompute sorted score buckets so every bootstrap draw uses identical tie rules."""

    def __init__(self, y: Array, p: Array) -> None:
        validate(y, p)
        self.y = y
        self.p = p
        order = np.argsort(-p, kind="stable")
        self.order = order
        self.starts = np.r_[0, np.flatnonzero(np.diff(p[order])) + 1]
        q = np.clip(p, 1e-15, 1 - 1e-15)
        self.loss = -(y * np.log(q) + (1 - y) * np.log1p(-q))
        self.square = (p - y) ** 2

    def scores(self, w: Array) -> dict[str, float | None]:
        sy = self.y[self.order]
        sw = w[self.order]
        pos = np.add.reduceat(sw * sy, self.starts)
        neg = np.add.reduceat(sw * (1 - sy), self.starts)
        tp, fp = np.cumsum(pos), np.cumsum(neg)
        P, N = tp[-1], fp[-1]
        precision = np.divide(tp, tp + fp, out=np.zeros(len(tp)), where=tp + fp > 0)
        ap = float(np.dot(precision, pos) / P) if P else None
        auc = float(np.sum(pos * (N - fp + 0.5 * neg)) / (P * N)) if P and N else None
        return {
            "brier": float(np.average(self.square, weights=w)),
            "log_loss": float(np.average(self.loss, weights=w)),
            "roc_auc": auc,
            "average_precision": ap,
        }


def decision(
    y: Array, p: Array, t: float, fp_cost: float = 1.0, fn_cost: float = 4.0
) -> dict[str, int | float]:
    validate(y, p)
    if not np.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("Threshold outside [0,1]")
    if any(
        type(cost) not in (int, float) or not 0.1 <= cost <= 100
        for cost in (fp_cost, fn_cost)
    ):
        raise ValueError("Costs must be finite numbers in [0.1, 100]")
    hit = p >= t
    tp = int(np.sum(hit & (y == 1)))
    fp = int(np.sum(hit & (y == 0)))
    fn = int(y.sum()) - tp
    tn = len(y) - tp - fp - fn
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "cost": fp_cost * fp + fn_cost * fn,
    }


def interval(values: list[float], n: int) -> list[float] | None:
    if len(values) < max(20, int(np.ceil(0.8 * n))):
        return None
    return [float(v) for v in np.quantile(values, [0.025, 0.975])]


def summarize(
    y: Array,
    p: Array,
    units: Array,
    seed: int,
    reps: int,
    fp_cost: float = 1.0,
    fn_cost: float = 4.0,
) -> Json:
    scorer = Scorer(y, p)
    if units.shape != y.shape or reps < 20:
        raise ValueError("Invalid bootstrap design")
    ids, inverse = np.unique(units, return_inverse=True)
    observed = scorer.scores(np.ones(len(y)))
    bucket = np.minimum((p * BINS).astype(int), BINS - 1)
    bins: list[Json] = []
    for i in range(BINS):
        mask = bucket == i
        bins.append(
            {
                "lower": i / BINS,
                "upper": (i + 1) / BINS,
                "n": int(mask.sum()),
                "positive": int(y[mask].sum()),
                "predicted": float(p[mask].mean()) if mask.any() else None,
                "observed": float(y[mask].mean()) if mask.any() else None,
            }
        )
    samples: dict[str, list[float]] = {n: [] for n in NAMES}
    bin_reps: list[list[float]] = [[] for _ in bins]
    rng = np.random.default_rng(seed)
    for _ in range(reps):
        counts = np.bincount(
            rng.integers(0, len(ids), size=len(ids)), minlength=len(ids)
        )
        weight = counts[inverse]
        m = scorer.scores(weight)
        for k, v in m.items():
            if v is not None:
                samples[k].append(v)
        denom = np.bincount(bucket, weights=weight, minlength=BINS)
        num = np.bincount(bucket, weights=weight * y, minlength=BINS)
        for j in np.flatnonzero(denom):
            bin_reps[j].append(float(num[j] / denom[j]))
    for j, b in enumerate(bins):
        b["ci"] = interval(bin_reps[j], reps)
        b["valid_draws"] = len(bin_reps[j])
    cautions = []
    if len(np.unique(y)) < 2:
        cautions.append("Single-class evaluation. ROC-AUC is undefined.")
    if min(len(np.unique(units[y == 1])), len(np.unique(units[y == 0]))) < 5:
        cautions.append(
            "Fewer than five devices contribute one class. Interpret intervals cautiously."
        )
    return {
        "metrics": {
            k: {
                "value": v,
                "ci": interval(samples[k], reps),
                "valid_draws": len(samples[k]),
            }
            for k, v in observed.items()
        },
        "bins": bins,
        "curve": [
            decision(y, p, k / 100, fp_cost, fn_cost) for k in range(101)
        ],
        "warnings": cautions,
        "positives": int(y.sum()),
        "n": len(y),
        "devices": len(ids),
    }
