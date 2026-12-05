# Reproducibility

Run commands inside science/ after installing requirements.lock. The only numerical dependency is NumPy 2.3.5. The repository's uv.lock also pins NumPy and wheel hashes. The recorded platform used Linux x86_64, CPython 3.12.16 and one BLAS thread. Keep LF line endings for code digests.

## Repeat one recorded run

Download a verified ZIP from the browser or extract the reviewed recordings.zip. Never extract arbitrary third-party bundles. A trusted checkout supplies the external SHA-256 anchor in release-pins.json. The jobs.json file supplies each inner ZIP digest. Check the chain using the builder.

```sh
python build.py
python -m zipfile -e recordings.zip runs/release
python engine.py verify runs/release/0632852529383eb427b97cff.zip
python engine.py reproduce runs/release/0632852529383eb427b97cff.zip
python engine.py reproduce runs/release/0632852529383eb427b97cff.zip --portable
python exchange.py runs/release/0632852529383eb427b97cff.zip > exchange.json
```

Strict mode checks input and four source hashes, the recorded environment fields and exact deterministic state/metric digest. ZIP timestamps, worker statistics, latency and throughput are excluded from equality. Portable mode keeps input and code hashes, rebinds metadata to the local environment, checks scientific controls and the criterion and compares scalar non-timing metrics at absolute 1e-8 and relative 1e-6 tolerance. It makes no promise of identical traces or population-level replication. Differences in BLAS, libm, floating-point rounding and versions can affect optimization and decisions. A changed input hash blocks both modes.

## New research cycle

```sh
python engine.py spec place --seed 13 --value 100 > first.json
A=$(python engine.py queue first.json --home runs)
python engine.py spec place --seed 13 --value 500 > second.json
B=$(python engine.py queue second.json --home runs --after "$A")
python engine.py work
python engine.py status
python engine.py compare
python engine.py export study.zip
python build.py study.zip
python engine.py archive "$B"
```

The same validated manifest can be queued in a fresh directory. The ID binds the protocol, environment, revision, source digests, data, seed and parameter. Dependency lists are immutable per ID inside a ledger. Identical re-submission is idempotent. Use `--home other` throughout to start clean. Do not combine different software revisions in one comparative analysis. Export targets must be new paths. Custom archives are for trusted private use only.

Use `python engine.py cancel ID` before completion. Cancellation is polled during each worker invocation. Re-run `work` to classify interrupted jobs as Failed, then `python engine.py retry ID` and `work`. Retry failed parents first. One explicit retry per job, none for official tasks. A verified negative observation can satisfy a dependency. Cancellation, archived failures and unverified parents cannot. The browser polls submitted local jobs and can refresh the ledger. The public site never polls.

## Checks

```sh
python -m pip install jsonschema==4.26.0 playwright==1.62.0
python -m unittest discover -s tests -v
python build.py
python previews.py
python -m playwright install chromium
python tests/browser.py
```

Set CHROME to an installed compatible binary instead of downloading Chromium. FML_ROOT optionally enables the private ingestion and scorer test. The HTML embeds one compressed dataset checked via Web Crypto and needs no JS packages, fonts or remote data requests.
