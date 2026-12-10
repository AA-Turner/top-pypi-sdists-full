# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compute checkpoint fingerprints for calibration stores."

from __future__ import annotations

import json
import os
from typing import Any

#: The model-block key holding the stamp. Spelled identically on the consumer
#: side; a store is the only thing the two share, so the key is the contract.
FINGERPRINT_KEY = "fingerprint"

#: Every field a stamp records, each one a thing that changes which centroids
#: are correct:
#:
#: ``model_name``
#:     The checkpoint directory's basename. Two fine-tunes of one base can ship
#:     byte-identical configs and identical weight shapes; the name is then the
#:     only cheap thing separating them.
#: ``architectures``, ``num_hidden_layers``, ``num_attention_heads``,
#: ``num_key_value_heads``, ``head_dim``, ``hidden_size``
#:     The stack and shape the fit ran against. A per-channel scale vector is
#:     indexed by head-dim channel and a per-layer table by layer, so these
#:     dims ARE the store's coordinate system.
#: ``kv_lora_rank``, ``qk_rope_head_dim`` (MLA only, absent otherwise)
#:     The MLA latent is the tensor an MLA store quantises; its width is the
#:     codec's channel count.
#: ``weight_quant``
#:     Weight quantisation propagates its error into every activation, so the
#:     K/V distribution an exl3 checkpoint emits is not the one its bf16 twin
#:     emits, and the centroids that minimise error on one do not minimise it
#:     on the other.
#: ``dtype``
#:     The dtype K/V arrives in bounds its dynamic range, which is what the
#:     per-channel scales normalise.
#: ``weight_bytes``
#:     A cheap proxy for "the weights at this path changed" -- the one field
#:     that notices a checkpoint replaced IN PLACE under an unchanged name. A
#:     digest of the weights would be exact and is a multi-terabyte read at
#:     every fit; the proxy's imprecision cuts the safe way, because a
#:     same-values-different-storage rewrite causes a false REFUSAL downstream
#:     and never a false acceptance.
#: ``weights_sample``
#:     A digest of a fixed sample of the weight BYTES (:func:`_weights_sample`).
#:     The one field that tells a checkpoint from a fine-tune of it that keeps
#:     its config, quantisation and file sizes, where every other field agrees.
#:     It is what lets a store be found for a checkpoint mounted under another
#:     directory name (:func:`identity_matches`).
FIELDS: tuple[str, ...] = (
    "model_name",
    "architectures",
    "num_hidden_layers",
    "num_loops",
    "num_attention_heads",
    "num_key_value_heads",
    "head_dim",
    "hidden_size",
    "kv_lora_rank",
    "qk_rope_head_dim",
    "weight_quant",
    "dtype",
    "weight_bytes",
    "weights_sample",
)

#: Bytes read from each weight file for :func:`_weights_sample`.
_SAMPLE_BYTES = 1 << 20

#: Suffixes counted into ``weight_bytes``.
_WEIGHT_SUFFIXES = frozenset({".safetensors", ".bin", ".pt", ".pth", ".gguf"})


def _weight_bytes(model_dir: str) -> int | None:
    "Return the total size of checkpoint weight files, or None if unreadable."
    try:
        total = 0
        with os.scandir(model_dir) as entries:
            for entry in entries:
                if os.path.splitext(entry.name)[1].lower() in _WEIGHT_SUFFIXES:
                    total += entry.stat().st_size
        return total
    except OSError:
        return None


def _weights_sample(model_dir: str) -> str | None:
    "Hash sampled tensor data from each weight file, or return None if unavailable."
    import hashlib
    import struct

    try:
        names = sorted(
            e.name
            for e in os.scandir(model_dir)
            if os.path.splitext(e.name)[1].lower() in _WEIGHT_SUFFIXES
        )
        if not names:
            return None
        digest = hashlib.sha256()
        for name in names:
            path = os.path.join(model_dir, name)
            with open(path, "rb") as fh:
                start = 0
                if name.lower().endswith(".safetensors"):
                    head = fh.read(8)
                    if len(head) == 8:
                        start = 8 + struct.unpack("<Q", head)[0]
                fh.seek(start)
                digest.update(str(os.path.getsize(path)).encode())
                digest.update(fh.read(_SAMPLE_BYTES))
        return digest.hexdigest()[:32]
    except OSError:
        return None


def identity_matches(have: dict, want: dict) -> bool:
    "Return whether two stamps identify the same checkpoint, ignoring its directory name."
    if not (have.get("weights_sample") and want.get("weights_sample")):
        return False
    return not [
        k for k in FIELDS if k != "model_name" and k in have and k in want and have[k] != want[k]
    ]


def _weight_quant(cfg: dict, text_cfg: dict) -> str:
    "Return the checkpoint's weight quantization as a comparable string."
    qc = cfg.get("quantization_config") or text_cfg.get("quantization_config")
    if not isinstance(qc, dict):
        return "none"
    parts = [str(qc.get("quant_method") or qc.get("method") or "unknown")]
    for key in ("bits", "weight_bits", "bpw", "group_size"):
        if (val := qc.get(key)) is not None:
            parts.append(f"{key}={val}")
    ggml_types = qc.get("ggml_types")
    if isinstance(ggml_types, list) and ggml_types:
        parts.append("ggml_types=" + ",".join(str(t) for t in ggml_types))
    return ":".join(parts)


def checkpoint_fingerprint(model_path: str) -> dict[str, Any] | None:
    "Return the checkpoint fingerprint, or None if it cannot be read."
    model_dir = os.path.expanduser(str(model_path))
    try:
        with open(os.path.join(model_dir, "config.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(cfg, dict):
        return None
    # Multimodal wrappers nest the decoder's dims under text_config, and the KV
    # cache a store describes is the text decoder's.
    text_cfg = cfg.get("text_config") if isinstance(cfg.get("text_config"), dict) else cfg

    heads = text_cfg.get("num_attention_heads")
    hidden = text_cfg.get("hidden_size")
    head_dim = text_cfg.get("head_dim") or text_cfg.get("kv_channels")
    if head_dim is None and heads and hidden:
        head_dim = int(hidden) // int(heads)

    fp: dict[str, Any] = {
        "model_name": os.path.basename(os.path.realpath(model_dir)),
        "architectures": ",".join(str(a) for a in (cfg.get("architectures") or [])),
        "num_hidden_layers": text_cfg.get("num_hidden_layers"),
        "num_attention_heads": heads,
        "num_key_value_heads": text_cfg.get("num_key_value_heads", heads),
        "head_dim": head_dim,
        "hidden_size": hidden,
        "weight_quant": _weight_quant(cfg, text_cfg),
        "dtype": str(text_cfg.get("torch_dtype") or cfg.get("torch_dtype") or "unknown"),
        "weight_bytes": _weight_bytes(model_dir),
        "weights_sample": _weights_sample(model_dir),
    }
    # MLA only. Absent on a GQA config and absent from a GQA store's stamp, so
    # the two compare equal without the consumer needing a special case.
    if text_cfg.get("kv_lora_rank") is not None:
        fp["kv_lora_rank"] = text_cfg.get("kv_lora_rank")
        fp["qk_rope_head_dim"] = text_cfg.get("qk_rope_head_dim")
    num_loops = int(text_cfg.get("num_loops") or 1)
    if num_loops > 1:
        fp["num_loops"] = num_loops
    return fp


def fingerprint_diff(have: dict, want: dict) -> list[str]:
    "Return shared fields on which two fingerprints differ."
    return [
        f"{k}: {have.get(k)!r} != {want.get(k)!r}"
        for k in FIELDS
        if k in have and k in want and have[k] != want[k]
    ]


def stamp_model_block(model: dict, model_path: str) -> None:
    "Record the checkpoint fingerprint in the model block, rejecting conflicts."
    fp = checkpoint_fingerprint(model_path)
    if fp is None:
        return
    prior = model.get(FINGERPRINT_KEY)
    if isinstance(prior, dict) and (diffs := fingerprint_diff(prior, fp)):
        raise ValueError(
            f"calibration store fingerprint conflict: this store is already stamped for "
            f"a different checkpoint than {model_path!r} ({'; '.join(diffs)}). A store "
            f"whose stages ran against two checkpoints is fitted to neither -- re-run "
            f"the whole calibration against one."
        )
    model[FINGERPRINT_KEY] = fp


def adopt_fingerprint(store: dict, fingerprint: dict | None) -> None:
    "Adopt a fit's fingerprint in the destination store, rejecting conflicts."
    if not isinstance(fingerprint, dict):
        return
    model = store.setdefault("model", {})
    prior = model.get(FINGERPRINT_KEY)
    if isinstance(prior, dict) and (diffs := fingerprint_diff(prior, fingerprint)):
        raise ValueError(
            f"calibration store fingerprint conflict: this store was fitted on a "
            f"different checkpoint than the calibration being merged into it "
            f"({'; '.join(diffs)}). One store holds codebooks for ONE checkpoint; "
            f"merge this fit into that checkpoint's own store instead."
        )
    model[FINGERPRINT_KEY] = dict(fingerprint)


def stamp_store(store: dict, model_path: str) -> None:
    """:func:`stamp_model_block` on ``store``'s model block, creating the block
    if the store has none yet."""
    stamp_model_block(store.setdefault("model", {}), model_path)


def fingerprint_violations(store: dict) -> list[str]:
    "Return validation problems in a store's fingerprint, if present."
    fp = (store.get("model") or {}).get(FINGERPRINT_KEY)
    if fp is None:
        return []
    if not isinstance(fp, dict):
        return [f"model.{FINGERPRINT_KEY} is {type(fp).__name__}, expected a dict"]
    if not fp.get("model_name"):
        return [f"model.{FINGERPRINT_KEY} carries no model_name"]
    return [
        f"model.{FINGERPRINT_KEY}.{k} is {type(v).__name__}, expected a scalar"
        for k, v in sorted(fp.items())
        if not isinstance(v, (str, int, float, bool, type(None)))
    ]


__all__ = [
    "FIELDS",
    "FINGERPRINT_KEY",
    "adopt_fingerprint",
    "checkpoint_fingerprint",
    "fingerprint_diff",
    "fingerprint_violations",
    "identity_matches",
    "stamp_model_block",
    "stamp_store",
]
