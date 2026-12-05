from itertools import combinations
from typing import Sequence
import numpy as np
from .contracts import Array, Panel, Split, Json, ids_hash


class LeakageError(ValueError):
    """The proposed experiment violates a declared information boundary."""


def check_inputs(p: Panel, features: Sequence[str]) -> None:
    if (
        len(p) == 0
        or not np.isin(p.y, [0, 1]).all()
        or not np.array_equal(p.X[:, 0], np.arange(len(p)))
    ):
        raise ValueError("Empty panel, invalid target or non-unique row identities")
    if len(set(zip(p.unit.tolist(), p.day.tolist()))) != len(p):
        raise LeakageError("Duplicate entity/date observations")
    if np.any(p.label_day <= p.day):
        raise ValueError("Outcome window must end after prediction")
    if not features or len(set(features)) != len(features):
        raise ValueError("Invalid feature contract")
    for f in features:
        if (
            f not in p.available_day
            or len(p.available_day[f]) != len(p)
            or not np.all(p.available_day[f] <= p.day)
        ):
            raise LeakageError(f"Unknown or future feature: {f}")


def check_fit(actual: Array, allowed: Array, stage: str) -> None:
    if len(actual) != len(allowed) or not np.array_equal(
        np.sort(actual), np.sort(allowed)
    ):
        raise LeakageError(f"Invalid {stage} fit scope")


def inspect_split(p: Panel, s: Split) -> Json:
    roles = s.roles()
    for name, ids in roles.items():
        if (
            ids.ndim != 1
            or not np.issubdtype(ids.dtype, np.integer)
            or not len(ids)
            or len(np.unique(ids)) != len(ids)
            or min(ids) < 0
            or max(ids) >= len(p)
        ):
            raise LeakageError(f"Invalid {name} row IDs")
    for a, b in combinations(roles, 2):
        if np.intersect1d(roles[a], roles[b]).size:
            raise LeakageError(f"Rows overlap: {a} and {b}")
    if sum(map(len, roles.values())) != len(p):
        raise LeakageError("Unassigned rows")
    dev = np.concatenate([s.train, s.calibration, s.test])
    if max(p.label_day[dev]) > min(p.day[s.audit]):
        raise LeakageError("Common audit clock crossed")
    for a, b in combinations(("train", "calibration", "test"), 2):
        if (
            s.name == "group"
            and np.intersect1d(p.unit[roles[a]], p.unit[roles[b]]).size
        ):
            raise LeakageError("Group-holdout entity overlap")
        if s.name == "temporal" and max(p.label_day[roles[a]]) > min(p.day[roles[b]]):
            raise LeakageError("Outcome horizon crosses chronological split")
    return {
        "roles": {
            k: {
                "n": len(ids),
                "positives": int(p.y[ids].sum()),
                "units": len(np.unique(p.unit[ids])),
                "first_day": int(min(p.day[ids])),
                "last_day": int(max(p.day[ids])),
                "last_label_day": int(max(p.label_day[ids])),
                "row_sha256": ids_hash(ids),
            }
            for k, ids in roles.items()
        },
        "seen_units_test": len(np.intersect1d(p.unit[s.train], p.unit[s.test])),
        "train_after_test_start": int(
            np.sum(p.label_day[s.train] > min(p.day[s.test]))
        ),
        "seen_units_audit": len(np.intersect1d(p.unit[s.train], p.unit[s.audit])),
    }
