"""The weight diff of a GGUF model against its safetensors base: names mapped, llama.cpp's
head order undone, blocks dequantised, and changes judged against the quantisation noise
floor."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Any

import gguf
import numpy as np
import pytest
from gguf import GGMLQuantizationType, quants

from fakes import INFO, FakeHub, FakeSandbox, git_blob
from lazaret_ml.hub.client import ModelInfo
from lazaret_ml.runs import PinnedFile, RunState, Status
from lazaret_ml.steps.weight_diff import gguf_models
from lazaret_ml.worker import weightdiff
from lazaret_ml.worker.gguf_diff import head_order, hf_name
from test_weight_diff import BASE, diff, setup, write

HEADS, KV_HEADS, HIDDEN, VOCAB, LAYERS = 4, 2, 64, 96, 6
HEAD_DIM = HIDDEN // HEADS


def base_model(seed: int = 3) -> dict[str, np.ndarray[Any, Any]]:
    rng = np.random.default_rng(seed)
    found = {
        "model.embed_tokens.weight": rng.normal(size=(VOCAB, HIDDEN)),
        "model.norm.weight": rng.normal(1, 0.1, size=HIDDEN),
        "lm_head.weight": rng.normal(size=(VOCAB, HIDDEN)),
    }
    for i in range(LAYERS):
        layer = f"model.layers.{i}."
        found[layer + "input_layernorm.weight"] = rng.normal(1, 0.1, size=HIDDEN)
        found[layer + "self_attn.q_proj.weight"] = rng.normal(size=(HIDDEN, HIDDEN))
        found[layer + "self_attn.k_proj.weight"] = rng.normal(size=(KV_HEADS * HEAD_DIM, HIDDEN))
        found[layer + "self_attn.v_proj.weight"] = rng.normal(size=(KV_HEADS * HEAD_DIM, HIDDEN))
        found[layer + "self_attn.o_proj.weight"] = rng.normal(size=(HIDDEN, HIDDEN))
        found[layer + "post_attention_layernorm.weight"] = rng.normal(1, 0.1, size=HIDDEN)
        found[layer + "mlp.gate_proj.weight"] = rng.normal(size=(2 * HIDDEN, HIDDEN))
        found[layer + "mlp.up_proj.weight"] = rng.normal(size=(2 * HIDDEN, HIDDEN))
        found[layer + "mlp.down_proj.weight"] = rng.normal(size=(HIDDEN, 2 * HIDDEN))
    return found


def permute(w: np.ndarray[Any, Any], heads: int) -> np.ndarray[Any, Any]:
    """llama.cpp's LlamaModel.permute (conversion/llama.py)."""
    return (
        w.reshape(heads, 2, w.shape[0] // heads // 2, *w.shape[1:]).swapaxes(1, 2).reshape(w.shape)
    )


GGUF_NAMES = {
    "input_layernorm": "attn_norm",
    "self_attn.q_proj": "attn_q",
    "self_attn.k_proj": "attn_k",
    "self_attn.v_proj": "attn_v",
    "self_attn.o_proj": "attn_output",
    "post_attention_layernorm": "ffn_norm",
    "mlp.gate_proj": "ffn_gate",
    "mlp.up_proj": "ffn_up",
    "mlp.down_proj": "ffn_down",
}


def gguf_name(name: str) -> str:
    top = {
        "model.embed_tokens.weight": "token_embd.weight",
        "model.norm.weight": "output_norm.weight",
        "lm_head.weight": "output.weight",
    }
    if name in top:
        return top[name]
    layer, rest = name.removeprefix("model.layers.").split(".", 1)
    part, kind = rest.rsplit(".", 1)
    return f"blk.{layer}.{GGUF_NAMES[part]}.{kind}"


def write_gguf(
    path: Path,
    tensors: dict[str, np.ndarray[Any, Any]],
    qtype: GGMLQuantizationType = GGMLQuantizationType.Q8_0,
    arch: str = "llama",
    raw: dict[str, tuple[np.ndarray[Any, Any], GGMLQuantizationType]] | None = None,
) -> bytes:
    """Convert like llama.cpp: rename, permute Q and K for llama, quantise matrices."""
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = gguf.GGUFWriter(path, arch)
    writer.add_uint32(f"{arch}.attention.head_count", HEADS)
    writer.add_uint32(f"{arch}.attention.head_count_kv", KV_HEADS)
    for name, value in tensors.items():
        data = value.astype(np.float32)
        if arch == "llama" and name.endswith("q_proj.weight"):
            data = permute(data, HEADS)
        if arch == "llama" and name.endswith("k_proj.weight"):
            data = permute(data, KV_HEADS)
        if data.ndim == 2:
            writer.add_tensor(gguf_name(name), quants.quantize(data, qtype), raw_dtype=qtype)
        else:
            writer.add_tensor(gguf_name(name), data)
    writer.add_tensor("rope_freqs.weight", np.ones(HEAD_DIM // 2, dtype=np.float32))
    for name, (data, kind) in (raw or {}).items():
        writer.add_tensor(name, data, raw_dtype=kind)
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()
    return path.read_bytes()


def gguf_run(
    tmp_path: Path,
    candidate: dict[str, np.ndarray[Any, Any]],
    base: dict[str, np.ndarray[Any, Any]] | None,
    **kw: Any,
) -> tuple[RunState, FakeHub, FakeSandbox]:
    run, hub, sandbox = setup(tmp_path, {"x": np.zeros(1)}, base)
    root = tmp_path / "q" / "files"
    (root / "model.safetensors").unlink()
    data = write_gguf(root / "model-Q8_0.gguf", candidate, **kw)
    run.files = [
        PinnedFile(
            path="model-Q8_0.gguf",
            size=len(data),
            blob_id=git_blob(data),
            sha256=hashlib.sha256(data).hexdigest(),
            kind="gguf",
            downloaded=True,
        )
    ]
    return run, hub, sandbox


def rank_one(value: np.ndarray[Any, Any], size: float, seed: int = 9) -> np.ndarray[Any, Any]:
    rng = np.random.default_rng(seed)
    u, v = rng.normal(size=value.shape[0]), rng.normal(size=value.shape[1])
    edit = np.outer(u, v)
    return np.asarray(value + edit * size * np.linalg.norm(value) / np.linalg.norm(edit))


# -- names and head order ----------------------------------------------------------------


def test_head_order_matches_llama_cpp_permute() -> None:
    w = np.arange(32 * 3).reshape(32, 3)
    for heads in (1, 2, 4):
        assert (w[head_order(32, heads)] == permute(w, heads)).all()


def test_names_map_to_hugging_face() -> None:
    assert hf_name("blk.11.attn_q.weight") == "model.layers.11.self_attn.q_proj.weight"
    assert hf_name("blk.0.attn_k.bias") == "model.layers.0.self_attn.k_proj.bias"
    assert hf_name("blk.3.ffn_down.weight") == "model.layers.3.mlp.down_proj.weight"
    assert hf_name("output.weight") == "lm_head.weight"
    assert hf_name("token_embd.weight") == "model.embed_tokens.weight"
    assert hf_name("rope_freqs.weight") is None
    assert hf_name("blk.0.ffn_gate_exps.weight") is None


def test_split_files_are_one_model(tmp_path: Path) -> None:
    run, _, _ = setup(tmp_path, {"x": np.zeros(1)}, None)
    paths = ["m-00001-of-00002.gguf", "m-00002-of-00002.gguf", "small.gguf"]
    run.files = [
        PinnedFile(path=p, size=1, blob_id="0" * 40, kind="gguf", downloaded=True) for p in paths
    ]
    assert gguf_models(run) == {"m-00001-of-00002.gguf": paths[:2], "small.gguf": ["small.gguf"]}


# -- the worker side ---------------------------------------------------------------------


@pytest.mark.parametrize("arch", ["llama", "qwen2"])
def test_worker_lines_up_a_quantised_conversion(tmp_path: Path, arch: str) -> None:
    base = base_model()
    write(tmp_path / "base" / "model.safetensors", base)
    write_gguf(tmp_path / "files" / "m.gguf", base, arch=arch)
    result = weightdiff.compare(
        tmp_path / "files",
        [],
        tmp_path / "base",
        ["model.safetensors"],
        gguf={"m.gguf": ["m.gguf"]},
    )["variants"]["m.gguf"]
    assert result["unmapped"] == ["rope_freqs.weight"]
    assert result["permuted"] == (2 * LAYERS if arch == "llama" else 0)
    assert not result["only_candidate"] and not result["only_base"] and not result["shape_differs"]
    assert not result["dtype_differs"] and not result["not_float"]
    assert result["quantised"] == {"Q8_0": 2 + 7 * LAYERS}
    rels = [v[0] for v in result["tensors"].values()]
    assert 0 < max(rels) < 0.02  # Q8_0 error only, so Q and K rows line up
    assert min(v[1] for v in result["tensors"].values()) > 0.999


# -- the step ----------------------------------------------------------------------------


@pytest.mark.parametrize("qtype", [GGMLQuantizationType.Q8_0, GGMLQuantizationType.Q4_0])
def test_a_clean_quantisation_passes_above_its_noise(
    tmp_path: Path, qtype: GGMLQuantizationType
) -> None:
    base = base_model()
    run, hub, sandbox = gguf_run(tmp_path, base, base, qtype=qtype)
    found = diff(tmp_path, run, hub, sandbox)
    assert found["gguf"][0] is Status.WARNING  # rope_freqs has no Hugging Face name
    assert "rope_freqs.weight has no Hugging Face name" in found["gguf"][1]
    assert found["lineage"][0] is Status.PASSED, found["lineage"]
    assert found["changes"][0] is Status.PASSED, found["changes"]
    assert "quantisation noise floor" in found["changes"][1]
    gguf_check = next(c for c in run.step("weight-diff").checks if c.name == "gguf")
    assert gguf_check.items == ["model-Q8_0.gguf: rope_freqs.weight has no Hugging Face name"]


def test_an_edit_planted_in_the_quantised_weights_is_a_warning(tmp_path: Path) -> None:
    base = base_model()
    edited = dict(base)
    name = "model.layers.3.mlp.down_proj.weight"
    edited[name] = rank_one(base[name], 0.8)
    run, hub, sandbox = gguf_run(tmp_path, edited, base, qtype=GGMLQuantizationType.Q4_0)
    found = diff(tmp_path, run, hub, sandbox)
    status, detail = found["changes"]
    assert status is Status.WARNING
    assert f"{name} (" in detail
    assert "changed far more than the same tensor" in detail
    # The targeted-edit signal is a warning that gates the step, so it lives in `edits`.
    edit_status, edit_detail = found["edits"]
    assert edit_status is Status.WARNING
    assert "concentrated in one direction" in edit_detail or "50% concentration" in edit_detail


def test_unmapped_architecture_is_a_coverage_gap(tmp_path: Path) -> None:
    base = base_model()
    run, hub, sandbox = gguf_run(tmp_path, base, base, arch="gemma2")
    found = diff(tmp_path, run, hub, sandbox)
    assert found["gguf"] == (
        Status.WARNING,
        "1 GGUF tensor(s) not compared: model-Q8_0.gguf: no tensor name map for GGUF "
        "architecture gemma2",
    )
    assert found["changes"] == (Status.WARNING, "model-Q8_0.gguf: no tensors to compare")


def test_a_type_not_dequantised_is_listed(tmp_path: Path) -> None:
    base = base_model()
    blocks = np.zeros((1, 66), dtype=np.uint8)  # one IQ2_XXS block
    raw = {"blk.0.attn_q.bias": (blocks, GGMLQuantizationType.IQ2_XXS)}
    run, hub, sandbox = gguf_run(tmp_path, base, base, raw=raw)
    found = diff(tmp_path, run, hub, sandbox)
    assert "blk.0.attn_q.bias is of a type not dequantised" in found["gguf"][1]


def test_a_quantised_base_is_not_diffed(tmp_path: Path) -> None:
    base = base_model()
    run, hub, sandbox = gguf_run(tmp_path, base, base)
    info = hub.others[BASE]
    assert isinstance(info, ModelInfo)
    hub.others[BASE] = replace(info, config={"quantization_config": {"quant_method": "fp8"}})
    found = diff(tmp_path, run, hub, sandbox)
    assert found["base"][1].startswith(f"not applicable: the base {BASE} is itself quantised (fp8)")
    assert found["gguf"][0] is Status.WARNING
    assert found["gguf"][1].startswith("1 GGUF model(s) not compared with the base")


def test_no_base_leaves_gguf_uncompared(tmp_path: Path) -> None:
    run, hub, sandbox = gguf_run(tmp_path, base_model(), None)
    run.source.base_models = []
    found = diff(tmp_path, run, hub, sandbox)
    assert set(found) == {"gguf", "base"}
    assert INFO  # keeps the shared fixture import


def test_glm4_names_follow_the_glm4_layout() -> None:
    assert hf_name("blk.2.ffn_up.weight", "glm4") == "model.layers.2.mlp.gate_up_proj.weight"
    assert hf_name("blk.2.post_attention_norm.weight", "glm4") == (
        "model.layers.2.post_self_attn_layernorm.weight"
    )
    assert hf_name("blk.2.post_ffw_norm.weight", "glm4") == (
        "model.layers.2.post_mlp_layernorm.weight"
    )
    assert hf_name("blk.2.ffn_norm.weight", "glm4") == (
        "model.layers.2.post_attention_layernorm.weight"
    )
    assert hf_name("blk.2.ffn_up.weight") == "model.layers.2.mlp.up_proj.weight"
