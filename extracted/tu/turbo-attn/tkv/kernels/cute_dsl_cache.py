# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Configure a persistent cache for CuTeDSL compilation."

from __future__ import annotations

import functools
import glob
import inspect
import logging
import os

logger = logging.getLogger(__name__)

CUTEDSL_CACHE_DIR_ENV = "CUTE_DSL_CACHE_DIR"
CUTEDSL_DUMP_DIR_ENV = "CUTE_DSL_DUMP_DIR"

_cache_dir_logged = False
_compile_only_cache_patched = False


def _default_cutedsl_cache_dir() -> str:
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(cache_home, "tkv", "cute_dsl_cache")


def cutedsl_cache_artifact_count() -> int:
    """Number of compiled-kernel artifacts currently in the cache dir."""
    cache_dir = os.environ.get(CUTEDSL_CACHE_DIR_ENV)
    if not cache_dir or not os.path.isdir(cache_dir):
        return 0
    return len(glob.glob(os.path.join(cache_dir, "*.mlir")))


def pin_cutedsl_dump_dir(cache_dir: str) -> None:
    "Keep the process working directory out of the CuTeDSL cache key."
    if os.environ.get(CUTEDSL_DUMP_DIR_ENV):
        return
    os.environ[CUTEDSL_DUMP_DIR_ENV] = cache_dir

    try:
        from cutlass.base_dsl.dsl import DSLSingletonMeta
    except Exception:
        # cutlass not imported yet: the envar above is picked up when the
        # singleton is constructed, which is the whole job.
        return
    for dsl in list(DSLSingletonMeta._instances.values()):
        envar = getattr(dsl, "envar", None)
        if getattr(envar, "prefix", None) == "CUTE_DSL":
            envar.dump_dir = cache_dir


def ensure_persistent_cutedsl_cache_dir() -> None:
    "Configure the CuTeDSL cache to use a persistent directory."
    global _cache_dir_logged
    existing = os.environ.get(CUTEDSL_CACHE_DIR_ENV)
    if existing:
        pin_cutedsl_dump_dir(existing)
        if not _cache_dir_logged:
            _cache_dir_logged = True
            logger.info(
                "CuTeDSL compile cache dir (operator-set): %s (%d cached kernels)",
                existing,
                cutedsl_cache_artifact_count(),
            )
        return

    cache_dir = _default_cutedsl_cache_dir()
    try:
        os.makedirs(cache_dir, exist_ok=True)
    except OSError as e:
        # Fail loud, run degraded: the DSL falls back to its tmpdir
        # default, i.e. per-boot recompilation.
        logger.warning(
            "Could not create persistent CuTeDSL cache dir %s (%s); "
            "CuTeDSL kernels will be re-JIT-compiled every boot.",
            cache_dir,
            e,
        )
        return

    os.environ[CUTEDSL_CACHE_DIR_ENV] = cache_dir
    pin_cutedsl_dump_dir(cache_dir)
    if not _cache_dir_logged:
        _cache_dir_logged = True
        logger.info(
            "CuTeDSL compile cache dir: %s (%d cached kernels present)",
            cache_dir,
            cutedsl_cache_artifact_count(),
        )


# Parameters generate_mlir must expose, in order, for the compile-only
# cache override below to be applicable.  If the installed cutlass DSL
# diverges, we refuse to patch (fail loud, run stock) instead of
# guessing.  Audited against nvidia-cutlass-dsl 4.5.2.
_GENERATE_MLIR_EXPECTED_PARAMS = (
    "self",
    "funcBody",
    "function_name",
    "gpu_module_attrs",
    "args",
    "kwonlyargs",
    "sig",
    "pipeline",
    "no_cache",
    "no_jit_engine",
    "compile_only",
)


def enable_cutedsl_compile_only_cache() -> None:
    "Enable the CuTeDSL file cache for compile-only calls."
    global _compile_only_cache_patched
    if _compile_only_cache_patched:
        return

    try:
        from cutlass.base_dsl.dsl import BaseDSL
    except Exception:
        logger.debug("cutlass DSL not importable; no compile cache to enable.")
        return

    original = BaseDSL.generate_mlir
    try:
        sig = inspect.signature(original)
        params = tuple(sig.parameters)
    except (TypeError, ValueError):
        params = ()
    if params[: len(_GENERATE_MLIR_EXPECTED_PARAMS)] != _GENERATE_MLIR_EXPECTED_PARAMS:
        logger.warning(
            "cutlass BaseDSL.generate_mlir signature changed (%s); NOT "
            "enabling the compile-only CuTeDSL cache — explicit "
            "cute.compile kernels will re-JIT every boot.",
            params,
        )
        return

    # DO NOT wrap the cached call in a try/except that falls back to the
    # uncached path: CuTeDSL's
    # _get_baked_dso_digest() is an ABI GUARD, not a cache miss. It raises
    # "Missing or stale DSO version module" when the Python frontend and the
    # cu<N> native libs are at DIFFERENT versions — a split install — and
    # compiling through that mismatch SIGSEGVs both ranks instead of failing
    # with a message. Let the guard raise; the split install is the bug, and
    # the build asserts version uniformity so it cannot reach a boot.
    @functools.wraps(original)
    def generate_mlir_with_persistent_cache(self, *args, **kwargs):
        bound = sig.bind(self, *args, **kwargs)
        if bound.arguments.get("compile_only") and bound.arguments.get("no_cache"):
            bound.arguments["no_cache"] = False
        return original(*bound.args, **bound.kwargs)

    BaseDSL.generate_mlir = generate_mlir_with_persistent_cache
    _compile_only_cache_patched = True
    logger.info(
        "Enabled the CuTeDSL on-disk compile cache for explicit "
        "cute.compile calls (compile-only no_cache override)."
    )


def arm_cutedsl_compile_cache() -> None:
    "Configure the persistent CuTeDSL cache and enable compile-only caching."
    ensure_persistent_cutedsl_cache_dir()
    enable_cutedsl_compile_only_cache()
