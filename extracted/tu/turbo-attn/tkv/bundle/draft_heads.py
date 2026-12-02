# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Default draft-head layer templates and calibration helpers."

from __future__ import annotations

from typing import Any

from tkv.bundle.schema import served_layers

# Model-family → list of draft-head pattern entries to add at migration time.
# Each entry is what gets appended to a store entry's "draft_head_layers".
#
# Pattern is matched case-insensitively as a *substring* in the layer name.
# Order matters when multiple entries could apply (first match wins at runtime).
#
# To add support for a new family: add an entry here. The migration will
# pick the entry that matches the model name (case-insensitive substring).
_DRAFT_HEAD_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    # Qwen3-Next / Qwen3.5 / Qwen3.6 MTP. Engines name the head's attention
    # under prefixes like "model.mtp.layers.0.self_attn.attn" or
    # "language_model.model.mtp.layers.0.self_attn.attn".
    # Pattern is matched as a case-insensitive substring against the
    # layer_name (e.g. "model.mtp.layers.0.self_attn.attn" or
    # "mtp.layers.0.self_attn.attn"). Use UN-anchored substrings so
    # both prefixed (".mtp.") and bare ("mtp.") layer-name forms match;
    # anchoring ".mtp." silently fails to match bare "mtp.layers.0..."
    # names that some configs use.
    "qwen3": [
        {
            "pattern": "mtp.",
            "kind": "mtp",
            # alias_to_layer filled in by migrator from full_attention_layers
            "alias_to_layer": None,
            "centroids": None,
            "per_channel_scales": None,
            "bits": None,
        }
    ],
    # DeepSeek-V3 / DeepSeek-MTP. Similar prefix pattern.
    "deepseek": [
        {
            "pattern": "mtp.",
            "kind": "mtp",
            "alias_to_layer": None,
            "centroids": None,
            "per_channel_scales": None,
            "bits": None,
        }
    ],
    # Llama-Eagle / MiniCPM-Eagle / Eagle2-VL family. Engines name eagle
    # heads with "eagle" or "draft_model" in the layer prefix.
    "eagle": [
        {
            "pattern": "eagle",
            "kind": "eagle",
            "alias_to_layer": None,
            "centroids": None,
            "per_channel_scales": None,
            "bits": None,
        },
        {
            "pattern": "draft_model.",
            "kind": "eagle",
            "alias_to_layer": None,
            "centroids": None,
            "per_channel_scales": None,
            "bits": None,
        },
    ],
}


def _pick_template_for_model(model_name: str) -> list[dict[str, Any]]:
    """Pick the appropriate draft-head template for the store's model."""
    name_lc = (model_name or "").lower()
    # Specific matches first (more specific patterns before generic).
    if "qwen" in name_lc:
        return _DRAFT_HEAD_TEMPLATES["qwen3"]
    if "deepseek" in name_lc:
        return _DRAFT_HEAD_TEMPLATES["deepseek"]
    if "eagle" in name_lc or "llama" in name_lc:
        # Llama families with eagle heads
        return _DRAFT_HEAD_TEMPLATES["eagle"]
    # Default: cover both mtp and eagle patterns so the store works on any
    # conventionally-named draft-head model.
    return _DRAFT_HEAD_TEMPLATES["qwen3"] + _DRAFT_HEAD_TEMPLATES["eagle"]


def alias_target(store: dict[str, Any]) -> int | None:
    """The layer every draft head aliases: the store's last served
    full-attention layer, or ``None`` when it serves none."""
    full_attn = [int(x) for x in served_layers(store)]
    return max(full_attn) if full_attn else None


def default_draft_head_layers(store: dict[str, Any], entry: dict[str, Any]) -> list[dict] | None:
    "Build the draft-head layer table for an entry, or return None when its alias layer or calibration data is unavailable."
    target = alias_target(store)
    if target is None:
        return None
    block = (entry.get("layers") or {}).get(str(target))
    pcs = entry.get("per_channel_scales") or {}
    k_pcs = (pcs.get("k") or {}).get(str(target))
    v_pcs = (pcs.get("v") or {}).get(str(target))
    if block is None or k_pcs is None or v_pcs is None:
        return None
    templates = _pick_template_for_model((store.get("model") or {}).get("path", ""))
    return [
        {
            **dict(tmpl),
            "alias_to_layer": target,
            "centroids": block,
            "per_channel_scales": {"k": k_pcs, "v": v_pcs},
        }
        for tmpl in templates
    ]


def stamp_meta(store: dict[str, Any], target: int, note: str) -> None:
    store.setdefault("model", {}).setdefault(
        "draft_head_meta",
        {
            "alias_target": target,
            "source_full_attn_count": len(store["model"].get("full_attention_layers") or []),
            "note": note,
        },
    )


def file_default_draft_heads(store: dict[str, Any]) -> list[str]:
    "Add default draft-head tables to eligible store entries in place and return the keys updated."
    target = alias_target(store)
    if target is None:
        return []
    filed = []
    for key, entry in (store.get("calibrations") or {}).items():
        if entry.get("draft_head_layers"):
            continue
        specs = default_draft_head_layers(store, entry)
        if specs is None:
            continue
        entry["draft_head_layers"] = specs
        filed.append(key)
    if filed:
        stamp_meta(
            store,
            target,
            "draft_head_layers filed at load (the store carries none), with inline "
            "cells and scales copied from alias_to_layer in each entry",
        )
    return filed
