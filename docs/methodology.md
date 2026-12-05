# How the comparison works

Each row describes a device at the start of a week. A positive identifies a service event during the following seven days. The outcome becomes observable at the next boundary. Available predictors include temperature, duty, seasonal phase and device identity. A receipt that encodes the outcome deliberately carries a later availability date. The leakage checker rejects it and the estimator accepts only the as-of feature matrix.

| Split | Who or when is held out? | Question it answers |
| --- | --- | --- |
| Random rows | Random observations from weeks 0–33. Devices recur and training can include later weeks. | Can the model interpolate among observations from this mixture? |
| Chronological | Train weeks 0–19, calibrate 20–26, test 27–33. | How well do old observations forecast later service for these devices? |
| Disjoint devices | 72 train, 24 calibrate, 24 test. Each partition includes weeks 0–33. | Does a relationship transfer to unseen devices in the same calendar regime? |
| Shared audit | Weeks 34–39 for all 120 devices, reserved before the three development splits. | How do these fitted models perform on exactly the same future rows? |

The group model was trained on 72 of the 120 audit devices. The random-row and chronological models saw all 120 training identities. A known unit can legitimately recur if the operational population is a returning fleet. A future record in training makes a random split unsuitable for prospective evaluation. The chosen protocol also changes training exposure to the simulated regime switch. Their score gap alone cannot identify how much each mechanism contributed.

The baseline estimates prevalence from training labels. The candidate fits a median imputer, standard scaler, one-hot unit encoder and L2-regularized logistic regression on training rows. Unseen device IDs receive a zero vector in the categorical block. The held-out recalibrator fits an affine transform on the raw logit scale with a nonnegative slope and mild fixed shrinkage toward identity. It falls back to the original probabilities when the calibration sample contains one class. Inspect the fit ledger and split-specific row hashes in the JSON report.

ROC-AUC measures pairwise ranking, with half credit for ties. Average precision weights precision at score cutoffs by their increment in recall. Brier is mean squared probability error. Log loss penalizes confidently wrong predictions. The baseline uses one tied score throughout. Reliability bins span eighths of the unit interval. Each nonempty bin displays its empirical frequency, mean score and sample count.

A false alarm costs one unit and a missed event costs four. With calibrated probabilities, constant costs and unrestricted intervention capacity, the break-even rule is to alert at 1 / (1 + 4) = 0.20. The slider explores all 101 grid points. The report counts an alert when the score equals the threshold. On a shared cohort total costs can be compared directly. On different-sized cohorts use cost per 100 observations and retain the population caveat.

Bounds are 2.5th and 97.5th percentiles over 200 bootstrap samples of complete devices with replacement. Held-out labels and predictions stay paired within each device. An interval needs at least 20 usable draws and at least 80% of requested draws. Undefined values are exported as JSON null. Sample size and sparse bins matter even when the interval is narrow.

The core dependencies use their upstream distribution terms. Scikit-learn, joblib and threadpoolctl declare BSD-3-Clause, PyYAML declares MIT. NumPy and SciPy include BSD-style core terms and bundled-component notices in their distributions. The project wheel contains the lab's own Python and UI resources. No third-party wheel or training data is redistributed here.

[scikit-learn calibration](https://scikit-learn.org/stable/modules/calibration.html) · [Data leakage](https://scikit-learn.org/stable/common_pitfalls.html) · [Average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) · [Logistic regression in 1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html) · [One-hot encoding in 1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.OneHotEncoder.html)
