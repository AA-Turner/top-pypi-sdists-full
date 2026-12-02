# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Loader interfaces for materializing key and value tiles in attention kernels."

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from tkv.kernels.loaders.loader import (
    BypassDecodeLoader,
    BypassLoader,
    DecodeLoader,
    HybridLoader,
    PrefillLoader,
    TkvDecodeLoader,
    TkvLoader,
)


@runtime_checkable
class PrefillLoaderFill(Protocol):
    "Protocol for a CuTeDSL prefill loader fill function."

    def __call__(self, *args: Any, **kwargs: Any) -> None: ...


__all__ = [
    "PrefillLoader",
    "TkvLoader",
    "HybridLoader",
    "BypassLoader",
    "DecodeLoader",
    "TkvDecodeLoader",
    "BypassDecodeLoader",
    "PrefillLoaderFill",
]
