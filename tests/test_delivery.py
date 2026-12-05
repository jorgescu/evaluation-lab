import json
from hashlib import sha256
import numpy as np
import pytest
from eval_lab.contracts import Scenario, canonical
from eval_lab.report import write_run


def test_small_end_to_end_and_write_once(tmp_path):
    c = Scenario(1, "small-run", 34, 30, 24, 4, 13, -2.3, 20)
    first = write_run(tmp_path, c)
    before = {p.name: p.read_bytes() for p in first.iterdir()}
    assert first == write_run(tmp_path, c)
    assert before == {p.name: p.read_bytes() for p in first.iterdir()}
    m = json.loads(before["manifest.json"])
    r = json.loads(before["report.json"])
    pred = json.loads(before["predictions.json"])
    members = json.loads(before["membership.json"])
    for f, h in m["files"].items():
        assert sha256(before[f]).hexdigest() == h
    assert sha256(canonical(pred)).hexdigest() == r["predictions_sha256"]
    assert sha256(canonical(members)).hexdigest() == r["membership_sha256"]
    audit = []
    for name, arm in r["arms"].items():
        split = arm["split"]["roles"]
        assert arm["fit"]["estimator_rows"] == split["train"]["row_sha256"]
        assert arm["fit"]["calibrator_rows"] == split["calibration"]["row_sha256"]
        audit.append(pred[name]["audit"]["row_id"])
        for role in ["test", "audit"]:
            rows = pred[name][role]
            for v in ["prior", "raw", "calibrated"]:
                ys = np.array(rows["y"])
                ps = np.array(rows[v])
                threshold = 0.2
                summary = arm["cohorts"][role][v]
                cm = summary["curve"][20]
                assert cm["fp"] == int(np.sum((ps >= threshold) & (ys == 0))) and cm[
                    "fn"
                ] == int(np.sum((ps < threshold) & (ys == 1)))
                assert summary["metrics"]["brier"]["value"] == pytest.approx(
                    np.mean((ps - ys) ** 2)
                )
                assert sum(b["n"] for b in summary["bins"]) == len(ys)
    assert audit[0] == audit[1] == audit[2]
    (first / "model-card.md").write_text("Edited after release")
    with pytest.raises(OSError):
        write_run(tmp_path, c)
    assert (first / "model-card.md").read_text() == "Edited after release"
