# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Cache dtype spellings registered by the plugin."

from __future__ import annotations

#: The tkv codec: packed bytes, calibrated centroids.
CODEC_CACHE_DTYPE = "tkv"

#: Bypass: the model's own KV, in whatever format the model produced.
#: ``"tkv-bf16"`` is the clean canonical alias; ``"tkv-bypass"`` is kept for
#: backwards compatibility.
BYPASS_CACHE_DTYPE = "tkv-bypass"
BF16_CACHE_DTYPE = "tkv-bf16"
BYPASS_CACHE_DTYPES: tuple[str, ...] = (BYPASS_CACHE_DTYPE, BF16_CACHE_DTYPE)


def is_bypass_cache_dtype(dtype: str | None) -> bool:
    """Return whether ``dtype`` selects the uncompressed native-KV bypass path."""
    return dtype in BYPASS_CACHE_DTYPES


#: The dtype string the engine's own MLA cache ops parse for the model's
#: own unquantized latent. :data:`BYPASS_CACHE_DTYPE` / :data:`BF16_CACHE_DTYPE`
#: name that same storage but are plugin spellings ``concat_and_cache_mla`` /
#: ``gather_and_maybe_dequant_cache`` reject, so the bypass impl hands the
#: parent this one instead.
UNQUANTIZED_MLA_CACHE_DTYPE = "auto"

__all__ = [
    "CODEC_CACHE_DTYPE",
    "BYPASS_CACHE_DTYPE",
    "BF16_CACHE_DTYPE",
    "BYPASS_CACHE_DTYPES",
    "is_bypass_cache_dtype",
    "UNQUANTIZED_MLA_CACHE_DTYPE",
]
