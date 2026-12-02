"""Does the model's input channel count fit the plan's image ``data_type``?

The PyTorch client loads a grayscale dataset as 1-channel images and an rgb one
as 3-channel images. A model whose first Conv2d expects another count validates
fine at upload but crashes on the client, so the link checks it. A multichannel
run reads every image's channels as stored, so the model's count is the run's
``channels``, 1 to ``MAX_IMAGE_CHANNELS``, and the dataset's images must have it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Protocol, cast

from tracebloc.utils.constants import (
    IMAGE_CLASSIFICATION,
    KEYPOINT_DETECTION,
    MAX_IMAGE_CHANNELS,
    MULTICHANNEL,
    OBJECT_DETECTION,
    PYTORCH_FRAMEWORK,
    SEMANTIC_SEGMENTATION,
)
from tracebloc.utils import data_probes


class _ChannelProbe(Protocol):
    def __call__(self, model: Any, default: int | None = 3) -> int | None: ...


#: utils' untyped probe, typed at this boundary: the first Conv2d's
#: ``in_channels``, else ``default``.
detect_input_channels = cast(
    _ChannelProbe,
    data_probes.detect_input_channels,
)

_IMAGE_CATEGORIES = (
    IMAGE_CLASSIFICATION,
    OBJECT_DETECTION,
    SEMANTIC_SEGMENTATION,
    KEYPOINT_DETECTION,
)


@dataclass(frozen=True)
class ChannelCheck:
    """``error`` to report, or ``None``; ``channels`` a multichannel run's count."""

    error: Optional[str]
    channels: Optional[int] = None


def _multichannel(
    framework: Any, category: Any, model: Any, attributes: Any
) -> ChannelCheck:
    channels = (
        detect_input_channels(model, default=None)
        if framework == PYTORCH_FRAMEWORK
        else None
    )
    dataset_channels: object = attributes.get("channels") if attributes else None
    if category != IMAGE_CLASSIFICATION:
        return ChannelCheck(
            f"data_type='multichannel' is read by image classification only, "
            f"not {category}."
        )
    if channels is None:
        return ChannelCheck(
            "data_type='multichannel' takes its channel count from the model's "
            "first convolution, and this model has none to read; use a PyTorch "
            "model whose first layer is a Conv2d."
        )
    if not 1 <= channels <= MAX_IMAGE_CHANNELS:
        return ChannelCheck(
            f"data_type='multichannel' reads 1 to {MAX_IMAGE_CHANNELS} channels, "
            f"and the model expects {channels}."
        )
    if isinstance(dataset_channels, int) and dataset_channels != channels:
        return ChannelCheck(
            f"data_type='multichannel' but the model expects {channels} input "
            f"channels and the dataset's images have {dataset_channels}; use a "
            f"model with {dataset_channels} input channels."
        )
    return ChannelCheck(None, channels)


def _recovery(channels: int, category: Any, colour: str) -> str:
    """The data_type that would read a ``channels``-channel model."""
    if channels not in (1, 3) and category == IMAGE_CLASSIFICATION:
        if 1 <= channels <= MAX_IMAGE_CHANNELS:
            return "or set data_type('multichannel')"
    return f"or set data_type('{colour}')"


def image_channel_check(
    data_type: Any, framework: Any, category: Any, model: Any, attributes: Any = None
) -> Optional[ChannelCheck]:
    """The check's verdict, or ``None`` where it does not apply: a colour run
    off PyTorch or off the image tasks. A colour model whose count cannot be
    read (no Conv2d) passes: the link never blocks on an unknown."""
    if data_type == MULTICHANNEL:
        return _multichannel(framework, category, model, attributes)
    if framework != PYTORCH_FRAMEWORK or category not in _IMAGE_CATEGORIES:
        return None
    channels = detect_input_channels(model, default=None)
    if channels is None:
        return ChannelCheck(None)
    if data_type == "grayscale" and channels != 1:
        return ChannelCheck(
            f"data_type='grayscale' but the model expects {channels} input "
            f"channels. A grayscale dataset feeds 1-channel images on the client; "
            f"use a model with 1 input channel, {_recovery(channels, category, 'rgb')}."
        )
    if data_type == "rgb" and channels != 3:
        return ChannelCheck(
            f"data_type='rgb' but the model expects {channels} input channels. An "
            f"rgb dataset feeds 3-channel images on the client; use a model with "
            f"3 input channels, {_recovery(channels, category, 'grayscale')}."
        )
    return ChannelCheck(None)
