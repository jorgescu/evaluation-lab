#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .ci-output
case "${1:-core}" in
  core)
    python -m pip install --require-hashes -r ci/requirements.txt
    uv sync --locked
    uv run --frozen ruff check --select E9,F63,F7,F82 src tests
    uv run --frozen mypy src/eval_lab
    uv run --frozen pytest -q
    uv run --frozen eval-lab run configs/leakage-demo.yaml
    uv run --frozen eval-lab run configs/calibration.yaml
    uv run --frozen python -m build --no-isolation --wheel
    ;;
  integration)
    if [[ -z "${BROWSER_EXECUTABLE:-}" ]]; then uv run --frozen python -m playwright install --with-deps chromium; fi
    shopt -s nullglob
    cases=(runs/leakage-demo-*)
    test "${#cases[@]}" -eq 1
    browser_args=(); if [[ -n "${BROWSER_EXECUTABLE:-}" ]]; then browser_args=(--chromium "$BROWSER_EXECUTABLE"); fi
    uv run --frozen python tests/browser_acceptance.py "${browser_args[@]}" --experiment "${cases[0]}" --out .ci-output/browser.json
    ;;
  *) echo "Unknown verification lane" >&2; exit 64 ;;
esac
