#!/usr/bin/env bash
# Build python-sdk/.venv for one sdk-test leg: the SDK and its dev extra, on one
# Python, at one DSPy version.
#
# CALLED BY: .github/workflows/ci-sdk.yml (sdk-test and sdk-test-with-cargo),
# .github/workflows/sdk-latest-dependencies.yml (with --latest), `just
# sdk-test-env` at the repo root, and scripts/test-in-linux.sh.
#
# The install reads uv.lock. pyproject.toml declares one dependency group per
# tested DSPy, named `dspy-` and the version with dots turned to dashes, and the lock
# holds a whole tree for each. A leg syncs its group's tree exactly, so only DSPy,
# and whatever that DSPy itself pins, differs between legs. A red leg means the
# change broke something rather than that an upstream release did. The lock moves only
# by a reviewed commit: a security upgrade when bin/vulncheck fails on an advisory a
# bump would fix, and any other upgrade as a deliberate lock bump.
#
# --latest resolves every package fresh, with only the Python and DSPy versions
# pinned, as a user's install today would. With the DSPy version `newest`, it pins no
# DSPy either, so the install takes the newest release `dspy>=…` admits, as `pip
# install cmpnd` does. It prints the DSPy it installed. The daily run in
# sdk-latest-dependencies.yml uses it.
#
# Usage: scripts/install-test-env.sh [--latest] <python-version> <dspy-version>
#   e.g. scripts/install-test-env.sh 3.13 3.3.0
#        scripts/install-test-env.sh --latest 3.13 3.5.0
#        scripts/install-test-env.sh --latest 3.14 newest
set -euo pipefail

usage() {
    echo "usage: $0 [--latest] <python-version> <dspy-version>" >&2
    exit 2
}

latest=false
if [ "${1:-}" = "--latest" ]; then
    latest=true
    shift
fi
[ "$#" -eq 2 ] || usage
python_version=$1
dspy_version=$2

cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [ "$latest" = true ]; then
    uv venv --clear --python "$python_version" .venv
    if [ "$dspy_version" = newest ]; then
        uv pip install --python .venv/bin/python -e ".[dev]"
    else
        uv pip install --python .venv/bin/python -e ".[dev]" "dspy==$dspy_version"
    fi
    echo "install-test-env: installed $(uv pip freeze --python .venv/bin/python | grep -i '^dspy==')"
    exit 0
fi
if [ "$dspy_version" = newest ]; then
    echo "install-test-env: the DSPy version newest needs --latest. uv.lock locks one tree per tested DSPy, and a locked install names one." >&2
    exit 2
fi

group="dspy-${dspy_version//./-}"
if ! grep -qE "^$group = " pyproject.toml; then
    echo "install-test-env: pyproject.toml declares no dependency group $group. To test dspy $dspy_version, add $group = [\"dspy==$dspy_version\"] to [dependency-groups] and to the conflicts list in [tool.uv], then run uv lock." >&2
    exit 2
fi
# --frozen installs exactly what uv.lock holds and never re-locks. sdk-lint's
# `uv lock --check` fails when the lock is stale against pyproject.toml.
uv sync --frozen --extra dev --no-default-groups --group "$group" --python "$python_version"
