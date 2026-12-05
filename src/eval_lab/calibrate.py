from dataclasses import dataclass
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from .contracts import Array
from .leakage import check_fit


@dataclass(frozen=True)
class Sigmoid:
    slope: float
    intercept: float
    status: str

    def predict(self, prob: Array) -> Array:
        if self.status.startswith("identity"):
            return np.array(prob, dtype=float, copy=True)
        return np.asarray(
            expit(self.slope * logit(np.clip(prob, 1e-12, 1 - 1e-12)) + self.intercept)
        )


def fit_calibrator(prob: Array, y: Array, observed: Array, allowed: Array) -> Sigmoid:
    check_fit(observed, allowed, "calibration")
    if (
        len(y) != len(observed)
        or len(prob) != len(y)
        or not len(y)
        or not np.isin(y, [0, 1]).all()
        or not np.isfinite(prob).all()
        or np.any((prob < 0) | (prob > 1))
    ):
        raise ValueError("Invalid calibration inputs")
    if len(np.unique(y)) < 2:
        return Sigmoid(1, 0, "identity: single calibration class")
    x = logit(np.clip(prob, 1e-12, 1 - 1e-12))

    def objective(ab: Array) -> tuple[float, Array]:
        a, b = ab
        z = a * x + b
        delta = expit(z) - y
        # A small fixed shrinkage toward the identity regularizes separation.
        loss = np.mean(np.logaddexp(0, z) - y * z) + 0.0005 * ((a - 1) ** 2 + b * b)
        return float(loss), np.array(
            [np.mean(delta * x) + 0.001 * (a - 1), np.mean(delta) + 0.001 * b]
        )

    result = minimize(
        objective,
        [1.0, 0.0],
        jac=True,
        method="L-BFGS-B",
        bounds=[(0.0, None), (None, None)],
        options={"ftol": 1e-13, "gtol": 1e-9},
    )
    if not result.success:
        raise RuntimeError("Held-out sigmoid optimization failed")
    return Sigmoid(float(result.x[0]), float(result.x[1]), "fitted")
