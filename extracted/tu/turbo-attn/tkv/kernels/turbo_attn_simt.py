# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Deprecated alias of :mod:`tkv.kernels.turbo_attn_decode`."

import sys
import warnings

from tkv.kernels import turbo_attn_decode as _renamed

warnings.warn(
    "tkv.kernels.turbo_attn_simt is renamed to tkv.kernels.turbo_attn_decode; the old path is "
    "removed in the next release",
    DeprecationWarning,
    stacklevel=2,
)
sys.modules[__name__] = _renamed
