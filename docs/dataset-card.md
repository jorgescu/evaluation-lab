# Dataset card · leakage-demo

Synthetic weekly telemetry of 120 fictional machines over 40 weeks. Seed 1401. The 4800 rows contain 979 positive next-week events and 396 missing temperature readings. The complete generated panel has SHA-256 `1369601ab2ec3d4cfea8f0600c1d5b69267571760bc84fe942870d286f2963fc`.

The generator draws a persistent device effect, a seasonal cycle, noisy temperature and duty, and binary events with an explicit seven-day horizon. Starting in week 22 (zero-based), the temperature association changes sign, workload shifts and sensor missingness increases. Values are synthetic. Device identity is available at prediction. The event receipt is only available after the horizon closes and is excluded from all model inputs. There is no customer information. Private original synthetic fixture. No outbound license assigned.
