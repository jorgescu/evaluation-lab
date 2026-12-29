import importlib.util
import json
from hashlib import sha256
from pathlib import Path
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


def test_cost_matrix_end_to_end(tmp_path):
    c = Scenario(1, "cost-run", 35, 20, 21, 7, 10, -3.0, 20, fp_cost=2.0, fn_cost=6.0)
    target = write_run(tmp_path, c)
    report = json.loads((target / "report.json").read_bytes())
    assert report["design"]["fp_cost"] == 2.0 and report["design"]["fn_cost"] == 6.0
    assert "FP=2 and FN=6" in (target / "model-card.md").read_text()
    checked = 0
    for arm in report["arms"].values():
        for cohort in arm["cohorts"].values():
            for entry in cohort.values():
                for counts in entry["curve"]:
                    assert counts["cost"] == 2.0 * counts["fp"] + 6.0 * counts["fn"]
                    checked += 1
    assert checked == 3 * 2 * 3 * 101
    spec = importlib.util.spec_from_file_location(
        "verify_experiment", Path(__file__).resolve().parents[1] / "scripts" / "verify_experiment.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.verify(target)["scenario"] == "cost-run"
