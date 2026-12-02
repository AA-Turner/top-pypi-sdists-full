"""A text model's sequence length: its own limit, bounded by memory (RFC-0309 U-D3, G6).

The limit is read from the model, never assumed:

* absolute positions: the position table's size, less the rows an architecture
  never uses as a position (RoBERTa-style ids start at ``padding_idx + 1``);
* rotary, ALiBi or relative positions: the model's declared maximum, bounded by
  the peak-memory estimate (``utils/peak_memory.py``) at the run's batch
  size once the training pod's memory is known;
* no positions (long-convolution, state-space): the same, and until the pod is
  known, the pod the RFC sizes conversion for, since their declared maximum
  (HyenaDNA's 1M) is no length a run can train at.

The chosen length is that limit, or the dataset's length when it is shorter. With
neither, it is RFC-0309 D3's default. Stdlib and ``tracebloc`` core at import;
torch is imported by the functions that read a model.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from tracebloc.utils.constants import _StringEnum  # pyright: ignore[reportPrivateUsage]

#: Config fields that name a model's maximum length, in the order they are read.
LIMIT_FIELDS = (
    "max_position_embeddings",
    "n_positions",
    "max_seq_len",
    "max_sequence_length",
    "seq_length",
    "n_ctx",
)

#: Model types whose position ids start at ``padding_idx + 1`` over a table of
#: ``max_position_embeddings`` rows (transformers' ``create_position_ids_from_input_ids``),
#: so ``padding_idx + 1`` rows are never a position. Held to the installed
#: transformers by ``tests/test_sequence_length.py``.
OFFSET_MODEL_TYPES = frozenset(
    {
        "EvollaModel",
        "altclip",
        "altclip_text_model",
        "altclip_vision_model",
        "bridgetower",
        "bridgetower_text_model",
        "bridgetower_vision_model",
        "camembert",
        "clap",
        "clap_audio_model",
        "clap_text_model",
        "esm",
        "evolla",
        "layoutlmv3",
        "lilt",
        "longformer",
        "luke",
        "markuplm",
        "mpnet",
        "pp_doclayout_v2",
        "roberta",
        "roberta-prelayernorm",
        "xlm-roberta",
        "xlm-roberta-xl",
        "xmod",
    }
)

#: Model types with no position embedding: long-convolution and state-space models.
POSITION_FREE_MODEL_TYPES = frozenset(
    {"hyena", "hyenadna", "mamba", "mamba2", "falcon_mamba", "rwkv"}
)

#: Config fields that only a rotary model sets.
_ROTARY_FIELDS = (
    "rope_parameters",
    "rope_theta",
    "rope_scaling",
    "rotary_dim",
    "rotary_pct",
    "rotary_emb_base",
    "global_rope_theta",
)
#: ``position_embedding_type`` values whose table is indexed by position.
_TABLE_POSITION_TYPES = frozenset({"absolute", "relative_key", "relative_key_query"})
#: Leaf module names of a non-HF position table (any name containing "position" too).
_POSITION_TABLE_NAMES = frozenset(
    {"pos", "wpe", "pos_emb", "pos_embed", "pos_embedding", "pos_embeddings"}
)

#: transformers' ``VERY_LARGE_INTEGER``: a tokenizer saved without a length.
_TOKENIZER_NO_LIMIT = int(1e30)
#: The longest length the memory bound searches when the model declares none.
SEARCH_CEILING = 1 << 20
#: RFC-0309 D3's ``sequence_length`` when neither the model nor the dataset has one.
DEFAULT_SEQUENCE_LENGTH = 128
#: The pod RFC-0309 U-D10 sizes conversion for (``memory.limit: 7G``), which
#: bounds a model nothing else bounds until the link answer's per-run memory
#: (``resources``) names the training pod's.
TRAINING_POD_MEMORY_BYTES = 7 * 1024**3


class PositionKind(_StringEnum):
    """How a model encodes positions, which decides whether memory bounds it."""

    ABSOLUTE = "absolute"
    ROTARY = "rotary"
    ALIBI = "alibi"
    RELATIVE = "relative"
    #: Declared position-free: a long-convolution or state-space model.
    NONE = "none"
    #: Nothing in the model says how it encodes positions.
    UNKNOWN = "unknown"


#: Positions a model can run past its declared maximum, at a cost in memory.
_SOFT_POSITIONS = frozenset(
    {PositionKind.ROTARY, PositionKind.ALIBI, PositionKind.RELATIVE}
)


class LengthSource(_StringEnum):
    """Where a sequence length came from."""

    MODEL_CONFIG = "model_config"
    POSITION_TABLE = "position_table"
    TOKENIZER = "tokenizer"
    MEMORY_BOUND = "memory_bound"
    DATASET = "dataset"
    DEFAULT = "default"


@dataclass(frozen=True)
class SequenceLimit:
    """The longest sequence a model takes, and why.

    ``model_limit`` is what the model declares, less reserved positions;
    ``memory_bound`` the longest length the memory estimate fits in
    ``memory_bytes``, ``None`` when no pod applies or the estimate cannot say.
    """

    positions: PositionKind
    model_limit: int | None
    model_source: LengthSource | None
    model_detail: str
    memory_bound: int | None
    batch_size: int
    memory_bytes: int | None

    @property
    def bound_by_memory(self) -> bool:
        return self.memory_bound is not None and (
            self.model_limit is None or self.memory_bound < self.model_limit
        )

    @property
    def limit(self) -> int | None:
        return self.memory_bound if self.bound_by_memory else self.model_limit

    @property
    def source(self) -> LengthSource | None:
        return LengthSource.MEMORY_BOUND if self.bound_by_memory else self.model_source

    @property
    def detail(self) -> str:
        if self.bound_by_memory:
            return (
                f"the memory estimate at batch_size={self.batch_size} within "
                f"{(self.memory_bytes or 0) / 1024**3:.1f} GiB"
            )
        return self.model_detail


@dataclass(frozen=True)
class SequenceLength:
    """The length a run trains at, with its source."""

    value: int
    source: LengthSource
    detail: str

    def plan_fields(self) -> dict[str, int]:
        """The plan value the engine reads (``data_shape``, its ``max_length``)."""
        return {"data_shape": self.value}


def _positive_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def _is_set(value: Any) -> bool:
    """A real config value, not a mock's auto-attribute or a ``None``."""
    if isinstance(value, bool):
        return value
    return isinstance(value, (int, float, str, dict)) and value not in ("", {})


def _has_alibi(config: Any) -> bool:
    if getattr(config, "model_type", None) == "bloom":
        return True
    if getattr(config, "alibi", None) is True:
        return True
    if _positive_int(getattr(config, "alibi_starting_size", None)):
        return True
    attn = getattr(config, "attn_config", None)
    alibi = (
        cast(dict[str, Any], attn).get("alibi")
        if isinstance(attn, dict)
        else getattr(attn, "alibi", None)
    )
    return alibi is True


def _position_table(model: Any) -> tuple[str, Any] | None:
    """A non-HF model's position table: an ``nn.Embedding`` named for positions."""
    import torch.nn as nn

    if not isinstance(model, nn.Module):
        return None
    # torch leaves ``named_modules``' return unannotated.
    for name, module in cast(Iterator[tuple[str, nn.Module]], model.named_modules()):
        leaf = name.rsplit(".", 1)[-1].lower()
        if isinstance(module, nn.Embedding) and (
            "position" in leaf or leaf in _POSITION_TABLE_NAMES
        ):
            return name, module
    return None


def position_kind(model: Any) -> PositionKind:
    """Classify how ``model`` encodes positions, from its config or its modules."""
    config = getattr(model, "config", None)
    has_table = _position_table(model) is not None
    if config is None:
        return PositionKind.ABSOLUTE if has_table else PositionKind.UNKNOWN
    if getattr(config, "model_type", None) in POSITION_FREE_MODEL_TYPES:
        return PositionKind.NONE
    if _has_alibi(config):
        return PositionKind.ALIBI
    declared = getattr(config, "position_embedding_type", None)
    if declared == "rotary":
        return PositionKind.ROTARY
    if declared in _TABLE_POSITION_TYPES:
        return PositionKind.ABSOLUTE
    if any(_is_set(getattr(config, name, None)) for name in _ROTARY_FIELDS):
        return PositionKind.ROTARY
    if _positive_int(getattr(config, "relative_attention_num_buckets", None)):
        return PositionKind.RELATIVE
    if has_table or any(
        _positive_int(getattr(config, name, None)) for name in LIMIT_FIELDS
    ):
        return PositionKind.ABSOLUTE
    return PositionKind.UNKNOWN


def reserved_positions(model: Any, declared: int) -> int:
    """Rows of a ``declared``-row position table that are never a position.

    A known RoBERTa-style type reserves ``pad_token_id + 1``. Any other model
    does when its table of exactly ``declared`` rows has a ``padding_idx``.
    """
    config = getattr(model, "config", None)
    if getattr(config, "model_type", None) in OFFSET_MODEL_TYPES:
        pad = getattr(config, "pad_token_id", None)
        pad = pad if isinstance(pad, int) and not isinstance(pad, bool) else 1
        return pad + 1
    table = _position_table(model)
    if table is not None:
        embedding = table[1]
        if embedding.num_embeddings == declared and embedding.padding_idx is not None:
            return int(embedding.padding_idx) + 1
    return 0


def _tokenizer_max_length(tokenizer_path: Any) -> tuple[int, str] | None:
    """``model_max_length`` from the tokenizer's config, else its truncation length."""
    if not tokenizer_path:
        return None
    path = Path(tokenizer_path)
    reads = (
        (path.parent / "tokenizer_config.json", ("model_max_length",)),
        (path, ("truncation", "max_length")),
    )
    for file, keys in reads:
        try:
            value: Any = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key in keys:
            value = cast(dict[str, Any], value).get(key) if isinstance(value, dict) else None
        value = _positive_int(value)
        if value is not None and value < _TOKENIZER_NO_LIMIT:
            return value, f"{file.name} {'.'.join(keys)}={value}"
    return None


def model_limit(
    model: Any, tokenizer_path: Any = None
) -> tuple[int | None, LengthSource | None, str]:
    """What the model declares as its longest sequence, less reserved positions."""
    config = getattr(model, "config", None)
    for name in LIMIT_FIELDS if config is not None else ():
        declared = _positive_int(getattr(config, name, None))
        if declared is None:
            continue
        reserved = reserved_positions(model, declared) if name == LIMIT_FIELDS[0] else 0
        detail = f"config.{name}={declared}"
        if reserved:
            detail += f", less {reserved} positions its ids never use"
        return declared - reserved, LengthSource.MODEL_CONFIG, detail
    table = _position_table(model)
    if table is not None:
        name, embedding = table
        reserved = reserved_positions(model, embedding.num_embeddings)
        detail = f"position table '{name}' of {embedding.num_embeddings} rows"
        if reserved:
            detail += f", less {reserved} its ids never use"
        return embedding.num_embeddings - reserved, LengthSource.POSITION_TABLE, detail
    from_tokenizer = _tokenizer_max_length(tokenizer_path)
    if from_tokenizer is not None:
        return (
            from_tokenizer[0],
            LengthSource.TOKENIZER,
            f"tokenizer {from_tokenizer[1]}",
        )
    return None, None, ""


def memory_bound(
    model: Any,
    *,
    category: str,
    batch_size: int,
    memory_bytes: int,
    ceiling: int,
    lora_enabled: bool = False,
    lora_r: Any = None,
    q_lora: bool = False,
) -> int | None:
    """The longest length up to ``ceiling`` whose memory estimate fits ``memory_bytes``.

    ``None`` when the model cannot be read, or does not fit even at length 1:
    that is its size, which the size caps judge, not its length.
    """
    from tracebloc.utils.peak_memory import (
        describe_model,
        estimate_peak_memory,
        needed_bytes,
    )

    shape = describe_model(model)
    if shape is None:
        return None

    def fits(length: int) -> bool:
        estimate = estimate_peak_memory(
            shape,
            category=str(category),
            batch_size=batch_size,
            input_size=length,
            lora_enabled=lora_enabled,
            lora_r=lora_r,
            q_lora=q_lora,
        )
        return needed_bytes(estimate) <= memory_bytes

    if not fits(1):
        return None
    if fits(ceiling):
        return ceiling
    low, high = 1, ceiling  # fits(low), not fits(high)
    while high - low > 1:
        middle = (low + high) // 2
        if fits(middle):
            low = middle
        else:
            high = middle
    return low


def resolve_sequence_limit(
    model: Any,
    *,
    category: str,
    batch_size: Any,
    tokenizer_path: Any = None,
    memory_bytes: int | None = None,
    lora_enabled: bool = False,
    lora_r: Any = None,
    q_lora: bool = False,
) -> SequenceLimit:
    """The model's own limit, bounded by memory unless positions are absolute.

    ``memory_bytes`` is the training pod's memory, once a use case names it.
    Without it, only a model nothing else bounds is held to
    ``TRAINING_POD_MEMORY_BYTES``: one with no positions, or soft positions and
    no declared maximum.
    """
    try:
        batch = max(1, int(batch_size or 1))
    except (TypeError, ValueError):
        batch = 1
    kind = position_kind(model)
    limit, source, detail = model_limit(model, tokenizer_path)
    if memory_bytes is None and (
        kind is PositionKind.NONE or (kind in _SOFT_POSITIONS and limit is None)
    ):
        memory_bytes = TRAINING_POD_MEMORY_BYTES
    bound = None
    if kind is not PositionKind.ABSOLUTE and memory_bytes is not None:
        bound = memory_bound(
            model,
            category=category,
            batch_size=batch,
            memory_bytes=memory_bytes,
            ceiling=limit or SEARCH_CEILING,
            lora_enabled=lora_enabled,
            lora_r=lora_r,
            q_lora=q_lora,
        )
    return SequenceLimit(kind, limit, source, detail, bound, batch, memory_bytes)


def choose_sequence_length(
    limit: SequenceLimit, dataset_length: Any = None
) -> SequenceLength:
    """The model's limit, or the dataset's length when it is shorter."""
    dataset = _positive_int(dataset_length)
    if limit.limit is not None and limit.source is not None:
        if dataset is None or limit.limit <= dataset:
            return SequenceLength(limit.limit, limit.source, limit.detail)
    if dataset is not None:
        return SequenceLength(dataset, LengthSource.DATASET, "the dataset's sequences")
    return SequenceLength(DEFAULT_SEQUENCE_LENGTH, LengthSource.DEFAULT, "RFC-0309 D3")


def check_declared_sequence_length(declared: int, limit: SequenceLimit) -> None:
    """Refuse a declared ``sequence_length`` the model cannot take; one message each."""
    if limit.positions is PositionKind.ABSOLUTE and limit.model_limit is None:
        raise ValueError(
            "Cannot tell this model's sequence limit: its positions are absolute, "
            f"but no {', '.join(LIMIT_FIELDS)} in its config, position table or "
            "tokenizer model_max_length says how many there are. Add "
            "max_position_embeddings to its config."
        )
    allowed = limit.limit
    if allowed is None or declared <= allowed:
        return
    if limit.bound_by_memory:
        raise ValueError(
            f"sequence_length={declared} does not fit the training pod: at "
            f"batch_size={limit.batch_size}, the memory estimate allows at most "
            f"{allowed} tokens within {(limit.memory_bytes or 0) / 1024**3:.1f} GiB. "
            f"Set sequence_length <= {allowed}, or lower batch_size."
        )
    raise ValueError(
        f"sequence_length={declared} exceeds this model's limit of {allowed} "
        f"tokens ({limit.detail}). Position IDs past it would go out of bounds "
        f"at training time. Set sequence_length <= {allowed}."
    )
