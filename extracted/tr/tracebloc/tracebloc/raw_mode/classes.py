"""A raw-mode model's classes against the dataset's, mapped as the engine's
``RawModelAdapter`` maps them: by name first, else as platform class indices."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, cast

from ..exceptions import RawModeCheckError


def _integral(values: Iterable[Any]) -> list[int] | None:
    """``values`` as ints when every one is a whole number, else ``None``
    (the engine's ``_integral_values``: ``1.0`` is ``1``, ``"1"`` is not)."""
    integers: list[int] = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            try:  # numpy scalars
                value = cast(Any, value).item()
            except AttributeError:
                return None
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return None
        if isinstance(value, float) and not value.is_integer():
            return None
        integers.append(int(value))
    return integers



def foreign_classes(model_classes: Iterable[Any], dataset_classes: Iterable[object]) -> list[str]:
    """The model's classes the engine cannot map onto ``dataset_classes``,
    sorted; ``[]`` when it can.

    As the engine reads them (``RawModelAdapter``): by NAME first, so an integer
    label that is a class name maps by name; otherwise, when every one is a
    whole number, as platform class indices ``0 .. n-1``.
    """
    known = {str(name) for name in dataset_classes}
    integral = _integral(model_classes)
    names = (
        [str(value) for value in integral]
        if integral is not None
        else [str(value) for value in model_classes]
    )
    if all(name in known for name in names):
        return []
    if integral is not None and all(0 <= v < len(known) for v in integral):
        return []
    return sorted(set(names) - known)



def _listed(values: Any) -> list[Any]:
    """``classes_`` (a list, a numpy array, a tensor) as a flat list."""
    if hasattr(values, "tolist"):
        values = values.tolist()
    flat: list[Any] = []
    items = cast("Sequence[Any]", values) if isinstance(values, (list, tuple)) else [values]
    for value in items:
        flat.extend(_listed(value) if isinstance(value, (list, tuple)) else [value])
    return flat



def check_exact_classes(model_classes: Any, dataset_classes: Iterable[object]) -> None:
    """Refuse, by name, a ``classes_`` that is not EXACTLY the dataset's classes,
    each once (the PyTorch raw paths: a score column per platform class).

    Mapped as the engine's ``RawModelAdapter`` maps it: by name first, else all
    whole numbers as platform indices ``0 .. n-1``.
    """
    model_classes = _listed(model_classes)
    known = [str(name) for name in dataset_classes]
    foreign = foreign_classes(model_classes, dataset_classes)
    if foreign:
        raise RawModeCheckError(
            f"The model's classes_ name class(es) {foreign} that are not among "
            f"this dataset's classes {known}."
        )
    integral = _integral(model_classes)
    names = [str(v) for v in (integral if integral is not None else model_classes)]
    if all(name in known for name in names):
        indices = [known.index(name) for name in names]
    else:  # all platform indices (foreign_classes passed them)
        indices = cast("list[int]", integral)
    if sorted(indices) != list(range(len(known))):
        raise RawModeCheckError(
            f"The model's classes_ {[str(c) for c in model_classes]} must name "
            f"exactly this dataset's classes {known}, each once, in the model's "
            "output column order."
        )



def link_dataset_classes(content: Mapping[str, Any]) -> list[Any]:
    """The use case's classes from the link answer: ``class_order``, else the
    keys of ``class_names``."""
    dataset_classes: Sequence[Any] | None = content.get("class_order")
    if not isinstance(dataset_classes, (list, tuple)) or not dataset_classes:
        class_names: Mapping[Any, Any] | None = content.get("class_names")
        dataset_classes = list(class_names) if isinstance(class_names, dict) else []
    return list(dataset_classes)

