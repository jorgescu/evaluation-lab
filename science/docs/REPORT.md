# Release evidence · 5 December 2026

36 first runs and 36 fresh-process repeats. All saved deterministic payloads agreed. Of the 36 hypotheses tested under specific conditions, 25 met their criterion. Neither the rate nor the benchmark controls are model rankings. The code that produced the archive is [f4b4b58](https://github.com/jorgescu/evaluation-lab/commit/f4b4b58c370a5260441f6a1953ccf4536658f1c0). The bundle contains the hash of each executed source file.

## Recorded findings

Three seeds per configuration. Means below include every seed.

| Study | Conditions | Observation |
|---|---|---|
| Decoder | Blocks of 4, 4096 outputs | Mean acceptance 69.37%. Mean 1496.33 logical batches. Mean 21.98 ms versus 21.70 ms for direct sampling. No wall-time speedup established. |
| Attention | N = 96 and 192 | Same-kernel error at most 2.78e-16 across all six runs. RMSE against softmax 0.1101 and 0.0923. Kernel state 576 bytes. Materialized score matrix 73,728 and 294,912 bytes. |
| Modular addition | Decay 0.1 and 0 | Training accuracy 1.0, held-out accuracy 0 at update 600 in all six. No delayed generalization event. |
| Patching | Decay 0.01 | Mean selected margin gain 2.608 logits against 0.154 control. Mean corrupted accuracy 16.41%, patched 21.88%, full restoration 99.48%. One neuron restores only a fraction of the signal. |
| Heat | Ridge 0.001 | Within RMSE 0.00103, shifted 0.18862. Shifted relative L2 11.18. Shifted classical RMSE 0.000169. Higher ridge 0.1 trades worse within RMSE for lower shifted error. |
| Placement | 100 and 500 moves | Strict improvement over greedy and random in only one of six runs, seed 19 at 500 moves. Length fell from 37 to 35. Every saved layout was legal. |

Both workers together reported 6.228093 CPU seconds. Maximum observed per-worker RSS was 29,440 KiB. Registration to last verification took 8.422238 seconds on the captured host. This excludes developer time, the separate Harbor runner, rendering, test repetitions, package installs and host overhead. No paid services or API calls. Electricity and energy consumption unknown.

## Verification ledger

- Linux x86_64, AMD EPYC 9V45, CPython 3.12.16, NumPy 2.3.5. `python engine.py suite`, `python engine.py export recordings.zip` and `python build.py` completed. Input archive SHA-256 d9839ffaaa7e1a45cf17a8df74a0a0538eb2d170d582516b1a998bf3225ecec1. Strict decoder and portable heat CLI repeats passed.
- With private FML_ROOT, `python -m unittest discover -s tests -v` passed 22 tests. `python benchmarks.py preflight` exited 2 by design. Registry ingestion used 48 task configurations in seven domains. 43 multi-GPU, four high-memory single-GPU, one CPU. The latter requests 48 CPUs and 98,304 MiB. No official evaluation.
- `python alchemy.py fixture "$FML_ROOT"` executed the official Python scorer on permuted, damaged and absent controls. Verified 128 questions, 256 prompts, one malformed plus one absent response in the damaged fixture. No model or forecast.
- [Harbor CPU control](https://github.com/jorgescu/evaluation-lab/actions/runs/47497757224) ran Docker with Harbor 0.25.0. Real artifact transfer to separate offline verifiers. Oracle 1, uniform Nop 0. Exact checksums and phase timings in harbor-evidence.json.
- [Public suite](https://github.com/jorgescu/evaluation-lab/actions/runs/47499266957) passed browser checks and 21 Python tests. One private test intentionally skipped. Chrome 158.0.8127.88 exercised every view at 360 and 1366 px, the 48 task pages, downloads, tampering and local execution. An earlier workflow failed during empty Python test discovery before the test file was added.
- The LF source, public schema and actual Paper Lab Claim subschema were checked locally. Public builds and release hashes are versioned. See the [portfolio workflows](https://github.com/jorgescu/jorgescu.github.io/actions) for live deployment status.

## Capability matrix

| Status | Scope |
|---|---|
| Implemented and verified | Six CPU studies, scheduler, replay, graph, local UI, metadata, scorer fixtures, separate Harbor controls |
| Implemented but not executed | Local model transport with a real reviewed image |
| Partially implemented | Cross-lab interchange, research roles, literature coverage, hardware preflight |
| Blocked by environment | Docker and compatible local model absent from authoring host. Educational Docker verified on GitHub. |
| Blocked by resources | Official task budgets exceed the educational allocation. |
| Not implemented | Official launch, unrestricted hypothesis execution, autonomous researchers, independent scientific replication and energy metering |

Next scientific priorities are unordered-pair splits, calibration under repeated independent data draws, learned maps on unseen grid resolutions and equal-compute placement comparisons.

## Interface inspection and source release

[Desktop capture](images/research-1330.webp) · [Mobile capture](images/research-390.webp). Both images show the actual standalone HTML and the recorded first shifted heat field. The initial local Chrome wrapper lacked its binary. An offline-cached Chromium 158.0.8127.0 subsequently ran the full browser suite locally. Separate axe-core 4.14.1 checks exercised the three instruments and the controls page at 320, 390, 820 and 1440 px. A keyboard focus defect on horizontally scrollable tables was fixed and all 16 checks passed for the selected WCAG tags. Automated checks have incomplete contrast coverage and do not replace manual assistive-technology testing.

The new modules and baseline compatibility changes were merged in [Evaluation Lab PR 8](https://github.com/jorgescu/evaluation-lab/pull/8). The public portfolio integration is tracked by [portfolio PR 3](https://github.com/jorgescu/jorgescu.github.io/pull/3). The portfolio preserves the essay and its original placement and installs only four pinned public files. The Python backend is never published there.
