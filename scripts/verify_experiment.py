"""Recompute published scores, thresholds and reliability bins from the row ledger."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import math
import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)


def canonical_digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


def verify(root):
    def read(name):
        return json.loads((root / (name + ".json")).read_bytes())

    manifest, report, predictions, members = (
        read(n) for n in ("manifest", "report", "predictions", "membership")
    )
    assert canonical_digest(report) == manifest["report_sha256"]
    assert canonical_digest(predictions) == report["predictions_sha256"]
    assert canonical_digest(members) == report["membership_sha256"]
    for key, digest in manifest["files"].items():
        assert sha256((root / key).read_bytes()).hexdigest() == digest
    common = predictions["temporal"]["audit"]
    fp_cost = report["design"]["fp_cost"]
    fn_cost = report["design"]["fn_cost"]
    assert report["design"] == manifest["design"]
    assert fp_cost == manifest["config"].get("fp_cost", 1)
    assert fn_cost == manifest["config"].get("fn_cost", 4)
    metrics_checked = thresholds_checked = bins_checked = 0
    for name, arm in report["arms"].items():
        ledger = members[name]
        union = sorted(row for ids in ledger.values() for row in ids)
        assert union == list(range(report["dataset"]["rows"]))
        for role, ids in ledger.items():
            assert (
                canonical_digest(sorted(ids))
                == manifest["splits"][name]["roles"][role]["row_sha256"]
            )
        assert (
            arm["fit"]["estimator_rows"]
            == arm["fit"]["prevalence_rows"]
            == canonical_digest(sorted(ledger["train"]))
        )
        assert arm["fit"]["calibrator_rows"] == canonical_digest(
            sorted(ledger["calibration"])
        )
        assert all(
            predictions[name]["audit"][key] == common[key]
            for key in ("row_id", "day", "unit", "y")
        )
        for role, variants in arm["cohorts"].items():
            rows = predictions[name][role]
            assert rows["row_id"] == ledger[role]
            y = np.array(rows["y"])
            for variant, summary in variants.items():
                scores = np.array(rows[variant])
                positives = int(sum(y))
                expected = {
                    "average_precision": average_precision_score(y, scores)
                    if positives
                    else None,
                    "brier": brier_score_loss(y, scores),
                    "roc_auc": roc_auc_score(y, scores)
                    if 0 < positives < len(y)
                    else None,
                    "log_loss": log_loss(
                        y, np.clip(scores, 1e-15, 1 - 1e-15), labels=[0, 1]
                    ),
                }
                for metric, value in expected.items():
                    observed = summary["metrics"][metric]["value"]
                    assert (
                        observed is None
                        if value is None
                        else math.isclose(value, observed, abs_tol=1e-12)
                    )
                    metrics_checked += 1
                assert len(summary["curve"]) == 101
                for index, counts in enumerate(summary["curve"]):
                    hit = scores >= index / 100
                    tp, fp, fn, tn = (
                        int(mask.sum())
                        for mask in (
                            hit & (y == 1),
                            hit & (y == 0),
                            ~hit & (y == 1),
                            ~hit & (y == 0),
                        )
                    )
                    assert counts == dict(
                        tp=tp, fp=fp, fn=fn, tn=tn, cost=fp_cost * fp + fn_cost * fn
                    )
                    thresholds_checked += 1
                for index, bucket in enumerate(summary["bins"]):
                    mask = (scores >= bucket["lower"]) & (
                        (scores <= 1) if index == 7 else (scores < bucket["upper"])
                    )
                    assert (bucket["n"], bucket["positive"]) == (
                        int(mask.sum()),
                        int(y[mask].sum()),
                    )
                    if mask.any():
                        assert math.isclose(
                            bucket["predicted"], scores[mask].mean(), abs_tol=1e-12
                        )
                        assert math.isclose(
                            bucket["observed"], y[mask].mean(), abs_tol=1e-12
                        )
                    else:
                        assert (
                            bucket["predicted"] is None and bucket["observed"] is None
                        )
                    bins_checked += 1
    return {
        "scenario": report["scenario"]["name"],
        "metrics": metrics_checked,
        "thresholds": thresholds_checked,
        "bins": bins_checked,
        "identical_audit_rows": len(common["row_id"]),
        "output_hashes": len(manifest["files"]),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directories", type=Path, nargs="+")
    print(
        json.dumps(
            [verify(folder) for folder in cli.parse_args().directories], indent=2
        )
    )
