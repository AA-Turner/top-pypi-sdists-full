"""What a converted model brings to its training plan (RFC-0309 G6, G11).

Read from the converter's outcome for the upload the plan links. A file the
peer wrote (Layer 0) has no outcome, and its plan is unchanged.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

from tracebloc.training.memory_estimate import per_run_limit_bytes
from tracebloc.utils.constants import MAX_IMAGE_CHANNELS

#: The plan fields the backend's experiment create reads a model's own image
#: normalisation from: one finite number per channel, 1 to MAX_IMAGE_CHANNELS
#: each, std above 0, sent together.
NORMALISATION_FIELDS = ("normalization_mean", "normalization_std")
#: The ``data_type`` whose images have three channels.
RGB = "rgb"
GRAYSCALE = "grayscale"


@dataclass(frozen=True)
class Normalisation:
    """A model's own mean and std per channel, and where they were read."""

    mean: tuple[float, ...]
    std: tuple[float, ...]
    detail: str

    def plan_fields(self, data_type: Any) -> dict[str, str]:
        """The create payload's fields, JSON lists as a form post carries them,
        or none for a pair the backend refuses for ``data_type``.

        A one-value pair is repeated per channel for an rgb run, as a
        one-value ``Normalize`` broadcasts over three channels. rgb takes 3
        values and grayscale 1 or 3; a multichannel run's count is checked
        against its ``channels`` by the backend.
        """
        mean, std = self.mean, self.std
        kind = str(data_type or RGB).strip().lower()
        if kind == RGB and len(mean) == 1:
            mean, std = mean * 3, std * 3
        if (kind == RGB and len(mean) != 3) or (
            kind == GRAYSCALE and len(mean) not in (1, 3)
        ):
            return {}
        return {
            "normalization_mean": json.dumps(list(mean)),
            "normalization_std": json.dumps(list(std)),
        }


def _channels(value: Any) -> tuple[float, ...] | None:
    if not isinstance(value, (list, tuple)):
        return None
    items = cast("Sequence[Any]", value)
    if not 1 <= len(items) <= MAX_IMAGE_CHANNELS:
        return None
    numbers: list[float] = []
    for item in items:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        number = float(item)
        if number != number or number in (float("inf"), float("-inf")):
            return None
        numbers.append(number)
    return tuple(numbers)


def normalisation(conversion: Any) -> Normalisation | None:
    """The model's own normalisation from ``conversion``, or ``None``.

    ``None`` for a file the peer wrote, for a model that declares none (the
    converter's ImageNet default, which the engine applies anyway), and for a
    pair the backend would refuse.
    """
    from tracebloc.convert.interfaces import ValueSource

    package = getattr(conversion, "package", None)
    if package is None or not getattr(conversion, "converted", False):
        return None
    values = {**getattr(conversion.recognition, "values", {}), **package.values}
    found = [values.get(name) for name in NORMALISATION_FIELDS]
    if any(v is None or v.provenance.source is ValueSource.DEFAULT for v in found):
        return None
    known = [v for v in found if v is not None]  # every one, by the check above
    mean, std = (_channels(v.value) for v in known)
    if mean is None or std is None or len(mean) != len(std):
        return None
    if any(value <= 0 for value in std):
        return None
    return Normalisation(mean, std, known[0].provenance.detail)


def text_sequence_length(
    model: Any,
    *,
    category: str,
    batch_size: Any,
    resources: Any,
    lora_enabled: bool,
    tokenizer_path: Any = None,
) -> Any:
    """The length a converted text model trains at (``SequenceLength``).

    The model's own limit, bounded by the memory estimate within the client's
    per-run memory.
    """
    from tracebloc.utils.sequence_length import (
        choose_sequence_length,
        resolve_sequence_limit,
    )

    limit = per_run_limit_bytes(resources)
    resolved = resolve_sequence_limit(
        model,
        category=category,
        batch_size=batch_size,
        tokenizer_path=tokenizer_path,
        memory_bytes=limit[0] if limit else None,
        lora_enabled=lora_enabled,
    )
    return choose_sequence_length(resolved)


@dataclass(frozen=True)
class ConvertedPlan:
    """The plan values a converted model brings; empty for a hand-written one.

    ``lora`` is LoRA's default (:func:`tracebloc.training.lora.lora_by_default`);
    ``sequence_length`` a text model's ``SequenceLength``, which is its
    ``data_shape``.
    """

    converted: bool = False
    normalisation: Normalisation | None = None
    lora: bool = False
    sequence_length: Any = None

    def plan_fields(self, data_type: Any) -> dict[str, str]:
        """What the experiment create carries; absent values are not sent."""
        if self.normalisation is None:
            return {}
        return self.normalisation.plan_fields(data_type)


def converted_plan(
    conversion: Any,
    *,
    model: Any,
    framework: str,
    category: str,
    batch_size: Any,
    resources: Any,
) -> ConvertedPlan:
    """The :class:`ConvertedPlan` for the upload ``conversion`` produced."""
    from tracebloc.training.lora import LORA_CATEGORIES, lora_by_default
    from tracebloc.utils.constants import PYTORCH_FRAMEWORK

    converted = bool(getattr(conversion, "converted", False))
    if not converted or framework != PYTORCH_FRAMEWORK:
        return ConvertedPlan()
    lora = lora_by_default(converted=True, category=category, model=model)
    length = None
    if category in LORA_CATEGORIES:
        written = getattr(conversion, "written", None)
        try:
            length = text_sequence_length(
                model,
                category=category,
                batch_size=batch_size,
                resources=resources,
                lora_enabled=lora,
                tokenizer_path=getattr(written, "tokenizer", None),
            )
        except Exception:  # noqa: BLE001 - reads the user's model and tokenizer files
            length = None  # the header's length stands; a plan value never breaks linking
    return ConvertedPlan(True, normalisation(conversion), lora, length)
