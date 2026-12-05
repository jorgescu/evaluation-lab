# Inspectable Science

Three connected instruments in Inspectable Systems. The original Evaluation Lab remains independent.

## Research Lab

[Open Research Lab](https://jorgescu.github.io/instruments/inspectable-science/#lab)

An inspectable machine learning laboratory for reproducible experiments, algorithmic behavior and scientific evidence.

Start with Neural operators. Switch between frequency bands, inspect a grid point and compare the learned field with the exact solution and a finite-difference solver. Change the seed or ridge penalty. The error under shift tells a different story from beating persistence. Five other workspaces expose a proposal trace, attention matrices, modular learning curves, activation interventions and discrete placement.

## ML Frontier Atlas

[Explore the atlas](https://jorgescu.github.io/instruments/inspectable-science/#atlas)

An interactive knowledge atlas connecting frontier machine learning research with its mathematical foundations, algorithms and executable experiments.

Search for a concept, task or run ID. Follow typed edges in either direction, switch abstraction levels or export the graph. Each task links to its public configuration and reference page. Local studies share concepts with some tasks. **No official FantasticML task has been run.**

## Discovery Engine

[Inspect the ledger](https://jorgescu.github.io/instruments/inspectable-science/#engine) · [Benchmark controls](https://jorgescu.github.io/instruments/inspectable-science/#engine/controls)

An observable research infrastructure for orchestrating hypotheses, experiments, agents, independent evaluation and verifiable evidence.

This release has deterministic software roles and a reviewed, finite catalog. It schedules jobs in one slot, enforces budgets and dependencies, and commits a ZIP after analytical checks and replay. Negative findings remain visible. Verification means the controls and deterministic replay passed. It cannot establish scientific truth or independent replication.

## Start locally

Use Linux or WSL2, Git and CPython 3.12. No services or model keys are required.

```sh
git clone https://github.com/jorgescu/evaluation-lab.git
cd evaluation-lab/science
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python engine.py suite
python local.py
```

Open <http://127.0.0.1:8543/>. Change the seed or setting and run a job. Stop the server with Ctrl+C. To use the recorded release offline, run `python build.py` and open `dist/index.html` in a current browser. Static pages replay captured states and calculate the decoder correction interactively. Only the local server and CLI run Python.

## Reading guide

- [Architecture and integration decisions](docs/ARCHITECTURE.md)
- [Experimental design and controls](docs/SCIENTIFIC-METHODOLOGY.md)
- [Run, compare, verify, export and recover](docs/REPRODUCIBILITY.md)
- [External evaluation rules and commands](docs/BENCHMARK-INTEGRITY.md)
- [Release findings and verification](docs/REPORT.md)
- [Limitations](docs/LIMITATIONS.md) · [Security](SECURITY.md) · [Attribution](THIRD_PARTY_NOTICES.md)

FantasticML and FanML-Alchemy are external benchmarks. Harbor is an external execution framework. This project supplies original educational experiments, an original Harbor task and adapters. The infrastructure tests do not measure any model's scientific ability.
