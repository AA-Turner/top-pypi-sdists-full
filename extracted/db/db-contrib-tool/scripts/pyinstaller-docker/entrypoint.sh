#!/bin/bash -i

# Fail on errors.
set -e

# Make sure .bashrc is sourced
. /app/.bashrc

# Allow the workdir to be set using an env var.
# Useful for CI pipiles which use docker for their build steps
# and don't allow that much flexibility to mount volumes
WORKDIR=${SRCDIR:-/src}

cd $WORKDIR

# Keep the container's venv separate from the host checkout's .venv mounted at $WORKDIR.
export UV_PROJECT_ENVIRONMENT=/app/venv

uv sync --locked --python "$(pyenv which python)"

# opentelemetry, when packaged by PyInstaller, crashes when run on some linux
# distributions different than the one it was created on. (Amazon 2023 arm64, for example)
uv pip freeze --python /app/venv | grep opentelemetry | cut -d= -f1 | xargs -r uv pip uninstall --python /app/venv

uv run --no-sync build
