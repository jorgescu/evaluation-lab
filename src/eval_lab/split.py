from __future__ import annotations
import numpy as np
from sklearn.model_selection import train_test_split
from .contracts import Array, Panel, Scenario, Split


def partitions(p: Panel, c: Scenario) -> list[Split]:
    n_dev = c.weeks - c.audit_weeks
    dev = np.flatnonzero(p.day < 7 * n_dev)
    audit = np.flatnonzero(p.day >= 7 * n_dev)

    def row_split(ids: Array, frac: float, seed: int) -> tuple[Array, Array]:
        # Randomize independently of outcomes. Every protocol keeps the complete audit block intact.
        a, b = train_test_split(ids, test_size=frac, shuffle=True, random_state=seed)
        return np.sort(a), np.sort(b)

    train, other = row_split(dev, 0.4, c.seed)
    cal, test = row_split(other, 0.5, c.seed + 1)
    random = Split("random", train, cal, test, audit)
    group_train, group_other = row_split(np.unique(p.unit), 0.4, c.seed)
    group_cal, group_test = row_split(group_other, 0.5, c.seed + 1)

    def rows_for(groups: Array) -> Array:
        return dev[np.isin(p.unit[dev], groups)]

    group = Split(
        "group", rows_for(group_train), rows_for(group_cal), rows_for(group_test), audit
    )
    first, second = int(0.6 * n_dev), int(0.8 * n_dev)
    week = p.day[dev] // 7
    temporal = Split(
        "temporal",
        dev[week < first],
        dev[(week >= first) & (week < second)],
        dev[week >= second],
        audit,
    )
    return [random, temporal, group]
