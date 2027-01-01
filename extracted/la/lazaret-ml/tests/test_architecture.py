"""Architecture checks on tiny dense models, without an inference framework."""

import json
import math
import struct
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeSandbox
from lazaret_ml.formats import architecture
from lazaret_ml.runs import Reason, Status
from lazaret_ml.worker import main as worker
from test_scan import scan
from weightfiles import safetensors

FAMILIES = ["llama", "mistral", "qwen2", "qwen3", "gemma", "gemma2", "bert", "gpt2"]
GLM_FAMILIES = ["chatglm", "glm", "glm4"]
Layout = dict[str, list[int]]


def example(model: str) -> tuple[dict[str, Any], Layout]:
    c: dict[str, Any] = dict(
        model_type=model,
        vocab_size=8,
        hidden_size=4,
        num_attention_heads=2,
        num_hidden_layers=1,
        intermediate_size=6,
        max_position_embeddings=16,
    )
    weights: Layout = {}

    def pair(name: str, width: int, *dims: int) -> None:
        weights[name + ".weight"] = [width, *dims]
        weights[name + ".bias"] = [width]

    if model == "chatglm":
        c = dict(
            model_type=model,
            architectures=["ChatGLMModel"],
            padded_vocab_size=8,
            hidden_size=4,
            num_layers=1,
            num_attention_heads=4,
            multi_query_attention=True,
            multi_query_group_num=2,
            kv_channels=4,
            ffn_hidden_size=6,
            tie_word_embeddings=False,
            add_qkv_bias=True,
            add_bias_linear=False,
        )
        weights = {
            "transformer.embedding.word_embeddings.weight": [8, 4],
            "transformer.encoder.final_layernorm.weight": [4],
            "transformer.output_layer.weight": [8, 4],
            "transformer.rotary_pos_emb.inv_freq": [1],
        }
        weights.update(
            {
                "transformer.encoder.layers.0." + name: shape
                for name, shape in {
                    "input_layernorm.weight": [4],
                    "post_attention_layernorm.weight": [4],
                    "self_attention.query_key_value.weight": [32, 4],
                    "self_attention.query_key_value.bias": [32],
                    "self_attention.dense.weight": [4, 16],
                    "mlp.dense_h_to_4h.weight": [12, 4],
                    "mlp.dense_4h_to_h.weight": [4, 6],
                }.items()
            }
        )
    elif model == "bert":
        weights["bert.embeddings.word_embeddings.weight"] = [8, 4]
        weights["bert.embeddings.position_embeddings.weight"] = [16, 4]
        weights["bert.embeddings.token_type_embeddings.weight"] = [2, 4]
        pair("bert.embeddings.LayerNorm", 4)
        for name in ["self.query", "self.key", "self.value", "output.dense"]:
            pair("bert.encoder.layer.0.attention." + name, 4, 4)
        pair("bert.encoder.layer.0.attention.output.LayerNorm", 4)
        pair("bert.encoder.layer.0.intermediate.dense", 6, 4)
        pair("bert.encoder.layer.0.output.dense", 4, 6)
        pair("bert.encoder.layer.0.output.LayerNorm", 4)
    elif model == "gpt2":
        c = dict(model_type=model, vocab_size=8, n_embd=4, n_layer=1, n_head=2, n_positions=16)
        weights["transformer.wte.weight"] = [8, 4]
        weights["transformer.wpe.weight"] = [16, 4]
        for layer in ["ln_f", "h.0.ln_1", "h.0.ln_2"]:
            pair("transformer." + layer, 4)
        for key, shape in {
            "attn.c_attn": [4, 12],
            "attn.c_proj": [4, 4],
            "mlp.c_fc": [4, 16],
            "mlp.c_proj": [16, 4],
        }.items():
            weights["transformer.h.0." + key + ".weight"] = shape
            weights["transformer.h.0." + key + ".bias"] = [shape[-1]]
    else:
        c.update(num_key_value_heads=1, head_dim=3, tie_word_embeddings=False)
        weights.update(
            {
                "model.embed_tokens.weight": [8, 4],
                "model.norm.weight": [4],
                "lm_head.weight": [8, 4],
            }
        )
        prefix = "model.layers.0."
        for name, shape in {
            "input_layernorm": [4],
            "post_attention_layernorm": [4],
            "self_attn.q_proj": [6, 4],
            "self_attn.k_proj": [3, 4],
            "self_attn.v_proj": [3, 4],
            "self_attn.o_proj": [4, 6],
            "mlp.gate_proj": [6, 4],
            "mlp.up_proj": [6, 4],
            "mlp.down_proj": [4, 6],
        }.items():
            weights[prefix + name + ".weight"] = shape
        if model in {"qwen2", "glm", "glm4"}:
            for key, width in [("q", 6), ("k", 3), ("v", 3)]:
                weights[prefix + "self_attn." + key + "_proj.bias"] = [width]
        if model in {"glm", "glm4"}:
            c["architectures"] = ["Glm4ForCausalLM" if model == "glm4" else "GlmForCausalLM"]
            del weights[prefix + "mlp.gate_proj.weight"]
            del weights[prefix + "mlp.up_proj.weight"]
            weights[prefix + "mlp.gate_up_proj.weight"] = [12, 4]
        if model == "glm4":
            for key in ("post_self_attn_layernorm", "post_mlp_layernorm"):
                weights[prefix + key + ".weight"] = [4]
        if model == "qwen3":
            for key in ("q", "k"):
                weights[prefix + "self_attn." + key + "_norm.weight"] = [3]
        if model == "gemma2":
            for key in ("pre", "post"):
                weights[prefix + key + "_feedforward_layernorm.weight"] = [4]
    return c, weights


def write(root: Path, c: dict[str, Any], weights: Layout) -> list[str]:
    root.mkdir(exist_ok=True)
    (root / "config.json").write_text(json.dumps(c))
    paths = ["a.safetensors", "b.safetensors"]
    for i, path in enumerate(paths):
        entries = {
            k: ("F32", dims, bytes(math.prod(dims) * 4)) for k, dims in list(weights.items())[i::2]
        }
        safetensors(root / path, entries)
    return paths


@pytest.mark.parametrize("model", FAMILIES + GLM_FAMILIES)
def test_across_shards_and_bad_projection(tmp_path: Path, model: str) -> None:
    c, w = example(model)
    valid = architecture.validate(tmp_path, write(tmp_path, c, w))
    assert valid["status"] == "checked", valid
    key = {
        "bert": "bert.encoder.layer.0.attention.self.key.weight",
        "gpt2": "transformer.h.0.attn.c_attn.weight",
        "chatglm": "transformer.encoder.layers.0.self_attention.query_key_value.weight",
        "glm": "model.layers.0.mlp.gate_up_proj.weight",
        "glm4": "model.layers.0.post_mlp_layernorm.weight",
    }.get(model, "model.layers.0.self_attn.k_proj.weight")
    w[key] = [4, 3]
    result = architecture.validate(tmp_path, write(tmp_path, c, w))
    assert result["status"] == "invalid" and key in result["detail"]


@pytest.mark.parametrize("model", FAMILIES + GLM_FAMILIES)
def test_missing_and_duplicate_weights(tmp_path: Path, model: str) -> None:
    c, w = example(model)
    paths = write(tmp_path, c, w)
    result = architecture.validate(tmp_path, [*paths, paths[0]])
    assert result["status"] == "invalid" and "duplicate" in result["detail"]
    w.pop(next(iter(w)))
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"


@pytest.mark.parametrize(
    "overrides",
    [
        {"num_hidden_layers": 0},
        {"num_hidden_layers": 2},
        {"num_hidden_layers": 10**9},
        {"hidden_size": True},
        {"num_key_value_heads": 3},
        {"num_attention_heads": 0},
        {"vocab_size": 7},
        {"intermediate_size": 8},
        {"architectures": ["BertModel"]},
    ],
)
def test_invalid_dimensions(tmp_path: Path, overrides: dict[str, Any]) -> None:
    c, w = example("llama")
    assert architecture.validate(tmp_path, write(tmp_path, c | overrides, w))["status"] == "invalid"


@pytest.mark.parametrize("model", GLM_FAMILIES)
def test_glm_dimensions_and_extra_tensor(tmp_path: Path, model: str) -> None:
    c, w = example(model)
    layer_key = "num_layers" if model == "chatglm" else "num_hidden_layers"
    for overrides in ({layer_key: 2}, {"hidden_size": 5}):
        assert (
            architecture.validate(tmp_path, write(tmp_path, c | overrides, w))["status"]
            == "invalid"
        )
    w["extra.weight"] = [4]
    result = architecture.validate(tmp_path, write(tmp_path, c, w))
    assert result["status"] == "review" and "extra.weight" in result["detail"]


def test_chatglm_head_and_tokenizer_use_padded_vocab(tmp_path: Path) -> None:
    c, w = example("chatglm")
    paths = write(tmp_path, c, w)
    tokenizer = tmp_path / "tokenizer.json"
    tokenizer.write_text('{"model":{"vocab":{"last":7}}}')
    assert architecture.validate(tmp_path, paths, tokenizer=True)["status"] == "checked"
    tokenizer.write_text('{"model":{"vocab":{"past_end":8}}}')
    assert architecture.validate(tmp_path, paths, tokenizer=True)["status"] == "invalid"
    del w["transformer.output_layer.weight"]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"
    assert (
        architecture.validate(tmp_path, write(tmp_path, c | {"tie_word_embeddings": True}, w))[
            "status"
        ]
        == "checked"
    )


@pytest.mark.parametrize(
    "config",
    [
        {"model_type": "chatglm", "inner_hidden_size": 16},
        {"model_type": "chatglm", "ffn_hidden_size": 6, "quantization_bit": 4},
        {"model_type": "chatglm", "ffn_hidden_size": 6, "pre_seq_len": 32},
        {"model_type": "glm4_moe", "n_routed_experts": 160},
        {"model_type": "glm4", "n_routed_experts": 160},
        {"model_type": "qwen3_vl_moe", "num_experts": 128},
        {"model_type": "qwen3", "num_experts": 128},
        {"model_type": "qwen2_vl", "vision_config": {}},
    ],
)
def test_glm_and_recognized_variants_are_not_covered(
    tmp_path: Path, config: dict[str, Any]
) -> None:
    (tmp_path / "config.json").write_text(json.dumps(config))
    assert architecture.validate(tmp_path, [])["status"] == "uncovered"


@pytest.mark.parametrize("name", ["ChatGLMModel", "Glm4MoeForCausalLM", "Qwen3_5ForCausalLM"])
@pytest.mark.parametrize("model_type", [None, "something_else"])
def test_a_known_class_without_its_model_type_requires_review(
    tmp_path: Path, name: str, model_type: str | None
) -> None:
    config = {"architectures": [name]} | ({"model_type": model_type} if model_type else {})
    (tmp_path / "config.json").write_text(json.dumps(config))
    assert architecture.validate(tmp_path, [])["status"] == "review"


@pytest.mark.parametrize("key", ["quantization_config", "vision_config"])
def test_only_a_real_marker_skips_the_check(tmp_path: Path, key: str) -> None:
    c, w = example("llama")
    paths = write(tmp_path, c | {key: {"bits": 4}}, w)
    assert architecture.validate(tmp_path, paths)["status"] == "uncovered"
    broken_values: list[Any] = [{}, [], "yes", 1, False]
    for broken in broken_values:
        paths = write(tmp_path, c | {key: broken}, w)
        result = architecture.validate(tmp_path, paths)
        assert result["status"] == "review" and key in result["detail"]
    assert (
        architecture.validate(tmp_path, write(tmp_path, c | {key: None}, w))["status"] == "checked"
    )


KIMI_K2 = {
    "model_type": "kimi_k2",
    "architectures": ["DeepseekV3ForCausalLM"],
    "num_hidden_layers": 2,
    "n_routed_experts": 4,
    "num_experts_per_tok": 2,
    "kv_lora_rank": 8,
    "qk_rope_head_dim": 4,
    "quantization_config": {"quant_method": "fp8"},
}
KIMI_LINEAR = {
    "model_type": "kimi_linear",
    "num_hidden_layers": 2,
    "num_experts": 4,
    "num_experts_per_token": 2,
    "kv_lora_rank": 8,
    "qk_rope_head_dim": 4,
    "linear_attn_config": {"full_attn_layers": [2], "kda_layers": [1]},
}
MINIMAX_M1 = {
    "model_type": "minimax_m1",
    "num_hidden_layers": 2,
    "num_local_experts": 4,
    "num_experts_per_tok": 2,
    "attn_type_list": [0, 1],
}


@pytest.mark.parametrize(
    ("config", "reason"),
    [
        (KIMI_K2, "multi-head latent attention, quantized weights"),
        (KIMI_LINEAR, "hybrid linear attention"),
        (MINIMAX_M1, "hybrid attention"),
        (
            {
                "model_type": "kimi_k25",
                "text_config": KIMI_K2,
                "vision_config": {"patch_size": 14},
            },
            "multimodal mixture of experts",
        ),
        (
            MINIMAX_M1
            | {"model_type": "minimax", "layer_types": ["linear_attention", "full_attention"]},
            "hybrid attention",
        ),
        (
            MINIMAX_M1 | {"model_type": "minimax_m2", "attn_type_list": [1, 1]},
            "mixture of experts",
        ),
        (
            {"architectures": ["MoonshotKimiaForCausalLM"], "kimia_audio_output_vocab": 32},
            "audio and text model",
        ),
    ],
)
def test_specialized_layouts_are_not_covered(
    tmp_path: Path, config: dict[str, Any], reason: str
) -> None:
    (tmp_path / "config.json").write_text(json.dumps(config))
    result = architecture.validate(tmp_path, [])
    assert result["status"] == "uncovered" and reason in result["detail"]


@pytest.mark.parametrize(
    ("config", "field"),
    [
        ({"model_type": "kimi_k2", "num_hidden_layers": 2, "hidden_size": 4}, "n_routed_experts"),
        (KIMI_K2 | {"n_routed_experts": True}, "n_routed_experts"),
        (KIMI_K2 | {"num_experts_per_tok": 5}, "num_experts_per_tok"),
        (KIMI_K2 | {"kv_lora_rank": 0}, "kv_lora_rank"),
        (KIMI_K2 | {"quantization_config": {"quant_method": 8}}, "quant_method"),
        (
            KIMI_LINEAR | {"linear_attn_config": {"full_attn_layers": [1], "kda_layers": [1]}},
            "linear_attn_config",
        ),
        (MINIMAX_M1 | {"attn_type_list": [False, 1]}, "attn_type_list"),
        ({"model_type": "kimi_k3", "text_config": KIMI_LINEAR}, "vision_config"),
    ],
)
def test_invalid_specialized_markers_fail(
    tmp_path: Path, config: dict[str, Any], field: str
) -> None:
    (tmp_path / "config.json").write_text(json.dumps(config))
    result = architecture.validate(tmp_path, [])
    assert result["status"] == "invalid" and field in result["detail"]


def moe_example(model: str) -> tuple[dict[str, Any], Layout]:
    """Three layers of width 4 with three experts. The first layer is dense."""
    c: dict[str, Any] = dict(
        model_type=model,
        architectures=["Qwen2MoeForCausalLM" if model == "qwen2_moe" else "Qwen3MoeForCausalLM"],
        vocab_size=8,
        hidden_size=4,
        num_attention_heads=2,
        num_key_value_heads=1,
        num_hidden_layers=3,
        intermediate_size=6,
        moe_intermediate_size=5,
        num_experts=3,
        num_experts_per_tok=2,
        decoder_sparse_step=1,
        mlp_only_layers=[0],
        tie_word_embeddings=False,
    )
    w: Layout = {
        "model.embed_tokens.weight": [8, 4],
        "model.norm.weight": [4],
        "lm_head.weight": [8, 4],
    }

    def mlp(name: str, inner: int) -> None:
        w[name + ".gate_proj.weight"] = [inner, 4]
        w[name + ".up_proj.weight"] = [inner, 4]
        w[name + ".down_proj.weight"] = [4, inner]

    dim = 2
    if model == "qwen2_moe":
        c["shared_expert_intermediate_size"] = 7
    else:
        dim = c["head_dim"] = 3
        c["attention_bias"] = False
    for i in range(3):
        prefix = f"model.layers.{i}."
        w[prefix + "input_layernorm.weight"] = [4]
        w[prefix + "post_attention_layernorm.weight"] = [4]
        w[prefix + "self_attn.o_proj.weight"] = [4, 2 * dim]
        for key, width in (("q", 2 * dim), ("k", dim), ("v", dim)):
            w[prefix + f"self_attn.{key}_proj.weight"] = [width, 4]
            if model == "qwen2_moe":
                w[prefix + f"self_attn.{key}_proj.bias"] = [width]
        if model == "qwen3_moe":
            w[prefix + "self_attn.q_norm.weight"] = [dim]
            w[prefix + "self_attn.k_norm.weight"] = [dim]
        if i == 0:
            mlp(prefix + "mlp", 6)
            continue
        w[prefix + "mlp.gate.weight"] = [3, 4]
        for expert in range(3):
            mlp(prefix + f"mlp.experts.{expert}", 5)
        if model == "qwen2_moe":
            mlp(prefix + "mlp.shared_expert", 7)
            w[prefix + "mlp.shared_expert_gate.weight"] = [1, 4]
    return c, w


def outcome(root: Path, c: dict[str, Any], w: Layout) -> tuple[str, str]:
    result = architecture.validate(root, write(root, c, w))
    return result["status"], result["detail"]


MOE = pytest.mark.parametrize("model", ["qwen2_moe", "qwen3_moe"])


@MOE
def test_moe_layout_passes(tmp_path: Path, model: str) -> None:
    c, w = moe_example(model)
    status, detail = outcome(tmp_path, c, w)
    assert status == "checked", detail
    assert f"3 layers, {len(w)} tensor shapes" in detail
    del w["lm_head.weight"]
    assert outcome(tmp_path, c, w)[0] == "invalid"
    assert outcome(tmp_path, c | {"tie_word_embeddings": True}, w)[0] == "checked"


@MOE
@pytest.mark.parametrize(
    ("key", "shape"),
    [
        ("model.layers.2.mlp.experts.2.down_proj.weight", None),
        ("model.layers.1.mlp.experts.0.up_proj.weight", [6, 4]),
        ("model.layers.1.mlp.gate.weight", None),
        ("model.layers.1.mlp.gate.weight", [4, 4]),
        ("model.layers.0.mlp.gate_proj.weight", [5, 4]),
        ("model.layers.1.self_attn.k_proj.weight", [4, 4]),
    ],
)
def test_moe_missing_or_misshapen_tensor(
    tmp_path: Path, model: str, key: str, shape: list[int] | None
) -> None:
    c, w = moe_example(model)
    if shape is None:
        del w[key]
    else:
        w[key] = shape
    status, detail = outcome(tmp_path, c, w)
    assert status == "invalid" and key in detail


@pytest.mark.parametrize(
    ("key", "shape"),
    [
        ("mlp.shared_expert.up_proj.weight", [5, 4]),
        ("mlp.shared_expert.down_proj.weight", None),
        ("mlp.shared_expert_gate.weight", [3, 4]),
        ("mlp.shared_expert_gate.weight", None),
    ],
)
def test_qwen2_moe_shared_expert(tmp_path: Path, key: str, shape: list[int] | None) -> None:
    c, w = moe_example("qwen2_moe")
    key = "model.layers.2." + key
    del w[key]
    if shape:
        w[key] = shape
    status, detail = outcome(tmp_path, c, w)
    assert status == "invalid" and key in detail


@MOE
def test_moe_sparse_and_dense_layers(tmp_path: Path, model: str) -> None:
    c, w = moe_example(model)
    # Every second layer is sparse: layer 1 only. Layer 2 then has to be dense.
    step = c | {"decoder_sparse_step": 2, "mlp_only_layers": []}
    status, detail = outcome(tmp_path, step, w)
    assert status == "invalid" and "model.layers.2.mlp.gate_proj.weight" in detail
    mixed = {k: v for k, v in w.items() if not k.startswith("model.layers.2.mlp.")}
    for name in ("gate_proj", "up_proj", "down_proj"):
        mixed[f"model.layers.2.mlp.{name}.weight"] = w[f"model.layers.0.mlp.{name}.weight"]
    assert outcome(tmp_path, step, mixed)[0] == "checked"
    assert outcome(tmp_path, c | {"mlp_only_layers": [0, 2]}, mixed)[0] == "checked"
    # With no exceptions listed, the dense first layer is missing its experts.
    assert outcome(tmp_path, c | {"mlp_only_layers": None}, w)[0] == "invalid"


@MOE
def test_moe_extra_tensors_need_review(tmp_path: Path, model: str) -> None:
    c, w = moe_example(model)
    for extra in (
        "model.layers.1.mlp.experts.3.up_proj.weight",
        "model.layers.1.mlp.experts.0.up_proj.bias",
        "model.layers.0.mlp.gate.weight",
        "visual.patch_embed.weight",
    ):
        status, detail = outcome(tmp_path, c, w | {extra: [4]})
        assert status == "review" and extra in detail


def test_moe_attention_bias(tmp_path: Path) -> None:
    c, w = moe_example("qwen3_moe")
    c["attention_bias"] = True
    assert outcome(tmp_path, c, w)[0] == "invalid"
    for i in range(3):
        for key, width in (("q", 6), ("k", 3), ("v", 3), ("o", 4)):
            w[f"model.layers.{i}.self_attn.{key}_proj.bias"] = [width]
    assert outcome(tmp_path, c, w)[0] == "checked"
    c, w = moe_example("qwen2_moe")
    assert outcome(tmp_path, c | {"qkv_bias": False}, w)[0] == "review"
    unbiased = {k: v for k, v in w.items() if not k.endswith(".bias")}
    assert outcome(tmp_path, c, unbiased)[0] == "invalid"
    assert outcome(tmp_path, c | {"qkv_bias": False}, unbiased)[0] == "checked"
    assert outcome(tmp_path, c | {"head_dim": 3}, w)[0] == "invalid"


@MOE
@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"num_experts": 10**9}, "expert tensors"),
        ({"num_experts": 2**31, "num_hidden_layers": 4096}, "expert tensors"),
        ({"num_experts": 2**31 + 1}, "num_experts"),
        ({"num_experts": 0}, "num_experts"),
        ({"num_experts": True}, "num_experts"),
        ({"num_experts": None}, "num_experts"),
        ({"num_experts_per_tok": 4}, "num_experts_per_tok"),
        ({"num_hidden_layers": 10**9}, "layer count"),
        ({"moe_intermediate_size": -1}, "moe_intermediate_size"),
        ({"num_key_value_heads": None}, "num_key_value_heads"),
        ({"decoder_sparse_step": 0}, "decoder_sparse_step"),
        ({"mlp_only_layers": [3]}, "mlp_only_layers"),
        ({"mlp_only_layers": [False]}, "mlp_only_layers"),
        ({"mlp_only_layers": "0"}, "mlp_only_layers"),
    ],
)
def test_moe_invalid_config(
    tmp_path: Path, model: str, overrides: dict[str, Any], reason: str
) -> None:
    c, w = moe_example(model)
    status, detail = outcome(tmp_path, c | overrides, w)
    assert status == "invalid" and reason in detail


@MOE
@pytest.mark.parametrize(
    "overrides",
    [
        {"quantization_config": {"quant_method": "gptq", "bits": 4}},
        {"quantization": {"group_size": 64, "bits": 4}},
        {"compression_config": {"quant_method": "compressed-tensors"}},
        {"vision_config": {"depth": 2}},
        {"n_routed_experts": 3},
    ],
)
def test_moe_variants_are_not_covered(
    tmp_path: Path, model: str, overrides: dict[str, Any]
) -> None:
    c, w = moe_example(model)
    assert outcome(tmp_path, c | overrides, w)[0] == "uncovered"


@MOE
def test_moe_with_another_dtype_needs_review(tmp_path: Path, model: str) -> None:
    c, w = moe_example(model)
    assert outcome(tmp_path, c | {"torch_dtype": "bfloat16"}, w)[0] == "review"


@MOE
@pytest.mark.parametrize("stacked", ["mlp.switch_mlp.up_proj.weight", "mlp.experts.gate_up_proj"])
def test_moe_stacked_experts_are_not_covered(tmp_path: Path, model: str, stacked: str) -> None:
    c, w = moe_example(model)
    separate = {k: v for k, v in w.items() if ".experts." not in k}
    name = "model.layers.1." + stacked
    status, detail = outcome(tmp_path, c, separate | {name: [3, 5, 4]})
    assert status == "uncovered" and "stacked" in detail
    # A stacked tensor beside separate experts does not hide a missing one.
    del w["model.layers.1.mlp.experts.1.up_proj.weight"]
    assert outcome(tmp_path, c, w | {name: [3, 5, 4]})[0] == "invalid"


def test_extra_layer_and_optional_tied_head(tmp_path: Path) -> None:
    c, w = example("llama")
    del w["lm_head.weight"]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"
    c["tie_word_embeddings"] = True
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "checked"
    w["model.layers.1.input_layernorm.weight"] = [4]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"


def test_scope_and_diagnostics(tmp_path: Path) -> None:
    c, w = example("mistral")
    change: dict[str, Any]
    for change in ({"quantization_config": {}}, {"torch_dtype": "float16"}):
        assert architecture.validate(tmp_path, write(tmp_path, c | change, w))["status"] == "review"
    w["something.else"] = [1]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "review"
    c["model_type"] = "whisper"
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "unsupported"
    (tmp_path / "config.json").write_bytes(b'{"model_type":"bert","model_type":"gpt2"}')
    assert architecture.validate(tmp_path, [])["status"] == "invalid"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("checked", Status.PASSED),
        ("invalid", Status.FAILED),
        ("review", Status.WARNING),
        ("bogus", Status.FAILED),
    ],
)
def test_scan_routes_worker_results(tmp_path: Path, status: str, expected: Status) -> None:
    box = FakeSandbox(
        architecture_result={"task": "architecture", "status": status, "detail": "test result"}
    )
    run = scan(tmp_path, sandbox=box)
    check = next(c for c in run.step("scan").checks if c.name == "architecture")
    assert check.status is expected
    assert "architecture" in box.read_only_jobs
    if status == "bogus":
        assert check.reason is Reason.ERROR


def test_worker_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = write(tmp_path / "files", *example("bert"))
    monkeypatch.setattr(worker, "QUARANTINE", tmp_path)
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"task": "architecture", "files": paths}))
    worker.main([str(job)])
    assert json.loads(capsys.readouterr().out)["status"] == "checked"


@pytest.mark.parametrize(
    "bad",
    [
        {"model": {"vocab": {"hello": 8}}},
        {"model": {"vocab": [["a", 0]] * 9}},
        {"model": {"vocab": {"a": 1}}, "added_tokens": [{"id": 8}]},
    ],
)
def test_token_ids_must_fit_embeddings(tmp_path: Path, bad: dict[str, Any]) -> None:
    paths = write(tmp_path, *example("bert"))
    tok = tmp_path / "tokenizer.json"
    tok.write_text(json.dumps({"model": {"vocab": {"last": 7}}}))
    assert architecture.validate(tmp_path, paths, tokenizer=True)["status"] == "checked"
    tok.write_text(json.dumps(bad))
    assert architecture.validate(tmp_path, paths, tokenizer=True)["status"] == "invalid"


def stored(root: Path, name: str, entry: tuple[str, list[int], bytes]) -> list[str]:
    """One more shard with one tensor."""
    safetensors(root / "c.safetensors", {name: entry})
    return ["a.safetensors", "b.safetensors", "c.safetensors"]


@pytest.mark.parametrize("model", ["llama", "bert", "chatglm", "gpt2"])
def test_tied_output_matrix_is_compared_with_the_embedding(tmp_path: Path, model: str) -> None:
    c, w = example(model)
    name = {
        "bert": "cls.predictions.decoder.weight",
        "chatglm": "transformer.output_layer.weight",
    }.get(model, "lm_head.weight")
    if model == "bert":
        c["architectures"] = ["BertForMaskedLM"]
        w.update(legacy_bert()[1])
        w = {k.replace(".gamma", ".weight").replace(".beta", ".bias"): v for k, v in w.items()}
    w.pop(name, None)
    c["tie_word_embeddings"] = True
    write(tmp_path, c, w)
    zeros = bytes(8 * 4 * 4)
    same = architecture.validate(tmp_path, stored(tmp_path, name, ("F32", [8, 4], zeros)))
    assert same["status"] == "checked", same
    # One changed bit, in the last value.
    changed = architecture.validate(
        tmp_path, stored(tmp_path, name, ("F32", [8, 4], zeros[:-1] + b"\1"))
    )
    assert changed["status"] == "review"
    assert "output matrix differs from the embedding" in changed["detail"]
    # The same numbers in another type are not compared.
    other = architecture.validate(tmp_path, stored(tmp_path, name, ("F16", [8, 4], zeros[:64])))
    assert other["status"] == "review"


IDS = struct.pack("<16q", *range(16))
TRIL = b"".join(struct.pack("<16f", *[1.0] * (i + 1), *[0.0] * (15 - i)) for i in range(16))
BYTE_TRIL = b"".join(b"\1" * (i + 1) + bytes(15 - i) for i in range(16))
MASK = "transformer.h.0.attn.bias"


@pytest.mark.parametrize(
    ("model", "name", "entry"),
    [
        ("bert", "bert.embeddings.position_ids", ("I64", [1, 16], IDS)),
        ("gpt2", MASK, ("F32", [1, 1, 16, 16], TRIL)),
        ("gpt2", MASK, ("BOOL", [1, 1, 16, 16], BYTE_TRIL)),
        ("gpt2", "transformer.h.0.attn.masked_bias", ("F32", [], struct.pack("<f", -1e4))),
    ],
)
def test_known_constants_are_compared_with_their_value(
    tmp_path: Path, model: str, name: str, entry: tuple[str, list[int], bytes]
) -> None:
    c, w = example(model)
    write(tmp_path, c, w)
    result = architecture.validate(tmp_path, stored(tmp_path, name, entry))
    assert result["status"] == "checked", result
    assert "1 constant(s) hold the expected values" in result["detail"]
    # Any changed byte leaves it an unrecognized tensor.
    dtype, shape, data = entry
    for at in (0, len(data) // 2, len(data) - 1):
        bad = data[:at] + bytes([data[at] ^ 1]) + data[at + 1 :]
        result = architecture.validate(tmp_path, stored(tmp_path, name, (dtype, shape, bad)))
        assert result["status"] == "review" and name in result["detail"]


@pytest.mark.parametrize(
    ("model", "name", "entry"),
    [
        ("bert", "bert.embeddings.position_ids", ("I64", [1, 8], IDS[:64])),
        ("bert", "bert.embeddings.position_ids", ("F64", [1, 16], IDS)),
        ("bert", "bert.extra.position_ids", ("I64", [1, 16], IDS)),
        ("gpt2", MASK, ("F32", [1, 1, 8, 32], TRIL)),
        ("llama", "h.0.attn.bias", ("F32", [1, 1, 16, 16], TRIL)),
    ],
)
def test_a_constant_of_another_shape_type_or_model_needs_review(
    tmp_path: Path, model: str, name: str, entry: tuple[str, list[int], bytes]
) -> None:
    c, w = example(model)
    write(tmp_path, c, w)
    assert architecture.validate(tmp_path, stored(tmp_path, name, entry))["status"] == "review"


def test_bert_next_sentence_head_has_its_shape_checked(tmp_path: Path) -> None:
    c, w = example("bert")
    head: Layout = {"cls.seq_relationship.weight": [2, 4], "cls.seq_relationship.bias": [2]}
    assert outcome(tmp_path, c, w | head)[0] == "checked"
    assert outcome(tmp_path, c, w | head | {"cls.seq_relationship.weight": [3, 4]})[0] == "invalid"
    del head["cls.seq_relationship.bias"]
    assert outcome(tmp_path, c, w | head)[0] == "invalid"


def head(name: str, rows: int) -> Layout:
    return {f"{name}.weight": [rows, 4], f"{name}.bias": [rows]}


THREE = {"id2label": {"0": "a", "1": "b", "2": "c"}}


@pytest.mark.parametrize(
    ("task", "config", "name", "rows"),
    [
        ("SequenceClassification", {"id2label": {"0": "LABEL_0"}}, "classifier", 1),
        ("SequenceClassification", THREE, "classifier", 3),
        ("SequenceClassification", {"num_labels": 5}, "classifier", 5),
        ("SequenceClassification", {}, "classifier", 2),
        ("TokenClassification", THREE | {"num_labels": 3}, "classifier", 3),
        ("QuestionAnswering", {}, "qa_outputs", 2),
        ("MultipleChoice", THREE, "classifier", 1),
    ],
)
def test_bert_task_head_has_its_shape_checked(
    tmp_path: Path, task: str, config: dict[str, Any], name: str, rows: int
) -> None:
    c, w = example("bert")
    c |= config | {"architectures": [f"BertFor{task}"]}
    assert outcome(tmp_path, c, w | head(name, rows))[0] == "checked"
    assert outcome(tmp_path, c, w | head(name, rows + 1))[0] == "invalid"
    assert outcome(tmp_path, c, w | {f"{name}.weight": [rows, 4]})[0] == "invalid"
    # A second head is still something the class does not have.
    status, detail = outcome(tmp_path, c, w | head(name, rows) | head("classifier2", rows))
    assert status == "review" and "2 unrecognized" in detail


@pytest.mark.parametrize(
    "config",
    [
        {"architectures": ["BertModel"]},
        {"architectures": ["BertForQuestionAnswering"]},
        {"architectures": ["BertForTokenClassification", "BertForSequenceClassification"]},
        {"architectures": ["BertForSequenceClassification"], "num_labels": 2} | THREE,
        {"architectures": ["BertForSequenceClassification"], "id2label": []},
        {"architectures": ["BertForSequenceClassification"], "num_labels": True},
    ],
)
def test_a_head_the_config_does_not_explain_needs_review(
    tmp_path: Path, config: dict[str, Any]
) -> None:
    c, w = example("bert")
    assert outcome(tmp_path, c | config, w | head("classifier", 3))[0] == "review"


def test_non_float_embedding_is_rejected(tmp_path: Path) -> None:
    c, w = example("gpt2")
    del w["transformer.wte.weight"]
    paths = write(tmp_path, c, w)
    safetensors(tmp_path / "c.safetensors", {"transformer.wte.weight": ("I32", [8, 4], bytes(128))})
    assert architecture.validate(tmp_path, [*paths, "c.safetensors"])["status"] == "invalid"


def test_a_layout_not_covered_passes_and_says_so(tmp_path: Path) -> None:
    result = {"task": "architecture", "status": "uncovered", "detail": "qwen3_5: not covered"}
    run = scan(tmp_path, sandbox=FakeSandbox(architecture_result=result))
    check = next(c for c in run.step("scan").checks if c.name == "architecture")
    assert check.status is Status.PASSED and check.reason is Reason.INAPPLICABLE
    assert check.detail == "qwen3_5: not covered; layout not checked"


def test_inapplicable_check_is_explicit(tmp_path: Path) -> None:
    run = scan(tmp_path)
    check = next(c for c in run.step("scan").checks if c.name == "architecture")
    assert check.reason is Reason.INAPPLICABLE


def test_family_names_are_distinct(tmp_path: Path) -> None:
    c, w = example("gemma")
    c["architectures"] = ["Gemma2ForCausalLM"]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"
    del c["model_type"]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "review"


def test_bare_backbone_with_no_lm_head(tmp_path: Path) -> None:
    c, w = example("llama")
    c["architectures"] = ["LlamaModel"]
    bare = {k.removeprefix("model."): v for k, v in w.items() if k != "lm_head.weight"}
    assert architecture.validate(tmp_path, write(tmp_path, c, bare))["status"] == "checked"


def legacy_bert() -> tuple[dict[str, Any], Layout]:
    """BERT with a language model head, as old checkpoints name its LayerNorm tensors."""
    c, w = example("bert")
    c["architectures"] = ["BertForMaskedLM"]
    w["cls.predictions.bias"] = [8]
    w["cls.predictions.transform.dense.weight"] = [4, 4]
    w["cls.predictions.transform.dense.bias"] = [4]
    w["cls.predictions.transform.LayerNorm.weight"] = [4]
    w["cls.predictions.transform.LayerNorm.bias"] = [4]
    return c, {
        k.replace("LayerNorm.weight", "LayerNorm.gamma").replace(
            "LayerNorm.bias", "LayerNorm.beta"
        ): v
        for k, v in w.items()
    }


LEGACY_LAYERNORMS = [
    "bert.embeddings.LayerNorm.gamma",
    "bert.encoder.layer.0.attention.output.LayerNorm.beta",
    "bert.encoder.layer.0.output.LayerNorm.gamma",
    "cls.predictions.transform.LayerNorm.beta",
]


def test_bert_legacy_layernorm_names(tmp_path: Path) -> None:
    c, w = legacy_bert()
    assert set(LEGACY_LAYERNORMS) < w.keys()
    result = architecture.validate(tmp_path, write(tmp_path, c, w))
    assert result["status"] == "checked", result
    assert f"{len(w)} tensor shapes checked" in result["detail"]


@pytest.mark.parametrize("name", LEGACY_LAYERNORMS)
def test_bert_legacy_layernorm_is_checked_as_strictly(tmp_path: Path, name: str) -> None:
    c, w = legacy_bert()
    modern = name.replace(".gamma", ".weight").replace(".beta", ".bias")
    for shape in ([5], [4, 1]):
        result = architecture.validate(tmp_path, write(tmp_path, c, w | {name: shape}))
        assert result["status"] == "invalid" and f"{name}: expected (4,)" in result["detail"]
    result = architecture.validate(tmp_path, write(tmp_path, c, w | {modern: [4]}))
    assert result["status"] == "invalid" and f"both {modern}" in result["detail"]
    del w[name]
    result = architecture.validate(tmp_path, write(tmp_path, c, w))
    assert result["status"] == "invalid" and f"missing {modern}" in result["detail"]


def test_legacy_layernorm_names_are_only_for_bert(tmp_path: Path) -> None:
    c, w = example("gpt2")
    w["transformer.ln_f.gamma"] = w.pop("transformer.ln_f.weight")
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"


def test_bert_declared_masked_lm_requires_head(tmp_path: Path) -> None:
    c, w = example("bert")
    c["architectures"] = ["BertForMaskedLM"]
    assert architecture.validate(tmp_path, write(tmp_path, c, w))["status"] == "invalid"
