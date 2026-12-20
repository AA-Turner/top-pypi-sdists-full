# SPDX-License-Identifier: Apache-2.0
"Resolves the implied TURBO_ATTN backend for tkv cache dtypes."

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from tkv.integrations.vllm.constants import BYPASS_CACHE_DTYPES, CODEC_CACHE_DTYPE

#: The ``--kv-cache-dtype`` values only TURBO_ATTN serves.
TKV_CACHE_DTYPES = (CODEC_CACHE_DTYPE, *BYPASS_CACHE_DTYPES)


def implies_turbo_attn(vllm_config: Any) -> bool:
    """Whether the config's KV cache dtype is one only TURBO_ATTN serves."""
    cache = getattr(vllm_config, "cache_config", None)
    return str(getattr(cache, "cache_dtype", "")) in TKV_CACHE_DTYPES


def wrap_backend_resolver(backend_base: Any, turbo_attn_class: Callable[[], Any]) -> bool:
    "Wraps the backend resolver to select TURBO_ATTN for implicit tkv cache dtypes; preserves named backends and reports whether a resolver exists."
    raw = backend_base.__dict__.get("resolve_user_selected_backend")
    if raw is None:
        return False
    orig = raw.__func__ if isinstance(raw, staticmethod) else raw
    if getattr(orig, "_tkv_implied_backend", False):
        return True

    def resolve_user_selected_backend(vllm_config):
        selected = orig(vllm_config)
        if selected is None and implies_turbo_attn(vllm_config):
            return turbo_attn_class()
        return selected

    resolve_user_selected_backend._tkv_implied_backend = True
    resolve_user_selected_backend.__wrapped__ = orig
    backend_base.resolve_user_selected_backend = staticmethod(resolve_user_selected_backend)
    return True
