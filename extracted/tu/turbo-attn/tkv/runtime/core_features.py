# SPDX-License-Identifier: Apache-2.0
"Per-layer attention feature state for TKVCore."

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch

from tkv.rel_bias import rel_bias_form


@dataclass
class PerLayerFeatures:
    "Optional attention feature configuration for a single layer."

    # ── Attention sinks (gpt-oss, DeepSeek variants) ─────────────────
    attn_sink: torch.Tensor | None = None

    # ── RoPE-split geometry (MLA, future rope-passthrough) ───────────
    rope_head_dim: int = 0

    # ── MLA-specific ─────────────────────────────────────────────────
    is_mla: bool = False
    kv_lora_rank: int = 0
    qk_rope_head_dim: int = 0
    qk_nope_head_dim: int = 0

    # ── Attention-variant per-layer state ─────────────────────────────
    #
    # Per-layer knobs for alibi / soft-cap attention variants. Default
    # ``None`` / ``0.0`` means "not configured", at which point callers
    # fall through to ``getattr(impl, ...)``.
    alibi_slopes: torch.Tensor | None = None
    logits_soft_cap: float = 0.0


# ── Runtime accessor helpers ────────────────────────────────────────
#
# Pure functions that runtime modules call instead of reaching into
# engine-specific impl attributes. All accept the ``core`` (typed as
# Any to avoid a circular import with ``tkv.runtime.attention``) and
# return the engine-agnostic view. Return no-op values when a feature
# is not populated.


def get_attn_sink(core: Any) -> torch.Tensor | None:
    "Return the per-head attention-sink tensor, if present."
    feats = getattr(core, "features", None)
    if feats is None:
        return None
    return feats.attn_sink


def has_rope_passthrough(core: Any) -> bool:
    "Return whether this layer has a RoPE passthrough tail."
    feats = getattr(core, "features", None)
    if feats is None:
        return False
    return feats.rope_head_dim > 0


def is_mla_layer(core: Any) -> bool:
    """Return True iff this layer uses the MLA shared-KV codec."""
    feats = getattr(core, "features", None)
    if feats is None:
        return False
    return feats.is_mla


def get_alibi_slopes(core: Any, impl_fallback: Any = None) -> torch.Tensor | None:
    "Return per-layer ALiBi slopes, falling back to the implementation."
    feats = getattr(core, "features", None)
    if feats is not None and feats.alibi_slopes is not None:
        return feats.alibi_slopes
    return getattr(impl_fallback, "alibi_slopes", None)


def get_logits_soft_cap(core: Any, impl_fallback: Any = None) -> float:
    "Return the per-layer logits soft cap, falling back to the implementation."
    feats = getattr(core, "features", None)
    if feats is not None and feats.logits_soft_cap != 0.0:
        return float(feats.logits_soft_cap)
    return float(getattr(impl_fallback, "logits_soft_cap", 0.0) or 0.0)


def slopes_tensor(slopes: Any) -> torch.Tensor | None:
    "Convert ALiBi slopes to an fp32 tensor, or return None."
    if slopes is None or len(slopes) == 0:
        return None
    return torch.as_tensor(slopes, dtype=torch.float32)


def layer_score_mods(
    core: Any, impl: Any, device: torch.device
) -> tuple[float, torch.Tensor | None]:
    "Return the layer's soft cap and device-ready ALiBi slopes."
    cached = getattr(impl, "_score_mods", None)
    if cached is not None and cached[0] == device:
        return cached[1], cached[2]
    cap = get_logits_soft_cap(core, impl)
    slopes = get_alibi_slopes(core, impl)
    slopes = slopes_tensor(slopes)
    if slopes is not None:
        slopes = slopes.to(device).contiguous()
    if impl is not None:
        impl._score_mods = (device, cap, slopes)
    return cap, slopes


def score_mod_kwargs(core: Any, impl: Any, device: torch.device) -> dict[str, Any]:
    "Return score-modification keyword arguments for a kernel launcher."
    cap, slopes = layer_score_mods(core, impl, device)
    out: dict[str, Any] = {}
    if cap:
        out["softcap"] = cap
    if slopes is not None:
        out["alibi_slopes"] = slopes
    # The call's relative bias rides on the layer's impl like its sink does
    # (``impl._attn_sink``): the engine sets it before the step's attention and every
    # kernel launched for the layer reads it from here. Never cached with the static mods.
    rel_bias = getattr(impl, "_rel_bias", None)
    if rel_bias is not None:
        out["rel_bias"] = rel_bias
    return out


def score_mod_fingerprint_fields(core: Any, impl: Any) -> tuple:
    "Return soft-cap and ALiBi fields for a kernel-shape fingerprint."
    cap = get_logits_soft_cap(core, impl)
    slopes = get_alibi_slopes(core, impl)
    out: tuple = ()
    if cap:
        out += ("softcap", cap)
    if slopes is not None and len(slopes) > 0:
        out += ("alibi",)
    rel_bias = getattr(impl, "_rel_bias", None)
    if rel_bias is not None:
        # The per-distance form is a build of its own: a shape fingerprint names which one a launch took.
        out += ("relbias", "logits") if rel_bias_form(rel_bias) == 2 else ("relbias",)
    return out


# ── Adapter population helpers ──────────────────────────────────────
#
# Engine adapters call these at layer-instance construction. Using
# duck-typed attribute access keeps this file free of any vllm /
# sglang imports.


def _parse_layer_idx_set(env_value: str) -> set[int]:
    "Parse layer indices from a space- or comma-separated string."
    if not env_value:
        return set()
    out: set[int] = set()
    for tok in env_value.replace(",", " ").split():
        tok = tok.strip()
        if not tok:
            continue
        try:
            out.add(int(tok))
        except ValueError:
            continue
    return out


def populate_from_vllm_impl(
    features: PerLayerFeatures,
    attn_module: Any,
    env_overrides: dict[str, str] | None = None,
    *,
    layer_idx: int | None = None,
) -> PerLayerFeatures:
    "Populate per-layer features from a duck-typed attention module."
    # SGLang names the soft cap ``logit_cap``; vLLM impls name it ``logits_soft_cap``.
    cap = getattr(attn_module, "logits_soft_cap", None) or getattr(attn_module, "logit_cap", None)
    features.logits_soft_cap = float(cap or 0.0)
    features.alibi_slopes = slopes_tensor(getattr(attn_module, "alibi_slopes", None))

    # Attention sinks — accept both naming conventions.
    sink = getattr(attn_module, "sinks", None)
    if sink is None:
        sink = getattr(attn_module, "attn_sink", None)
    if sink is not None:
        features.attn_sink = sink

    # MLA geometry — all three attributes come together.
    kv_lora_rank = getattr(attn_module, "kv_lora_rank", 0) or 0
    qk_rope = getattr(attn_module, "qk_rope_head_dim", 0) or 0
    qk_nope = getattr(attn_module, "qk_nope_head_dim", 0) or 0
    if kv_lora_rank > 0 or qk_rope > 0 or qk_nope > 0:
        features.is_mla = kv_lora_rank > 0
        features.kv_lora_rank = int(kv_lora_rank)
        features.qk_rope_head_dim = int(qk_rope)
        features.qk_nope_head_dim = int(qk_nope)
        if qk_rope > 0:
            features.rope_head_dim = int(qk_rope)

    return features


def populate_from_sglang_layer(
    features: PerLayerFeatures,
    layer_desc: Any,
    env_overrides: dict[str, str] | None = None,
    *,
    layer_idx: int | None = None,
) -> PerLayerFeatures:
    "Populate per-layer features from a duck-typed SGLang layer descriptor."
    if layer_idx is None:
        layer_idx = getattr(layer_desc, "layer_id", None)
    # SGLang's layer-desc surface is close enough to vLLM's that the
    # vLLM populator covers it verbatim. We split the two entry points
    # so each engine has a clear named hook and the two can diverge
    # later without churning callers.
    return populate_from_vllm_impl(features, layer_desc, env_overrides, layer_idx=layer_idx)
