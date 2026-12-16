"""Convert a Hugging Face PEFT LoRA adapter to River's adapter layout.

The inverse of :mod:`river_client.hf_export`. Only the base model's
safetensors headers are read, never its weights; conversion runs on CPU and
leaves the source adapter unchanged. Install ``river-client[hf-export]``.

The source directory must hold exactly ``adapter_config.json`` and one
``adapter_model.safetensors``. The output holds the same two files in River's
layout: text-model module paths, one rank and one alpha for every module (rank
and alpha patterns and rsLoRA scaling are folded into the factors exactly),
fused expert parameter adapters split into per-expert adapters, and Qwen
gated-delta-net ``in_proj_qkv``/``in_proj_z`` adapters merged into River's
fused ``in_proj_qkvz``. Rank directions with no update (padding) get a fresh
A row and a zero B column, so they train. Which modules a trainer can train is
decided when the checkpoint loads, not here.

Conversion is planned from the safetensors headers, then each group of
tensors (one module, one Qwen gated-delta-net layer, or one fused expert
parameter) is loaded, transformed and streamed into the output file, so
memory is bounded by the largest group rather than the adapter.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import re
import struct
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from river_client.hf_export import (
    _BaseIndex,
    _base_tensors,
    _pattern_value,
    _text_path,
)
from river_client.types import LoraConfig, RiverTimeoutError

CONFIG_FILE = "adapter_config.json"
WEIGHTS_FILE = "adapter_model.safetensors"

_RIVER_PREFIX = "base_model.model.model."
_ADAPTER_KEY = re.compile(r"^base_model\.model\.(.+)\.lora_([AB])\.weight$")
_BASE_LAYERS = re.compile(r"(?:\.base_layer)+$")
_GDN_PART = re.compile(r"(.+\.linear_attn)\.in_proj_(qkv|z)")
_MAX_HEADER_BYTES = 100_000_000
_REFORMAT_HINT = (
    "Re-save the adapter with PEFT's save_pretrained(path, "
    "safe_serialization=True) without sharding, or copy just those two files "
    "into a new directory."
)
# PEFT options that change the tensor layout or the update beyond B @ A.
_UNSUPPORTED_OPTIONS = {
    "use_dora": "DoRA adapters",
    "modules_to_save": "modules_to_save (fully trained copies of base modules)",
    "fan_in_fan_out": "fan_in_fan_out adapters",
    "lora_bias": "LoRA bias terms",
    "trainable_token_indices": "trainable token embeddings",
    "layer_replication": "layer replication",
    "alora_invocation_tokens": "activated LoRA (aLoRA), which applies only after "
    "invocation tokens",
    "use_qalora": "QA-LoRA, which pools the adapter's input",
    "arrow_config": "Arrow routing between adapters",
    "loftq_config": "LoftQ initialization, which also rewrites the base weights",
}
# init_lora_weights values that only initialize A and B. Every other method
# (PiSSA, OLoRA, CorDA, EVA, LoftQ, orthogonal, ...) also changes the base
# weights or starts from a non-zero update, which River's base model lacks.
_ACCEPTED_INITS = (True, False, "gaussian")
# safetensors dtypes of adapter factors and their torch names.
_FACTOR_DTYPES = {"F32": "float32", "F16": "float16", "BF16": "bfloat16"}
# Base dtypes whose last dimension is the layer's input size (not packed).
_UNPACKED_BASE_DTYPES = {"F64", "F32", "F16", "BF16", "F8_E4M3", "F8_E5M2"}

# A DeepSeek V4 base checkpoint keeps the reference implementation's names.
_DEEPSEEK_V4_LAYOUT = re.compile(
    r"layers\.\d+\.(?:attn\.wkv|ffn\.(?:experts\.\d+|shared_experts)\.w[123])"
)
_DEEPSEEK_V4_FFN = {
    "w1": "gate_proj",
    "w3": "up_proj",
    "w2": "down_proj",
    "gate_proj": "gate_proj",
    "up_proj": "up_proj",
    "down_proj": "down_proj",
}
# transformers' DeepSeek V4 port renames the attention projections.
_DEEPSEEK_V4_ATTENTION = {
    "q_a_proj": "wq_a",
    "q_b_proj": "wq_b",
    "kv_proj": "wkv",
    "gate_proj": "wgate",
    "o_b_proj": "wo_b",
}
# Amazon Ergo checkpoints keep the serving layout: layers.N.attention.{wqkv,wo},
# layers.0.feed_forward.{up,down}.weight, layers.N.feed_forward.shared_{up,down}_proj
# ([in, out], no .weight suffix), layers.N.feed_forward.{up_proj,down_proj} (3D
# MXFP4 [E, out, in//2] or BF16 [E, in, out]), and output.weight.
_ERGO_LAYOUT = re.compile(r"layers\.\d+\.attention\.wqkv")
_ERGO_SHARED = re.compile(r"(layers\.\d+\.feed_forward)\.shared_(up|down)")
_ERGO_EXPERTS_OWNER = re.compile(r"layers\.(\d+)\.(?:mlp|feed_forward)\.experts")
_ERGO_QKV_PART = re.compile(r"(layers\.\d+\.attention)\.(q|k|v)_proj")
_ERGO_ATTN = {"qkv_proj": "wqkv", "o_proj": "wo"}
_ERGO_MLP = {"up_proj": "up", "down_proj": "down"}

# Fused expert parameters in declaration order; PEFT nests one wrapper per
# targeted parameter, the first declared innermost.
_FUSED_PARAMETERS = ("gate_up_proj", "up_proj", "down_proj")
_PER_EXPERT = re.compile(r"(.+\.experts)\.(\d+)\.(gate|up|down)_proj")
# PEFT's ParamWrapper factors a fused [experts, out, in] parameter (one whose
# module is not ``is_transposed``) as A [experts*rank, out] and
# B [in, rank*experts] before 0.20.0, and as A [experts*rank, in] and
# B [out, rank*experts] from 0.20.0, which swaps in and out features
# (``_did_swap_in_out_features``) for every such parameter. 0.19.0 swapped
# only for modules marked ``is_transposed``, so it still wrote the old layout
# for these. The factor shapes, not the config's peft_version, tell the two
# apart: PEFT keeps a loaded config's peft_version when it saves again.


class AdapterFormatError(ValueError):
    """The adapter directory is not a single-file Hugging Face PEFT adapter."""


@dataclass(frozen=True)
class AdapterSummary:
    """What a converted adapter contains and the LoRA settings it needs."""

    rank: int
    alpha: float
    tensor_count: int
    modules: tuple[str, ...]
    rank_expanded: bool
    lora_config: LoraConfig


@dataclass(frozen=True)
class PreparedAdapter:
    """A River-layout adapter directory and its summary."""

    directory: Path
    summary: AdapterSummary


def _check_layout(source: str | os.PathLike[str]) -> Path:
    root = Path(source)
    if not root.is_dir():
        raise AdapterFormatError(
            f"{root} is not a directory. An adapter directory holds exactly "
            f"{CONFIG_FILE} and {WEIGHTS_FILE}. {_REFORMAT_HINT}"
        )
    entries = {path.name: path for path in root.iterdir()}
    required = {CONFIG_FILE, WEIGHTS_FILE}
    problems = []
    if missing := sorted(required - entries.keys()):
        problems.append("missing " + ", ".join(missing))
    if extra := sorted(entries.keys() - required):
        problems.append("unexpected " + ", ".join(extra))
    if not_files := sorted(
        name for name in required & entries.keys() if not entries[name].is_file()
    ):
        problems.append("not a regular file: " + ", ".join(not_files))
    if problems:
        raise AdapterFormatError(
            f"{root} must hold exactly {CONFIG_FILE} and one {WEIGHTS_FILE} "
            f"({'; '.join(problems)}). Sharded, .bin and other layouts are not "
            f"supported. {_REFORMAT_HINT}"
        )
    return root


def _read_config(root: Path) -> dict[str, Any]:
    try:
        config = json.loads((root / CONFIG_FILE).read_text())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AdapterFormatError(f"Cannot read {root / CONFIG_FILE}: {error}") from None
    if not isinstance(config, dict) or config.get("peft_type") != "LORA":
        raise AdapterFormatError(
            f"{root / CONFIG_FILE} is not a PEFT LoRA adapter (peft_type must be LORA)"
        )
    for option, description in _UNSUPPORTED_OPTIONS.items():
        if config.get(option):
            raise ValueError(f"River cannot import {description} ({option})")
    init = config.get("init_lora_weights", True)
    if not any(init is value or init == value for value in _ACCEPTED_INITS):
        raise ValueError(
            f"River cannot import adapters initialized with init_lora_weights={init!r}: "
            "that method also changes the base weights. Accepted values: true, "
            "false, 'gaussian'."
        )
    if config.get("bias", "none") != "none":
        raise ValueError("River can import only adapters with bias='none'")
    rank, alpha = config.get("r"), config.get("lora_alpha")
    if type(rank) is not int or rank < 1:
        raise ValueError(f"Invalid LoRA rank r={rank!r}")
    if (
        not isinstance(alpha, int | float)
        or isinstance(alpha, bool)
        or not math.isfinite(alpha)
        or alpha <= 0
    ):
        raise ValueError(f"Invalid lora_alpha={alpha!r}")
    return config


def check_adapter(source: str | os.PathLike[str]) -> Path:
    """Validate an adapter directory locally, before any network access.

    The directory must hold exactly ``adapter_config.json`` and one
    ``adapter_model.safetensors``, and the config must describe a plain LoRA
    adapter River can import.
    """
    root = _check_layout(source)
    _read_config(root)
    return root


class _Reader:
    """Reads single tensors of a safetensors file into fresh buffers."""

    def __init__(self, path: Path):
        self.path = path
        try:
            with path.open("rb") as file:
                (size,) = struct.unpack("<Q", file.read(8))
                if size > _MAX_HEADER_BYTES:
                    raise ValueError("header too large")
                header = json.loads(file.read(size))
        except (OSError, struct.error, ValueError) as error:
            raise AdapterFormatError(
                f"{path} is not a safetensors file: {error}"
            ) from None
        header.pop("__metadata__", None)
        self.start = 8 + size
        self.header: dict[str, dict] = header
        for key, info in header.items():
            if info.get("dtype") not in _FACTOR_DTYPES:
                raise ValueError(
                    f"Unsupported adapter tensor dtype {info.get('dtype')} for {key}"
                )

    def shape(self, key: str) -> tuple[int, ...]:
        return tuple(self.header[key]["shape"])

    def dtype(self, key: str) -> str:
        return self.header[key]["dtype"]

    def load(self, key: str):
        import torch

        info = self.header[key]
        begin, end = info["data_offsets"]
        dtype = getattr(torch, _FACTOR_DTYPES[info["dtype"]])
        count = math.prod(info["shape"])
        if end - begin != count * dtype.itemsize or count == 0:
            raise ValueError(f"Corrupt adapter tensor {key}")
        buffer = bytearray(end - begin)
        with self.path.open("rb") as file:
            file.seek(self.start + begin)
            if file.readinto(buffer) != len(buffer):
                raise ValueError(f"Truncated adapter tensor {key}")
        return torch.frombuffer(buffer, dtype=dtype).reshape(info["shape"])


def _dtype_name(tensor) -> str:
    """The safetensors name of an adapter factor's dtype."""
    names = {torch_name: name for name, torch_name in _FACTOR_DTYPES.items()}
    return names[str(tensor.dtype).removeprefix("torch.")]


def _scale_power(config: dict) -> float:
    return 0.5 if config.get("use_rslora", False) else 1.0


def _category(module: str) -> str | None:
    """LoRA category of a River module path, as River's trainer classifies it."""
    parts = module.split(".")
    if any(part in ("visual", "mtp", "indexer") or "vision" in part for part in parts):
        return None
    if parts[-1] in ("shared_expert_gate", "in_proj_a", "in_proj_b"):
        return None
    if parts[-1] == "gate" and any(
        part in ("mlp", "ffn", "block_sparse_moe") for part in parts
    ):
        return None
    if any(part == "experts" or part.startswith("shared_expert") for part in parts):
        return "mlp"
    if any(part.endswith("attn") or part == "attention" for part in parts):
        return "attn"
    if any(part in ("mlp", "ffn", "feed_forward") for part in parts):
        return "mlp"
    if parts[-1] in ("lm_head", "output"):
        return "unembed"
    return None


def _summary(
    modules: list[str], rank: int, alpha: float, *, rank_expanded: bool
) -> AdapterSummary:
    categories = {_category(module) for module in modules}
    train_attn = "attn" in categories
    train_mlp = "mlp" in categories
    if not (train_attn or train_mlp or "unembed" in categories):
        # The trainer's own default when a checkpoint names no category.
        train_attn = train_mlp = True
    return AdapterSummary(
        rank=rank,
        alpha=float(alpha),
        tensor_count=2 * len(modules),
        modules=tuple(sorted(modules)),
        rank_expanded=rank_expanded,
        lora_config=LoraConfig(
            rank=rank,
            alpha=float(alpha),
            train_attn=train_attn,
            train_mlp=train_mlp,
            train_unembed="unembed" in categories,
        ),
    )


def _deepseek_v4_spellings(text: str) -> list[str]:
    """River spellings an HF/PEFT DeepSeek V4 module path may denote."""
    text = re.sub(r"^(layers\.\d+)\.self_attn\.", r"\1.attn.", text)
    text = re.sub(r"^(layers\.\d+)\.mlp\.", r"\1.ffn.", text)
    if text in ("head", "output", "unembed_tokens"):
        return ["lm_head"]
    ffn = re.fullmatch(
        r"(layers\.\d+\.ffn\.(?:experts\.\d+|shared_experts))\.(\w+)", text
    )
    if ffn and ffn[2] in _DEEPSEEK_V4_FFN:
        return [f"{ffn[1]}.{_DEEPSEEK_V4_FFN[ffn[2]]}"]
    attention = re.fullmatch(r"(layers\.\d+\.attn)\.(.+)", text)
    if attention is None:
        return [text]
    owner, _, leaf = attention[2].rpartition(".")
    leaf = _DEEPSEEK_V4_ATTENTION.get(leaf, leaf)
    owners = [owner]
    # transformers nests the indexer under the compressor; the checkpoint
    # nests the indexer's compressor under the indexer.
    if owner == "compressor.indexer.scorer":
        owners = ["indexer"]
    elif owner.startswith("compressor.indexer"):
        rest = owner.removeprefix("compressor.indexer")
        owners = [f"indexer.compressor{rest}", f"indexer{rest}"]
    return [".".join(part for part in (attention[1], o, leaf) if part) for o in owners]


def _ergo_spellings(text: str) -> list[str]:
    """River spellings an HF/PEFT Amazon Ergo module path may denote."""
    if text in ("lm_head", "output"):
        return ["output"]
    if attn := re.fullmatch(
        r"(layers\.\d+)\.self_attn\.(qkv_proj|o_proj|q_proj|k_proj|v_proj)", text
    ):
        return [f"{attn[1]}.attention.{_ERGO_ATTN.get(attn[2], attn[2])}"]
    if dense := re.fullmatch(r"(layers\.\d+)\.mlp\.(up_proj|down_proj)", text):
        return [f"{dense[1]}.feed_forward.{_ERGO_MLP[dense[2]]}"]
    if shared := re.fullmatch(
        r"(layers\.\d+)\.mlp\.shared_experts\.(up_proj|down_proj)", text
    ):
        return [f"{shared[1]}.feed_forward.shared_{_ERGO_MLP[shared[2]]}"]
    if expert := re.fullmatch(
        r"(layers\.\d+)\.mlp\.experts\.(\d+)\.(up_proj|down_proj)", text
    ):
        return [f"{expert[1]}.feed_forward.experts.{expert[2]}.{expert[3]}"]
    return [text]


class _Resolver:
    """Maps HF/PEFT module paths to River module paths on one base model."""

    def __init__(self, index: _BaseIndex):
        self.index = index
        self.deepseek_v4 = any(
            _DEEPSEEK_V4_LAYOUT.fullmatch(path) for path in index.module_paths()
        )
        self.ergo = any(_ERGO_LAYOUT.fullmatch(path) for path in index.module_paths())

    def spellings(self, text: str) -> list[str]:
        if self.ergo:
            return _ergo_spellings(text)
        return _deepseek_v4_spellings(text) if self.deepseek_v4 else [text]

    def _ergo_shared_expert(self, name: str) -> tuple[int, int | None] | None:
        """(rows, input size) of an Ergo shared-expert projection, whose base
        stores an ``[in, out]`` 2-D parameter without a ``.weight`` suffix."""
        if not self.ergo:
            return None
        match = _ERGO_SHARED.fullmatch(name)
        if match is None:
            return None
        names = self.index.parameters(f"{match[1]}.shared_{match[2]}_proj")
        if len(names) != 1 or len(shape := self.index.shapes[names[0]]) != 2:
            return None
        in_features = (
            shape[0]
            if self.index.dtypes.get(names[0]) in _UNPACKED_BASE_DTYPES
            else None
        )
        return shape[1], in_features

    def _ergo_expert_param(
        self, ff_owner: str, parameter: str
    ) -> tuple[int, int, int | None] | None:
        """(experts, output rows, input size) of an Ergo 3-D routed-expert
        parameter (``up_proj`` or ``down_proj``)."""
        if not self.ergo:
            return None
        names = self.index.parameters(f"{ff_owner}.{parameter}")
        if len(names) != 1 or len(shape := self.index.shapes[names[0]]) != 3:
            return None
        key = names[0]
        dtype = self.index.dtypes.get(key)
        if dtype in _UNPACKED_BASE_DTYPES:
            # Ergo BF16 stores [experts, in, out].
            return shape[0], shape[2], shape[1]
        # Ergo MXFP4 stores U8 [experts, out, in // 2] beside `<param>_scale`.
        in_features = (
            shape[2] * 2
            if dtype == "U8" and self.index.parameters(f"{ff_owner}.{parameter}_scale")
            else None
        )
        return shape[0], shape[1], in_features

    def _ergo_qkv_rows(self, attn_owner: str) -> dict[str, int] | None:
        """Row counts for Q, K, and V in an Ergo fused ``attention.wqkv`` weight.

        ``attention.wo`` has input size ``q_dim = num_heads * head_dim`` and
        ``attention.wqkv`` has output rows ``q_dim + 2 * kv_dim`` (Q, then K,
        then V). Falls back to Ergo's 8:1:1 Q/K/V split only when ``wo`` is
        absent or packed.
        """
        if not self.ergo:
            return None
        wqkv = f"{attn_owner}.wqkv"
        if not self.index.modules(f"model.{wqkv}"):
            return None
        total = self.rows(wqkv)
        wo = f"{attn_owner}.wo"
        q_rows = self.columns(wo) if self.index.modules(f"model.{wo}") else None
        if q_rows is not None and 0 < q_rows < total and (total - q_rows) % 2 == 0:
            kv_rows = (total - q_rows) // 2
            return {"q": q_rows, "k": kv_rows, "v": kv_rows}
        if q_rows is None and total % 10 == 0:
            kv_rows = total // 10
            return {"q": 8 * kv_rows, "k": kv_rows, "v": kv_rows}
        return None

    def _ergo_split_qkv(self, name: str) -> tuple[int, int | None] | None:
        """(rows, input size) of a split Q/K/V projection into Ergo's ``wqkv``."""
        if not self.ergo:
            return None
        match = _ERGO_QKV_PART.fullmatch(name)
        if match is None:
            return None
        attn_owner, part = match.groups()
        qkv_rows = self._ergo_qkv_rows(attn_owner)
        if qkv_rows is None:
            return None
        return qkv_rows[part], self.columns(f"{attn_owner}.wqkv")

    def _gdn_parts(self, module: str) -> list[str] | None:
        if not module.endswith(".linear_attn.in_proj_qkvz"):
            return None
        prefix = module.removesuffix("in_proj_qkvz")
        parts = [prefix + suffix for suffix in ("in_proj_qkv", "in_proj_z")]
        return parts if all(self.index.modules(part) for part in parts) else None

    def _fused_expert(self, name: str) -> tuple[int, int | None] | None:
        """(rows, input size) of a per-expert River module whose base stores
        all experts in one 3-D parameter, or None."""
        match = _PER_EXPERT.fullmatch(name)
        if match is None:
            return None
        owner, expert, projection = match.groups()
        if self.ergo:
            if projection not in ("up", "down"):
                return None
            ff_owner = owner.removesuffix(".experts")
            geom = self._ergo_expert_param(ff_owner, f"{projection}_proj")
            if geom is None or int(expert) >= geom[0]:
                return None
            return geom[1], geom[2]
        parameter = "down_proj" if projection == "down" else "gate_up_proj"
        names = self.index.parameters(f"model.{owner}.{parameter}")
        if len(names) != 1 or len(shape := self.index.shapes[names[0]]) != 3:
            return None
        if int(expert) >= shape[0]:
            return None
        rows = shape[1] if parameter == "down_proj" else shape[1] // 2
        return rows, self._in_features(names[0])

    def river_name(self, text: str) -> str | None:
        """The River path of an HF text-model path that exists in the base."""
        for candidate in self.spellings(text):
            module = f"model.{candidate}"
            if (
                self.index.modules(module)
                or self._gdn_parts(module)
                or self._ergo_shared_expert(candidate)
                or self._ergo_split_qkv(candidate)
                or self._fused_expert(candidate)
            ):
                return candidate
        return None

    def _weights(self, name: str) -> list[str]:
        module = f"model.{name}"
        if self.index.modules(module):
            return [f"{self.index.resolve(module)}.weight"]
        parts = self._gdn_parts(module) or [module]
        return [f"{self.index.resolve(part)}.weight" for part in parts]

    def rows(self, name: str) -> int:
        """Output rows of the base weight(s) a River module adapts."""
        if not self.index.modules(f"model.{name}"):
            if shared := self._ergo_shared_expert(name):
                return shared[0]
            if split_qkv := self._ergo_split_qkv(name):
                return split_qkv[0]
            if fused := self._fused_expert(name):
                return fused[0]
        total = 0
        for weight in self._weights(name):
            shape = self.index.shapes[weight]
            if len(shape) != 2:
                raise ValueError(f"Base weight for {name} is not a matrix: {shape}")
            total += shape[0]
        return total

    def columns(self, name: str) -> int | None:
        """Input size of a River module's base weight, if its storage shows it."""
        if not self.index.modules(f"model.{name}"):
            if shared := self._ergo_shared_expert(name):
                return shared[1]
            if split_qkv := self._ergo_split_qkv(name):
                return split_qkv[1]
            if fused := self._fused_expert(name):
                return fused[1]
        weight = self._weights(name)[0]
        return self._in_features(weight)

    def _in_features(self, weight: str) -> int | None:
        if self.index.dtypes.get(weight) not in _UNPACKED_BASE_DTYPES:
            return None  # Packed (for example 4-bit) storage hides the input size.
        return self.index.shapes[weight][-1]

    def expert_geometry(
        self, owner_text: str
    ) -> dict[str, tuple[int, int, int | None]]:
        """(experts, output rows, input size) of each fused expert parameter."""
        if self.ergo and (match := _ERGO_EXPERTS_OWNER.fullmatch(owner_text)):
            ff_owner = f"layers.{match[1]}.feed_forward"
            ergo_fused = {
                parameter: geom
                for parameter in ("up_proj", "down_proj")
                if (geom := self._ergo_expert_param(ff_owner, parameter)) is not None
            }
            if ergo_fused:
                return ergo_fused
        fused = {}
        for parameter in _FUSED_PARAMETERS:
            names = self.index.parameters(f"{owner_text}.{parameter}")
            if len(names) > 1:
                raise ValueError(f"Ambiguous base parameter {owner_text}.{parameter}")
            if names and len(shape := self.index.shapes[names[0]]) == 3:
                fused[parameter] = (shape[0], shape[1], self._in_features(names[0]))
        if fused:
            return fused

        def weight(expert: int, projection: str) -> str | None:
            name = self.river_name(f"{owner_text}.{expert}.{projection}")
            return self._weights(name)[0] if name else None

        count = 0
        while weight(count, "gate_proj") or weight(count, "down_proj"):
            count += 1
        gate, down = weight(0, "gate_proj"), weight(0, "down_proj")
        if not count or gate is None or down is None:
            raise ValueError(f"No base expert weights for {owner_text}")
        return {
            "gate_up_proj": (
                count,
                2 * self.index.shapes[gate][0],
                self._in_features(gate),
            ),
            "down_proj": (count, self.index.shapes[down][0], self._in_features(down)),
        }


@dataclass(frozen=True)
class _Output:
    """One River module of the output: its factors' shapes and dtypes."""

    name: str
    rank: int
    rows: int
    columns: int
    a_dtype: str
    b_dtype: str


@dataclass
class _Group:
    """Tensors loaded, transformed and written together.

    ``outputs`` and ``input_rank`` are known after :meth:`plan`, which reads
    at most this group's tensors. :meth:`tensors` yields each output's
    (name, A, B) in ``outputs`` order, with the module's scaling folded in
    relative to ``scale``, the output adapter's alpha / rank.
    """

    reader: _Reader
    outputs: list[_Output] = field(default_factory=list)
    input_rank: int = 0

    def plan(self) -> None:
        pass

    def scales(self) -> list[float]:
        """Scale of every source factor pair in this group."""
        raise NotImplementedError

    def tensors(self, scale: float) -> Iterator[tuple[str, Any, Any]]:
        raise NotImplementedError


@dataclass
class _Plain(_Group):
    name: str = ""
    a_key: str = ""
    b_key: str = ""
    scale: float = 1.0

    def __post_init__(self):
        rank, columns = self.reader.shape(self.a_key)
        self.outputs = [
            _Output(
                self.name,
                rank,
                self.reader.shape(self.b_key)[0],
                columns,
                self.reader.dtype(self.a_key),
                self.reader.dtype(self.b_key),
            )
        ]
        self.input_rank = rank

    def scales(self):
        return [self.scale]

    @property
    def identity(self) -> bool:
        """Already River's key for this module."""
        return self.a_key == f"{_RIVER_PREFIX}{self.name}.lora_A.weight"

    def tensors(self, scale):
        a, b = self.reader.load(self.a_key), self.reader.load(self.b_key)
        yield self.name, *_apply_scale(self.name, a, b, self.scale / scale)


@dataclass(frozen=True)
class _Part:
    a_key: str
    b_key: str
    scale: float


@dataclass
class _MergedParts(_Group):
    """Separate row-block adapters merged into one fused River projection.

    Used for Qwen GDN ``in_proj_qkv``/``in_proj_z`` -> ``in_proj_qkvz`` and
    Ergo split ``q_proj``/``k_proj``/``v_proj`` -> ``attention.wqkv``. Equal A
    factors share one rank. Otherwise A is stacked and B placed block-diagonally
    into each part's row slice; directions whose B is zero add nothing and are
    left out, so an untrained part costs no rank.
    """

    name: str = ""
    order: tuple[str, ...] = ()
    parts: dict[str, _Part] = field(default_factory=dict)
    rows: dict[str, int] = field(default_factory=dict)
    source_label: str = ""
    target_label: str = ""
    shared: bool = False
    live: dict[str, Any] = field(default_factory=dict)

    @property
    def _present(self) -> list[str]:
        return [part for part in self.order if part in self.parts]

    def _row_offset(self, part: str) -> int:
        offset = 0
        for candidate in self.order:
            if candidate == part:
                return offset
            offset += self.rows[candidate]
        raise KeyError(part)

    def plan(self):
        import torch

        keys = [key for part in self.parts.values() for key in (part.a_key, part.b_key)]
        dtypes = {self.reader.dtype(key) for key in keys}
        columns = {self.reader.shape(part.a_key)[1] for part in self.parts.values()}
        if len(dtypes) != 1 or len(columns) != 1:
            raise ValueError(
                f"{self.source_label} adapters differ in kind for {self.name}"
            )
        self.input_rank = max(
            self.reader.shape(part.a_key)[0] for part in self.parts.values()
        )
        present = self._present
        rank = self.input_rank
        if len(present) >= 2:
            a_tensors = [self.reader.load(self.parts[p].a_key) for p in present]
            first = a_tensors[0]
            self.shared = all(
                a.shape == first.shape and torch.equal(a, first) for a in a_tensors[1:]
            )
            if not self.shared:
                for p in present:
                    b = self.reader.load(self.parts[p].b_key)
                    self.live[p] = (b != 0).any(dim=0).nonzero().flatten()
                rank = sum(len(live) for live in self.live.values())
        (dtype,) = dtypes
        self.outputs = [
            _Output(
                self.name,
                rank,
                sum(self.rows[p] for p in self.order),
                columns.pop(),
                dtype,
                dtype,
            )
        ]

    def scales(self):
        return [part.scale for part in self.parts.values()]

    def tensors(self, scale):
        import torch

        present = self._present
        loaded = {
            p: (
                self.reader.load(self.parts[p].a_key),
                self.reader.load(self.parts[p].b_key),
                self.parts[p].scale,
            )
            for p in present
        }
        total_rows = sum(self.rows[p] for p in self.order)
        if len(present) == 1:
            p = present[0]
            a, b, part_scale = loaded[p]
            full = b.new_zeros(total_rows, b.shape[1])
            offset = self._row_offset(p)
            full[offset : offset + self.rows[p]] = b
            yield self.name, *_apply_scale(self.name, a, full, part_scale / scale)
            return
        if self.shared:
            first_a, first_b, first_scale = loaded[present[0]]
            if all(loaded[p][2] == first_scale for p in present[1:]):
                full = first_b.new_zeros(total_rows, first_b.shape[1])
                for p in present:
                    offset = self._row_offset(p)
                    full[offset : offset + self.rows[p]] = loaded[p][1]
                yield (
                    self.name,
                    *_apply_scale(self.name, first_a, full, first_scale / scale),
                )
                return
            # One A serves every present part, so each part's scaling goes on its B.
            scaled_bs = [
                _scaled(self.name, loaded[p][1], loaded[p][2] / scale) for p in present
            ]
            a, *scaled_bs = _same_dtype(first_a, *scaled_bs)
            full = scaled_bs[0].new_zeros(total_rows, a.shape[0])
            for p, b in zip(present, scaled_bs, strict=True):
                offset = self._row_offset(p)
                full[offset : offset + self.rows[p]] = b
            yield self.name, a, full
            return
        scaled_as, scaled_bs = [], []
        for p in present:
            a_p, b_p, s_p = loaded[p]
            live = self.live[p]
            a_s, b_s = _apply_scale(self.name, a_p[live], b_p[:, live], s_p / scale)
            scaled_as.append(a_s)
            scaled_bs.append(b_s)
        promoted = _same_dtype(*scaled_as, *scaled_bs)
        scaled_as = list(promoted[: len(present)])
        scaled_bs = list(promoted[len(present) :])
        total_rank = sum(a.shape[0] for a in scaled_as)
        full_b = scaled_bs[0].new_zeros(total_rows, total_rank)
        col = 0
        for p, b in zip(present, scaled_bs, strict=True):
            offset = self._row_offset(p)
            width = b.shape[1]
            full_b[offset : offset + self.rows[p], col : col + width] = b
            col += width
        yield self.name, torch.cat(scaled_as), full_b


@dataclass
class _FusedExperts(_Group):
    """One PEFT 3-D expert parameter adapter, split into per-expert adapters.

    A fused [experts, out, in] parameter's factors are A [experts*rank, in]
    and B [out, rank*experts] when ``swapped`` (PEFT 0.20.0 and later), so
    expert e's River A is A[e] and its River B is B[:, :, e]. Otherwise, as
    earlier PEFT and ``hf_export._export_fused_experts`` write them, they are
    A [experts*rank, out] and B [in, rank*experts], so expert e's River B is
    A[e].T and its River A is B[:, :, e].T. Either way B's columns are
    rank-major, and each expert is scaled by the parameter's own alpha/rank.
    """

    a_key: str = ""
    b_key: str = ""
    swapped: bool = False
    parameter: str = ""
    count: int = 0
    rank: int = 0
    scale: float = 1.0
    names: dict[str, list[str]] = field(default_factory=dict)  # projection -> experts
    selected: dict[str, Any] = field(default_factory=dict)

    @property
    def projections(self) -> tuple[str, ...]:
        if self.parameter == "gate_up_proj":
            return ("gate", "up")
        if self.parameter == "up_proj":
            return ("up",)
        return ("down",)

    @property
    def _up_key(self) -> str:
        """The source factor holding every expert's River B."""
        return self.b_key if self.swapped else self.a_key

    @property
    def _down_key(self) -> str:
        """The source factor holding every expert's River A."""
        return self.a_key if self.swapped else self.b_key

    def _ups(self):
        """Every expert's River B, [experts, out, rank]."""
        if self.swapped:
            b = self.reader.load(self.b_key)
            return b.reshape(b.shape[0], self.rank, self.count).permute(2, 0, 1)
        a = self.reader.load(self.a_key)
        return a.reshape(self.count, self.rank, a.shape[1]).transpose(1, 2)

    def _downs(self):
        """Every expert's River A, [experts, rank, in]."""
        if self.swapped:
            a = self.reader.load(self.a_key)
            return a.reshape(self.count, self.rank, a.shape[1])
        b = self.reader.load(self.b_key)
        return b.reshape(b.shape[0], self.rank, self.count).permute(2, 1, 0)

    def plan(self):
        import torch

        self.input_rank = self.rank
        up, down = self.reader.shape(self._up_key), self.reader.shape(self._down_key)
        rows, columns = (up[0], down[1]) if self.swapped else (up[1], down[0])
        block_rows = rows // len(self.projections)
        everything = torch.arange(self.rank)
        self.selected = {projection: everything for projection in self.projections}
        if len(self.projections) == 2:
            ups = self._ups()
            used = [
                (ups[:, index * block_rows : (index + 1) * block_rows] != 0)
                .any(dim=0)
                .any(dim=0)
                for index in range(2)
            ]
            del ups
            if not (used[0] & used[1]).any():
                # Gate and up use disjoint rank directions, as River's export
                # writes them. A direction neither uses adds nothing to either
                # update, so split the free ones to recover equal ranks.
                free = (~(used[0] | used[1])).nonzero().flatten().tolist()
                counts = [int(mask.sum()) for mask in used]
                target = max(*counts, math.ceil(self.rank / 2))
                take = target - counts[0]
                gate = used[0].nonzero().flatten().tolist() + free[:take]
                up = used[1].nonzero().flatten().tolist() + free[take:]
                self.selected = {
                    "gate": torch.tensor(sorted(gate), dtype=torch.long),
                    "up": torch.tensor(sorted(up), dtype=torch.long),
                }
                self.input_rank = max(len(gate), len(up))
        self.outputs = [
            _Output(
                name,
                len(self.selected[projection]),
                block_rows,
                columns,
                self.reader.dtype(self._down_key),
                self.reader.dtype(self._up_key),
            )
            for projection in self.projections
            for name in self.names[projection]
        ]

    def scales(self):
        return [self.scale]

    def tensors(self, scale):
        ups, downs = self._ups(), self._downs()
        block_rows = ups.shape[1] // len(self.projections)
        for index, projection in enumerate(self.projections):
            columns = self.selected[projection]
            block = ups[:, index * block_rows : (index + 1) * block_rows]
            for expert, name in enumerate(self.names[projection]):
                yield (
                    name,
                    *_apply_scale(
                        name,
                        downs[expert][columns].clone(),
                        block[expert][:, columns].clone(),
                        self.scale / scale,
                    ),
                )


# Folding a scale must be ordinary rounding: each non-zero value of a scaled
# factor may change by at most one machine epsilon relative to the exact
# product (round-to-nearest itself errs by at most half that), and must stay
# a normal number, since a subnormal keeps only part of the dtype's precision.


def _scale_one(tensor, factor: float):
    """``tensor * factor`` rounded once to its dtype, or None if that is
    more than ordinary rounding."""
    import torch

    if factor == 1.0:
        return tensor
    exact = tensor.double() * factor
    result = exact.to(tensor.dtype)
    if not result.isfinite().all():
        return None
    nonzero = exact != 0
    if nonzero.any():
        info = torch.finfo(tensor.dtype)
        rounded, wanted = result.double()[nonzero], exact[nonzero]
        if (rounded.abs() < info.tiny).any():
            return None
        if ((rounded - wanted).abs() > info.eps * wanted.abs()).any():
            return None
    return result


def _same_dtype(*tensors):
    """The tensors, all in float32 if any one was promoted to it."""
    import torch

    if len({tensor.dtype for tensor in tensors}) == 1:
        return tensors
    return tuple(tensor.to(torch.float32) for tensor in tensors)


def _scaled(name: str, tensor, factor: float):
    """``tensor * factor`` within ordinary rounding of its dtype, else in
    float32; refuses if float32 cannot hold it either."""
    import torch

    if math.isclose(factor, 1.0, rel_tol=1e-12, abs_tol=0.0):
        return tensor
    for candidate in (tensor, tensor.float()):
        result = _scale_one(candidate, factor)
        if result is not None:
            return result
        if candidate.dtype == torch.float32:
            break
    raise ValueError(
        f"Folding the adapter's scaling into {name} overflows or underflows "
        "even in float32"
    )


def _apply_scale(name: str, a, b, factor: float):
    """Fold ``factor`` into B, else A, else both evenly, within ordinary
    rounding of the factors' dtype. If no placement fits, the module's
    factors are promoted to float32 and placed again; refuses only if
    float32 cannot hold them either."""
    import torch

    if math.isclose(factor, 1.0, rel_tol=1e-12, abs_tol=0.0):
        return a, b
    placements = ((1.0, factor), (factor, 1.0), (factor**0.5, factor**0.5))
    for a_in, b_in in ((a, b), (a.float(), b.float())):
        for scale_a, scale_b in placements:
            new_a, new_b = _scale_one(a_in, scale_a), _scale_one(b_in, scale_b)
            if new_a is not None and new_b is not None:
                return new_a, new_b
        if a.dtype == b.dtype == torch.float32:
            break
    raise ValueError(
        f"Folding the adapter's rank and alpha scaling into {name} overflows "
        "or underflows even in float32"
    )


def _revive_dead_directions(name: str, a, b):
    """Give rank directions with A row = 0 and B column = 0 a fresh A row.

    Such a direction (rank padding, or one the source never trained) gets
    no gradient and would never train. Initialize its A row as River's
    trainer initializes a fresh LoRA A (Kaiming-uniform, a=sqrt(5)) with a
    seed derived from the module name, so conversion stays deterministic.
    B stays zero, so the update B @ A is unchanged.
    """
    import torch

    dead = (a == 0).all(dim=1) & (b == 0).all(dim=0)
    if not dead.any():
        return a
    seed = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")
    rows = torch.empty(a.shape, dtype=torch.float32)
    torch.nn.init.kaiming_uniform_(
        rows, a=math.sqrt(5), generator=torch.Generator().manual_seed(seed)
    )
    a = a.clone()
    a[dead] = rows[dead].to(a.dtype)
    return a


# First range of a header request; most safetensors headers fit in it.
_HEADER_PROBE_BYTES = 100_000
# Largest sharded-checkpoint index read from the Hub.
_INDEX_MAX_BYTES = 64 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024
# Largest error body read to explain a failed request.
_ERROR_MAX_BYTES = 64 * 1024
_CONTENT_RANGE = re.compile(r"bytes (\d+)-(\d+)/(?:\d+|\*)")


def _read_capped(chunks, cap: int, what: str) -> bytes:
    """Concatenate ``chunks``, refusing (and so closing) past ``cap`` bytes."""
    body = bytearray()
    for chunk in chunks:
        if len(body) + len(chunk) > cap:
            raise ValueError(f"{what} is longer than the {cap} bytes expected")
        body += chunk
    return bytes(body)


def _with_body(response, body: bytes):
    """A copy of a streamed error response holding ``body``, for
    huggingface_hub's error mapping, which reads the body.

    ``body`` is already decoded, so the copy drops Content-Encoding (which
    would decode it again) and the original Content-Length.
    """
    headers = [
        (key, value)
        for key, value in response.headers.items()
        if key.lower() not in ("content-encoding", "content-length")
    ]
    if hasattr(response, "iter_bytes"):  # httpx
        import httpx

        return httpx.Response(
            response.status_code,
            headers=headers,
            content=body,
            request=response.request,
        )
    import requests
    from requests.structures import CaseInsensitiveDict

    bounded = requests.Response()
    bounded.status_code = response.status_code
    bounded.headers = CaseInsensitiveDict(headers)
    bounded.url = response.url
    bounded.reason = response.reason
    bounded.request = response.request
    bounded._content = body
    return bounded


def _accept(response, chunks, *, cap, byte_range, missing_ok, what):
    """The body of one Hub response, read within ``cap`` bytes.

    A range request must come back as 206 with a Content-Range starting at
    the requested offset; a server that ignores the range is refused before
    its body is read.
    """
    from huggingface_hub.utils import hf_raise_for_status

    status = response.status_code
    if status == 404 and missing_ok:
        return None
    if status >= 400:
        try:
            body = _read_capped(chunks, _ERROR_MAX_BYTES, what)
        except ValueError:
            raise ValueError(f"{what} failed with HTTP {status}") from None
        hf_raise_for_status(_with_body(response, body))
        raise ValueError(f"{what} failed with HTTP {status}")
    if byte_range is None:
        if status != 200:
            raise ValueError(f"{what} returned HTTP {status}")
        return _read_capped(chunks, cap, what)
    first, last = byte_range
    match = _CONTENT_RANGE.fullmatch(response.headers.get("content-range", ""))
    if status != 206 or match is None or int(match[1]) != first or int(match[2]) > last:
        raise ValueError(
            f"{what}: the server did not honor the byte range (HTTP {status}); "
            "refusing to download the whole file"
        )
    expected = int(match[2]) - first + 1
    body = _read_capped(chunks, expected, what)
    if len(body) != expected:
        raise ValueError(f"{what}: the range response is truncated")
    return body


def _hub_get(url, headers, timeout, *, cap, byte_range=None, missing_ok=False, what):
    """One bounded GET through huggingface_hub's session (httpx or requests)."""
    from huggingface_hub.utils import get_session

    if byte_range is not None:
        headers = {**headers, "range": f"bytes={byte_range[0]}-{byte_range[1]}"}
    session = get_session()
    options = dict(cap=cap, byte_range=byte_range, missing_ok=missing_ok, what=what)
    if hasattr(session, "stream"):  # httpx, huggingface_hub >= 1.0
        with session.stream("GET", url, headers=headers, timeout=timeout) as response:
            return _accept(response, response.iter_bytes(_READ_CHUNK_BYTES), **options)
    response = session.get(url, headers=headers, timeout=timeout, stream=True)
    try:
        return _accept(response, response.iter_content(_READ_CHUNK_BYTES), **options)
    finally:
        response.close()


def _hub_tensors(
    base_model: str, revision: str | None, deadline: float
) -> dict[str, tuple[tuple[int, ...], str]]:
    """Base headers from the Hugging Face Hub within an overall budget.

    One request at a time: the index, then one or two range requests per
    shard header, each read within an explicit byte cap. Each request gets
    the budget left at that moment as its connect/read timeout, and the
    deadline is checked after every response. The timeout limits waiting,
    not transfer: a response that keeps trickling in can overrun the budget.
    """
    from huggingface_hub import hf_hub_url
    from huggingface_hub.utils import build_hf_headers

    what = "reading the base model's headers"
    headers = build_hf_headers()

    def get(filename: str, **options):
        _check_deadline(deadline, what)
        body = _hub_get(
            hf_hub_url(base_model, filename, revision=revision),
            headers,
            deadline - time.monotonic(),
            what=f"Reading {filename} of {base_model}",
            **options,
        )
        _check_deadline(deadline, what)
        return body

    try:
        index = get(
            "model.safetensors.index.json", cap=_INDEX_MAX_BYTES, missing_ok=True
        )
        if index is None:
            shards = ["model.safetensors"]
        else:
            shards = sorted(set(json.loads(index)["weight_map"].values()))
        tensors = {}
        for shard in shards:
            probe = get(
                shard,
                cap=_HEADER_PROBE_BYTES,
                byte_range=(0, _HEADER_PROBE_BYTES - 1),
            )
            if len(probe) < 8:
                raise ValueError(f"Truncated safetensors header in {shard}")
            (size,) = struct.unpack("<Q", probe[:8])
            if size > _MAX_HEADER_BYTES:
                raise ValueError(f"Safetensors header of {shard} is too large")
            if len(probe) - 8 >= size:
                header = probe[8 : 8 + size]
            else:
                header = get(shard, cap=size, byte_range=(8, size + 7))
            if len(header) != size:
                raise ValueError(
                    f"Safetensors header of {shard} has {len(header)} bytes, "
                    f"not the {size} it declares"
                )
            parsed = json.loads(header)
            parsed.pop("__metadata__", None)
            for key, info in parsed.items():
                tensors[key] = (tuple(info["shape"]), info["dtype"])
        return tensors
    except RiverTimeoutError:
        raise
    except Exception as error:
        if time.monotonic() >= deadline:
            raise RiverTimeoutError(f"Adapter import timed out {what}") from error
        raise


def _base_headers(base_model: str, revision: str | None, deadline: float | None):
    # Local headers are small files read inline; Hub requests carry the
    # remaining budget as their timeout.
    if deadline is None or Path(base_model).is_dir():
        return _base_tensors(base_model, revision)
    return _hub_tensors(base_model, revision, deadline)


def _check_deadline(deadline: float | None, what: str = "converting") -> None:
    if deadline is not None and time.monotonic() >= deadline:
        raise RiverTimeoutError(f"Adapter import timed out {what}")


@dataclass
class _Plan:
    root: Path
    config: dict
    base_model: str
    revision: str | None
    groups: list[_Group]
    rank: int
    alpha: float
    scale: float
    rank_expanded: bool
    identity: bool

    @property
    def summary(self) -> AdapterSummary:
        return _summary(
            [output.name for group in self.groups for output in group.outputs],
            self.rank,
            self.alpha,
            rank_expanded=self.rank_expanded,
        )


def _declared_parameters(owner: str, config: dict) -> list[str]:
    """Fused parameters of ``owner`` named by ``target_parameters``, in model
    declaration order.

    PEFT converts ``target_parameters`` into a set and iterates
    ``module.named_parameters(recurse=False)``, so wrapper nesting follows
    module parameter declaration order (first declared innermost), never the
    list order of ``target_parameters``.
    """
    raw = config.get("target_parameters") or []
    targets = [raw] if isinstance(raw, str) else list(raw)
    return [
        parameter
        for parameter in _FUSED_PARAMETERS
        if any(
            f"{owner}.{parameter}" == target
            or f"{owner}.{parameter}".endswith(f".{target}")
            for target in targets
        )
    ]


def _fused_groups(owner, entries, resolver, config, reader, power):
    """Match each fused-expert adapter of ``owner`` to its parameter and
    factor layout."""
    owner_text = _text_path(owner)
    geometry = resolver.expert_geometry(owner_text)
    raw_declared = _declared_parameters(owner, config)
    declared = raw_declared or list(geometry)
    keys = {depth: (a_key, b_key) for depth, a_key, b_key in entries}

    def fits(parameter: str, swapped: bool, a_key: str, b_key: str) -> bool:
        if parameter not in geometry:
            return False
        count, rows, columns = geometry[parameter]
        a_shape, b_shape = reader.shape(a_key), reader.shape(b_key)
        if len(a_shape) != 2 or len(b_shape) != 2:
            return False
        # A's columns and B's rows, as (out, in) of the [experts, out, in] base.
        out, size = (b_shape[0], a_shape[1]) if swapped else (a_shape[1], b_shape[0])
        return (
            out == rows
            and columns in (None, size)
            and a_shape[0] == b_shape[1]
            and a_shape[0] % count == 0
        )

    def assign(swapped: bool) -> dict[str, tuple[str, str]] | None:
        candidates = {
            depth: [p for p in declared if fits(p, swapped, *pair)]
            for depth, pair in keys.items()
        }
        assigned = {}
        if all(len(found) == 1 for found in candidates.values()):
            for depth, (parameter,) in candidates.items():
                assigned[parameter] = keys[depth]
        elif sorted(candidates) == list(range(len(entries))) and len(declared) == len(
            entries
        ):
            # Geometry cannot tell them apart. PEFT wraps the first-declared
            # parameter innermost.
            for depth in candidates:
                assigned[declared[len(declared) - 1 - depth]] = keys[depth]
        if len(assigned) != len(entries) or not all(
            fits(parameter, swapped, *pair) for parameter, pair in assigned.items()
        ):
            return None
        return assigned

    matches = {swapped: assign(swapped) for swapped in (False, True)}
    found = [swapped for swapped, found in matches.items() if found is not None]
    if (
        len(found) > 1
        and resolver.ergo
        and len(entries) > 1
        and sorted(keys) == list(range(len(entries)))
        and raw_declared == ["up_proj", "down_proj"]
        and set(raw_declared).issubset(geometry)
    ):
        # Ergo's up_proj ([inter, hidden]) and down_proj ([hidden, inter]) are
        # exact transposes, so the opposite factor layout fits by swapping which
        # parameter sits at which wrapper depth. PEFT wraps module parameters in
        # authoritative declaration order (ErgoMoE / modeling_ergo.py declares
        # up_proj before down_proj -> up_proj innermost, down_proj outermost,
        # independent of target_parameters list order). Apply this tie-breaker
        # only for Ergo when target_parameters selects both parameters; reject
        # unresolved ambiguity otherwise.
        expected_nesting = {
            raw_declared[len(raw_declared) - 1 - depth]: keys[depth] for depth in keys
        }
        ordered = [s for s in found if matches[s] == expected_nesting]
        if len(ordered) == 1:
            found = ordered
    if not found:
        raise ValueError(
            f"Cannot match the fused expert adapters of {owner} to its base "
            f"parameters {sorted(geometry)}; check target_parameters"
        )
    if len(found) > 1:
        parameters = sorted({p for assigned in matches.values() for p in assigned})
        raise ValueError(
            f"Cannot determine the factor layout of the fused expert adapters "
            f"of {owner} ({', '.join(parameters)}) from their shapes: they fit "
            f"both the layout PEFT 0.20.0 and later saves and the one earlier "
            f"versions save, because a parameter's input and output sizes are "
            f"equal or the base checkpoint's packed storage hides its input size"
        )
    (swapped,) = found
    assigned = matches[swapped]
    groups = []
    for parameter, (a_key, b_key) in assigned.items():
        count = geometry[parameter][0]
        rank = reader.shape(a_key)[0] // count
        name = f"{owner}.{parameter}"
        expected = _pattern_value(config.get("rank_pattern", {}), name, config["r"])
        if rank != expected:
            raise ValueError(
                f"Fused adapter {name} has rank {rank}, config says {expected}"
            )
        alpha = _pattern_value(
            config.get("alpha_pattern", {}), name, config["lora_alpha"]
        )
        group = _FusedExperts(
            reader,
            a_key=a_key,
            b_key=b_key,
            swapped=swapped,
            parameter=parameter,
            count=count,
            rank=rank,
            scale=alpha / rank**power,
        )
        for projection in group.projections:
            group.names[projection] = []
            for expert in range(count):
                text = f"{owner_text}.{expert}.{projection}_proj"
                group.names[projection].append(
                    resolver.river_name(text) or resolver.spellings(text)[0]
                )
        groups.append(group)
    return groups


def _plan(
    root: Path,
    *,
    base_model: str | None,
    revision: str | None,
    allow_rank_expansion: bool,
    deadline: float | None = None,
) -> _Plan:
    config = _read_config(root)
    base_model = base_model or config.get("base_model_name_or_path")
    if not base_model:
        raise ValueError(
            "Specify base_model or set base_model_name_or_path in adapter_config.json"
        )
    revision = revision if revision is not None else config.get("revision")
    tensors = _base_headers(base_model, revision, deadline)
    resolver = _Resolver(
        _BaseIndex(
            {key: shape for key, (shape, dtype) in tensors.items()},
            {key: dtype for key, (shape, dtype) in tensors.items()},
        )
    )
    reader = _Reader(root / WEIGHTS_FILE)

    pairs: dict[str, dict[str, str]] = {}
    for key in reader.header:
        if ".lora_embedding_" in key:
            raise ValueError(f"River cannot import embedding LoRA: {key}")
        match = _ADAPTER_KEY.fullmatch(key)
        if match is None:
            raise ValueError(
                f"Unsupported adapter tensor {key}: expected "
                "base_model.model.<module>.lora_A.weight or .lora_B.weight"
            )
        module, factor = match.groups()
        pairs.setdefault(module, {})[factor] = key
    if not pairs:
        raise ValueError("Adapter has no LoRA tensors")

    power = _scale_power(config)
    plain: dict[str, _Plain] = {}
    gdn: dict[str, dict[str, _Part]] = {}
    ergo_qkv: dict[str, dict[str, _Part]] = {}
    fused: dict[str, list] = {}
    sources: dict[str, str] = {}

    def claim(name: str, source: str) -> None:
        if name in sources:
            raise ValueError(
                f"Adapter modules {sources[name]} and {source} both map to {name}"
            )
        sources[name] = source

    for module, keys in sorted(pairs.items()):
        if keys.keys() != {"A", "B"}:
            raise ValueError(f"Missing LoRA A/B pair for {module}")
        owner = _BASE_LAYERS.sub("", module)
        if owner.rsplit(".", 1)[-1] == "experts" and (
            config.get("target_parameters")
            or resolver.river_name(_text_path(owner)) is None
        ):
            depth = (len(module) - len(owner)) // len(".base_layer")
            fused.setdefault(owner, []).append((depth, keys["A"], keys["B"]))
            continue
        if owner != module:
            raise ValueError(f"Unsupported nested adapter module {module}")
        a_shape, b_shape = reader.shape(keys["A"]), reader.shape(keys["B"])
        rank = _pattern_value(config.get("rank_pattern", {}), module, config["r"])
        if (
            len(a_shape) != 2
            or len(b_shape) != 2
            or a_shape[0] != rank
            or b_shape[1] != rank
        ):
            raise ValueError(
                f"Invalid LoRA shapes for {module}: A={a_shape}, B={b_shape}, r={rank}"
            )
        alpha = _pattern_value(
            config.get("alpha_pattern", {}), module, config["lora_alpha"]
        )
        name = resolver.river_name(_text_path(module))
        if name is None:
            raise ValueError(
                f"Adapter module {module} matches no weight of base model {base_model}"
            )
        if b_shape[0] != (rows := resolver.rows(name)):
            raise ValueError(
                f"LoRA B for {module} has {b_shape[0]} rows; the base weight has {rows}"
            )
        if (columns := resolver.columns(name)) is not None and a_shape[1] != columns:
            raise ValueError(
                f"LoRA A for {module} has {a_shape[1]} columns; the base weight has {columns}"
            )
        claim(name, module)
        gdn_part = _GDN_PART.fullmatch(name)
        if gdn_part and not resolver.index.modules(f"model.{gdn_part[1]}.in_proj_qkvz"):
            gdn.setdefault(gdn_part[1], {})[gdn_part[2]] = _Part(
                keys["A"], keys["B"], alpha / rank**power
            )
            continue
        if resolver.ergo and (ergo_qkv_part := _ERGO_QKV_PART.fullmatch(name)):
            ergo_qkv.setdefault(ergo_qkv_part[1], {})[ergo_qkv_part[2]] = _Part(
                keys["A"], keys["B"], alpha / rank**power
            )
            continue
        plain[name] = _Plain(
            reader,
            name=name,
            a_key=keys["A"],
            b_key=keys["B"],
            scale=alpha / rank**power,
        )

    groups: list[_Group] = list(plain.values())
    for prefix, parts in gdn.items():
        name = f"{prefix}.in_proj_qkvz"
        claim(name, f"{prefix}.in_proj_qkv/in_proj_z")
        groups.append(
            _MergedParts(
                reader,
                name=name,
                order=("qkv", "z"),
                parts=parts,
                rows={
                    part: resolver.rows(f"{prefix}.in_proj_{part}")
                    for part in ("qkv", "z")
                },
                source_label="linear_attn.in_proj_qkv and in_proj_z",
                target_label="in_proj_qkvz",
            )
        )
    for prefix, parts in ergo_qkv.items():
        name = f"{prefix}.wqkv"
        present_names = "/".join(f"{p}_proj" for p in ("q", "k", "v") if p in parts)
        claim(name, f"{prefix}.{present_names}")
        qkv_rows = resolver._ergo_qkv_rows(prefix)
        assert qkv_rows is not None
        groups.append(
            _MergedParts(
                reader,
                name=name,
                order=("q", "k", "v"),
                parts=parts,
                rows=qkv_rows,
                source_label="attention q_proj/k_proj/v_proj",
                target_label="attention.wqkv",
            )
        )
    for owner, entries in fused.items():
        for group in _fused_groups(owner, entries, resolver, config, reader, power):
            for output_name in (n for names in group.names.values() for n in names):
                claim(output_name, f"{owner}.{group.parameter}")
            groups.append(group)

    # One scale for every module: the adapter's default alpha / r**p.
    scale = config["lora_alpha"] / config["r"] ** power
    for group in groups:
        _check_deadline(deadline)
        group.plan()
        if any(
            not math.isclose(own / scale, 1.0, rel_tol=1e-12, abs_tol=0.0)
            for own in group.scales()
        ):
            # Folding may promote a module to float32; learn which by doing it.
            for index, (name, a, b) in enumerate(group.tensors(scale)):
                output = group.outputs[index]
                group.outputs[index] = dataclasses.replace(
                    output, a_dtype=_dtype_name(a), b_dtype=_dtype_name(b)
                )
    groups.sort(key=lambda group: group.outputs[0].name)
    # A merged layer whose B factors are all zero needs no rank of its own.
    rank = max(1, *(output.rank for group in groups for output in group.outputs))
    input_rank = max(group.input_rank for group in groups)
    rank_expanded = rank > input_rank
    if rank_expanded and not allow_rank_expansion:
        expanded = next(
            (
                group
                for group in groups
                if isinstance(group, _MergedParts)
                and any(output.rank > input_rank for output in group.outputs)
            ),
            None,
        )
        source_label = (
            expanded.source_label
            if expanded is not None
            else "linear_attn.in_proj_qkv and in_proj_z"
        )
        target_label = expanded.target_label if expanded is not None else "in_proj_qkvz"
        raise ValueError(
            f"This adapter's {source_label} have different "
            f"LoRA A factors. River trains them as one fused {target_label} module, "
            f"so the exact import needs rank {rank} instead of {input_rank}. "
            "Pass allow_rank_expansion=True to import it at that rank."
        )
    identity = (
        all(isinstance(group, _Plain) and group.identity for group in groups)
        and rank == config["r"]
        and all(group.outputs[0].rank == rank for group in groups)
        and not config.get("rank_pattern")
        and not config.get("alpha_pattern")
        and not config.get("use_rslora")
    )
    if identity:
        # The source files are uploaded unchanged, so the model must be
        # created with exactly the alpha they declare: the server and the
        # trainer compare it for equality.
        alpha = config["lora_alpha"]
    else:
        alpha = scale * rank
        # Tidy float noise near a whole number (7.9999999999 -> 8), but only
        # relative to alpha's own size: a small positive alpha must never
        # round to zero, which would erase the update.
        if round(alpha) and math.isclose(
            alpha, round(alpha), rel_tol=1e-12, abs_tol=0.0
        ):
            alpha = round(alpha)
    return _Plan(
        root,
        config,
        base_model,
        revision,
        groups,
        rank,
        alpha,
        scale,
        rank_expanded,
        identity,
    )


def _write(plan: _Plan, destination: Path, deadline: float | None = None) -> None:
    """Stream every group into one safetensors file and write the config."""
    import torch

    header: dict[str, Any] = {"__metadata__": {"format": "pt"}}
    offset = 0
    for group in plan.groups:
        for output in group.outputs:
            for factor, dtype, shape in (
                ("A", output.a_dtype, [plan.rank, output.columns]),
                ("B", output.b_dtype, [output.rows, plan.rank]),
            ):
                size = math.prod(shape) * getattr(torch, _FACTOR_DTYPES[dtype]).itemsize
                header[f"{_RIVER_PREFIX}{output.name}.lora_{factor}.weight"] = {
                    "dtype": dtype,
                    "shape": shape,
                    "data_offsets": [offset, offset + size],
                }
                offset += size
    encoded = json.dumps(header, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 8)

    destination.mkdir()
    with (destination / WEIGHTS_FILE).open("wb") as file:
        file.write(struct.pack("<Q", len(encoded)))
        file.write(encoded)
        for group in plan.groups:
            _check_deadline(deadline)
            produced = group.tensors(plan.scale)
            for output in group.outputs:
                name, a, b = next(produced)
                if (
                    name != output.name
                    or a.shape[0] != output.rank
                    or (_dtype_name(a), _dtype_name(b))
                    != (output.a_dtype, output.b_dtype)
                ):
                    raise AssertionError(f"Conversion plan mismatch at {name}")
                if a.shape[0] < plan.rank:
                    pad = plan.rank - a.shape[0]
                    a = torch.cat([a, a.new_zeros(pad, a.shape[1])])
                    b = torch.cat([b, b.new_zeros(b.shape[0], pad)], dim=1)
                a = _revive_dead_directions(name, a, b)
                for tensor in (a, b):
                    if not tensor.isfinite().all():
                        raise ValueError(f"Adapter module {name} has non-finite values")
                    file.write(tensor.contiguous().view(torch.uint8).numpy())
            if next(produced, None) is not None:
                raise AssertionError("Conversion plan mismatch: extra tensors")
        if file.tell() != 8 + len(encoded) + offset:
            raise AssertionError("Conversion wrote an unexpected number of bytes")

    config = plan.config
    river_config = {
        "peft_type": "LORA",
        "task_type": config.get("task_type") or "CAUSAL_LM",
        "base_model_name_or_path": plan.base_model,
        "revision": plan.revision,
        "r": plan.rank,
        "lora_alpha": plan.alpha,
        "lora_dropout": 0.0,
        "bias": "none",
        "use_rslora": False,
        "use_dora": False,
        "fan_in_fan_out": False,
        "target_modules": sorted(
            {
                output.name.rsplit(".", 1)[-1]
                for group in plan.groups
                for output in group.outputs
            }
        ),
        "rank_pattern": {},
        "alpha_pattern": {},
        "modules_to_save": None,
        "init_lora_weights": True,
        "inference_mode": True,
    }
    (destination / CONFIG_FILE).write_text(json.dumps(river_config, indent=2) + "\n")


def _convert(
    root: Path,
    output: str | Path,
    *,
    base_model: str | None,
    revision: str | None,
    allow_rank_expansion: bool,
    deadline: float | None = None,
) -> AdapterSummary:
    destination = Path(output).resolve()
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    plan = _plan(
        root,
        base_model=base_model,
        revision=revision,
        allow_rank_expansion=allow_rank_expansion,
        deadline=deadline,
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f".{destination.name}-", dir=destination.parent
    ) as staging:
        staged = Path(staging) / "adapter"
        _write(plan, staged, deadline)
        if destination.exists():
            raise FileExistsError(f"Destination already exists: {destination}")
        os.rename(staged, destination)
    return plan.summary


def to_river_adapter(
    source: str | Path,
    output: str | Path,
    *,
    base_model: str | None = None,
    revision: str | None = None,
    allow_rank_expansion: bool = True,
) -> AdapterSummary:
    """Convert an HF/PEFT LoRA adapter to River's layout in a new directory.

    Every module is resolved against the safetensors headers of the adapter's
    base model (``base_model_name_or_path``, or ``base_model``; a local
    directory or a Hugging Face Hub id). Rank and alpha patterns and rsLoRA
    are folded into one rank and alpha by padding each module's rank (zero B
    columns, freshly initialized A rows) and rescaling its factors, so every
    update B @ A * scale is unchanged up to ordinary rounding in the factors'
    dtype (a module whose half-precision factors cannot hold the folded scale
    within one rounding step is stored in float32) and the padding trains. Qwen
    gated-delta-net adapters whose ``in_proj_qkv`` and ``in_proj_z`` A factors
    differ merge at their combined rank; with ``allow_rank_expansion=False``
    a rank increase raises. Writes ``output`` atomically and never
    overwrites it.
    """
    return _convert(
        check_adapter(source),
        output,
        base_model=base_model,
        revision=revision,
        allow_rank_expansion=allow_rank_expansion,
    )


@contextmanager
def prepared_adapter(
    source: str | os.PathLike[str],
    *,
    base_model: str | None = None,
    default_base_model: str | None = None,
    revision: str | None = None,
    allow_rank_expansion: bool = True,
    deadline: float | None = None,
) -> Iterator[PreparedAdapter]:
    """Yield a River-layout version of ``source`` and its summary.

    The adapter is resolved against its base model either way. When every
    key, the rank and the alpha are already River's, ``source`` itself is
    yielded; otherwise a converted copy in a temporary directory.
    ``deadline`` (a ``time.monotonic()`` value) bounds the conversion.
    """
    root = check_adapter(source)
    if base_model is None and not _read_config(root).get("base_model_name_or_path"):
        base_model = default_base_model
    plan = _plan(
        root,
        base_model=base_model,
        revision=revision,
        allow_rank_expansion=allow_rank_expansion,
        deadline=deadline,
    )
    if plan.identity:
        yield PreparedAdapter(root, plan.summary)
        return
    with tempfile.TemporaryDirectory(prefix="river-adapter-import-") as staging:
        output = Path(staging) / "adapter"
        _write(plan, output, deadline)
        yield PreparedAdapter(output, plan.summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-model")
    parser.add_argument("--revision")
    parser.add_argument(
        "--no-rank-expansion",
        action="store_true",
        help="Fail instead of combining the ranks of differing Qwen in_proj_qkv "
        "and in_proj_z adapters.",
    )
    args = parser.parse_args()
    summary = to_river_adapter(
        args.source,
        args.output,
        base_model=args.base_model,
        revision=args.revision,
        allow_rank_expansion=not args.no_rank_expansion,
    )
    print(
        f"River adapter saved to {args.output}: rank {summary.rank}, "
        f"alpha {summary.alpha:g}, {len(summary.modules)} modules"
        + (" (rank expanded)" if summary.rank_expanded else "")
    )


if __name__ == "__main__":
    main()
