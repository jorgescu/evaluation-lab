from __future__ import annotations
from typing import Any
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from .contracts import Array, COLUMNS, FEATURES, Panel, Split
from .leakage import check_fit, check_inputs, inspect_split


class FitScope(TransformerMixin, BaseEstimator):
    def fit(self, X: Array, y: Any = None) -> FitScope:
        self.fit_rows_ = X[:, 0].astype(int).copy()
        return self

    def transform(self, X: Array) -> Array:
        return X


def matrix(p: Panel, ids: Array) -> Array:
    # Only the row ledger and declared as-of features cross the fitting boundary.
    return p.X[np.ix_(ids, np.array([0, *[COLUMNS[f] for f in FEATURES]], dtype=int))]


def fit_models(p: Panel, s: Split, seed: int) -> tuple[Pipeline, Pipeline]:
    check_inputs(p, FEATURES)
    inspect_split(p, s)
    if len(np.unique(p.y[s.train])) != 2:
        raise ValueError("Training requires both target classes")
    numeric = Pipeline(
        [
            ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
        ]
    )
    transforms = ColumnTransformer(
        [
            ("numeric", numeric, [COLUMNS[f] for f in FEATURES[:-1]]),
            ("unit", OneHotEncoder(handle_unknown="ignore"), [COLUMNS["unit_code"]]),
        ],
        remainder="drop",
    )
    candidate = Pipeline(
        [
            ("fit_scope", FitScope()),
            ("features", transforms),
            (
                "model",
                LogisticRegression(
                    C=1.0, solver="lbfgs", max_iter=500, tol=1e-8, random_state=seed
                ),
            ),
        ]
    )
    # DummyClassifier ignores its input values; its observed training row IDs are audited.
    baseline = Pipeline(
        [
            ("fit_scope", FitScope()),
            ("constant", ColumnTransformer([("ignored_by_prior", "passthrough", [0])])),
            ("model", DummyClassifier(strategy="prior")),
        ]
    )
    for model in (candidate, baseline):
        model.fit(matrix(p, s.train), p.y[s.train])
        check_fit(
            model.named_steps["fit_scope"].fit_rows_,
            s.train,
            "preprocessing and estimator",
        )
    return baseline, candidate
