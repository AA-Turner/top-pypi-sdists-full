# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Cache dtype spellings registered by the plugin."

from __future__ import annotations

#: The tkv codec: packed bytes, calibrated centroids.
CODEC_CACHE_DTYPE = "tkv"

#: Bypass: the model's own KV, in whatever format the model produced.
BYPASS_CACHE_DTYPE = "tkv-bypass"

#: The dtype string the engine's own MLA cache ops parse for the model's
#: own unquantized latent. :data:`BYPASS_CACHE_DTYPE` names that same
#: storage but is a plugin spelling ``concat_and_cache_mla`` /
#: ``gather_and_maybe_dequant_cache`` reject, so the bypass impl hands the
#: parent this one instead.
UNQUANTIZED_MLA_CACHE_DTYPE = "auto"

__all__ = [
    "CODEC_CACHE_DTYPE",
    "BYPASS_CACHE_DTYPE",
    "UNQUANTIZED_MLA_CACHE_DTYPE",
]
