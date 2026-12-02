# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Helpers for SGLang hybrid sliding-window layouts."

from __future__ import annotations

from typing import Any, NamedTuple

from tkv.errors import UnsupportedFeatureError
from tkv.integrations.sglang._adapter import core_window
from tkv.integrations.sglang._args import runner_args


class Geometry(NamedTuple):
    """The heads one attention kind serves, per tensor-parallel rank."""

    num_q_heads: int
    num_kv_heads: int
    head_dim: int


def full_geometry(runner: Any, attn_tp: int) -> Geometry:
    mc = runner.model_config
    return Geometry(mc.get_num_attention_heads(attn_tp), mc.get_num_kv_heads(attn_tp), mc.head_dim)


def swa_geometry(runner: Any, attn_tp: int) -> Geometry:
    "The head geometry of sliding-window layers."
    mc = runner.model_config
    swa_q = getattr(getattr(mc, "hf_text_config", None), "swa_num_attention_heads", None)
    kv_heads, head_dim = _swa_kv_shape(mc, attn_tp)
    return Geometry(
        max(1, int(swa_q) // attn_tp) if swa_q else mc.get_num_attention_heads(attn_tp),
        kv_heads,
        head_dim,
    )


def _swa_kv_shape(mc: Any, attn_tp: int) -> tuple[int, int]:
    return mc.get_swa_num_kv_heads(attn_tp), int(getattr(mc, "swa_head_dim", None) or mc.head_dim)


def kv_shape_of(runner: Any, layer_id: int, attn_tp: int) -> tuple[int, int]:
    """``(num_kv_heads, head_dim)`` of layer ``layer_id``'s KV."""
    mc = runner.model_config
    if is_hybrid_swa(runner) and int(layer_id) in set(mc.swa_attention_layer_ids):
        return _swa_kv_shape(mc, attn_tp)
    return mc.get_num_kv_heads(attn_tp), mc.head_dim


def is_hybrid_swa(runner: Any) -> bool:
    """Whether SGLang resolved the model to its two-pool sliding-window layout."""
    return bool(getattr(getattr(runner, "model_config", None), "is_hybrid_swa", False))


def layer_range(runner: Any) -> tuple[int, int]:
    """``(start, end)`` of the layer ids the runner serves."""
    li = runner.layer_info
    start = int(li.start_layer)
    return start, int(li.end_layer) or (start + int(li.num_effective_layers))


def layer_split(model_config: Any, start: int, end: int) -> tuple[list[int], list[int]]:
    """``(full_attention_ids, swa_ids)`` of the layers in ``[start, end)``."""
    full = sorted(int(i) for i in model_config.full_attention_layer_ids if start <= int(i) < end)
    swa = sorted(int(i) for i in model_config.swa_attention_layer_ids if start <= int(i) < end)
    return full, swa


def window_of(runner: Any) -> int:
    "The sliding-window size reported by the runner."
    window = core_window(getattr(runner, "sliding_window_size", None))
    if window is None:
        raise UnsupportedFeatureError(
            "TKV (SGLang): SGLang resolved the model to its hybrid sliding-window layout but "
            "reports no sliding window (runner.sliding_window_size is unset)"
        )
    return window


def pools_bytes(runner: Any, full_cell: int, swa_cell: int) -> int:
    """The bytes both pools hold, at ``full_cell`` and ``swa_cell`` bytes per
    token slot: the budget the recent ring's share is capped against."""
    return (
        int(runner.max_total_num_tokens) * full_cell
        + int(runner.swa_max_total_num_tokens) * swa_cell
    )


def refuse_unserved_layout(runner: Any, full_ids: list[int], swa_ids: list[int]) -> None:
    "Raise an error for unsupported hybrid sliding-window layouts."
    if not full_ids:
        raise UnsupportedFeatureError(
            "TKV (SGLang): every attention layer of this model is sliding-window, which "
            "SGLang serves from a token-level pool (PureSWATokenToKVPoolAllocator) that "
            "the paged codec cache does not stand behind. Serve it with --kv-cache-dtype auto."
        )
    if not swa_ids:
        raise UnsupportedFeatureError(
            "TKV (SGLang): SGLang resolved the model to its hybrid sliding-window layout "
            "but lists no sliding-window layer"
        )
    if getattr(runner_args(runner), "speculative_algorithm", None) is not None:
        raise UnsupportedFeatureError(
            "TKV (SGLang): speculative decoding on a sliding-window model is not wired "
            "(the draft worker runs its own backend over the two-pool layout, and a verify "
            "step's window is not applied). Serve it without --speculative-algorithm."
        )
