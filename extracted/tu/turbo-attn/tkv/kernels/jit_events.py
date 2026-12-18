# SPDX-License-Identifier: Apache-2.0
'"""Track and announce JIT kernel builds in this process."""'

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)

__all__ = [
    "JitBuild",
    "add_jit_build_listener",
    "expect_builds",
    "jit_builds",
    "note_jit_build",
    "remove_jit_build_listener",
]


@dataclass(frozen=True)
class JitBuild:
    "One kernel module compiled by this process."

    cache_name: str
    kernel_label: str
    params_repr: str
    kind: str


_LOCK = threading.Lock()
_BUILDS: list[JitBuild] = []
_LISTENERS: list[Callable[[JitBuild], None]] = []
_EXPECTED = False


def expect_builds(expected: bool = True) -> None:
    """Declare that this process compiles on purpose (the precompile bake)."""
    global _EXPECTED
    _EXPECTED = bool(expected)


def add_jit_build_listener(fn: Callable[[JitBuild], None]) -> None:
    """Call ``fn(build)`` for every later build. Idempotent per callable."""
    with _LOCK:
        if fn not in _LISTENERS:
            _LISTENERS.append(fn)


def remove_jit_build_listener(fn: Callable[[JitBuild], None]) -> None:
    with _LOCK:
        if fn in _LISTENERS:
            _LISTENERS.remove(fn)


def jit_builds() -> tuple[JitBuild, ...]:
    """Every build this process has noted, in order."""
    with _LOCK:
        return tuple(_BUILDS)


def note_jit_build(cache_name: str, kernel_label: str, params_repr: str, *, kind: str) -> None:
    "Announce a kernel build and notify registered listeners."
    build = JitBuild(str(cache_name), str(kernel_label), str(params_repr), str(kind))
    with _LOCK:
        _BUILDS.append(build)
        listeners = list(_LISTENERS)
    if not _EXPECTED:
        logger.warning(
            "tkv JIT-COMPILING %s %s (cache_name=%s, %s): no module cache, kernel store or "
            "fleet share held it, so this process waits for nvcc. Bake it for this "
            "config (python -m tkv.kernels.precompile --model <model>) to skip the wait. "
            "A boot compiles what it lacks; TKV_NO_JIT=1 refuses a compile only once "
            "the engine serves.",
            build.kind,
            build.kernel_label,
            build.cache_name,
            build.params_repr,
        )
    for fn in listeners:
        try:
            fn(build)
        except Exception:  # noqa: BLE001 -- a reporter must never fail a build
            logger.exception("tkv JIT build listener %r failed", fn)


def _reset_for_tests() -> None:
    global _EXPECTED
    with _LOCK:
        _BUILDS.clear()
        _LISTENERS.clear()
    _EXPECTED = False
