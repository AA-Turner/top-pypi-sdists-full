#!/usr/bin/env bash
# Run the SDK's fork and sender scenarios with the servers and worker pools they
# cover installed: gunicorn, Celery, uvicorn and gevent, from the `fork-matrix`
# dependency group, which never reaches the wheel.
#
# CALLED BY: .github/workflows/ci-sdk.yml (sdk-fork-matrix-macos) and `just
# sdk-fork-matrix` at the repo root. Extra arguments go to pytest.
#
# Each scenario runs in a fresh interpreter (tests/_fresh_interpreter.py), so the
# suite's own threads never sit beside a fork. Without the group installed, the
# server and pool scenarios skip and the rest still run, as they do in sdk-test.
set -euo pipefail

cd "$(dirname "$0")/.."

uv sync --locked --extra dev --group fork-matrix
uv run --locked --extra dev --group fork-matrix python -m pytest \
    tests/test_sender_scenarios.py tests/test_exporter_fork_exec.py \
    -v -o faulthandler_timeout=120 "$@"
