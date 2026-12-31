# SPDX-License-Identifier: Apache-2.0
"Record kernel build requests for later prebuilding."

from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)

#: The directory holding the ``tkv`` package; ``kernel`` recipes store
#: ``cu_path`` relative to it so a recording from one checkout path replays
#: from another.
PACKAGE_PARENT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_LOG: str = tkv_flags().jit_recipe_log
_SEEN: set[str] = set()
_SEEN_LOCK = threading.Lock()


def set_log_path(path: str) -> None:
    """Point recording at ``path`` (empty disables). For the replayer and tests."""
    global _LOG
    _LOG = path


def package_relative(path: str) -> str | None:
    "Return a package-relative path, or None if outside the package."
    rel = os.path.relpath(os.path.abspath(path), PACKAGE_PARENT)
    if rel.startswith(os.pardir) or not rel.startswith("tkv" + os.sep):
        return None
    return rel


def _append(entry: dict) -> None:
    try:
        line = json.dumps(entry, sort_keys=True)
    except (TypeError, ValueError):
        # An argument JSON cannot carry cannot be replayed faithfully either.
        logger.debug("tkv: variant recipe not recordable: %r", entry.get("fn") or entry)
        return
    with _SEEN_LOCK:
        if line in _SEEN:
            return
        _SEEN.add(line)
    try:
        # One write(2) per line on an O_APPEND descriptor: concurrent recorders
        # (two cards' containers, a `vllm serve` child) interleave whole lines.
        fd = os.open(_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
        try:
            os.write(fd, (line + "\n").encode())
        finally:
            os.close(fd)
    except OSError:
        logger.debug("tkv: could not append a variant recipe to %s", _LOG, exc_info=True)


def _file_sha256(path: str) -> str | None:
    import hashlib

    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def record_kernel(
    *,
    cu_path: str,
    cpp_header: str,
    exported_functions: list[str],
    cache_name: str,
    defines: dict,
    kernel_label: str,
    params_repr: str,
    extra_include_paths: list[str] | None,
    derived_defines: dict | None = None,
    device: bool = False,
    in_process: bool = False,
) -> None:
    "Record a resolved kernel build request for later replay."
    if not _LOG:
        return
    rel = package_relative(cu_path)
    if rel is None:
        return
    includes = []
    for p in extra_include_paths or ():
        r = package_relative(p)
        if r is None:
            return
        includes.append(r)
    _append(
        {
            "kind": "kernel",
            "cu_path": rel,
            # The .cu the header was recorded against. A replay reads the .cu
            # from ITS checkout and the header from here, so a recipe from a
            # revision whose .cu differs would build one revision's binding
            # over another's kernel (tkv/kernels/jit_prebuild.py skips it).
            "cu_sha256": _file_sha256(cu_path),
            "cpp_header": cpp_header,
            "exported_functions": list(exported_functions),
            "cache_name": cache_name,
            # Pairs, not an object: the -D flags are emitted in this order, the
            # line is serialised with sorted keys, and a reordered flag list is
            # a different nvcc command line, which ninja rebuilds.
            "defines": [[k, int(v) if isinstance(v, bool) else v] for k, v in defines.items()],
            "kernel_label": kernel_label,
            "params_repr": params_repr,
            "extra_include_paths": includes,
            "derived_defines": [
                [k, r, None if v is None else int(v)]
                for k, (r, v) in (derived_defines or {}).items()
            ],
            **({"device": True} if device else {}),
            # The torch-linked build of a unit that serves device-only (the bit-identity tests compare the two). A
            # replay that did not know would build the device module again, and every lane would compile this one on
            # its card.
            **({"in_process": True} if in_process else {}),
        }
    )


def record_call(target: str, **kwargs: Any) -> None:
    "Record a load_inline launcher build for later replay."
    if _LOG:
        _append({"kind": "call", "fn": target, "kwargs": kwargs})
