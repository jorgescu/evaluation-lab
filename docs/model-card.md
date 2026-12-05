# Model card · leakage-demo

Forecast weekly binary service events in a generated environment. Compare a training-prevalence baseline and fixed logistic regression with median imputation, standardization and one-hot unit identity. New units receive the all-zero identity vector. A regularized monotone sigmoid is fitted on separate calibration rows. The predeclared operating point is 0.20 under costs FP=1 and FN=4. The slider explores costs after evaluation.

| Protocol | Internal positives / n | Raw AP | Calibrated Brier | Forward audit Brier |
| --- | ---: | ---: | ---: | ---: |
| random | 166 / 816 | 0.4719 | 0.1358 | 0.1586 |
| temporal | 137 / 840 | 0.1577 | 0.1385 | 0.1497 |
| group | 155 / 816 | 0.3686 | 0.1432 | 0.1694 |

The internal test sets represent different target populations. The common forward audit uses the exact same rows for all protocols. Per-device intervals retain repeated observations within devices. They omit uncertainty from model refitting and time-series shocks. Real-world use requires a target, observation timestamps, costs, rights, and external validation from the intended domain.
