# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Register TKV as a vLLM attention backend."

from tkv.integrations.vllm.constants import BYPASS_CACHE_DTYPES
from tkv.integrations.vllm.plugin import StaleVllmForkError, register_tkv
from tkv.runtime.bypass_bf16 import register_bypass_probe

__all__ = ["StaleVllmForkError", "register_tkv"]


def _vllm_bypass_mode_active() -> bool:
    from vllm.config import get_current_vllm_config

    cc = getattr(get_current_vllm_config(), "cache_config", None)
    return getattr(cc, "cache_dtype", None) in BYPASS_CACHE_DTYPES


register_bypass_probe(_vllm_bypass_mode_active)

# Auto-register on import so ``import tkv.integrations.vllm`` is
# enough in scripts that don't go through the entry-point loader. The
# ``vllm.general_plugins`` entry point in pyproject.toml is the
# preferred path. Guarded so CPU-only CI (no vLLM installed) can still
# import downstream test modules that reference the backend without
# trying to monkey-patch ``vllm.v1.worker``. A STOCK (non-fork) vLLM
# raises StaleVllmForkError (or AttributeError on older builds) — same
# situation (this vLLM can't host the backend), same skip on bare import
# while the vLLM plugin entry point raises loudly.
try:
    register_tkv()
except (ImportError, AttributeError, StaleVllmForkError) as _e:
    if (
        not isinstance(_e, StaleVllmForkError)
        and "vllm" not in str(_e)
        and "TURBO_ATTN" not in str(_e)
    ):
        raise
    import logging as _logging

    _logging.getLogger(__name__).info(
        "vLLM not importable or lacks required fork hooks (stock build); "
        "skipping TKV auto-register (%s)",
        _e,
    )
