# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Deprecated alias for :mod:`tkv.kernels.turbo_attn_decode_mla`."

import sys
import warnings

from tkv.kernels import turbo_attn_decode_mla as _renamed

warnings.warn(
    "tkv.kernels.turbo_attn_simt_mla is renamed to tkv.kernels.turbo_attn_decode_mla; the old path is "
    "removed in the next release",
    DeprecationWarning,
    stacklevel=2,
)
sys.modules[__name__] = _renamed
