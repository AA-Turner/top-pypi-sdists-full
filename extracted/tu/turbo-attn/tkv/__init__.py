# SPDX-License-Identifier: Apache-2.0
"Turbo Attention provides TurboQuant KV-cache compression for LLM inference."

from tkv.calibrate_online import OnlineCalibrator
from tkv.codec import TkvCodec
from tkv.config import TKV_FLAGS, TkvFlags, configure, override, tkv_flags
from tkv.core import (
    build_inv_rotation_matrix,
    build_rotation_matrix,
    compute_codebook,
    generate_wht_signs,
    packed_dim,
    padded_dim,
)
from tkv.errors import (
    TkvApiMismatch,
    TkvCalibrationError,
    TkvConfigError,
    TkvError,
    TkvKernelError,
    TkvStoreError,
    TkvUnsupportedError,
    UnsupportedFeatureError,
)
from tkv.libtkv import c_api_paths
from tkv.log import apply_log_level as _apply_log_level
from tkv.version import commit as _commit
from tkv.version import get as _get_version

_apply_log_level()
__version__ = _get_version()
#: Commit this build was made from; None for a build that did not record one.
__commit_id__: str | None = _commit()
__all__ = [
    "TKV_FLAGS",
    "OnlineCalibrator",
    "TkvApiMismatch",
    "TkvCalibrationError",
    "TkvCodec",
    "TkvConfigError",
    "TkvError",
    "TkvFlags",
    "TkvKernelError",
    "TkvStoreError",
    "TkvUnsupportedError",
    "UnsupportedFeatureError",
    "__commit_id__",
    "__version__",
    "build_inv_rotation_matrix",
    "build_rotation_matrix",
    "c_api_paths",
    "compute_codebook",
    "configure",
    "generate_wht_signs",
    "override",
    "packed_dim",
    "padded_dim",
    "tkv_flags",
    "attend_fresh_quantized",
    "preload_bound_modules",
]

#: Imported on first use: the attend entry pulls in the kernel modules.
_LAZY = {
    "attend_fresh_quantized": "tkv.runtime.attend.fresh_quantized",
    "preload_bound_modules": "tkv.kernels._devmod",
}


def __getattr__(name: str):
    mod = _LAZY.get(name)
    if mod is None:
        raise AttributeError(f"module 'tkv' has no attribute {name!r}")
    import importlib

    return getattr(importlib.import_module(mod), name)
