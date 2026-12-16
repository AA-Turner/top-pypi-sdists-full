#!/usr/bin/env bash
# Run the SDK suite (or a subset) on Linux, in a container that installs its own
# dependencies.
#
# The lane exists because some of what this SDK has to get right is only
# observable on Linux, and a macOS developer cannot see it: `fork` is
# multiprocessing's default start method there and `spawn` is macOS's.
# Discovering that in CI, one push at a time, is the loop this replaces.
#
# The repo-root `docs/` comes along because the ingest-conformance fixtures read
# `docs/ingest-api.yaml` and `docs/schemas/*` by path from the repo root. The
# editable fake-provider package comes along because uv resolves it from the SDK
# lock. Worker pins, truncation vectors and the kernel's module inventory
# (`worker-wasm/docs/guest-modules.md`, which the skill's package list is checked
# against) keep their cross-component checks live, as do serve's route goldens,
# which the SDK's list of ingest routes is checked against.
# Read-only Git metadata lets the size report compare a committed revision.
#
# It deliberately does NOT mount the host `.venv`: those wheels are macOS
# wheels, and a container reusing them fails in ways that teach you nothing about
# the code. uv installs from uv.lock inside, which is also what makes this a real
# answer to "would CI see this too". SDK_TEST_DSPY_VERSION picks a DSPy group the
# way an sdk-test leg does (scripts/install-test-env.sh). SDK_TEST_PYTHON_VERSION
# picks its Python version, defaulting to 3.12. The copy also drops
# `.pyc` files because their embedded source paths may name a worktree that moved
# or no longer exists.
#
# Usage — everything, or a pytest selector:
#   python-sdk/scripts/test-in-linux.sh
#   python-sdk/scripts/test-in-linux.sh tests/test_exporter_queue.py -v
#   SDK_TEST_DSPY_VERSION=3.3.0 python-sdk/scripts/test-in-linux.sh tests/test_run_attribution_paths.py -v
#
# Called by: `just sdk-test-linux` (repo root). No CI workflow — CI already runs
# on Linux; this is the local mirror of what it does.
set -euo pipefail

SDK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(cd "${SDK_DIR}/.." && pwd)"
SOURCE_GIT_COMMON_DIR="$(git -C "${REPO_DIR}" rev-parse --path-format=absolute --git-common-dir)"
SOURCE_GIT_DIR="$(git -C "${REPO_DIR}" rev-parse --absolute-git-dir)"
IMAGE="${SDK_TEST_LINUX_IMAGE:-ghcr.io/astral-sh/uv:python3.12-trixie-slim}"
ARGS=("$@")
if [ ${#ARGS[@]} -eq 0 ]; then
    ARGS=(tests/ -k "not e2e")
fi

# The host tree is mounted read-only and copied into a tmpfs, so uv resolves and
# writes a Linux venv without touching the macOS .venv the developer is mid-edit
# against. `docs/` comes along because the schema tests read the ingest spec out
# of it.
exec docker run --rm \
    -v "${REPO_DIR}:/repo:ro" \
    -v "${SOURCE_GIT_COMMON_DIR}:${SOURCE_GIT_COMMON_DIR}:ro" \
    -w /work/python-sdk \
    --tmpfs /work:exec,size=3g \
    -e UV_LINK_MODE=copy \
    -e SDK_TEST_DSPY_VERSION="${SDK_TEST_DSPY_VERSION:-}" \
    -e SDK_TEST_PYTHON_VERSION="${SDK_TEST_PYTHON_VERSION:-3.12}" \
    -e SDK_TEST_GIT_DIR="${SOURCE_GIT_DIR}" \
    -e GIT_CONFIG_COUNT=1 \
    -e GIT_CONFIG_KEY_0=safe.directory \
    -e GIT_CONFIG_VALUE_0=/work \
    "${IMAGE}" \
    bash -euo pipefail -c 'mkdir -p /work
cp -r /repo/python-sdk /repo/fake-provider /repo/docs /work/
mkdir -p /work/worker-wasm/guest/pins/lines /work/worker-wasm/kernels /work/worker-wasm/tests/fixtures /work/worker-wasm/docs
cp /repo/worker-wasm/kernels/lines.toml /work/worker-wasm/kernels/
cp /repo/worker-wasm/guest/pins/lines/*.env /work/worker-wasm/guest/pins/lines/
cp /repo/worker-wasm/tests/fixtures/truncation-envelopes.json /work/worker-wasm/tests/fixtures/
cp /repo/worker-wasm/docs/guest-modules.md /work/worker-wasm/docs/
mkdir -p /work/serve/cmd/cmpnd-serve/testdata
cp /repo/serve/cmd/cmpnd-serve/testdata/ingest_role_routes.txt /repo/serve/cmd/cmpnd-serve/testdata/route_table.txt /work/serve/cmd/cmpnd-serve/testdata/
printf "gitdir: %s\n" "$SDK_TEST_GIT_DIR" > /work/.git
rm -rf /work/python-sdk/.venv
find /work/python-sdk -name "*.pyc" -delete
if [ -n "$SDK_TEST_DSPY_VERSION" ]; then
    scripts/install-test-env.sh "$SDK_TEST_PYTHON_VERSION" "$SDK_TEST_DSPY_VERSION"
else
    uv sync --extra dev --quiet --python "$SDK_TEST_PYTHON_VERSION"
fi
exec uv run --no-sync python -m pytest "$@"' bash "${ARGS[@]}"
