# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Ahead-of-time loading and export of CuTeDSL prefill kernels."

from __future__ import annotations

import functools
import hashlib
import json
import logging
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

AOT_SUBDIR = "aot"
#: Bump when the key's composition or the artifact format changes.
_KEY_VERSION = 1
#: DSL environment attributes that only name file locations.
_ENVAR_PATH_ATTRS = frozenset({"dump_dir", "cache_dir", "shared_libs"})
_FA_ENV = ("FA_CLC", "FA_DISABLE_2CTA")


def aot_enabled() -> bool:
    from tkv.config import tkv_flags

    return bool(tkv_flags().prefill_cute_aot)


def aot_dir() -> Path | None:
    root = os.environ.get("CUTE_DSL_CACHE_DIR")
    return Path(root, AOT_SUBDIR) if root else None


def _tree_digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        rel = p.relative_to(root).as_posix()
        if "/tests/" in f"/{rel}" or "__pycache__" in rel:
            continue
        h.update(rel.encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


@functools.lru_cache(maxsize=1)
def tkv_source_digest() -> str:
    """Digest of every non-test ``.py`` in the ``tkv`` package (once per process)."""
    import tkv

    return _tree_digest(Path(tkv.__file__).resolve().parent)


@functools.cache
def _external_module_digest(module: str) -> str:
    mod = sys.modules.get(module)
    path = getattr(mod, "__file__", None)
    if not path:
        # Unknown provenance: a key nobody else can produce, so never a hit.
        return f"unhashable:{module}:{os.getpid()}"
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _dsl_fingerprint() -> dict[str, Any]:
    from importlib.metadata import version

    out: dict[str, Any] = {"dsl": version("nvidia-cutlass-dsl")}
    try:
        from cutlass.cutlass_dsl import CuTeDSL

        # The CuTe DSL instance the prefill kernels compile under, built on
        # first use. Read by name, not by walking every DSL singleton.
        envar = CuTeDSL._get_dsl().envar
        # Resolve the arch first: the property fills ``_arch`` lazily, and
        # a key read before and after that would differ. Private fields are
        # caches of public ones, which is why they are skipped.
        out["arch"] = str(getattr(envar, "arch", None))
        out["envar"] = {
            k: str(v)
            for k, v in sorted(vars(envar).items())
            if v is not None and not k.startswith("_") and k not in _ENVAR_PATH_ATTRS
        }
    except Exception:  # noqa: BLE001 — a DSL without the singleton: key on the version only
        pass
    return out


def _device_cc() -> list[int]:
    from tkv.kernels import cute_offline

    # An offline compile keys its kernels as a device of its target would.
    target = cute_offline.active()
    if target is not None:
        return list(target.capability)
    import torch

    return list(torch.cuda.get_device_capability())


def aot_key(cache_key: tuple, fill_modules: tuple[str, ...] = ()) -> str:
    """The AOT artifact key for one dispatcher ``cache_key`` on the current device."""
    ext = sorted(
        (m, _external_module_digest(m))
        for m in set(fill_modules)
        if m and m != "tkv" and not m.startswith("tkv.")
    )
    payload = {
        "v": _KEY_VERSION,
        "cache_key": repr(cache_key),
        "tkv_src": tkv_source_digest(),
        "ext_src": ext,
        "cc": _device_cc(),
        "fa": {k: os.environ.get(k, "") for k in _FA_ENV},
        **_dsl_fingerprint(),
    }
    blob = json.dumps(payload, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:32]


def _function_name(key: str) -> str:
    return f"tkv_prefill_{key}"


def _load_module(path: str) -> Any:
    try:
        from cutlass.cute.runtime import load_module
    except ImportError:  # older layout
        from cutlass.runtime import load_module
    return load_module(path, enable_tvm_ffi=True)


def load(key: str) -> Any | None:
    """The compiled kernel for ``key`` from its exported object, or ``None``."""
    d = aot_dir()
    if d is None:
        return None
    path = d / f"{key}.o"
    if not path.is_file():
        return None
    try:
        return getattr(_load_module(str(path)), _function_name(key))
    except Exception as e:  # noqa: BLE001 — a bad artifact is a miss, never a failure
        logger.warning("tkv cute AOT: could not load %s (%r); compiling instead", path, e)
        return None


def publish(key: str, compiled: Any, directory: Path | None = None) -> bool:
    """Export ``compiled`` under ``key`` (into ``directory``, default :func:`aot_dir`).

    Atomic; never raises.
    """
    d = directory if directory is not None else aot_dir()
    export = getattr(compiled, "export_to_c", None)
    if d is None or export is None:
        return False
    try:
        d.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=f".{key}.", suffix=".o", dir=d)
        os.close(fd)
        try:
            export(tmp, function_name=_function_name(key))
            os.chmod(tmp, 0o644)
            os.replace(tmp, d / f"{key}.o")
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return True
    except Exception as e:  # noqa: BLE001 — the JIT kernel is already serving; export is a bonus
        logger.warning("tkv cute AOT: export of %s failed (%r)", key, e)
        return False
