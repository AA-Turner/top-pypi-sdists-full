"""Header counts read off the built model when neither the dataset nor the family gave them.

``vocab_size`` is the word embedding's rows, and the tokenizer's
ids must fit in them; ``num_feature_points`` is the first layer's in-features
when that layer is a ``Linear``. A known family reads them from its config; the
peer's own code declares none, so they are read from ``MyModel`` built on the
meta device. The dataset's count, when given, is in the header already and wins.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

from tracebloc.convert.interfaces import (
    OWN_CODE_FAMILY,
    ConversionRefusedError,
    ConverterWiringError,
    GeneratedPackage,
    Provenance,
    RefusalCause,
    SourcedValue,
    ValueSource,
)
from tracebloc.convert.package import code_failure, meta_model, write_package
from tracebloc.utils.constants import TaskCategory

#: Categories whose first ``Linear`` reads the dataset's feature columns. A
#: keypoint model's count is its keypoints, and a time-series model's first
#: ``Linear`` may read a flattened window, so neither is read off the model.
FEATURE_COLUMN_TASKS = (
    TaskCategory.TABULAR_CLASSIFICATION,
    TaskCategory.TABULAR_REGRESSION,
    TaskCategory.TIME_TO_EVENT_PREDICTION,
)

#: The counts this module reads.
READ_COUNTS = ("vocab_size", "num_feature_points")

#: Name parts of the tables ``input_ids`` do not index: positions, segments.
NOT_WORD_TABLES = ("pos", "type", "segment", "wpe")



def tokenizer_size(path: Path | None) -> int | None:
    """One past the highest id ``tokenizer.json`` emits; ``None`` when there is
    none or it cannot be read (the token-id check reports that)."""
    if path is None or not path.is_file():
        return None
    try:
        from tokenizers import Tokenizer

        # tokenizers ships no type stubs.
        loaded = Tokenizer.from_file(str(path))  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        ids = _token_ids(loaded)
    except Exception:  # noqa: BLE001 - an unreadable tokenizer declares no size
        return None
    return max(ids) + 1 if ids else None


def _token_ids(tokenizer: Any) -> list[int]:
    """Every id the tokenizer emits, added tokens included."""
    return [int(i) for i in tokenizer.get_vocab(with_added_tokens=True).values()]


def word_embedding(model: Any, size: int | None) -> tuple[str, Any] | None:
    """The table ``input_ids`` index: a word table by name, else the one the
    tokenizer's size matches, else the largest that is not a position or segment table
    (as ``find_word_embedding`` does at upload): a small unrelated table registered
    first, such as a role or label table, is not the word table."""
    import torch

    from tracebloc.utils.nlp_model_probes import (
        _looks_like_word_embedding,  # pyright: ignore[reportPrivateUsage]
    )

    tables = [
        (name, layer)
        for name, layer in model.named_modules()
        if isinstance(layer, torch.nn.Embedding) and not _position_or_segment(name)
    ]
    named = [t for t in tables if _looks_like_word_embedding(t[0])]
    if named:
        return max(named, key=lambda t: t[1].num_embeddings)
    sized = [t for t in tables if t[1].num_embeddings == size]
    if sized:
        return sized[0]
    return max(tables, key=lambda t: t[1].num_embeddings) if tables else None


def _position_or_segment(name: str) -> bool:
    """Whether a part of the module's name marks a position or segment table."""
    parts = re.split(r"[._]", name.lower())
    return any(part.startswith(word) for part in parts for word in NOT_WORD_TABLES)


def vocab_size(model: Any, tokenizer: Path | None) -> SourcedValue | None:
    """The word embedding's rows, refused when the tokenizer's ids overflow them."""
    size = tokenizer_size(tokenizer)
    found = word_embedding(model, size)
    if found is None:
        return None
    name, layer = found
    rows = int(layer.num_embeddings)
    if size is not None and size > rows:
        raise ConversionRefusedError(
            RefusalCause.MISSING_PART,
            f"{type(model).__name__} can't be converted: its tokenizer.json has "
            f"{size} tokens but its word embedding `{name}` has {rows} rows, so "
            "token ids would fall outside it; bring the tokenizer the model was "
            f"trained with, or a model whose embedding has {size} rows",
        )
    checked = f", which {tokenizer.name} fits" if tokenizer and size else ""
    detail = f"the built model's word embedding `{name}`{checked}"
    return SourcedValue(rows, Provenance(ValueSource.MODEL, detail, size is not None))


def num_feature_points(model: Any) -> SourcedValue | None:
    """The in-features of the first layer ``forward`` calls, when that layer is a
    ``torch.nn.Linear``; ``None`` when the call order cannot be traced."""
    import torch

    first = first_called_layer(model)
    if first is None or not isinstance(first[1], torch.nn.Linear):
        return None
    name, layer = first
    detail = f"the built model's first layer `{name}` (Linear in_features)"
    return SourcedValue(int(layer.in_features), Provenance(ValueSource.MODEL, detail))


def first_called_layer(model: Any) -> tuple[str, Any] | None:
    """The first module with weights of its own that ``forward`` calls, in call
    order as ``torch.fx`` traces it, not the order the modules were registered."""
    import copy

    import torch.fx

    from tracebloc.convert.outputs import OUTPUT_ADAPTER

    traced = model
    model_class = cast("type[Any]", type(model))
    forward = vars(model_class).get("forward")
    if OUTPUT_ADAPTER in getattr(forward, "__globals__", {}):
        # The generated ``MyModel.forward(*args, **kwargs)`` only adapts the peer
        # class's output; ``torch.fx`` cannot unpack its ``*args``, so the peer's
        # own forward, on the same modules, is the one traced.
        traced = copy.copy(model)
        traced.__class__ = type(model).__mro__[1]
    try:
        graph = torch.fx.symbolic_trace(traced).graph
    except Exception:  # noqa: BLE001 - an untraceable forward gives no count
        return None
    for node in graph.nodes:
        if node.op != "call_module":
            continue
        layer = model.get_submodule(str(node.target))
        if next(layer.parameters(recurse=False), None) is not None:
            return str(node.target), layer
    return None


def wanted(category: str, missing: Sequence[str]) -> list[str]:
    """The counts in ``missing`` this module reads for ``category``."""
    names = [name for name in missing if name in READ_COUNTS]
    if category not in FEATURE_COLUMN_TASKS:
        names = [name for name in names if name != "num_feature_points"]
    return names


def from_model(
    package: GeneratedPackage, missing: Sequence[str], tokenizer: Path | None
) -> Mapping[str, SourcedValue]:
    """The ``missing`` header counts read off the PyTorch model ``package`` builds.

    The peer's own code raising when it runs here is its :func:`code_failure`.
    """
    names = wanted(str(package.header["category"].value), missing)
    if not names:
        return {}
    with tempfile.TemporaryDirectory(prefix="tracebloc_counts_") as raw:
        written = write_package(package, Path(raw), "counts")
        try:
            model = meta_model(written)
        except (ConversionRefusedError, ConverterWiringError):
            raise
        except Exception as error:
            if package.family != OWN_CODE_FAMILY:
                raise
            raise code_failure(written, error) from error
    readers = {
        "vocab_size": lambda: vocab_size(model, tokenizer),
        "num_feature_points": lambda: num_feature_points(model),
    }
    found = {name: readers[name]() for name in names}
    return {name: value for name, value in found.items() if value is not None}
