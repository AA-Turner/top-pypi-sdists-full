"""Peak-memory estimate for one training, and why a plan does not fit.

WHY (tracebloc/backend#5165). A causal-LM run (distilgpt2, batch 8, sequence
128, no LoRA) was OOM-killed three times at a client's 3 GiB per-run limit, and
nothing said beforehand that it would not fit. The plan is now sized to the
memory each training gets (``tracebloc.training.memory_sizing``), and
``start()`` refuses one that does not fit: the limit is the data owner's
(``tracebloc resources set``), not ours to override.

FIT, AT A MARGIN. The estimate cannot see allocator fragmentation or short
evaluation spikes, so a plan fits only below ``WARN_FRACTION`` (90%) of the limit.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

from tracebloc.utils.constants import PYTORCH_FRAMEWORK
from tracebloc.utils.peak_memory import (
    GIB,
    MemoryEstimate,
    _TEXT_CATEGORIES,  # pyright: ignore[reportPrivateUsage] - the estimate's text categories
    describe_model,
    estimate_peak_memory,
    needed_bytes,
)

#: Decimal GB, the unit the client reports its per-run memory in (client-runtime
#: ``convert_memory_to_gb``: a ``3Gi`` limit arrives as ``3.22``).
GB = 1000**3
WARN_FRACTION = 0.9


def per_run_limit_bytes(resources: Any) -> tuple[int, str] | None:
    """The client's per-run memory from the link response's ``resources``.

    ``memory_gb`` is the smallest per-run memory among the dataset's clients,
    in decimal GB (the backend's ``get_dataset_edge_resources``). A GPU fleet
    trains in GPU memory, so it is compared with ``gpu_memory_gb`` instead.
    ``None`` when the backend did not say.
    """
    if not isinstance(resources, dict):
        return None
    resources = cast("Mapping[str, Any]", resources)
    if resources.get("gpu"):
        value, where = resources.get("gpu_memory_gb"), "GPU memory"
    else:
        value, where = resources.get("memory_gb"), "memory"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if value <= 0:
        return None
    return int(value * GB), where


def memory_fit_warning(
    estimate: MemoryEstimate, limit_bytes: int, where: str = "memory"
) -> str | None:
    """Why the plan does not fit ``limit_bytes``, or ``None`` when it fits with
    margin. ``start()`` refuses a plan with this message (``memory_sizing``)."""
    needed = needed_bytes(estimate, where)
    if needed < WARN_FRACTION * limit_bytes:
        return None
    # Only knobs the facade accepts for this category: ``sequence_length`` and
    # ``enable_lora`` are text-only, and an image's size is fixed per model.
    text = estimate.inputs.get("category") in _TEXT_CATEGORIES
    fixes = [
        "lower the batch size or the sequence length"
        if text
        else "lower the batch size"
    ]
    if text and not estimate.inputs.get("lora"):
        fixes.append("turn on LoRA")
    if where != "GPU memory":
        fixes.append("raise the limit with `tracebloc resources set --memory`")
    advice = (
        fixes[0] if len(fixes) == 1 else ", ".join(fixes[:-1]) + ", or " + fixes[-1]
    )
    return (
        f"This training needs about {needed / GIB:.1f} GiB of {where} at its "
        f"peak, and the smallest secure environment it trains on gives each "
        f"training {limit_bytes / GIB:.1f} GiB. To fit, {advice}."
    )


def check_training_memory(
    *,
    model: Any,
    framework: Any,
    category: Any,
    batch_size: Any,
    input_size: Any,
    lora_enabled: bool,
    lora_r: Any,
    q_lora: bool,
    optimizer: Any,
    resources: Any,
) -> dict[str, Any] | None:
    """Estimate, limit and warning, as JSON-serialisable data; ``None`` if unknown.

    ``None`` when the model is not PyTorch or cannot be read; ``limit_gib`` and
    ``warning`` are ``None`` when the backend sent no per-run memory.
    ``estimate_gib`` is the figure compared with ``limit_gib``: on a GPU fleet
    the device's share, without the host-only ``runtime`` and ``save``, which
    ``terms_gib`` still lists.
    """
    if str(framework) != str(PYTORCH_FRAMEWORK):
        return None
    shape = describe_model(model)
    if shape is None:
        return None
    estimate = estimate_peak_memory(
        shape,
        category=str(category),
        batch_size=batch_size,
        input_size=input_size,
        lora_enabled=bool(lora_enabled),
        lora_r=lora_r,
        q_lora=bool(q_lora),
        optimizer=optimizer,
    )
    limit = per_run_limit_bytes(resources)
    warning = memory_fit_warning(estimate, *limit) if limit else None
    needed = needed_bytes(estimate, limit[1]) if limit else estimate.total_bytes
    return {
        "estimate_gib": round(needed / GIB, 2),
        "terms_gib": {k: round(v / GIB, 3) for k, v in estimate.terms.items()},
        "limit_gib": round(limit[0] / GIB, 2) if limit else None,
        "warning": warning,
    }
