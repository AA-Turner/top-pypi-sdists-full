# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compatibility helpers for detecting vLLM and providing fallback types and logging."

from __future__ import annotations

import importlib.util
import logging


def _vllm_is_present() -> bool:
    spec = importlib.util.find_spec("vllm")
    return spec is not None and spec.origin is not None


if _vllm_is_present():
    from vllm.config.cache import CacheDType
    from vllm.v1.attention.backend import (
        AttentionBackend,
        AttentionCGSupport,
        AttentionImpl,
    )
    from vllm.v1.attention.backends.flash_attn import (
        FlashAttentionMetadata,
    )

    try:
        from vllm.v1.kv_cache_interface import FullAttentionSpec, SlidingWindowSpec
    except ImportError:  # vLLM >= 0.35 unified both into AttentionSpec
        from vllm.v1.kv_cache_interface import AttentionSpec as FullAttentionSpec
        from vllm.v1.kv_cache_interface import AttentionSpec as SlidingWindowSpec

    from tkv.integrations.vllm._vendored_fa_metadata_builder import (
        FlashAttentionMetadataBuilder,
    )

    _VLLM_AVAILABLE = True
else:
    _VLLM_AVAILABLE = False

    # Type-annotation alias only (PEP 563: annotations are strings here).
    CacheDType = str  # type: ignore[misc,assignment]

    class _StubBase:
        "Subscriptable stand-in base class for use when vLLM is unavailable."

        def __class_getitem__(cls, _item):
            return cls

    class AttentionBackend(_StubBase):  # type: ignore[no-redef]
        pass

    class AttentionImpl(_StubBase):  # type: ignore[no-redef]
        pass

    class AttentionCGSupport:  # type: ignore[no-redef]
        UNIFORM_BATCH = "UNIFORM_BATCH"
        NEVER = "NEVER"

    class FlashAttentionMetadata(_StubBase):  # type: ignore[no-redef]
        pass

    class FullAttentionSpec(_StubBase):  # type: ignore[no-redef]
        pass

    class SlidingWindowSpec(_StubBase):  # type: ignore[no-redef]
        pass

    class FlashAttentionMetadataBuilder(_StubBase):  # type: ignore[no-redef]
        pass


def get_logger(name: str) -> logging.Logger:
    "Return a vLLM-scoped logger when available, or a standard logger otherwise."
    try:
        from vllm.logger import init_logger as _init_logger

        return _init_logger(name if name.split(".", 1)[0] == "vllm" else f"vllm.{name}")
    except Exception:
        return logging.getLogger(name)


def engine_places_kv_views() -> bool:
    "Whether the engine binds each layer a pre-placed cache view."
    if not _VLLM_AVAILABLE:
        return False
    try:
        from vllm.v1.kv_cache_interface import create_kv_cache_views  # noqa: F401
    except ImportError:
        return False
    return True
