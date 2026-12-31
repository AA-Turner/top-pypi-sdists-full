"""The class head: found in the weights, resized for the use case, its old
weights left out.

A head is changed only once it is identified: for a classification-family
task, the last 2-D weight in the checkpoint whose rows equal the class count
the model was trained with. Anything else (a detector's box head, a
segmentation map, an auxiliary layer) is never guessed at; a class count that
cannot be carried over is refused.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from tracebloc.convert.interfaces import (
    ConversionRefusedError,
    RefusalCause,
    SourcedValue,
)
from tracebloc.utils.constants import TaskCategory

#: Tasks whose head is one linear layer with a row per class (one row: a
#: regression's predicted number).
CLASSIFICATION_HEADS = (
    TaskCategory.IMAGE_CLASSIFICATION,
    TaskCategory.TEXT_CLASSIFICATION,
    TaskCategory.SENTENCE_PAIR_CLASSIFICATION,
    TaskCategory.MULTI_LABEL_TEXT_CLASSIFICATION,
    TaskCategory.TEXT_REGRESSION,
    TaskCategory.TOKEN_CLASSIFICATION,
    TaskCategory.TABULAR_CLASSIFICATION,
    TaskCategory.TIME_SERIES_CLASSIFICATION,
)


@dataclass(frozen=True)
class Head:
    """What the package does to the head for one class count."""

    #: The head's module path, when the generated code replaces it.
    resize: str | None = None
    #: The class count the weights were trained for.
    trained: int | None = None
    #: The weight names left out because the head starts fresh.
    dropped: tuple[str, ...] = ()
    #: Whether the use case's class count differs from the trained one.
    changed: bool = False


def last_head(
    weights: Mapping[str, Any], rows: int | None, under: str | None = None
) -> str | None:
    """The module of the last 2-D ``weight`` with ``rows`` rows (any, if
    ``None``), within the module ``under`` when one is named."""
    found = None
    for key, tensor in weights.items():
        if under is not None and not key.startswith(under + "."):
            continue
        if key.endswith(".weight") and getattr(tensor, "ndim", 0) == 2:
            if rows is None or tensor.shape[0] == rows:
                found = key[: -len(".weight")]
    return found


def _returned_head(state: Mapping[str, Any], weights: Mapping[str, Any]) -> str | None:
    """The layer ``forward`` returns the output of, when it names exactly one."""
    returned: tuple[str, ...] = tuple(state.get("return_heads") or ())
    if len(returned) != 1:
        return None
    return last_head(weights, None, under=returned[0])


def _refuse(
    name: str, category: TaskCategory, why: str, class_count: str | None = None
) -> ConversionRefusedError:
    """``class_count`` is the argument that already sets the head, when the fix is
    to give its trained value rather than to add one."""
    if class_count is None:
        fix = (
            "give its constructor an argument that sets the out_features of the "
            "Linear layer forward returns (any name, such as num_classes), and "
        )
    else:
        fix = (
            f"add `{class_count}: <the classes the weights were trained for>` to a "
            "YAML or JSON config next to the model, or "
        )
    return ConversionRefusedError(
        RefusalCause.NO_TASK_CLASS,
        f"{name}'s class head for a {category.value} use case cannot be "
        f"identified ({why}); {fix}upload weights trained for the use case's "
        "classes, or none",
    )


def plan(
    state: Mapping[str, Any],
    category: TaskCategory,
    classes: int | None,
    class_count: str | None,
    trained: SourcedValue | None,
) -> Head:
    """How the head is carried to ``classes``; ``class_count`` is the
    constructor argument that sets it, ``trained`` the count the sources give."""
    name = state["class_name"]
    weights = state.get("weights")
    if classes is None:
        return Head()
    known = trained.value if trained is not None else None
    if not isinstance(known, int) or isinstance(known, bool):
        known = None
    if class_count is None and category not in CLASSIFICATION_HEADS:
        raise _refuse(name, category, "its constructor takes no class count")
    if not weights:
        if class_count is None:
            raise _refuse(name, category, "there are no weights to find it in")
        return Head(trained=known, changed=known != classes)
    path = None
    if known is None:
        path = _returned_head(state, weights)
        known = int(weights[f"{path}.weight"].shape[0]) if path else None
    if known == classes:
        return Head(trained=known)
    if category not in CLASSIFICATION_HEADS:
        raise _refuse(name, category, "only a classifier's head is told apart")
    if known is None:
        raise _refuse(
            name,
            category,
            "neither a saved class count nor forward names it",
            class_count,
        )
    path = path or last_head(weights, known)
    if path is None:
        given = ""
        if trained is not None and trained.value == known:
            given = f", as {trained.provenance.detail} says"
        raise _refuse(
            name,
            category,
            f"no linear layer has a row per class for {known} classes{given}",
            class_count,
        )
    dropped = tuple(k for k in (f"{path}.weight", f"{path}.bias") if k in weights)
    return Head(
        resize=path if class_count is None else None,
        trained=known,
        dropped=dropped,
        changed=True,
    )
