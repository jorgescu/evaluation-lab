from dataclasses import replace
from pathlib import Path
import numpy as np
import pytest
from sklearn import metrics as sk
from eval_lab.calibrate import fit_calibrator
from eval_lab.contracts import FEATURES, Scenario, canonical
from eval_lab.datasets.synthetic import generate
from eval_lab.leakage import LeakageError, check_fit, check_inputs, inspect_split
from eval_lab.metrics import Scorer, decision, summarize
from eval_lab.split import partitions
from eval_lab.train import fit_models, matrix


@pytest.fixture(scope="module")
def scenario():
    return Scenario.load(Path("configs/leakage-demo.yaml"))


@pytest.fixture(scope="module")
def panel(scenario):
    return generate(scenario)


@pytest.fixture(scope="module")
def splits(panel, scenario):
    return {s.name: s for s in partitions(panel, scenario)}


def test_reproducible_panel(scenario, panel):
    other = generate(scenario)
    assert other.digest == panel.digest and np.array_equal(
        panel.X, other.X, equal_nan=True
    )
    assert generate(replace(scenario, seed=2401)).digest != panel.digest
    assert len(panel) == 4800 and np.all(panel.label_day - panel.day == 7)
    assert len(np.unique(panel.unit)) == 120 and np.isnan(panel.X[:, 1]).any()


def test_shared_audit_exact_membership(panel, splits):
    audit = splits["temporal"].audit
    for s in splits.values():
        assert np.array_equal(s.audit, audit)
        assert np.array_equal(
            np.sort(np.concatenate(list(s.roles().values()))), np.arange(len(panel))
        )
        assert np.min(panel.day[audit]) >= max(panel.label_day[s.test])
    g = splits["group"]
    for a, b in [(g.train, g.calibration), (g.train, g.test), (g.calibration, g.test)]:
        assert set(panel.unit[a]).isdisjoint(panel.unit[b])
    t = splits["temporal"]
    for a, b in [(t.train, t.calibration), (t.calibration, t.test), (t.test, t.audit)]:
        assert max(panel.label_day[a]) <= min(panel.day[b])
    assert inspect_split(panel, splits["random"])["train_after_test_start"] > 0


def test_future_feature_and_unknown_availability(panel):
    for features in [(*FEATURES, "event_receipt"), ("unregistered",)]:
        with pytest.raises(LeakageError):
            check_inputs(panel, features)
    availability = panel.available_day.copy()
    availability["duty"] = availability["duty"].astype(float)
    availability["duty"][3] = np.nan
    with pytest.raises(LeakageError):
        check_inputs(replace(panel, available_day=availability), FEATURES)
    assert matrix(panel, np.arange(10)).shape == (10, len(FEATURES) + 1)


def test_overlap_mislabeled_protocol_and_horizon(panel, splits):
    s = splits["temporal"]
    with pytest.raises(LeakageError, match="Rows overlap"):
        inspect_split(panel, replace(s, test=np.r_[s.test, s.train[0]]))
    with pytest.raises(LeakageError, match="entity overlap"):
        inspect_split(panel, replace(splits["random"], name="group"))
    with pytest.raises(LeakageError, match="chronological"):
        inspect_split(panel, replace(splits["random"], name="temporal"))
    times = panel.label_day.copy()
    times[s.train[-1]] += 1
    with pytest.raises(LeakageError, match="horizon"):
        inspect_split(replace(panel, label_day=times), s)
    with pytest.raises(LeakageError, match="Invalid train"):
        inspect_split(panel, replace(s, train=np.r_[s.train, s.train[0]]))
    t = panel.day.copy()
    t[120] = t[0]
    with pytest.raises(LeakageError, match="Duplicate entity/date"):
        check_inputs(replace(panel, day=t), FEATURES)


def test_actual_training_transform_and_calibration_scope(panel, splits):
    s = splits["temporal"]
    _, m = fit_models(panel, s, 3)
    x = matrix(panel, s.train)[:, 1:5]
    tr = m.named_steps["features"].named_transformers_["numeric"]
    np.testing.assert_allclose(
        tr.named_steps["impute"].statistics_, np.nanmedian(x, axis=0)
    )
    imputed = np.where(np.isnan(x), np.nanmedian(x, axis=0), x)
    np.testing.assert_allclose(
        tr.named_steps["scale"].mean_, imputed.mean(axis=0), atol=1e-12
    )
    full = matrix(panel, np.arange(len(panel)))
    bad = tr.fit(full[:, 1:5])
    assert not np.allclose(bad.named_steps["scale"].mean_, imputed.mean(axis=0))
    with pytest.raises(LeakageError):
        check_fit(full[:, 0].astype(int), s.train, "preprocessing")
    with pytest.raises(LeakageError):
        fit_calibrator(
            np.ones(len(s.test)) * 0.3, panel.y[s.test], s.test, s.calibration
        )


def test_no_test_labels_in_fitting(panel, splits):
    s = splits["temporal"]
    perm = panel.y.copy()
    perm[s.test] = 1 - perm[s.test]
    perm[s.audit] = 1 - perm[s.audit]
    x = panel.X.copy()
    x[:, -1] = perm
    alternate = replace(panel, y=perm, X=x)
    calibrated = []
    for p in (panel, alternate):
        _, m = fit_models(p, s, 1)
        pr = m.predict_proba(matrix(p, s.calibration))[:, 1]
        cal = fit_calibrator(pr, p.y[s.calibration], s.calibration, s.calibration)
        calibrated.append(cal.predict(m.predict_proba(matrix(p, s.audit))[:, 1]))
    np.testing.assert_equal(calibrated[0], calibrated[1])


def test_closed_form_metrics_and_boundary_ties():
    y = np.array([0, 1, 0, 1])
    p = np.array([0.1, 0.4, 0.4, 0.8])
    m = Scorer(y, p).scores(np.ones(4))
    assert m["roc_auc"] == pytest.approx(0.875) and m[
        "average_precision"
    ] == pytest.approx((1 + 2 / 3) / 2)
    assert m["brier"] == pytest.approx((0.01 + 0.36 + 0.16 + 0.04) / 4)
    assert m["log_loss"] == pytest.approx(-np.mean(np.log([0.9, 0.4, 0.6, 0.8])))
    assert decision(y, p, 0.4) == {"tp": 2, "fp": 1, "fn": 0, "tn": 1, "cost": 1}
    assert decision(y, p, 1)["cost"] == 8 and decision(y, p, 0)["fp"] == 2


@pytest.mark.parametrize("seed", range(5))
def test_weighted_scores_match_sklearn_with_ties(seed):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, 43)
    p = rng.integers(1, 10, 43) / 10
    w = rng.integers(0, 5, 43)
    v = Scorer(y, p).scores(w)
    for k, f in [
        ("roc_auc", sk.roc_auc_score),
        ("average_precision", sk.average_precision_score),
        ("log_loss", sk.log_loss),
        ("brier", sk.brier_score_loss),
    ]:
        assert v[k] == pytest.approx(f(y, p, sample_weight=w))


@pytest.mark.parametrize("bad", [np.nan, -0.01, 1.01])
def test_invalid_threshold(bad):
    with pytest.raises(ValueError):
        decision(np.array([1]), np.array([0.6]), bad)


def test_configurable_cost_matrix():
    y = np.array([0, 1, 0, 1])
    p = np.array([0.1, 0.4, 0.4, 0.8])
    assert decision(y, p, 0.4, fp_cost=2, fn_cost=0.5) == {
        "tp": 2,
        "fp": 1,
        "fn": 0,
        "tn": 1,
        "cost": 2,
    }
    assert decision(y, p, 1, fp_cost=2, fn_cost=0.5)["cost"] == 1.0
    for bad in (0, -1, 101, float("nan"), True, "2"):
        with pytest.raises(ValueError):
            decision(y, p, 0.5, fp_cost=bad)
        with pytest.raises(ValueError):
            decision(y, p, 0.5, fn_cost=bad)
    drawn = summarize(y, p, np.arange(4), 7, 20, fp_cost=3, fn_cost=1)
    assert all(
        counts["cost"] == 3 * counts["fp"] + 1 * counts["fn"]
        for counts in drawn["curve"]
    )


def test_scenario_cost_keys(scenario, tmp_path):
    assert scenario.fp_cost == 1.0 and scenario.fn_cost == 4.0
    base = Path("configs/leakage-demo.yaml").read_text()
    f = tmp_path / "costs.yaml"
    f.write_text(base + "fp_cost: 2.5\nfn_cost: 7\n")
    loaded = Scenario.load(f)
    assert loaded.fp_cost == 2.5 and loaded.fn_cost == 7
    for bad in ("fp_cost: 0\n", "fp_cost: 0.01\n", "fn_cost: 101\n", "fp_cost: abc\n", "fp_cost: true\n"):
        f.write_text(base + bad)
        with pytest.raises(ValueError):
            Scenario.load(f)


@pytest.mark.parametrize("kind", [0, 1])
def test_single_class_and_empty_bins(kind):
    y = np.full(7, kind)
    p = np.full(7, 0.5)
    d = summarize(y, p, np.arange(7), 2, 30)
    assert (
        d["metrics"]["roc_auc"]["value"] is None
        and d["metrics"]["roc_auc"]["ci"] is None
    )
    assert d["metrics"]["average_precision"]["value"] == (1.0 if kind else None)
    assert len(d["warnings"]) and all(
        b["observed"] is None for b in d["bins"] if b["n"] == 0
    )
    cal = fit_calibrator(p, y, np.arange(7), np.arange(7))
    np.testing.assert_equal(cal.predict(np.array([0.0, 0.5, 1.0])), [0.0, 0.5, 1.0])


def test_labels_and_predictions_fail_closed(panel, splits):
    y = panel.y.astype(float)
    y[55] = np.nan
    with pytest.raises(ValueError):
        check_inputs(replace(panel, y=y), FEATURES)
    with pytest.raises(ValueError):
        fit_models(replace(panel, y=np.ones(len(panel))), splits["temporal"], 1)
    for p in [np.array([np.nan]), np.array([1.2]), np.array([])]:
        with pytest.raises(ValueError):
            Scorer(np.array([0]), p)


def test_binning_boundaries_and_cluster_bootstrap():
    y = np.array([0, 0, 1, 1])
    p = np.array([0, 0.125, 0.875, 1])
    u = np.array([0, 0, 1, 1])
    d = summarize(y, p, u, 14, 100)
    assert [b["n"] for b in d["bins"]] == [1, 1, 0, 0, 0, 0, 0, 2]
    assert 20 < d["metrics"]["roc_auc"]["valid_draws"] < 80
    assert d["metrics"]["roc_auc"]["ci"] is None
    assert canonical(d) == canonical(summarize(y, p, u, 14, 100))


def test_config_errors(scenario, tmp_path):
    base = Path("configs/leakage-demo.yaml").read_text()
    f = tmp_path / "bad.yaml"
    for s in [
        base + "seed: 99\n",
        base.replace("schema: 1", "schema: 2"),
        base.replace("seed: 1401", "seed: true"),
        base + "extra: 1\n",
    ]:
        f.write_text(s)
        with pytest.raises(ValueError):
            Scenario.load(f)
