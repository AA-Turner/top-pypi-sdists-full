"""Compare Transformer dimensions with safetensors metadata in the worker."""

from __future__ import annotations

import re
import struct
from collections.abc import Iterable
from pathlib import Path
from typing import Any, NamedTuple

from lazaret_ml.formats import headers

FAMILIES = {
    "llama": "Llama",
    "mistral": "Mistral",
    "qwen2": "Qwen2",
    "qwen3": "Qwen3",
    "qwen2_moe": "Qwen2Moe",
    "qwen3_moe": "Qwen3Moe",
    "gemma": "Gemma",
    "gemma2": "Gemma2",
    "bert": "Bert",
    "gpt2": "GPT2",
    "chatglm": "ChatGLM",
    "glm": "Glm",
    "glm4": "Glm4",
}
REVIEW_FAMILIES = {
    "glm4_moe": "Glm4Moe",
    "glm4_moe_lite": "Glm4MoeLite",
    "glm4v": "Glm4v",
    "glm4v_moe": "Glm4vMoe",
    "qwen2_vl": "Qwen2VL",
    "qwen2_5_vl": "Qwen2_5_VL",
    "qwen3_vl": "Qwen3VL",
    "qwen3_vl_moe": "Qwen3VLMoe",
    "qwen3_5": "Qwen3_5",
}
SPECIALIZED_FAMILIES = {
    "kimi_k2": "KimiK2",
    "kimi_linear": "KimiLinear",
    "kimi_k25": "KimiK25",
    "kimi_k3": "KimiK3",
    "kimi_k31": "KimiK31",
    "kimi_vl": "KimiVL",
    "deepseek_v3": "DeepseekV3",
    "moonvit": "MoonViT",
    "kimi_audio": "MoonshotKimia",
    "minimax": "MiniMax",
    "minimax_text_01": "MiniMaxText01",
    "minimax_m1": "MiniMaxM1",
    "minimax_m2": "MiniMaxM2",
    "minimax_m3_vl": "MiniMaxM3Sparse",
    "minimax_m2_mini_vl": "MiniMaxM2MiniVL",
    "minimax_vl_01": "MiniMaxVL01",
    "minimax_music3": "MiniMaxMusic3",
    "vtp": "VTP",
}
NESTED_LAYOUTS = {
    "kimi_k25": "kimi_k2",
    "kimi_k3": "kimi_linear",
    "kimi_k31": "kimi_linear",
    "kimi_vl": "deepseek_v3",
    "minimax_vl_01": "minimax_text_01",
    "minimax_m3_vl": "minimax_m3_vl",
    "minimax_m2_mini_vl": "minimax_m3_vl",
}
EXPERT_FAMILIES = {"qwen2_moe", "qwen3_moe"}
# Layouts where one tensor holds every expert, such as MLX exports.
STACKED_EXPERTS = re.compile(r"\.mlp\.(?:switch_mlp|experts\.[a-z_]+)(?:\.|$)")
MAX_LAYERS = 4096
# Constants older transformers versions saved next to the weights. Each has one right value,
# so it is compared with that value.
POSITION_IDS = re.compile(r"(?:bert\.)?embeddings\.position_ids")
CAUSAL_MASK = re.compile(r"(?:transformer\.)?h\.[0-9]+\.attn\.bias")
MASK_FILL = re.compile(r"(?:transformer\.)?h\.[0-9]+\.attn\.masked_bias")
ONES = {"F32": struct.pack("<f", 1), "F16": struct.pack("<e", 1), "BOOL": b"\1", "U8": b"\1"}
EMBEDDINGS = (
    "embed_tokens.weight",
    "word_embeddings.weight",
    "wte.weight",
)
OUTPUTS = (
    "lm_head.weight",
    "cls.predictions.decoder.weight",
    "transformer.output_layer.weight",
    "output_layer.weight",
)
CHUNK = 4 * 1024 * 1024
MAX_CONFIG = 2 * 1024 * 1024
Shape = tuple[int, ...]
Config = dict[str, Any]


class Invalid(Exception):
    pass


def _dim(config: Config, key: str, default: int | None = None) -> int:
    value = config.get(key, default)
    if type(value) is not int or not 0 < value <= 2**31:
        raise Invalid(f"invalid or missing {key}")
    return value


def _flag(config: Config, key: str, default: bool = False) -> bool:
    value = config.get(key, default)
    if type(value) is not bool:
        raise Invalid(f"invalid {key}")
    return value


def _attention_widths(c: Config, h: int, heads: int) -> tuple[int, int]:
    kv = _dim(c, "num_key_value_heads", heads)
    if heads % kv:
        raise Invalid("num_attention_heads must be divisible by num_key_value_heads")
    if c.get("head_dim") is None:
        if h % heads:
            raise Invalid("hidden_size must be divisible by num_attention_heads without head_dim")
        dim = h // heads
    else:
        dim = _dim(c, "head_dim")
    return kv, dim


def _decoder(c: Config, model: str, h: int, heads: int) -> dict[str, Shape]:
    kv, dim = _attention_widths(c, h, heads)
    inner = _dim(c, "intermediate_size")
    attn_bias = _flag(c, "attention_bias")
    mlp_bias = _flag(c, "mlp_bias")
    block: dict[str, Shape] = {
        "input_layernorm.weight": (h,),
        "post_attention_layernorm.weight": (h,),
    }
    for proj, width in (("q", heads * dim), ("k", kv * dim), ("v", kv * dim)):
        block[f"self_attn.{proj}_proj.weight"] = (width, h)
        if model == "qwen2" or attn_bias:
            block[f"self_attn.{proj}_proj.bias"] = (width,)
    block["self_attn.o_proj.weight"] = (h, heads * dim)
    if attn_bias and model != "qwen2":
        block["self_attn.o_proj.bias"] = (h,)
    if model == "qwen3":
        block["self_attn.q_norm.weight"] = block["self_attn.k_norm.weight"] = (dim,)
    if model == "gemma2":
        block["pre_feedforward_layernorm.weight"] = (h,)
        block["post_feedforward_layernorm.weight"] = (h,)
    for proj in ("gate", "up", "down"):
        out, inp = (h, inner) if proj == "down" else (inner, h)
        block[f"mlp.{proj}_proj.weight"] = (out, inp)
        if mlp_bias:
            block[f"mlp.{proj}_proj.bias"] = (out,)
    return block


def _sparse_layers(c: Config, layers: int) -> set[int]:
    """The layers with experts, by the rule in the transformers decoder layer."""
    step = _dim(c, "decoder_sparse_step", 1)
    dense = c.get("mlp_only_layers")
    if dense is None:
        dense = []
    if not isinstance(dense, list) or any(type(i) is not int or not 0 <= i < layers for i in dense):
        raise Invalid("invalid mlp_only_layers")
    return set(range(step - 1, layers, step)) - set(dense)


def _qwen_moe(
    c: Config, model: str, h: int, heads: int, sparse_layers: int, present: int
) -> tuple[dict[str, Shape], dict[str, Shape]]:
    """The tensors of a dense layer and of a layer with experts."""
    experts = _dim(c, "num_experts")
    if _dim(c, "num_experts_per_tok") > experts:
        raise Invalid("num_experts_per_tok exceeds num_experts")
    # Checked before any name is built, so a config cannot ask for more than the files hold.
    declared = 3 * experts * sparse_layers
    if declared > present:
        raise Invalid(f"config declares {declared} expert tensors, the files hold {present} in all")
    _dim(c, "num_key_value_heads")
    # These layouts have no MLP bias. Qwen2-MoE sets its attention bias with qkv_bias only.
    plain = c | {"mlp_bias": False}
    if model == "qwen3_moe":
        dense = _decoder(plain, "qwen3", h, heads)
    else:
        if _attention_widths(c, h, heads)[1] * heads != h:
            raise Invalid("head_dim times num_attention_heads must equal hidden_size")
        attention = "qwen2" if _flag(c, "qkv_bias", True) else "llama"
        dense = _decoder(plain | {"attention_bias": False}, attention, h, heads)
    sparse = {key: shape for key, shape in dense.items() if not key.startswith("mlp.")}
    sparse["mlp.gate.weight"] = (experts, h)

    def mlp(name: str, inner: int) -> None:
        for proj in ("gate", "up", "down"):
            shape = (h, inner) if proj == "down" else (inner, h)
            sparse[f"mlp.{name}.{proj}_proj.weight"] = shape

    if model == "qwen2_moe":
        mlp("shared_expert", _dim(c, "shared_expert_intermediate_size"))
        sparse["mlp.shared_expert_gate.weight"] = (1, h)
    if sparse_layers:
        inner = _dim(c, "moe_intermediate_size")
        for i in range(experts):
            mlp(f"experts.{i}", inner)
    return dense, sparse


def _biased(shapes: dict[str, Shape], *, transposed: bool = False) -> dict[str, Shape]:
    block: dict[str, Shape] = {}
    for name, shape in shapes.items():
        block[name + ".weight"] = shape
        block[name + ".bias"] = (shape[-1 if transposed else 0],)
    return block


def _bert(c: Config, h: int, vocab: int) -> tuple[dict[str, Shape], dict[str, Shape]]:
    inner = _dim(c, "intermediate_size")
    base = {
        "embeddings.word_embeddings.weight": (vocab, h),
        "embeddings.position_embeddings.weight": (_dim(c, "max_position_embeddings"), h),
        "embeddings.token_type_embeddings.weight": (_dim(c, "type_vocab_size", 2), h),
        **_biased({"embeddings.LayerNorm": (h,)}),
    }
    block = _biased(
        {
            "attention.self.query": (h, h),
            "attention.self.key": (h, h),
            "attention.self.value": (h, h),
            "attention.output.dense": (h, h),
            "attention.output.LayerNorm": (h,),
            "intermediate.dense": (inner, h),
            "output.dense": (h, inner),
            "output.LayerNorm": (h,),
        }
    )
    return base, block


# Old BERT checkpoints (google-bert/bert-base-uncased among them) keep the TensorFlow
# names of the LayerNorm weight and bias. transformers renames them as it loads.
_BERT_LEGACY = {"LayerNorm.weight": "LayerNorm.gamma", "LayerNorm.bias": "LayerNorm.beta"}


def _bert_stored_names(expected: dict[str, Shape], names: set[str]) -> dict[str, Shape]:
    """The expected BERT tensors under the names this checkpoint stores them by."""
    stored: dict[str, Shape] = {}
    for name, shape in expected.items():
        for modern, old in _BERT_LEGACY.items():
            legacy = name.removesuffix(modern) + old
            if name.endswith(modern) and legacy in names:
                if name in names:
                    raise Invalid(f"bert: both {name} and its legacy name {legacy}")
                name = legacy
                break
        stored[name] = shape
    return stored


# Class -> its output layer. Multiple choice scores one answer at a time; the others have a
# row for each label.
_BERT_HEADS = {
    "BertForSequenceClassification": "classifier",
    "BertForTokenClassification": "classifier",
    "BertForQuestionAnswering": "qa_outputs",
    "BertForMultipleChoice": "classifier",
}


def _labels(c: Config) -> int | None:
    """How many labels the config declares, 2 when it names none, as in transformers.
    None when it does not say so clearly."""
    names, count = c.get("id2label"), c.get("num_labels")
    if names is not None and not (isinstance(names, dict) and names):
        return None
    if count is not None and (type(count) is not int or count < 1):
        return None
    if names is not None and count is not None and len(names) != count:
        return None
    return len(names) if names is not None else count or 2


def _bert_head(c: Config, h: int, names: set[str]) -> dict[str, Shape]:
    """The output layer of the one task class the config names, when the files have it."""
    classes = c.get("architectures") or []
    if len(classes) != 1 or classes[0] not in _BERT_HEADS:
        return {}
    head = _BERT_HEADS[classes[0]]
    labels = 1 if classes[0] == "BertForMultipleChoice" else _labels(c)
    if labels is None or not {f"{head}.weight", f"{head}.bias"} & names:
        return {}
    return _biased({head: (labels, h)})


def _gpt2(c: Config, h: int, vocab: int) -> tuple[dict[str, Shape], dict[str, Shape]]:
    inner = _dim(c, "n_inner") if c.get("n_inner") is not None else 4 * h
    base = {
        "wte.weight": (vocab, h),
        "wpe.weight": (_dim(c, "n_positions"), h),
        **_biased({"ln_f": (h,)}),
    }
    # Hugging Face GPT-2 stores Conv1D projections as [input, output].
    block = _biased(
        {
            "ln_1": (h,),
            "ln_2": (h,),
            "attn.c_attn": (h, 3 * h),
            "attn.c_proj": (h, h),
            "mlp.c_fc": (h, inner),
            "mlp.c_proj": (inner, h),
        },
        transposed=True,
    )
    return base, block


def _chatglm(
    c: Config, h: int, vocab: int, heads: int
) -> tuple[dict[str, Shape], dict[str, Shape]]:
    dim = _dim(c, "kv_channels")
    groups = _dim(c, "multi_query_group_num", 1) if _flag(c, "multi_query_attention") else heads
    if heads % groups:
        raise Invalid("num_attention_heads must be divisible by multi_query_group_num")
    inner = _dim(c, "ffn_hidden_size")
    fused = (heads + 2 * groups) * dim
    base = {
        "embedding.word_embeddings.weight": (vocab, h),
        "encoder.final_layernorm.weight": (h,),
    }
    block = {
        "input_layernorm.weight": (h,),
        "post_attention_layernorm.weight": (h,),
        "self_attention.query_key_value.weight": (fused, h),
        "self_attention.dense.weight": (h, heads * dim),
        "mlp.dense_h_to_4h.weight": (2 * inner, h),
        "mlp.dense_4h_to_h.weight": (h, inner),
    }
    if _flag(c, "add_qkv_bias"):
        block["self_attention.query_key_value.bias"] = (fused,)
    return base, block


def _glm(c: Config, model: str, h: int, heads: int) -> dict[str, Shape]:
    kv, dim = _attention_widths(c, h, heads)
    inner = _dim(c, "intermediate_size")
    block: dict[str, Shape] = {
        "input_layernorm.weight": (h,),
        "post_attention_layernorm.weight": (h,),
        "self_attn.o_proj.weight": (h, heads * dim),
        "mlp.gate_up_proj.weight": (2 * inner, h),
        "mlp.down_proj.weight": (h, inner),
    }
    if model == "glm4":
        block["post_self_attn_layernorm.weight"] = (h,)
        block["post_mlp_layernorm.weight"] = (h,)
    bias = _flag(c, "attention_bias", True)
    for proj, width in (("q", heads * dim), ("k", kv * dim), ("v", kv * dim)):
        block[f"self_attn.{proj}_proj.weight"] = (width, h)
        if bias:
            block[f"self_attn.{proj}_proj.bias"] = (width,)
    return block


def _vocab(c: Config, model: str) -> int:
    return _dim(c, "padded_vocab_size" if model == "chatglm" else "vocab_size")


def _expected(c: Config, model: str, names: set[str]) -> tuple[dict[str, Shape], int]:
    gpt = model == "gpt2"
    h = _dim(c, "n_embd" if gpt else "hidden_size")
    heads = _dim(c, "n_head" if gpt else "num_attention_heads")
    layer_key = {"gpt2": "n_layer", "chatglm": "num_layers"}.get(model, "num_hidden_layers")
    layers = _dim(c, layer_key)
    if layers > MAX_LAYERS:
        raise Invalid(f"layer count exceeds {MAX_LAYERS}")
    vocab = _vocab(c, model)
    experts: dict[str, Shape] = {}
    sparse: set[int] = set()
    if (gpt or model == "bert") and h % heads:
        raise Invalid("hidden width must be divisible by attention head count")
    if model == "bert":
        prefix, stack = "bert.", "encoder.layer."
        base, block = _bert(c, h, vocab)
    elif gpt:
        prefix, stack = "transformer.", "h."
        base, block = _gpt2(c, h, vocab)
    elif model == "chatglm":
        prefix, stack = "transformer.", "encoder.layers."
        base, block = _chatglm(c, h, vocab, heads)
    else:
        prefix, stack = "model.", "layers."
        base = {"embed_tokens.weight": (vocab, h), "norm.weight": (h,)}
        if model in EXPERT_FAMILIES:
            sparse = _sparse_layers(c, layers)
            block, experts = _qwen_moe(c, model, h, heads, len(sparse), len(names))
        elif model in {"glm", "glm4"}:
            block = _glm(c, model, h, heads)
        else:
            block = _decoder(c, model, h, heads)
    if not any(n.startswith(prefix) for n in names):
        prefix = ""
    expected = {prefix + name: shape for name, shape in base.items()}
    for i in range(layers):
        for key, shape in (experts if i in sparse else block).items():
            expected[f"{prefix}{stack}{i}.{key}"] = shape
    pattern = re.compile(re.escape(prefix + stack) + r"([0-9]+)\.")
    for name in names:
        match = pattern.match(name)
        if match and (len(match[1]) > 5 or int(match[1]) >= layers):
            raise Invalid(f"unexpected layer in {name[:120]!r}, declared {layers} layers")
    if model == "bert":
        if any(n.startswith(prefix + "pooler.") for n in names):
            expected.update(_biased({prefix + "pooler.dense": (h, h)}))
        if any(n.startswith("cls.predictions.") for n in names) or any(
            cls in {"BertForMaskedLM", "BertForPreTraining", "BertLMHeadModel"}
            for cls in c.get("architectures") or []
        ):
            if not {"cls.predictions.bias", "cls.predictions.decoder.bias"} & names:
                raise Invalid("missing BERT language model bias")
            if not _flag(c, "tie_word_embeddings", True):
                expected["cls.predictions.decoder.weight"] = (vocab, h)
            expected.update(
                _biased(
                    {
                        "cls.predictions.transform.dense": (h, h),
                        "cls.predictions.transform.LayerNorm": (h,),
                    }
                )
            )
            for key, dims in (
                ("bias", (vocab,)),
                ("decoder.bias", (vocab,)),
                ("decoder.weight", (vocab, h)),
            ):
                if "cls.predictions." + key in names:
                    expected["cls.predictions." + key] = dims
        # The next sentence head of BERT's pre-training, which published models often keep.
        if any(n.startswith("cls.seq_relationship.") for n in names):
            expected.update(_biased({"cls.seq_relationship": (2, h)}))
        expected.update(_bert_head(c, h, names))
        expected = _bert_stored_names(expected, names)
    elif model == "chatglm":
        head = prefix + "output_layer.weight"
        if head in names or not _flag(c, "tie_word_embeddings"):
            expected[head] = (vocab, h)
        rotary = prefix + "rotary_pos_emb.inv_freq"
        if rotary in names:
            expected[rotary] = ((_dim(c, "kv_channels") + 2) // 4,)
    else:
        tied = _flag(c, "tie_word_embeddings", model in {"gpt2", "gemma", "gemma2"})
        if "lm_head.weight" in names or (
            not tied and (_causal(c) or (prefix and not c.get("architectures")))
        ):
            expected["lm_head.weight"] = (vocab, h)
    return expected, layers


def _stacked_experts(names: Iterable[str]) -> bool:
    """Experts saved as one tensor per projection, with none saved on its own."""
    names = list(names)
    return any(STACKED_EXPERTS.search(n) for n in names) and not any(
        re.search(r"\.mlp\.experts\.[0-9]", n) for n in names
    )


def _causal(c: Config) -> bool:
    return any(a.endswith(("ForCausalLM", "LMHeadModel")) for a in c.get("architectures") or [])


class _Stored(NamedTuple):
    shape: Shape
    dtype: str
    path: Path
    start: int
    size: int


def _read(root: Path, files: list[str]) -> dict[str, _Stored]:
    weights: dict[str, _Stored] = {}
    for path in files:
        header, size = headers.read_header(root / path)
        errors: list[str] = []
        names = headers.check_header(header, size, errors)
        if errors:
            raise Invalid(errors[0])
        if len(weights) + len(names) > headers.MAX_TENSORS:
            raise Invalid("too many tensors across shards")
        for name in names:
            if name in weights:
                raise Invalid(f"duplicate tensor across shards: {name[:120]!r}")
            entry = header[name]
            begin, end = entry["data_offsets"]
            start = (root / path).stat().st_size - size + begin
            weights[name] = _Stored(
                tuple(entry["shape"]), entry["dtype"], root / path, start, end - begin
            )
    return weights


def _same_bytes(a: _Stored, b: _Stored) -> bool:
    """Whether two stored tensors are the same, byte for byte."""
    if (a.shape, a.dtype, a.size) != (b.shape, b.dtype, b.size):
        return False
    with a.path.open("rb") as one, b.path.open("rb") as two:
        one.seek(a.start)
        two.seek(b.start)
        left = a.size
        while left:
            chunk = one.read(min(left, CHUNK))
            if not chunk or chunk != two.read(len(chunk)):
                return False
            left -= len(chunk)
    return True


def _known_constant(name: str, stored: _Stored, model: str, positions: int) -> bool:
    """Whether a tensor is a constant the model type is known to save, with its exact value:
    BERT's position numbers, GPT-2's causal mask and the number that fills the mask."""
    shape, dtype, path, start, size = stored
    if model == "bert" and POSITION_IDS.fullmatch(name):
        if shape != (1, positions) or dtype != "I64" or size != 8 * positions:
            return False
        rows = (struct.pack("<q", i) for i in range(positions))
    elif model == "gpt2" and CAUSAL_MASK.fullmatch(name):
        one = ONES.get(dtype)
        if one is None or shape != (1, 1, positions, positions):
            return False
        zero = bytes(len(one))
        rows = (one * (i + 1) + zero * (positions - i - 1) for i in range(positions))
    elif model == "gpt2" and MASK_FILL.fullmatch(name):
        if shape != () or dtype != "F32":
            return False
        rows = (struct.pack("<f", v) for v in (-1e4,))
    else:
        return False
    with path.open("rb") as handle:
        handle.seek(start)
        return all(handle.read(len(row)) == row for row in rows)


def _token_ids(root: Path, vocab: int) -> None:
    # The highest ID matters. Counting entries misses sparse or added token IDs.
    limit = 64 * 1024 * 1024
    with (root / "tokenizer.json").open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise Invalid("tokenizer.json exceeds 64 MiB")
    data = headers.load_json(raw)
    if not isinstance(data, dict) or not isinstance(data.get("model"), dict):
        raise Invalid("invalid tokenizer.json model")
    entries = data["model"].get("vocab")
    if isinstance(entries, dict):
        if any(type(i) is not int or not 0 <= i < vocab for i in entries.values()):
            raise Invalid("tokenizer.json contains an ID outside the embedding rows")
    elif isinstance(entries, list):
        if len(entries) > vocab:
            raise Invalid("tokenizer vocabulary exceeds embedding rows")
    elif entries is not None:
        raise Invalid("invalid tokenizer vocabulary")
    added = data.get("added_tokens", [])
    if not isinstance(added, list):
        raise Invalid("invalid added_tokens")
    for token in added:
        if (
            not isinstance(token, dict)
            or type(token.get("id")) is not int
            or not 0 <= token["id"] < vocab
        ):
            raise Invalid("added token has an invalid embedding row")


def _family(name: str) -> str | None:
    # Gemma and Gemma2 share a prefix. Match the start of the class suffix too.
    for model, prefix in (FAMILIES | REVIEW_FAMILIES | SPECIALIZED_FAMILIES).items():
        if name.startswith(prefix) and name[len(prefix) :].startswith(
            ("For", "Model", "LMHeadModel")
        ):
            return model
    return None


def _config_object(config: Config, key: str) -> Config:
    section = config.get(key)
    if not isinstance(section, dict) or not section:
        raise Invalid(f"invalid or missing {key}")
    return section


def _hybrid_layers(config: Config, key: str, layers: int, values: tuple[Any, Any]) -> None:
    schedule = config.get(key)
    if (
        not isinstance(schedule, list)
        or len(schedule) != layers
        or any(type(item) is not type(values[0]) or item not in values for item in schedule)
    ):
        raise Invalid(f"invalid or missing {key}")


def _specialized(c: Config, model: str) -> str:
    if model == "moonvit":
        _dim(c, "patch_size")
        return "vision encoder"
    if model == "vtp":
        _dim(c, "vision_patch_size")
        _dim(c, "vision_depth")
        return "vision tokenizer"
    if model == "kimi_audio":
        _dim(c, "kimia_audio_output_vocab")
        return "audio and text model"
    if model == "minimax_music3":
        if "MiniMaxMusic3ForConditionalGeneration" not in (c.get("architectures") or []):
            raise Invalid("missing MiniMaxMusic3ForConditionalGeneration architecture")
        return "music generation config supplies no dense layout"

    layout = NESTED_LAYOUTS.get(model, model)
    multimodal = model in NESTED_LAYOUTS
    text = c
    if multimodal:
        _config_object(c, "vision_config")
        text = _config_object(c, "text_config")
    layers = _dim(text, "num_hidden_layers")
    if layers > MAX_LAYERS:
        raise Invalid(f"layer count exceeds {MAX_LAYERS}")
    expert_key = {
        "kimi_k2": "n_routed_experts",
        "deepseek_v3": "n_routed_experts",
        "kimi_linear": "num_experts",
    }.get(layout, "num_local_experts")
    top_k_key = "num_experts_per_token" if layout == "kimi_linear" else "num_experts_per_tok"
    experts = _dim(text, expert_key)
    if _dim(text, top_k_key) > experts:
        raise Invalid(f"{top_k_key} exceeds {expert_key}")

    reason = "mixture of experts"
    if layout in {"kimi_k2", "deepseek_v3", "kimi_linear"}:
        _dim(text, "kv_lora_rank")
        _dim(text, "qk_rope_head_dim")
        if text.get("q_lora_rank") is not None:
            _dim(text, "q_lora_rank")
        reason += " with multi-head latent attention"
    if layout == "kimi_linear":
        linear = _config_object(text, "linear_attn_config")
        full = linear.get("full_attn_layers")
        kda = linear.get("kda_layers")
        if not isinstance(full, list) or not isinstance(kda, list) or not full or not kda:
            raise Invalid("invalid full_attn_layers or kda_layers in linear_attn_config")
        indices = full + kda
        if (
            len(indices) != layers
            or any(type(i) is not int for i in indices)
            or sorted(indices) != list(range(1, layers + 1))
        ):
            raise Invalid("linear_attn_config must assign each layer exactly once")
        reason += " and hybrid linear attention"
    if layout in {"minimax_text_01", "minimax_m1"}:
        _hybrid_layers(text, "attn_type_list", layers, (0, 1))
        reason += " with hybrid attention"
    if layout == "minimax":
        _hybrid_layers(text, "layer_types", layers, ("linear_attention", "full_attention"))
        reason += " with hybrid attention"
    if layout == "minimax_m2" and "attn_type_list" in text:
        _hybrid_layers(text, "attn_type_list", layers, (0, 1))
    if layout == "minimax_m3_vl" and text.get("sparse_attention_config") is not None:
        _config_object(text, "sparse_attention_config")
        reason += " with sparse attention"
    quantized = False
    for config in (c, text) if multimodal else (c,):
        if config.get("quantization_config") is not None:
            quant = _config_object(config, "quantization_config")
            if not isinstance(quant.get("quant_method"), str) or not quant["quant_method"].strip():
                raise Invalid("invalid or missing quantization_config.quant_method")
            quantized = True
    if quantized:
        reason += ", quantized weights"
    return f"multimodal {reason}" if multimodal else reason


def _not_covered(detail: str) -> dict[str, str]:
    """A layout this check cannot express. That says nothing about the model, so a known
    family is treated like an unknown one: the check does not apply."""
    return {"status": "uncovered", "detail": detail}


def validate(root: Path, files: list[str], *, tokenizer: bool = False) -> dict[str, str]:
    """Read metadata only. Return a bounded, explicit coverage result."""
    try:
        with (root / "config.json").open("rb") as handle:
            raw = handle.read(MAX_CONFIG + 1)
        if len(raw) > MAX_CONFIG:
            raise Invalid("config.json exceeds the architecture check limit")
        c = headers.load_json(raw)
        if not isinstance(c, dict):
            raise Invalid("config.json must contain an object")
        model = c.get("model_type")
        classes = c.get("architectures")
        if classes is not None and (
            not isinstance(classes, list) or not all(isinstance(a, str) for a in classes)
        ):
            raise Invalid("invalid architectures")
        families = {_family(name) for name in classes or []}
        if model is None and families == {"kimi_audio"}:
            model = "kimi_audio"
        if isinstance(model, str) and model in SPECIALIZED_FAMILIES:
            reason = _specialized(c, model)
            return _not_covered(f"{model}: {reason} outside dense shape coverage")
        if isinstance(model, str) and model in REVIEW_FAMILIES:
            return _not_covered(f"{model}: architecture check does not cover this variant")
        if not isinstance(model, str) or model not in FAMILIES:
            if families - {None}:
                return {
                    "status": "review",
                    "detail": "recognized architecture without matching model_type",
                }
            return {"status": "unsupported", "detail": "no supported model_type in config.json"}
        if families - {None, model}:
            raise Invalid("architectures conflicts with model_type")
        for key in ("quantization_config", "vision_config"):
            # An empty or broken marker is no reason to skip the check.
            if key in c and c[key] is not None and not (isinstance(c[key], dict) and c[key]):
                return {"status": "review", "detail": f"{model}: {key} is empty or not an object"}
        if (
            c.get("quantization_config") is not None
            or any(c.get(key) for key in ("num_local_experts", "n_routed_experts"))
            or (model not in EXPERT_FAMILIES and c.get("num_experts"))
            or (
                model in EXPERT_FAMILIES
                and any(c.get(k) is not None for k in ("quantization", "compression_config"))
            )
            or c.get("add_cross_attention")
            or c.get("vision_config") is not None
            or (
                model == "chatglm"
                and (
                    c.get("ffn_hidden_size") is None
                    or c.get("pre_seq_len") is not None
                    or c.get("quantization_bit")
                    or _flag(c, "add_bias_linear")
                    or not _flag(c, "post_layer_norm", True)
                    or not _flag(c, "rmsnorm", True)
                )
            )
        ):
            return _not_covered(f"{model}: architecture check does not cover this variant")
        weights = _read(root, files)
        if model in EXPERT_FAMILIES and _stacked_experts(weights):
            return _not_covered(
                f"{model}: architecture check does not cover stacked expert tensors"
            )
        expected, layers = _expected(c, model, set(weights))
        dtype = c.get("dtype") or c.get("torch_dtype")
        declared = {"float16": "F16", "float32": "F32", "bfloat16": "BF16", "float64": "F64"}.get(
            str(dtype)
        )
        different = 0
        for name, shape in expected.items():
            if name not in weights:
                raise Invalid(f"{model}: missing {name}")
            actual, kind = weights[name][:2]
            if actual != shape:
                raise Invalid(f"{name}: expected {shape}, got {actual[:8]}")
            if kind not in {"F16", "BF16", "F32", "F64"}:
                raise Invalid(f"{name}: expected a floating point weight, got {kind}")
            if declared and kind != declared:
                different += 1
        if tokenizer:
            _token_ids(root, _vocab(c, model))
        positions = 0
        if model in {"bert", "gpt2"}:
            positions = _dim(c, "n_positions" if model == "gpt2" else "max_position_embeddings")
        extra = sorted(
            name
            for name in weights.keys() - expected.keys()
            if not _known_constant(name, weights[name], model, positions)
        )
        constants = len(weights.keys() - expected.keys()) - len(extra)
        notes = []
        if None in families:
            notes.append("unrecognized architecture class")
        if c.get("tie_word_embeddings") is True:
            embedding = next(n for n in expected if n.endswith(EMBEDDINGS))
            separate = [
                n
                for n in OUTPUTS
                if n in weights and not _same_bytes(weights[n], weights[embedding])
            ]
            if separate:
                notes.append(
                    "tied embeddings declared, but the stored output matrix differs from the "
                    "embedding"
                )
        if extra:
            notes.append(f"{len(extra)} unrecognized tensor(s), including {extra[0][:100]!r}")
        if different:
            notes.append(f"{different} tensor(s) differ from declared {declared}")
        detail = f"{model}: {layers} layers, {len(expected)} tensor shapes checked"
        if constants:
            detail += f", {constants} constant(s) hold the expected values"
        if notes:
            return {"status": "review", "detail": detail + ", " + ", ".join(notes)}
        return {"status": "checked", "detail": detail}
    except (Invalid, headers.HeaderError, ValueError) as exc:
        return {"status": "invalid", "detail": str(exc)[:400]}
    except OSError:
        return {"status": "error", "detail": "cannot read config or weights"}
