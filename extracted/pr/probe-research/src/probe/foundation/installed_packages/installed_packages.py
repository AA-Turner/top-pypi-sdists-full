"""Whether a package is installed in this interpreter, found and never imported (the W&B reader looks for `wandb`)."""

from __future__ import annotations

import importlib.util


def is_package_installed(name: str) -> bool:
    """Found, never imported: importing `wandb` costs seconds and can fail for reasons the command itself
    would report better. A half-installed package, or a module with no spec, is missing."""
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return False
    # A namespace package has no origin: W&B's own `./wandb/` run folder, on sys.path as the
    # working directory, is found as `wandb` without the package being installed.
    return spec is not None and spec.origin is not None
