# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Validate calibration-store geometry and compatibility with served models."

from __future__ import annotations

import base64
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: The oldest calibration store version this runtime accepts. A store below it
#: is refused at load; it must be recalibrated, or replaced by a store at this
#: version or later.
MIN_STORE_VERSION = 59

#: Keys a model config may use for the head dim of a second layer kind
#: (models whose full and sliding layers differ in width).
_EXTRA_HEAD_DIM_KEYS = ("global_head_dim", "full_attention_head_dim", "swa_head_dim")

_RECALIBRATE = (
    "Recalibrate with `python -m tkv.auto_calibrate --model <model> --output <file>`, "
    f"or use a v{MIN_STORE_VERSION}+ store fitted on this model."
)


def refuse_old_store(store: Any, path: str) -> None:
    "Raise if the store schema version is below the minimum."
    from tkv.bundle.schema import SCHEMA_VERSION

    got = store.get("schema_version") if isinstance(store, Mapping) else None
    if isinstance(got, int) and not isinstance(got, bool) and got < MIN_STORE_VERSION:
        raise RuntimeError(
            f"TKV calibration file {path} is not a schema-v{SCHEMA_VERSION} calibration store "
            f"(schema_version={got}): this runtime accepts v{MIN_STORE_VERSION} or later only. "
            f"There are no migrations: regenerate it. {_RECALIBRATE}{_restamp_hint(got)} "
            f"A v{got} file is never served."
        )


def _restamp_hint(got: int) -> str:
    "Return a re-stamping hint for supported older stores."
    if got in (57, 58):
        return f" A v{got} store can instead be re-stamped with scripts/restamp_store.py."
    return ""


@dataclass(frozen=True)
class ModelGeometry:
    "Geometry requirements for a calibration store's model."

    num_layers: int
    num_kv_heads: int
    head_dims: frozenset[int]
    full_attention_layers: frozenset[int] | None = None
    sliding_attention_layers: frozenset[int] | None = None
    num_kv_shared_layers: int = 0


def _as_dict(cfg: Any) -> dict:
    if isinstance(cfg, Mapping):
        return dict(cfg)
    to_dict = getattr(cfg, "to_dict", None)
    if callable(to_dict):
        return dict(to_dict())
    return dict(vars(cfg))


def geometry_from_hf_config(cfg: Any) -> ModelGeometry:
    """The geometry of an HF model config (a dict, a ``PretrainedConfig``, or a
    multimodal wrapper whose ``text_config`` holds the language model)."""
    top = _as_dict(cfg)
    text = top.get("text_config")
    t = _as_dict(text) if text is not None else top
    heads = int(t["num_attention_heads"])
    kv = int(t.get("num_key_value_heads") or heads)
    head_dim = t.get("head_dim") or t.get("kv_channels") or int(t["hidden_size"]) // heads
    dims = {int(head_dim)} | {int(t[k]) for k in _EXTRA_HEAD_DIM_KEYS if t.get(k)}
    full = sliding = None
    kinds = t.get("layer_types")
    if isinstance(kinds, list) and kinds:
        full = frozenset(i for i, k in enumerate(kinds) if k == "full_attention")
        sliding = frozenset(i for i, k in enumerate(kinds) if k == "sliding_attention")
    num_loops = max(1, int(t.get("num_loops") or 1))
    return ModelGeometry(
        num_layers=int(t["num_hidden_layers"]) * num_loops,
        num_kv_heads=kv,
        head_dims=frozenset(dims),
        full_attention_layers=full,
        sliding_attention_layers=sliding,
        num_kv_shared_layers=int(t.get("num_kv_shared_layers") or 0),
    )


#: The second layer kind's head-dim key a kernel bake plans, and the config key naming
#: how many KV heads those layers carry. Gemma 4 31B: 16 KV heads at head_dim 256 on its
#: sliding layers, 4 at global_head_dim 512 on its full layers. When the second key is
#: absent the second kind shares the model's ``num_key_value_heads`` (Gemma 4 E2B: 1).
_PLANNED_EXTRA_WIDTHS = {"global_head_dim": "num_global_key_value_heads"}


def attention_variants(cfg: Any) -> list[tuple[int, int]]:
    "Return the distinct attention head-dimension and KV-head pairs in a config."
    top = _as_dict(cfg)
    text = top.get("text_config")
    t = _as_dict(text) if text is not None else top

    def field(key: str) -> Any:
        # A multimodal wrapper may state a field on itself rather than its text config.
        return t.get(key) or top.get(key)

    heads = int(field("num_attention_heads"))
    kv = int(field("num_key_value_heads") or heads)
    head_dim = int(field("head_dim") or field("kv_channels") or int(field("hidden_size")) // heads)
    pairs = {(head_dim, kv)}
    for key, kv_key in _PLANNED_EXTRA_WIDTHS.items():
        extra = field(key)
        if extra and int(extra) != head_dim:
            pairs.add((int(extra), int(field(kv_key) or kv)))
    return sorted(pairs)


def geometry_of(model: Any) -> ModelGeometry:
    """``model`` as a :class:`ModelGeometry`: one already, an HF config (dict or
    object), or a model directory holding ``config.json``."""
    if isinstance(model, ModelGeometry):
        return model
    if isinstance(model, (str, os.PathLike)):
        cfg_path = os.path.join(os.fspath(model), "config.json")
        if os.path.exists(cfg_path):
            with open(cfg_path, encoding="utf-8") as fh:
                return geometry_from_hf_config(json.load(fh))
        # A hub id: its config, from the local cache only (no download here).
        from transformers import AutoConfig

        return geometry_from_hf_config(
            AutoConfig.from_pretrained(os.fspath(model), local_files_only=True)
        )
    return geometry_from_hf_config(model)


def try_geometry_of(model: Any) -> ModelGeometry | None:
    "Return model geometry, or None when it cannot be read."
    if model is None:
        return None
    try:
        return geometry_of(model)
    except (OSError, KeyError, TypeError, ValueError, ImportError, json.JSONDecodeError):
        return None


def _int(v: Any) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _layer_dims(store: Mapping) -> dict[str, int]:
    """Each layer's head dim: its own record in any entry, else the model's."""
    model = store.get("model") or {}
    base = _int(model.get("head_dim"))
    out: dict[str, int] = {}
    for entry in (store.get("calibrations") or {}).values():
        for lid, block in (entry.get("layers") or {}).items():
            d = _int((block or {}).get("head_dim"))
            if d:
                out.setdefault(str(lid), d)
    for lid in model.get("full_attention_layers") or []:
        if base:
            out.setdefault(str(lid), base)
    return out


def _cell_violations(where: str, bw: int, cell: Mapping) -> list[str]:
    out = []
    want_c = 1 << bw
    cen, bnd = cell.get("centroids") or [], cell.get("boundaries")
    if len(cen) != want_c:
        out.append(f"{where}.centroids: expected {want_c} (= 2**{bw}), got {len(cen)}")
    if bnd is not None and len(bnd) != want_c - 1:
        out.append(f"{where}.boundaries: expected {want_c - 1} (= 2**{bw} - 1), got {len(bnd)}")
    return out


def geometry_violations(store: Mapping) -> list[str]:
    "Return geometry violations within the store."
    out: list[str] = []
    model = store.get("model") or {}
    heads, base_dim = _int(model.get("num_kv_heads")), _int(model.get("head_dim"))
    if not heads or heads <= 0:
        out.append(
            f"model.num_kv_heads: expected a positive int, got {model.get('num_kv_heads')!r}"
        )
    if not base_dim or base_dim <= 0:
        out.append(f"model.head_dim: expected a positive int, got {model.get('head_dim')!r}")
    layers = model.get("full_attention_layers") or []
    bad = [x for x in layers if _int(x) is None or x < 0]
    if bad:
        out.append(f"model.full_attention_layers: expected non-negative ints, got {bad}")
    if len(set(map(str, layers))) != len(layers):
        out.append("model.full_attention_layers: expected distinct layer ids, got duplicates")
    dims = _layer_dims(store)
    for key, entry in (store.get("calibrations") or {}).items():
        for lid, block in (entry.get("layers") or {}).items():
            for ck, cell in (block or {}).items():
                if "_bits_" not in ck or not isinstance(cell, dict):
                    continue
                bw = _int(cell.get("bit_width")) or int(ck.rsplit("_", 1)[1])
                if not 1 <= bw <= 8:
                    out.append(
                        f"calibrations[{key}].layers[{lid}].{ck}: expected width 1..8, got {bw}"
                    )
                    continue
                out += _cell_violations(f"calibrations[{key}].layers[{lid}].{ck}", bw, cell)
        for side, per_layer in (entry.get("per_channel_scales") or {}).items():
            for lid, vec in (per_layer or {}).items():
                want = dims.get(str(lid), base_dim)
                padded = _int(((entry.get("layers") or {}).get(str(lid)) or {}).get("padded_dim"))
                n = len(vec) if isinstance(vec, list) else None
                if want and n not in (want, padded):
                    out.append(
                        f"calibrations[{key}].per_channel_scales.{side}[{lid}]: "
                        f"expected {want} channels (the layer's head_dim), got {n}"
                    )
    for bkey, basis in (store.get("bases") or {}).items():
        pre = basis.get("pre") if isinstance(basis, dict) else None
        if not pre:
            continue
        if basis.get("dtype", "float32") != "float32":
            out.append(f"bases[{bkey}].dtype: expected 'float32', got {basis.get('dtype')!r}")
        for lid, sides in pre.items():
            d = dims.get(str(lid), base_dim)
            want = [heads, d, d]
            for side, blob in (sides or {}).items():
                where = f"bases[{bkey}].pre[{lid}].{side}"
                shape = list(blob.get("shape") or [])
                if shape != want:
                    out.append(
                        f"{where}.shape: expected {want} (num_kv_heads, head_dim, head_dim), "
                        f"got {shape}"
                    )
                    continue
                try:
                    nbytes = len(base64.b64decode(blob.get("b64") or ""))
                except (ValueError, TypeError):
                    out.append(f"{where}.b64: not valid base64")
                    continue
                if nbytes != 4 * heads * d * d:
                    out.append(
                        f"{where}.b64: expected {4 * heads * d * d} bytes "
                        f"(fp32 {want}), got {nbytes}"
                    )
    return out


def model_violations(store: Mapping, model: ModelGeometry) -> list[str]:
    """Every way ``store`` does not fit ``model``, naming field and values."""
    out: list[str] = []
    m = store.get("model") or {}
    heads = _int(m.get("num_kv_heads"))
    if heads != model.num_kv_heads:
        out.append(f"model.num_kv_heads: the model has {model.num_kv_heads}, the store {heads}")
    for lid, d in sorted(_layer_dims(store).items(), key=lambda kv: int(kv[0])):
        if d not in model.head_dims:
            out.append(
                f"layer {lid} head_dim: the model has {sorted(model.head_dims)}, the store {d}"
            )
    stored = {
        "full_attention_layers": [int(x) for x in m.get("full_attention_layers") or []],
        "sliding_attention_layers": [int(x) for x in m.get("sliding_attention_layers") or []],
    }
    for name, ids in stored.items():
        beyond = [i for i in ids if i >= model.num_layers]
        if beyond:
            out.append(
                f"model.{name}: the model has {model.num_layers} layers (0..{model.num_layers - 1}), "
                f"the store names {beyond}"
            )
        kinds = getattr(model, name)
        if kinds is not None:
            wrong = sorted(set(ids) - kinds - {i for i in ids if i >= model.num_layers})
            if wrong:
                out.append(
                    f"model.{name}: the model's {name.replace('_', ' ')} are {sorted(kinds)}, "
                    f"the store also names {wrong}"
                )
            # The other direction. A store fitted on a shallower or differently
            # laid-out stack names only layers this model also has, so the check
            # above passes it; the layers it never saw would then serve default
            # codebooks (SGLang's pool keeps them without a word) or fail at the
            # first per-layer apply, after the weights are on the card.
            owned_below = model.num_layers - model.num_kv_shared_layers
            uncovered = sorted(i for i in kinds - set(ids) if i < owned_below)
            if uncovered:
                out.append(
                    f"model.{name}: the model's {name.replace('_', ' ')} are {sorted(kinds)}, "
                    f"the store has no entry for {uncovered}"
                )
    return out


def refuse(problems: list[str], path: str, what: str) -> None:
    "Raise an error if problems are present."
    if not problems:
        return
    head = "\n  ".join(problems[:20])
    more = f"\n  ... and {len(problems) - 20} more" if len(problems) > 20 else ""
    raise RuntimeError(
        f"TKV calibration file {path} does not match {what} "
        f"({len(problems)} problem(s)). {_RECALIBRATE}\n  {head}{more}"
    )


def refuse_model_mismatch(store: Mapping, path: str, model: Any) -> None:
    "Raise if the store does not fit the model."
    refuse(model_violations(store, geometry_of(model)), path, "the served model")
