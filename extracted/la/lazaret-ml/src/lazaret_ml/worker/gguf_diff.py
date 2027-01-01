"""Read a GGUF model as Hugging Face-named float tensors for the weight diff. Runs in the worker.

A GGUF file stores the same weights as the base model's safetensors, under other names
and, for most tensors, quantised. To compare the two:

- names are mapped per architecture from llama.cpp's tensor names (``blk.N.attn_q.weight``)
  to the Hugging Face names the base uses (``model.layers.N.self_attn.q_proj.weight``).
  A tensor with no mapping is listed, never compared or dropped quietly;
- shapes are reversed: GGUF lists the fastest-moving dimension first;
- for the ``llama`` architecture, llama.cpp's converter reorders the rows of the query and
  key projections per attention head (``LlamaModel.permute`` in its ``conversion/llama.py``).
  The base's rows are read in that order, so the same weights line up;
- quantised tensors are dequantised whole block by whole block (see
  :func:`lazaret_ml.worker.gguf_values.chunks`), but only for the types in
  :data:`DEQUANTISED`, whose decoding the tests check against line-by-line translations of
  llama.cpp's ``dequantize_row_*``. Tensors of other types are listed as not compared.

Nothing here decides anything: the host reads what :func:`index` leaves out.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, replace
from pathlib import Path

from lazaret_ml.formats import gguf_file
from lazaret_ml.formats.gguf_meta import SCALARS, STRING
from lazaret_ml.formats.tensors import TensorError
from lazaret_ml.worker import weightdiff

# Types dequantised for the diff: float types read as they are, and block types whose
# decoding the tests check against translations of llama.cpp's reference code.
FLOAT_TYPES = frozenset(weightdiff.FLOATS)
DEQUANTISED = frozenset(
    {"Q4_0", "Q4_1", "Q5_0", "Q5_1", "Q8_0", "Q2_K", "Q3_K", "Q4_K", "Q5_K", "Q6_K", "IQ4_NL"}
    | {"IQ4_XS"}
)

# llama.cpp's per-layer tensor names, and the Hugging Face names of the dense decoder
# families whose GGUF architecture uses them (llama, mistral as llama, qwen2, qwen3).
_LAYER_NAMES = {
    "attn_norm": "input_layernorm",
    "attn_q": "self_attn.q_proj",
    "attn_k": "self_attn.k_proj",
    "attn_v": "self_attn.v_proj",
    "attn_output": "self_attn.o_proj",
    "attn_q_norm": "self_attn.q_norm",
    "attn_k_norm": "self_attn.k_norm",
    "ffn_norm": "post_attention_layernorm",
    "ffn_gate": "mlp.gate_proj",
    "ffn_up": "mlp.up_proj",
    "ffn_down": "mlp.down_proj",
}
_GLOBAL_NAMES = {
    "token_embd": "model.embed_tokens",
    "output_norm": "model.norm",
    "output": "lm_head",
}
# Per-architecture differences from those names. GLM-4 (0414, Glm4ForCausalLM) keeps the
# gate and up projections fused in one tensor, which llama.cpp stores as ffn_up, and adds
# a norm after attention and after the MLP. Checked against a real glm4 GGUF and the
# base's safetensors index.
_ARCH_LAYER_NAMES = {
    "glm4": {
        "ffn_up": "mlp.gate_up_proj",
        "post_attention_norm": "post_self_attn_layernorm",
        "post_ffw_norm": "post_mlp_layernorm",
    },
}
# Architectures mapped, and whether llama.cpp permuted their query and key rows.
ARCHITECTURES = {"llama": True, "qwen2": False, "qwen3": False, "glm4": False}
_BLOCK = re.compile(r"^blk\.(\d+)\.([a-z_]+)\.(weight|bias)$")
_GLOBAL = re.compile(r"^([a-z_]+)\.(weight|bias)$")


def hf_name(name: str, architecture: str = "llama") -> str | None:
    """The Hugging Face name of a llama.cpp tensor name, or None if it has none."""
    block = _BLOCK.match(name)
    if block:
        layer, part, kind = block.groups()
        names = {**_LAYER_NAMES, **_ARCH_LAYER_NAMES.get(architecture, {})}
        mapped = names.get(part)
        return f"model.layers.{layer}.{mapped}.{kind}" if mapped else None
    top = _GLOBAL.match(name)
    if top and top.group(1) in _GLOBAL_NAMES:
        return f"{_GLOBAL_NAMES[top.group(1)]}.{top.group(2)}"
    return None


def head_order(rows: int, heads: int) -> list[int]:
    """The base rows in the order llama.cpp's ``permute`` writes them for ``heads`` heads.

    ``permute`` reshapes the rows to (heads, 2, rows // heads // 2) and swaps the last two
    axes, so new row (h, j, k) holds old row h * head_dim + k * head_dim // 2 + j.
    """
    if heads <= 0 or rows % (2 * heads):
        raise TensorError(f"{rows} rows do not split into {heads} attention heads")
    dim = rows // heads
    half = dim // 2
    return [h * dim + k * half + j for h in range(heads) for j in range(half) for k in (0, 1)]


def metadata(parsed: gguf_file.GgufFile) -> dict[str, object]:
    """Scalar and string metadata values by key. Arrays are left out."""
    found: dict[str, object] = {}
    for key, raw in parsed.kv:
        (key_length,) = struct.unpack_from("<Q", raw, 0)
        at = 8 + key_length
        (kind,) = struct.unpack_from("<I", raw, at)
        if kind == STRING:
            (length,) = struct.unpack_from("<Q", raw, at + 4)
            found[key] = raw[at + 12 : at + 12 + length].decode("utf-8", errors="replace")
        elif kind in SCALARS:
            (found[key],) = struct.unpack_from(SCALARS[kind], raw, at + 4)
    return found


@dataclass
class Indexed:
    tensors: dict[str, weightdiff.Entry]  # by Hugging Face name, ready to compare
    architecture: str
    unmapped: list[str]  # GGUF names with no Hugging Face name
    undecoded: list[str]  # GGUF names of types not dequantised
    quantised: dict[str, str]  # Hugging Face name -> GGUF type, for block types
    permuted: dict[str, int]  # Hugging Face name -> heads its rows were reordered for
    bytes: int  # stored bytes of every tensor in the files
    tensor_count: int


def index(root: Path, files: list[str]) -> Indexed:
    """Every tensor of one GGUF model (one file, or the shards of a split file)."""
    tensors: dict[str, weightdiff.Entry] = {}
    unmapped: list[str] = []
    undecoded: list[str] = []
    quantised: dict[str, str] = {}
    permuted: dict[str, int] = {}
    architecture = ""
    meta: dict[str, object] = {}
    total = count = 0
    for rel in files:
        path = root / rel
        if root.resolve() not in path.resolve().parents:
            raise TensorError(f"{rel}: path leaves the folder")
        parsed = gguf_file.parse(path)
        found = metadata(parsed)
        arch = str(found.get(gguf_file.ARCHITECTURE_KEY, ""))
        if arch:
            if architecture and arch != architecture:
                raise TensorError(f"{rel}: architecture {arch} differs from {architecture}")
            architecture = arch
            meta.update(found)
        for t in parsed.tensors:
            total += t.nbytes
            count += 1
            if architecture not in ARCHITECTURES:
                unmapped.append(t.name)
                continue
            name = hf_name(t.name, architecture)
            if name is None:
                unmapped.append(t.name)
                continue
            if name in tensors:
                raise TensorError(f"{t.name[:100]}: in more than one file")
            if t.type_name not in FLOAT_TYPES and t.type_name not in DEQUANTISED:
                undecoded.append(t.name)
                continue
            if t.type_name not in FLOAT_TYPES:
                quantised[name] = t.type_name
            tensors[name] = weightdiff.Entry(
                path, t.type_name, tuple(reversed(t.dims)), parsed.data_start + t.offset, t.nbytes
            )
    if ARCHITECTURES.get(architecture):
        heads = meta.get(f"{architecture}.attention.head_count")
        kv_heads = meta.get(f"{architecture}.attention.head_count_kv", heads)
        for name in tensors:
            if ".self_attn.q_proj." in name or ".self_attn.k_proj." in name:
                n = heads if ".q_proj." in name else kv_heads
                if type(n) is not int or n <= 0:
                    raise TensorError(f"{architecture}: attention head count missing")
                permuted[name] = n
    return Indexed(
        tensors,
        architecture,
        sorted(unmapped),
        sorted(undecoded),
        quantised,
        permuted,
        total,
        count,
    )


def reorder(
    base: dict[str, weightdiff.Entry], permuted: dict[str, int]
) -> dict[str, weightdiff.Entry]:
    """The base with the rows of each permuted tensor read in llama.cpp's order."""
    out = dict(base)
    for name, heads in permuted.items():
        entry = base.get(name)
        if entry is None or entry.inline is not None or not entry.shape:
            continue
        out[name] = replace(entry, row_order=tuple(head_order(entry.shape[0], heads)))
    return out
