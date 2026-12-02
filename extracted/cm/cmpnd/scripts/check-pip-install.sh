#!/usr/bin/env bash
# Install cmpnd with pip's own resolver and check that the installed package
# imports and instruments DSPy. Called by .github/workflows/ci-sdk.yml (the
# sdk-test-with-cargo job, the sdk-test leg for Python 3.15).
#
# `pip install cmpnd` is the install PyPI advertises. pip honours the
# requires-python upper bounds that uv ignores, so this check fails when no
# dspy release admits the Python version. PYO3_USE_ABI3_FORWARD_COMPATIBILITY
# is set to 0, so an extension without a wheel for this Python fails the
# install and does not build from source.
#
# Usage: scripts/check-pip-install.sh <python-version> <dspy-version>
#   e.g. scripts/check-pip-install.sh 3.15 3.5.0
set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "usage: $0 <python-version> <dspy-version>" >&2
    exit 2
fi
python_version=$1
dspy_version=$2

sdk_dir=$(cd "$(dirname "$0")/.." && pwd)
venv_dir=$(mktemp -d)
trap 'rm -rf "$venv_dir"' EXIT

uv venv --seed --python "$python_version" "$venv_dir"
PYO3_USE_ABI3_FORWARD_COMPATIBILITY=0 \
    "$venv_dir/bin/python" -m pip install "$sdk_dir" "dspy==$dspy_version"

# -I keeps the checkout off sys.path, so the import reads the installed
# package and not the source tree.
cd "$venv_dir"
"$venv_dir/bin/python" -I -c "import cmpnd; cmpnd.configure(api_key='ci'); cmpnd.auto_instrument(); print('cmpnd', cmpnd.__file__)"
