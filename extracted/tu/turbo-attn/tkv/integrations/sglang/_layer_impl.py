# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The duck-typed ``impl`` the attend wrappers read per-layer state from."""

from __future__ import annotations

from typing import Any

import torch

from tkv.errors import TkvConfigError
from tkv.integrations.sglang.pool import TkvPool


class _LayerImplAdapter:
    "Adapt layer state for attention wrappers."

    def __init__(self, pool: TkvPool, layer: Any) -> None:
        self._layer_name = getattr(layer, "layer_name", f"layer.{layer.layer_id}")
        self._layer_idx = layer.layer_id
        self.alibi_slopes = getattr(layer, "alibi_slopes", None)
        self.logits_soft_cap = float(getattr(layer, "logit_cap", 0.0) or 0.0)
        # fp32 per-head attention sinks on the layer's device, read by the attend
        # kernels as ``impl._attn_sink``; None for a model without sinks.
        self._attn_sink: torch.Tensor | None = None
        self._attn_sink_src: torch.Tensor | None = None

    def bind_sink(self, sinks: torch.Tensor, num_heads: int) -> None:
        """Cache ``sinks`` as the layer's fp32 sink, once per source tensor."""
        if sinks is self._attn_sink_src:
            return
        if sinks.dim() != 1 or sinks.shape[0] != num_heads:
            raise TkvConfigError(
                f"TKV (SGLang): layer {self._layer_idx} passes sinks of shape "
                f"{tuple(sinks.shape)} but serves {num_heads} query heads on this rank"
            )
        self._attn_sink_src = sinks
        self._attn_sink = sinks.detach().to(dtype=torch.float32).contiguous()
