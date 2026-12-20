# SPDX-License-Identifier: Apache-2.0
"Lifecycle helpers for the TKV vLLM integration."

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


# ── KV budget fallback ───────────────────────────────────────────────────────


def apply_kv_budget_fallback(profiled_bytes: int, vllm_config) -> int | None:
    "Return a KV budget estimate when profiling yields no usable value."
    if profiled_bytes > 0:
        return None
    try:
        import torch

        free_gpu_memory, _ = torch.cuda.mem_get_info()
        # We don't have init_snapshot/requested_memory directly here —
        # vllm_config.cache_config.gpu_memory_utilization gives the
        # intent. Conservative: take actual_free * gpu_memory_utilization
        # as an upper bound; the worker's enforce path will further trim.
        util = float(vllm_config.cache_config.gpu_memory_utilization)
        actual_free = int(free_gpu_memory * util)
        if actual_free > 0:
            logger.warning(
                "TKV: profiler reports %d KV bytes; falling back to "
                "%.2f GiB (free * gpu_memory_utilization=%.2f)",
                profiled_bytes,
                actual_free / 1024**3,
                util,
            )
            return actual_free
    except Exception as e:
        logger.warning("TKV: profiler-fallback failed: %s", e)
    return None


# ── Hybrid model block-size pre-flight ───────────────────────────────────────


def validate_hybrid_block_size(model, vllm_config) -> None:
    "Validate block-size compatibility for hybrid models."
    cfg = getattr(model, "config", None)
    is_hybrid = (
        bool(getattr(cfg, "mamba_layers", None))
        or bool(getattr(cfg, "linear_layer_ids", None))
        or "mamba" in str(type(model)).lower()
        or "hybrid" in str(type(model)).lower()
    )
    if not is_hybrid:
        return
    cc = vllm_config.cache_config
    sc = vllm_config.scheduler_config
    block_size = int(getattr(cc, "block_size", 0) or 0)
    mnbt = int(getattr(sc, "max_num_batched_tokens", 0) or 0)
    if block_size and mnbt and block_size > mnbt:
        suggested = ((block_size // 1024) + 1) * 1024
        raise RuntimeError(
            f"\n\nTURBO ATTENTION PRE-FLIGHT FAIL: hybrid model attention "
            f"block_size={block_size} exceeds --max-num-batched-tokens={mnbt}.\n"
            "\n"
            "Set:\n"
            f"    --max-num-batched-tokens {suggested}    (or higher)\n"
            "\n"
            "See docker/GOTCHAS.md for details.\n"
        )


# ── Prefill chunk wave-alignment advisory ────────────────────────────────────


def advise_prefill_chunk_wave_alignment(vllm_config) -> None:
    "Log when the configured prefill chunk is not wave-aligned."
    from tkv.kernels.cuda.prefill.verify_splits import sm_count
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        _turbo_attn_int8_requested,
        wave_aligned_prefill_chunk,
    )

    if not _turbo_attn_int8_requested():
        return  # the CuTeDSL route tiles the packed rows differently
    try:
        import torch

        from tkv.kernels.cuda.prefill.turbo_attn_int8 import DEFAULT_TILE

        sc = vllm_config.scheduler_config
        mc = vllm_config.model_config
        pc = vllm_config.parallel_config
        chunk = int(getattr(sc, "max_num_batched_tokens", 0) or 0)
        max_model_len = int(getattr(mc, "max_model_len", 0) or 0)
        h_q = int(mc.get_num_attention_heads(pc))
        h_kv = int(mc.get_num_kv_heads(pc))
        tile_m = int(DEFAULT_TILE["tile_m"])
        if chunk <= 0 or max_model_len <= 0 or h_q <= 0 or h_kv <= 0:
            return
        sm_count = sm_count(torch.device("cuda", torch.cuda.current_device()))
        aligned = wave_aligned_prefill_chunk(
            chunk,
            num_q_heads=h_q,
            num_kv_heads=h_kv,
            tile_m=tile_m,
            sm_count=sm_count,
            max_chunk=max_model_len,
        )
    except Exception as e:  # an advisory must never be able to fail a boot
        logger.debug("TKV prefill-chunk advisory skipped: %s", e)
        return
    if aligned == chunk:
        return
    ctas = -(-chunk * (h_q // h_kv) // tile_m) * h_kv
    logger.info(
        "TKV prefill chunk %d puts %d CTAs on %d SMs (%.2f waves) at H_q=%d "
        "per rank; --max-num-batched-tokens %d fills whole waves. Weigh that "
        "against the activation memory and KV pages a wider chunk reserves.",
        chunk,
        ctas,
        sm_count,
        ctas / sm_count,
        h_q,
        aligned,
    )


# ── MLA KV-dtype coupling pre-flight ─────────────────────────────────────────


def _model_has_mla_layer(model) -> bool:
    "Return whether the model contains an MLA attention module."
    from tkv.integrations.vllm.mla_impl import _is_mla_attn_module

    modules = getattr(model, "modules", None)
    if not callable(modules):
        return False
    for m in modules():
        if _is_mla_attn_module(m):
            return True
    return False


def validate_mla_kv_dtype(model, vllm_config) -> None:
    "Validate KV-cache dtype settings for MLA models."
    if not _model_has_mla_layer(model):
        return

    from tkv.integrations.vllm.constants import is_bypass_cache_dtype
    from tkv.integrations.vllm.mla_impl import tkv_mla_enabled

    cc = vllm_config.cache_config
    kv_cache_dtype = getattr(cc, "cache_dtype", None)

    if is_bypass_cache_dtype(kv_cache_dtype):
        logger.info(
            "TKV: MLA layers serve %s — the model's own uncompressed latent "
            "through vLLM's MLA backend. No codec, no calibration.",
            kv_cache_dtype,
        )
        return

    if tkv_mla_enabled():
        if kv_cache_dtype != "tkv":
            raise RuntimeError(
                "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: TKV_MLA_ENABLE=1 but "
                f"kv_cache_dtype={kv_cache_dtype!r} (not 'tkv') — the tkv MLA "
                "backend will NOT be selected and stock vLLM MLA would run with "
                "tkv KV-quant silently inactive.\n"
                "\n"
                "vLLM only consults the tkv MLA selector hook when\n"
                "kv_cache_dtype == 'tkv', so leaving it at its default ('auto')\n"
                "makes TKV_MLA_ENABLE=1 a silent no-op on MLA layers.\n"
                "\n"
                "Either:\n"
                "    - set --kv-cache-dtype tkv  (use the tkv MLA backend), or\n"
                "    - set TKV_MLA_ENABLE=0       (intentionally use stock MLA).\n"
                "\n"
                "See docker/GOTCHAS.md for details.\n"
            )
        return

    logger.warning(
        "TKV: MLA layers detected but TKV_MLA_ENABLE=0 — stock vLLM MLA "
        "in use, tkv KV-quant is INACTIVE on these layers. Set "
        "TKV_MLA_ENABLE=1 (and --kv-cache-dtype tkv) to enable tkv MLA "
        "KV-quant. (This is a valid choice; warning only.)"
    )
