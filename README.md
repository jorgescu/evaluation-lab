# Evaluation Lab

A service planner wants to know which machines will need attention in the next seven days. A random split of weekly observations gives a raw ROC-AUC of 0.770. Keeping later weeks for evaluation gives 0.488. Those tests contain different rows. The lab lets you repeat the comparison on the same six future weeks, look inside the reliability bins and price the consequences of an alert.

## Reproduce the study

Use CPython 3.12.16 and uv 0.13.9 for the recorded environment. The first dependency installation needs a package index or a populated uv cache. After that the two studies run offline. The dashboard opens directly from disk.

```sh
uv sync --frozen
uv run --offline --frozen mypy src/eval_lab
uv run --offline --frozen pytest -q
uv run --offline --frozen eval-lab run configs/leakage-demo.yaml
uv run --offline --frozen eval-lab run configs/calibration.yaml
uv run --offline --frozen python scripts/verify_experiment.py runs/*
```

Open the printed experiment directory's `index.html`. Set **Evaluation cohort** to **Common forward audit** to hold observations fixed across both panels. Switch **Predictions** to **After calibration**. Move **Alert threshold** to see how many false alarms are exchanged for missed events. The default 0.20 threshold was fixed in advance. The JSON export contains the numbers used by both panels. Each completed directory is immutable. A repeat with identical bytes resolves to the same directory.

## Results

The primary run uses 4,800 synthetic observations from 120 devices, seed 1401. The input digest is `1369601ab2ec3d4cfea8f0600c1d5b69267571760bc84fe942870d286f2963fc`. Each audit cell below uses the same 720 rows and 130 events.

| Training and evaluation protocol | Internal test positives / rows | Internal raw ROC-AUC | Internal raw AP | Forward raw ROC-AUC | Forward Brier, raw → calibrated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random rows | 166 / 816 | 0.7701 | 0.4719 | 0.5791 | 0.1652 → 0.1586 |
| Chronological | 137 / 840 | 0.4876 | 0.1577 | 0.4890 | 0.2170 → 0.1497 |
| Disjoint devices | 155 / 816 | 0.6642 | 0.3686 | 0.5271 | 0.1677 → 0.1694 |

Lower Brier values indicate more accurate probabilities. Held-out recalibration helped the chronological model and slightly worsened the device-holdout result. A constant training-prevalence predictor is available beside both model variants. The second scenario changes the event intercept and seed (1402). It yields 311 events in 4,800 rows, letting users see how support and average precision change as positives become less common.

## Data and traceability

All observations come from the versioned generator in this repository. Historical churn source data, splits and predictions were unavailable for inspection. This independent study makes no claims about churn or industrial service records.

| Evidence | File or entry point |
| --- | --- |
| Frozen prediction task, splits, costs and inference limits | [Study protocol](docs/study-protocol.md), Git tag `protocol-v1` |
| Generator and scenario parameters | [Synthetic generator](src/eval_lab/datasets/synthetic.py), [primary config](configs/leakage-demo.yaml), [rare-event config](configs/calibration.yaml) |
| Role boundaries, feature availability, fit scopes | [Leakage checks](src/eval_lab/leakage.py), [training pipeline](src/eval_lab/train.py) |
| Membership, fit ledger and row-level probabilities | Generated `membership.json`, `report.json` and `predictions.json` |
| Run metadata, input digest and output file digests | Generated `manifest.json`, [v1 schema](docs/manifest.schema.json) |
| Interpretation and transfer to another problem | [Methodology](docs/methodology.md), [limitations](docs/limitations.md), [dataset card](docs/dataset-card.md), [model card](docs/model-card.md) |

Use the typed [scoring functions](src/eval_lab/metrics.py) on another model's held-out probabilities. Provide binary labels, finite probabilities and a cluster identifier per row. Group identifiers define what gets resampled together.

```python
import numpy as np
from eval_lab.metrics import decision, summarize

labels = np.array([0, 1, 0, 1])
prob = np.array([0.1, 0.7, 0.3, 0.8])
units = np.array([1, 1, 2, 2])
counts = decision(labels, prob, 0.2)
report = summarize(labels, prob, units, seed=41, reps=200)
```

Only generated data and original application code are included. The project and generated data have no assigned outbound license. Dependency terms are recorded in [methodology](docs/methodology.md).

## Verification

Grouped and temporal splits preserve the evaluation boundary. [Verification commands, release controls and evidence boundaries](docs/ci-and-supply-chain.md). Hosted CI status awaits a run on the intended repository.

[Reproduce the benchmark and inspect its raw output](benchmarks/README.md).


## Public snapshot provenance

This source snapshot is based on archived development revision `e7670b1d11688141ff809ac51c4a5312b515c0b5`. The archived revision and historical tags cited above may not be reachable from the new public repository. Historical test and benchmark figures describe the recorded environment; hosted CI must be checked independently. No outbound open-source license has been assigned.


## Inspectable Science

[Research Lab, ML Frontier Atlas and Discovery Engine](science/README.md) share six bounded CPU experiments, a navigable research graph and a replayable SQLite execution ledger. The modules run independently of the calibration study above.
