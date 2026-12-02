"""Which keys of a converted model are its task's head, which starts fresh.

Stdlib and ``tracebloc`` core at import.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from tracebloc.convert.interfaces import GeneratedPackage
from tracebloc.utils.constants import TaskCategory

#: The Hugging Face ``problem_type`` a task's head is built with, which picks
#: the loss and activation transformers apply. Set from the task, never carried
#: from the checkpoint.
PROBLEM_TYPES: Mapping[TaskCategory, str] = {
    TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION: "multi_label_classification",
    TaskCategory.TEXT_REGRESSION: "regression",
}
#: Tasks whose Hugging Face head is named for the use case's classes once the
#: link gives them; until then transformers' ``LABEL_<n>``.
NAMED_AT_LINK = frozenset({TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION})


def head_config(
    category: TaskCategory, class_names: Sequence[str], classes: int | None
) -> dict[str, Any]:
    """The config keys the task sets on a Hugging Face head: its ``problem_type``,
    and ``id2label`` / ``label2id`` when ``class_names`` are as many as ``classes``."""
    config: dict[str, Any] = {}
    if category in PROBLEM_TYPES:
        config["problem_type"] = PROBLEM_TYPES[category]
    if category in NAMED_AT_LINK and class_names and len(class_names) == classes:
        config["id2label"] = dict(enumerate(class_names))
        config["label2id"] = {name: index for index, name in enumerate(class_names)}
    return config

#: A package value naming its backbone's module: the keys the shipped weights
#: lack outside it, or in its pooler, start fresh (:func:`head_key`).
BACKBONE_PREFIX = "backbone_prefix"


def head_key(key: str, backbone: str) -> bool:
    """Whether ``key`` is the task's head of a model whose backbone is ``backbone``:
    outside it, or in its ``pooler``, which only a head reads (Hugging Face's
    ``base_model_prefix``)."""
    return not key.startswith(f"{backbone}.") or key.startswith(f"{backbone}.pooler.")


def fresh_head(package: GeneratedPackage, keys: Iterable[str]) -> set[str]:
    """The keys of a built package, ``keys``, its weights lack in its head; empty
    for a package that declares no :data:`BACKBONE_PREFIX` or ships no weights."""
    declared = package.values.get(BACKBONE_PREFIX)
    if declared is None or package.weights is None:
        return set()
    from safetensors import safe_open

    # safetensors' stub leaves the handle's type open.
    with safe_open(str(package.weights), framework="pt") as weights:  # pyright: ignore[reportUnknownVariableType]
        shipped: set[str] = set(weights.keys())  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
    return {k for k in keys if k not in shipped and head_key(k, declared.value)}


def collapse(fresh: Iterable[str], keys: Iterable[str]) -> tuple[str, ...]:
    """The shortest module prefixes whose every key in ``keys`` is ``fresh``:
    ``classifier.`` for a head whose layers all start fresh."""
    fresh, keys = set(fresh), list(keys)
    prefixes: set[str] = set()
    for key in fresh:
        parts = key.split(".")
        for depth in range(1, len(parts)):
            prefix = ".".join(parts[:depth]) + "."
            if all(other in fresh for other in keys if other.startswith(prefix)):
                prefixes.add(prefix)
                break
        else:
            prefixes.add(key)
    return tuple(sorted(prefixes))
