from __future__ import annotations
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from platform import python_version
import shutil
import tempfile
import numpy as np
from threadpoolctl import threadpool_limits
from .calibrate import fit_calibrator
from .contracts import (
    FEATURES,
    Json,
    Panel,
    Scenario,
    Split,
    canonical,
    fingerprint,
    ids_hash,
)
from .datasets.synthetic import generate
from .leakage import check_inputs, inspect_split
from .metrics import summarize
from .split import partitions
from .train import fit_models, matrix

VARIANTS = ("prior", "raw", "calibrated")


def run_arm(p: Panel, s: Split, c: Scenario) -> tuple[Json, Json]:
    audit = inspect_split(p, s)
    prior, model = fit_models(p, s, c.seed)
    q = model.predict_proba(matrix(p, s.calibration))[:, 1]
    calibrator = fit_calibrator(
        q, p.y[s.calibration], p.X[s.calibration, 0].astype(int), s.calibration
    )
    cohort: Json = {}
    predictions: Json = {}
    for role, ids in (("test", s.test), ("audit", s.audit)):
        raw = model.predict_proba(matrix(p, ids))[:, 1]
        scores = {
            "prior": prior.predict_proba(matrix(p, ids))[:, 1],
            "raw": raw,
            "calibrated": calibrator.predict(raw),
        }
        cohort[role] = {
            k: summarize(
                p.y[ids], v, p.unit[ids], c.seed + 41, c.bootstrap, c.fp_cost, c.fn_cost
            )
            for k, v in scores.items()
        }
        predictions[role] = {
            "row_id": ids.tolist(),
            "unit": p.unit[ids].tolist(),
            "day": p.day[ids].tolist(),
            "y": p.y[ids].tolist(),
            **{k: v.tolist() for k, v in scores.items()},
        }
    numeric = model.named_steps["features"].named_transformers_["numeric"]
    fit = {
        "estimator_rows": ids_hash(model.named_steps["fit_scope"].fit_rows_),
        "prevalence_rows": ids_hash(prior.named_steps["fit_scope"].fit_rows_),
        "calibrator_rows": ids_hash(s.calibration),
        "imputer_medians": numeric.named_steps["impute"].statistics_.tolist(),
        "scaler_means": numeric.named_steps["scale"].mean_.tolist(),
        "solver_iterations": int(model.named_steps["model"].n_iter_[0]),
        "sigmoid": asdict(calibrator),
    }
    return {"split": audit, "fit": fit, "cohorts": cohort}, predictions


def run(c: Scenario) -> tuple[Json, Json, Json]:
    p = generate(c)
    check_inputs(p, FEATURES)
    splits = partitions(p, c)
    arms: Json = {}
    preds: Json = {}
    members: Json = {}
    with threadpool_limits(limits=1):
        for s in splits:
            arms[s.name], preds[s.name] = run_arm(p, s, c)
            members[s.name] = {k: v.tolist() for k, v in s.roles().items()}
    report: Json = {
        "schema": 1,
        "scenario": c.export(),
        "synthetic": True,
        "target": "Service event in the next 7 days",
        "dataset": {
            "sha256": p.digest,
            "rows": len(p),
            "units": c.units,
            "positives": int(p.y.sum()),
            "missing_temperature": int(np.isnan(p.X[:, 1]).sum()),
            "features": list(FEATURES),
            "excluded_feature": "event_receipt",
            "license": "Private original synthetic fixture. No outbound license assigned.",
            "provenance": "Generator v1; fictional machine telemetry.",
        },
        "design": {
            "fp_cost": c.fp_cost,
            "fn_cost": c.fn_cost,
            "threshold": 0.20,
            "interval": "95% device-cluster percentile bootstrap, conditional on fitted model and calendar window",
            "bootstrap_seed": c.seed + 41,
            "probability_bins": 8,
            "threshold_grid": 101,
            "label_horizon_days": 7,
        },
        "arms": arms,
        "predictions_sha256": fingerprint(preds),
        "membership_sha256": fingerprint(members),
    }
    return report, preds, members


def cards(r: Json) -> dict[str, str]:
    c = r["scenario"]
    d = r["dataset"]
    dataset = f"""# Dataset card · {c["name"]}

Synthetic weekly telemetry of {d["units"]} fictional machines over {c["weeks"]} weeks. Seed {c["seed"]}. The {d["rows"]} rows contain {d["positives"]} positive next-week events and {d["missing_temperature"]} missing temperature readings. The complete generated panel has SHA-256 `{d["sha256"]}`.

The generator draws a persistent device effect, a seasonal cycle, noisy temperature and duty, and binary events with an explicit seven-day horizon. Starting in week {c["shift_week"]} (zero-based), the temperature association changes sign, workload shifts and sensor missingness increases. Values are synthetic. Device identity is available at prediction. The event receipt is only available after the horizon closes and is excluded from all model inputs. There is no customer information. {d["license"]}
"""
    lines = [
        "# Model card · " + c["name"],
        "",
        "Forecast weekly binary service events in a generated environment. Compare a training-prevalence baseline and fixed logistic regression with median imputation, standardization and one-hot unit identity. New units receive the all-zero identity vector. A regularized monotone sigmoid is fitted on separate calibration rows. The predeclared operating point is 0.20 under costs FP={:g} and FN={:g}. The slider and cost inputs explore other operating points after evaluation.".format(
            c["fp_cost"], c["fn_cost"]
        ),
        "",
        "| Protocol | Internal positives / n | Raw AP | Calibrated Brier | Forward audit Brier |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for k, a in r["arms"].items():
        t = a["cohorts"]["test"]
        au = a["cohorts"]["audit"]
        fmt = lambda v: "Undefined" if v is None else f"{v:.4f}"
        lines.append(
            f"| {k} | {t['raw']['positives']} / {t['raw']['n']} | {fmt(t['raw']['metrics']['average_precision']['value'])} | {fmt(t['calibrated']['metrics']['brier']['value'])} | {fmt(au['calibrated']['metrics']['brier']['value'])} |"
        )
    lines += [
        "",
        "The internal test sets represent different target populations. The common forward audit uses the exact same rows for all protocols. Per-device intervals retain repeated observations within devices. They omit uncertainty from model refitting and time-series shocks. Real-world use requires a target, observation timestamps, costs, rights, and external validation from the intended domain.",
    ]
    return {
        "dataset-card.md": dataset.strip() + "\n",
        "model-card.md": "\n".join(lines) + "\n",
    }


def html(report: Json) -> str:
    ui = files("eval_lab").joinpath("ui")
    return (
        ui.joinpath("index.html")
        .read_text()
        .replace("/*EVAL_STYLE*/", ui.joinpath("style.css").read_text())
        .replace("/*EVAL_APP*/", ui.joinpath("app.js").read_text())
        .replace("__EVAL_DATA__", canonical(report).decode().replace("<", "\\u003c"))
    )


def write_run(root: Path, c: Scenario) -> Path:
    report, preds, members = run(c)
    env = {
        pkg: version(pkg)
        for pkg in (
            "evaluation-lab",
            "numpy",
            "scipy",
            "scikit-learn",
            "PyYAML",
            "joblib",
            "threadpoolctl",
        )
    }
    ident = fingerprint(report)
    payload = {
        name: canonical(value) + b"\n"
        for name, value in (
            ("report.json", report),
            ("predictions.json", preds),
            ("membership.json", members),
        )
    }
    payload.update({k: v.encode() for k, v in cards(report).items()})
    payload["index.html"] = html(report).encode()
    manifest = {
        "schema": 1,
        "report_sha256": ident,
        "config": c.export(),
        "dataset": report["dataset"],
        "environment": {"python": python_version(), **env},
        "design": report["design"],
        "splits": {k: v["split"] for k, v in report["arms"].items()},
        "files": {k: sha256(v).hexdigest() for k, v in payload.items()},
    }
    payload["manifest.json"] = canonical(manifest) + b"\n"
    delivery = sha256(payload["manifest.json"]).hexdigest()
    root.mkdir(exist_ok=True, parents=True)
    target = root / (c.name + "-" + delivery[:16])
    stage = Path(tempfile.mkdtemp(dir=root, prefix=".building-"))
    try:
        for name, raw in payload.items():
            (stage / name).write_bytes(raw)
        try:
            stage.rename(target)
        except OSError:
            if (
                not target.is_dir()
                or set(x.name for x in target.iterdir()) != set(payload)
                or any((target / k).read_bytes() != v for k, v in payload.items())
            ):
                raise
        return target
    finally:
        if stage.exists():
            shutil.rmtree(stage)
