"""Warn when the model's input size differs from the dataset's resolution (#802).

The engine resizes every image to the experiment's ``data_shape`` and, when the
dataset's reconciled ``resolution`` differs, says so only in the training pod
log. This surfaces the same comparison at ``link_model_dataset()`` and before
``start()``. It only warns: a different size is a valid run, never a block.

The comparison mirrors tracebloc-engine
``core/datasets/attribute_alignment.py::image_attribute_divergences`` (with its
``_target_hw``) so the SDK and the pod log never disagree:

* ``data_shape`` is a scalar square size, or an ``[H, W]`` pair (keypoint
  detection); anything else is "no target" and nothing is compared.
* the reconciled ``resolution`` is ``[height, width]`` (ingest canonical); a
  value that is not a two-item list of ints is "no resolution".
* sizes are printed WxH, as the engine prints them.

The backend sends the facts as ``image_attributes`` on the link answer. Until
it does (or for a dataset without them), every function here returns ``None``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional, Tuple, cast

from tracebloc.training.shape import _IMAGE_CATEGORIES  # pyright: ignore[reportPrivateUsage] - the shared category list


def _target_hw(data_shape: Any) -> Optional[Tuple[int, int]]:
    """The model's resize target as ``(height, width)``, or ``None``.

    Same rules as the engine's ``attribute_alignment._target_hw``.
    """
    if data_shape is None:
        return None
    if isinstance(data_shape, (list, tuple)):
        sides = cast("Sequence[Any]", data_shape)
        if len(sides) != 2:
            return None
        try:
            return int(sides[0]), int(sides[1])
        except (TypeError, ValueError):
            return None
    try:
        size = int(data_shape)
    except (TypeError, ValueError):
        return None
    return size, size


def _resolution_hw(image_attributes: Any) -> Optional[Tuple[int, int]]:
    """The dataset's reconciled ``resolution`` as ``(height, width)``, or ``None``."""
    if not isinstance(image_attributes, dict):
        return None
    resolution: object = cast("Mapping[str, Any]", image_attributes).get("resolution")
    if not isinstance(resolution, (list, tuple)):
        return None
    sides = cast("Sequence[Any]", resolution)
    if len(sides) != 2:
        return None
    try:
        return int(sides[0]), int(sides[1])
    except (TypeError, ValueError):
        return None


def input_size(category: Any, data_shape: Any) -> list[int] | None:
    """The size every image is resized to, ``[height, width]``, or ``None``.

    ``None`` for a non-image category (its ``data_shape`` is a sequence length)
    or a ``data_shape`` the engine would not read. Never raises.
    """
    if category not in _IMAGE_CATEGORIES:
        return None
    try:
        target = _target_hw(data_shape)
    except OverflowError:  # int() of an infinite float
        return None
    return None if target is None else list(target)


def image_size_warning(
    category: Any, data_shape: Any, image_attributes: Any, model_name: Any = ""
) -> Optional[str]:
    """The warning to print when the model's input size differs from the
    dataset's resolution, else ``None``.

    ``None`` for a non-image category, an unreadable ``data_shape``, a dataset
    without a reconciled ``resolution`` (including a backend that does not send
    ``image_attributes`` yet), or equal sizes. Never raises.
    """
    try:
        if category not in _IMAGE_CATEGORIES:
            return None
        target = _target_hw(data_shape)
        dataset = _resolution_hw(image_attributes)
        if target is None or dataset is None or target == dataset:
            return None
        (th, tw), (h, w) = target, dataset
        if th >= h and tw >= w:
            direction = "an upscale, which costs memory and compute and adds no detail"
        elif th <= h and tw <= w:
            direction = "a downscale, which discards detail"
        else:
            direction = "a resize that enlarges one side and shrinks the other"
        model = f"'{model_name}'" if model_name else "The model"
        return (
            f"Warning: {model} trains at {tw}x{th} (WxH), but this dataset's "
            f"images are {w}x{h} (WxH). Every image is resized to {tw}x{th}: "
            f"{direction}."
        )
    # int() of a size or resolution: an infinite float overflows. An optional
    # check must never break linking or start().
    except (TypeError, ValueError, OverflowError):
        return None
