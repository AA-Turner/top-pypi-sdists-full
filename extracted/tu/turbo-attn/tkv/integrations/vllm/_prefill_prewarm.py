# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Prewarm vLLM prefill kernels for served codec layers."

from __future__ import annotations

from typing import Any

from tkv.engine import BootPlan, prewarm
from tkv.integrations.vllm._recent_ring import _kv_block_size, _tkv_modules
from tkv.integrations.vllm._vllm_compat import get_logger
from tkv.runtime.attend.engine_prewarm import PrewarmLayer

logger = get_logger(__name__)


def prewarm_prefill(plan: BootPlan, worker: Any, model: Any) -> None:
    """Warm the prefill kernels and int8 split chooser for ``model``'s layers."""
    try:
        import torch

        # A CUDA build with no visible device raises from the capture query.
        if torch.cuda.is_available() and torch.cuda.is_current_stream_capturing():
            return
        device = worker.device
        layers, page_size, mtp = [], None, None
        for module, impl in _tkv_modules(model):
            impl._ensure_one_time_init(module)
            core = impl._get_core(device)
            layers.append(
                PrewarmLayer.from_core(core, sliding_window=impl._sliding_window_scalar, impl=impl)
            )
            page_size = page_size or _kv_block_size(module)
            if getattr(impl, "_mtp_enabled", False):
                mtp = int(getattr(impl, "_mtp_block_m", 0) or 0)
        if not layers:
            return
    except Exception as e:  # noqa: BLE001 - a warm must never break a servable boot
        logger.warning("TKV prefill prewarm (vLLM) failed: %s", e)
        return
    prewarm(
        plan,
        lambda: layers,
        device=device,
        dtype=worker.vllm_config.model_config.dtype,
        mtp_block_m=mtp,
        page_size=page_size,
    )
