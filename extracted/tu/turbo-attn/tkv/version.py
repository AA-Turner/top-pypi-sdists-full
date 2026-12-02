# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Provides the package version and build commit."

from __future__ import annotations

import importlib
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _dist_version

try:
    # Written by setuptools-scm at build time and absent in a source tree that was
    # never built, so it is imported by name rather than as a static dependency.
    _build_info = importlib.import_module("tkv._version")
except ImportError:
    _build_info = None

__all__ = ["commit", "get"]


def get() -> str:
    "Return the package version."
    if _build_info is not None:
        return str(_build_info.version)

    try:
        return _dist_version("turbo-attn")
    except PackageNotFoundError as exc:
        raise RuntimeError(
            "cannot determine the turbo-attn version: tkv/_version.py is absent "
            "(this source tree was never built) and no `turbo-attn` distribution "
            "is installed. Run `pip install -e .` in a checkout with the v* tags "
            "fetched, or set SETUPTOOLS_SCM_PRETEND_VERSION_FOR_TURBO_ATTN."
        ) from exc


def commit() -> str | None:
    """Commit this build was made from; None for a build that did not record one."""
    return getattr(_build_info, "commit_id", None)
