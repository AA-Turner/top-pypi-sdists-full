"""Peak-memory estimate for one training run (tracebloc/backend#5165).

WHAT IS COUNTED. Bytes resident at the worst moment of a cycle, PyTorch only
(the other frameworks have no comparable state to count, so they get no
estimate rather than a guess):

``runtime``      Python + torch + transformers + the engine and its data
                 loader, before the model: ``RUNTIME_BYTES`` (1 GiB). Run 2
                 of the measured case sampled 1.5-1.88 GiB with ~0.9 GiB of
                 model state and step transients, which leaves ~1 GiB here.
``weights``      every parameter, ``DTYPE_BYTES`` each (fp32 training).
``gradients``    one per TRAINABLE parameter.
``optimizer``    per trainable parameter, the parameter-sized tensors the
                 optimizer keeps (``_OPTIMIZER_STATES``); an optimizer not
                 listed there counts as Adam.
``activations``  what autograd keeps for backward. Text: the transformer
                 estimate of Korthikanti et al. 2022 (arXiv:2205.05198),
                 ``17·s·h + 2.5·a·s²`` elements per layer per sample, at
                 ``DTYPE_BYTES``. Images: ``IMAGE_ACTIVATION_FACTOR`` times
                 the input tensor (a ResNet-50 at 224 px keeps ~100x its
                 input); keypoint detection ``KEYPOINT_ACTIVATION_FACTOR``
                 times, as its models keep full-resolution feature maps
                 (the zoo's HRNet Heatmap holds ~40 MB per sample at 64 px).
                 Other categories: none counted.
``logits``       the language-model head's ``batch × seq × vocab`` tensor,
                 ``LOGITS_COPIES`` (4) times: the logits, the shifted copy
                 the causal loss makes, log-softmax, and its gradient.
                 Masked / causal LM and seq2seq only.
``save``         end of each cycle the engine writes the weights from views
                 of the model's storage, or a delta built one key at a time
                 (fp16, sparse, under one copy); ``safetensors`` before 0.8
                 flattens that payload once more to write it. ``SAVE_COPIES``
                 (1) copy of the weights covers both.

PEAK, NOT AVERAGE. The step's transients and the save's copy are ADDED, not
maxed: CPU RSS does not drop after a step (the allocator keeps the freed
pages), so the save lands on top of the step's high-water mark.

LoRA. Trainable parameters are the adapters the engine would add: ``r·(in +
out)`` per ``nn.Linear`` (the engine adapts ``nn.Linear`` only). Activations
are still counted in full, which over-counts when the adapters sit only near
the output; conservative on purpose.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tracebloc.utils.constants import (
    CAUSAL_LANGUAGE_MODELING,
    IMAGE_CLASSIFICATION,
    KEYPOINT_DETECTION,
    MASKED_LANGUAGE_MODELING,
    OBJECT_DETECTION,
    SEMANTIC_SEGMENTATION,
    SEQ2SEQ,
    TEXT_SEQUENCE_CATEGORIES,
)

GIB = 1024**3

RUNTIME_BYTES = 1 * GIB
DTYPE_BYTES = 4
LOGITS_COPIES = 4
SAVE_COPIES = 1
IMAGE_ACTIVATION_FACTOR = 100
#: Keypoint models keep stride-1 feature maps up to 512 channels, not the
#: down-sampling stack the factor above was measured on. Measured (tracebloc/
#: tracebloc-py-package#1727): the zoo's HRNet Heatmap at 64 px held ~2.4 GiB
#: at batch 32 and ran out of memory at batch 128 on 6.9 GB. Set a little
#: above the ~800x that measurement gives, conservative like the rest.
KEYPOINT_ACTIVATION_FACTOR = 1000

#: When the model does not say: GPT-2 / BERT-base sizes, a head of 64.
DEFAULT_HIDDEN = 768
DEFAULT_VOCAB = 50257
HEAD_DIM = 64

_TEXT_CATEGORIES_WITH_LM_HEAD = frozenset(
    {CAUSAL_LANGUAGE_MODELING, MASKED_LANGUAGE_MODELING, SEQ2SEQ}
)
#: Every text category: a transformer over a sequence.
_TEXT_CATEGORIES = frozenset(TEXT_SEQUENCE_CATEGORIES)
_IMAGE_CATEGORIES = frozenset(
    {
        IMAGE_CLASSIFICATION,
        OBJECT_DETECTION,
        SEMANTIC_SEGMENTATION,
        KEYPOINT_DETECTION,
    }
)
#: Parameter-sized state tensors per parameter, for every optimizer the engine
#: builds, as it builds them: ``torch.optim.<Name>(params, lr=...)``, so SGD has
#: torch's default momentum 0 and keeps no momentum buffer.
_OPTIMIZER_STATES = {
    "sgd": 0,
    "adam": 2,
    "adamw": 2,
    "adamax": 2,
    "adadelta": 2,
    "rprop": 2,
    "rmsprop": 1,
    "adagrad": 1,
    "asgd": 1,
}
_UNKNOWN_OPTIMIZER_STATES = 2


@dataclass(frozen=True)
class ModelShape:
    """What the estimate needs to know about the model; ``None`` = not known."""

    parameters: int
    hidden_size: int | None = None
    num_layers: int | None = None
    num_heads: int | None = None
    vocab_size: int | None = None
    #: ``(in_features, out_features)`` of every ``nn.Linear``, for LoRA.
    linear_layers: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class MemoryEstimate:
    """The estimate, term by term (bytes), and the inputs it was taken for."""

    terms: dict[str, int]
    inputs: dict[str, Any] = field(default_factory=dict[str, Any])

    @property
    def total_bytes(self) -> int:
        return int(sum(self.terms.values()))

    @property
    def total_gib(self) -> float:
        return self.total_bytes / GIB


def _first_int(obj: Any, *names: str) -> int | None:
    for name in names:
        value = getattr(obj, name, None)
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return None


def describe_model(model: Any) -> ModelShape | None:
    """Read a PyTorch model's size and shape; ``None`` when it is not one.

    A Hugging Face ``config`` (on the model or any submodule) names hidden
    size, layers, heads and vocabulary; without one the largest
    ``nn.Embedding`` gives vocabulary and hidden size.
    """
    try:
        import torch.nn as nn
    except ImportError:  # no torch: not a PyTorch model
        return None
    if not isinstance(model, nn.Module):
        return None
    parameters = sum(int(p.numel()) for p in model.parameters())
    if parameters <= 0:
        return None
    config = None
    for module in model.modules():
        config = getattr(module, "config", None)
        if config is not None and hasattr(config, "vocab_size"):
            break
        config = None
    linear = tuple(
        (m.in_features, m.out_features)
        for m in model.modules()
        if isinstance(m, nn.Linear)
    )
    hidden = layers = heads = vocab = None
    if config is not None:
        hidden = _first_int(config, "hidden_size", "n_embd", "d_model", "dim")
        layers = _first_int(
            config, "num_hidden_layers", "n_layer", "num_layers", "n_layers"
        )
        heads = _first_int(config, "num_attention_heads", "n_head", "num_heads")
        vocab = _first_int(config, "vocab_size")
    if hidden is None or vocab is None:
        embeddings = [m for m in model.modules() if isinstance(m, nn.Embedding)]
        if embeddings:
            largest = max(embeddings, key=lambda e: e.num_embeddings)
            vocab = vocab or largest.num_embeddings
            hidden = hidden or largest.embedding_dim
    return ModelShape(
        parameters=parameters,
        hidden_size=hidden,
        num_layers=layers,
        num_heads=heads,
        vocab_size=vocab,
        linear_layers=linear,
    )


def _optimizer_states(optimizer: Any) -> int:
    name = str(optimizer or "").strip().lower()
    return _OPTIMIZER_STATES.get(name, _UNKNOWN_OPTIMIZER_STATES)


def _lora_trainable(shape: ModelShape, rank: int) -> int:
    if shape.linear_layers:
        return int(sum(rank * (i + o) for i, o in shape.linear_layers))
    # No layer list: an adapter on every hidden-sized matrix, about 2r/h of it.
    hidden = shape.hidden_size or DEFAULT_HIDDEN
    return int(min(shape.parameters, shape.parameters * 2 * rank / hidden))


def _text_layers(shape: ModelShape, hidden: int, vocab: int) -> int:
    if shape.num_layers:
        return shape.num_layers
    # A transformer block holds ~12·h² parameters; the rest is the embedding.
    body = max(shape.parameters - vocab * hidden, 12 * hidden * hidden)
    return max(1, round(body / (12 * hidden * hidden)))


def estimate_peak_memory(
    shape: ModelShape,
    *,
    category: str,
    batch_size: int,
    input_size: int | None,
    lora_enabled: bool = False,
    lora_r: int | None = None,
    q_lora: bool = False,
    optimizer: str | None = None,
) -> MemoryEstimate:
    """Peak bytes of one training run; see the module docstring for each term.

    ``input_size`` is the sequence length for text and the image side for
    images (the plan's ``data_shape``).
    """
    batch = max(1, int(batch_size or 1))
    size = int(input_size) if input_size else 0
    params = shape.parameters
    # QLoRA keeps the frozen base in 4 bits; one byte per weight, to be safe.
    weight_bytes = 1 if (lora_enabled and q_lora) else DTYPE_BYTES
    trainable = _lora_trainable(shape, int(lora_r or 8)) if lora_enabled else params
    weights = params * weight_bytes + (trainable * DTYPE_BYTES if lora_enabled else 0)

    activations = 0
    logits = 0
    if category in _TEXT_CATEGORIES:
        hidden = shape.hidden_size or DEFAULT_HIDDEN
        vocab = shape.vocab_size or DEFAULT_VOCAB
        heads = shape.num_heads or max(1, hidden // HEAD_DIM)
        layers = _text_layers(shape, hidden, vocab)
        seq = size or 512
        per_layer = 17 * seq * hidden + 2.5 * heads * seq * seq
        activations = int(batch * layers * per_layer * DTYPE_BYTES)
        if category in _TEXT_CATEGORIES_WITH_LM_HEAD:
            logits = batch * seq * vocab * DTYPE_BYTES * LOGITS_COPIES
    elif category in _IMAGE_CATEGORIES and size:
        factor = (
            KEYPOINT_ACTIVATION_FACTOR
            if category == KEYPOINT_DETECTION
            else IMAGE_ACTIVATION_FACTOR
        )
        activations = batch * 3 * size * size * DTYPE_BYTES * factor

    terms = {
        "runtime": RUNTIME_BYTES,
        "weights": int(weights),
        "gradients": trainable * DTYPE_BYTES,
        "optimizer": trainable * DTYPE_BYTES * _optimizer_states(optimizer),
        "activations": int(activations),
        "logits": int(logits),
        "save": params * DTYPE_BYTES * SAVE_COPIES,
    }
    inputs = {
        "parameters": params,
        "trainable_parameters": trainable,
        "batch_size": batch,
        "input_size": size or None,
        "lora": bool(lora_enabled),
        "optimizer": optimizer,
        "category": category,
    }
    return MemoryEstimate(terms=terms, inputs=inputs)


def needed_bytes(estimate: MemoryEstimate, where: str = "memory") -> int:
    """The bytes the estimate puts against a limit in ``where``.

    The one place the comparison figure is taken, so the warning and the
    reported estimate cannot quote different numbers.
    """
    needed = estimate.total_bytes
    if where == "GPU memory":
        # On a GPU the device holds the model, its state and the step;
        # the runtime and the save live in host memory.
        needed -= estimate.terms["runtime"] + estimate.terms["save"]
    return needed
