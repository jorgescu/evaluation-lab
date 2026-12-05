"""Host-side scientific checks. Replay only the deterministic payload."""

import math
from design import digest, inputs, validate


def stable(result):
    m = {
        k: x
        for k, x in result["metrics"].items()
        if x["unit"] not in ("s", "symbols/s")
    }
    return digest([result["state"], m])


def evaluate(d, out):
    k, seed, v = validate(d, False)
    raw = out["metrics"]
    m = {key: x["value"] for key, x in raw.items()}
    if not all(
        math.isfinite(x) and raw[a]["conditions"] == d["id"] and raw[a]["n"] > 0
        for a, x in m.items()
    ):
        raise ValueError("Metric contract failed")
    s = out["state"]
    if k == "decode":
        test = "Mass reconstruction and empirical normalization"
        acc = [min(x, y) for x, y in zip(s["p"], s["q"])]
        valid = all(
            abs(a + (1 - sum(acc)) * z - p) < 1e-12
            for a, z, p in zip(acc, s["correction"], s["p"])
        )
        valid &= abs(sum(s["observed"]) - 1) < 1e-12 and m["target_batches"] <= 4096
        passed = m["max_error"] <= m["coverage_radius"]
    elif k == "attention":
        test = "Positive weights and exact buffer dimensions"
        valid = (
            m["kernel_state"] == 576
            and m["dense_scores"] == 8 * v * v
            and all(x > 0 for row in s["kernel"] for x in row)
        )
        passed = m["kernel_error"] < 1e-10
    elif k == "place":
        test = "Independent Manhattan cost and legality at each saved checkpoint"

        def legal(p, cost):
            coords = [divmod(i, 5) for i in p]
            length = sum(
                sum(abs(x - y) for x, y in zip(coords[i], coords[j]))
                for i, j in s["edges"]
            )
            return (
                len(p) == len(set(p)) == 12
                and min(p) >= 0
                and max(p) < 25
                and cost == length
            )

        valid = all(
            legal(cur, c) and legal(best, b) and b <= c
            for _, c, b, best, cur in s["curve"]
        )
        valid &= legal(s["greedy"], m["greedy"]) and legal(
            s["random"], m["random_best"]
        )
        valid &= m["wirelength"] == s["curve"][-1][2]
        passed = m["wirelength"] < min(m["greedy"], m["random_best"])
    elif k == "grok":
        test = "Disjoint ordered-pair split and held-out accuracy count"
        valid = (
            sorted(s["split"]) == list(range(169))
            and abs(m["held_accuracy"] * 85 - round(m["held_accuracy"] * 85)) < 1e-10
        )
        passed = bool(m["delayed_event"])
    elif k == "patch":
        test = "Full restoration control and training-based selection"
        valid = m["full_error"] < 1e-12 and s["selected"] == s["salience"].index(
            max(s["salience"])
        )
        valid &= len(set(map(tuple, inputs(k, seed, v)["x"]))) == 384
        passed = m["margin_gain"] > max(0, m["control_gain"])
    else:
        test = "Zero endpoints, unique coefficient triples and finite-difference reference RMSE < 0.01"
        valid = all(
            abs(a[0]) + abs(a[-1]) < 1e-12 for band in s.values() for a in band.values()
        )
        valid &= len(set(map(tuple, inputs(k, seed, v)["coeff"]))) == 256
        valid &= all(m[b + "_classical"] < 0.01 for b in s)
        passed = all(m[b + "_rmse"] < m[b + "_persistence"] for b in s)
    if not valid:
        raise ValueError(test)
    return dict(
        check=test,
        criterion_met=passed,
        finding="Supported locally"
        if passed
        else "Not observed within budget"
        if k == "grok"
        else "Counterexample under these conditions",
        replication="Independent replication pending",
        deterministic_hash=stable(out),
    )
