# Inspectable Science · verified release

5 December 2026. This record captures the observed release, not the current health of future deployments.

## Executive summary and access

| Instrument | Open | What is verified |
|---|---|---|
| Research Lab | [Public workspace](https://jorgescu.github.io/instruments/inspectable-science/#lab) | Six algorithm inspectors, parameter and seed comparisons, curves, negative observations and downloadable checked bundles |
| ML Frontier Atlas | [Public atlas](https://jorgescu.github.io/instruments/inspectable-science/#atlas) | 48 pinned tasks, seven domains, seven navigation levels, 372 nodes and 489 sourced or editorial edges |
| Discovery Engine | [Public ledger](https://jorgescu.github.io/instruments/inspectable-science/#engine) | Dependency pairs, lifecycle, tool invocation records, independent-process checks and provenance for each result |

The full release includes 36 original runs and 36 deterministic replays. Static presentation, browser calculations, local execution and official evaluation are separate capabilities. No official FantasticML task or model was evaluated. No paid API or GPU service was used.

## Architecture, repositories and changes

All three modules live in [evaluation-lab/science](https://github.com/jorgescu/evaluation-lab/tree/88a8e9197b6ecddbc7d31e495ea015cfa7e63c80/science). No repositories were created. Protocols, NumPy workers, SQLite, a separate verifier and static HTML share one versioned data model. The first public graph has 372 nodes, including original conceptual paths to six local methods. Pages publishes a digest-checked standalone and three SVG previews. The primary essay keeps its position.

| Change | Merged PR | Merge commit |
|---|---|---|
| Scientific code, adapters, evidence and research tools | [Evaluation Lab 8](https://github.com/jorgescu/evaluation-lab/pull/8) | 69c7c1e930961a0f01b1dc978d176e76c91833c2 |
| Keyboard-scrollable tables and real captures | [Evaluation Lab 9](https://github.com/jorgescu/evaluation-lab/pull/9) | 88a8e9197b6ecddbc7d31e495ea015cfa7e63c80 |
| Portfolio entries and checked standalone | [Portfolio 3](https://github.com/jorgescu/jorgescu.github.io/pull/3) | 133ee63c41652ec58333a316b6f513a96176f40b |
| Unambiguous Pages artifact names across retries | [Portfolio 4](https://github.com/jorgescu/jorgescu.github.io/pull/4) | 52a3c53af0e541e1622fb0562f424d853f48f3f7 |

Numerical sources at f4b4b58c370a5260441f6a1953ccf4536658f1c0. Frontend and documentation at 6e5bc505823e96d526b922d9874d2875ca73e9fd. Public index.html SHA-256 341c55eb76715a2d8f8d9f068c7ce7c1c8e1012f83d7388b3ea98a9e94137cb1.

## Experiments and real results

Each configuration used all of seeds 7, 19 and 43. There are two configurations per method. Twenty-five configured runs met their declared local criterion and eleven did not. This count has no interpretation as a cross-method accuracy or benchmark score.

| Study | Finding |
|---|---|
| Speculative decoding | For block size four, mean 1496.33 logical verification batches for 4096 symbols. Mean acceptance 69.37%. Mean elapsed 21.98 ms against 21.70 ms direct. No measured speedup established. |
| Linear attention | Max same-kernel error 2.78e-16 over six runs. State 576 bytes compared to score arrays of 73,728 or 294,912 bytes. Softmax output differs. |
| Modular addition | All six reached 100% train accuracy, 0% held-out accuracy at update 600. No delayed generalization event. |
| Activation patching | At decay 0.01, selected-neuron mean margin gain 2.608 logits against 0.154 for the training-selected minimum-salience control. Partial recovery only. |
| Heat operator | At ridge 0.001, mean learned RMSE went from 0.00103 to 0.18862 under frequency shift. Shifted classical RMSE 0.000169. The shifted relative error exposes the limits of beating persistence. |
| Macro placement | Only the 500-move run at seed 19 beat both greedy and random baselines. Its length fell from 37 to 35 pitches. Every saved layout passed the independent legality test. |

## External integrations and integrity

- FantasticML metadata are pinned at 485e72cdce3392c855c0b834500b49fdf680f3bb. The adapter verifies dataset.toml, README tables, 48 individual configurations, licence and notice files using Git blob hashes. Requirements yield 43 multi-GPU tasks, four high-memory single-GPU tasks and one CPU task requiring 48 CPUs and 96 GiB. Unknown hardware and unreviewed task-specific restrictions block authorization. Public descriptions and concept relationships are marked editorial.
- FanML-Alchemy's entire pinned loader and unmodified official scorer ran for three private fixture sets. The pipeline verified 128 questions in two orders, complete coverage for valid fixture replies, one invalid and one missing reply in the damaged set, and no score in the absent set. The public aggregates suppress any fixture forecast. No weights or real model benchmark were run.
- Harbor 0.25.0 ran an original correction-law task on Docker, on a standard public GitHub runner. The network-disabled verifier received only a JSON artifact. Real Oracle/Nop rewards were 1/0 with matching reward and trial records. [Pinned control log](https://github.com/jorgescu/evaluation-lab/actions/runs/47497757224). This checks infrastructure only.
- Private files, solutions, reference keys and prompts were excluded. No training or raw model output publication. Work acted as infrastructure developer, with no assertion of model independence or lack of contamination. The official execution gate denies launch. See [policy and commands](../science/docs/BENCHMARK-INTEGRITY.md).

## Verification and release

- Local Linux, CPython 3.12.16 and NumPy 2.3.5. All 22 Python tests passed with FML_ROOT, including pinned ingestion and scorer execution. Locally cached Chromium 158.0.8127.0 also ran browser tests for replay, configuration, local execution, downloads, bad archives, empty states and responsive navigation.
- [CI for the published implementation](https://github.com/jorgescu/evaluation-lab/actions/runs/47499266957) passed browser checks and 21 Python tests. The only omitted test requires the private source mount. The original parent project's checks and supply-chain workflow passed before merge.
- [Actual Pages deployment](https://github.com/jorgescu/jorgescu.github.io/actions/runs/47500260674) passed after the per-attempt filename fix. The first deploy reported a provider failure. Its retry exposed a name collision between artifacts of successive attempts. The fix preserves the destination and checks the exact uploaded name.
- [Anonymous production verification](https://github.com/jorgescu/jorgescu.github.io/actions/runs/47500087378) checked HTTP 200 and SHA-256 for the HTML and three SVGs, all three links on Home, Work, Labs and Releases, the essay and sibling instruments. Chromium 158.0.8127.88 rendered every instrument at 320, 390, 820 and 1440 px, then downloaded an experimental ZIP. Axe reported zero selected WCAG violations on those views. Some color-contrast checks were incomplete. This is not an accessibility certification.

## Resources and costs

The 72 measured workers together reported 6.228093 CPU seconds, with a highest per-worker RSS of 29,440 KiB. Registration to final verification took 8.422238 seconds in the recorded suite. The pinned Harbor CI job occupied a standard hosted runner for 114 wall seconds including setup and controls. These are different measurements and cannot be summed as CPU time. No paid service, larger runner, inference API or purchased compute was used. No estimate is supplied for total infrastructure energy, electricity, hardware depreciation or the whole engineering session.

## Interoperability, local execution and limitations

A real Paper Lab Claim projection validates against its published subschema. An exchange bundle carries the field samples, geometry, workload, dependency and resource records and concept path. Other consumers are linked and have documented boundaries. No evidence is silently inserted into another project's ledger. No external scheduler, infrastructure agent, CAD engine or Loptr instance was claimed to ingest this release.

```sh
git clone https://github.com/jorgescu/evaluation-lab.git
cd evaluation-lab/science
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python build.py
python engine.py suite
python local.py
```

Open <http://127.0.0.1:8543/> on Linux or WSL2. For the offline historical explorer open dist/index.html. To repeat a recorded result, download its ZIP and run python engine.py reproduce FILE.zip --portable. [Exact verification and comparison commands](../science/docs/REPRODUCIBILITY.md).

| Status | Boundary |
|---|---|
| Implemented and verified | All six CPU studies, replay, graph, queue, browser and command line, checked publication, FantasticML metadata, official Alchemy scorer on fixtures, Harbor separate verifier and original task |
| Implemented but not executed | Real reviewed local model with the optional no-tools inference transport |
| Partially implemented | Hardware qualification, research roles, breadth of literature, cross-project ingestion and provenance automation |
| Blocked by environment | Docker unavailable on the authoring host. Educational execution verified on the public runner. No suitable local model available. |
| Blocked by resources | Official FantasticML tasks exceed the current laboratory allocation. |
| Not implemented | Authorized official trial launcher, distributed scheduler, general-purpose autonomous researcher, independent external replication and energy monitoring |

The strongest scientific demonstration is a study where meeting the success criterion reveals that the criterion was too weak. The learned heat operator beats persistence yet misses the shifted reference by a large relative amount. Next investigations should compare against the numerical solver directly, test grid transfer, split modular data by unordered pairs, include additional controls for neuron selection and match total compute for placement. New protocols and their results must be versioned separately.
