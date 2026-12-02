"""Size a training's batch, and LoRA, to the memory its secure environment gives it.

The model file's ``batch_size`` is sized for one assumed secure environment. The
link answer says what each training really gets (``resources``, the smallest
among the secure environments the dataset trains on), so the plan is sized to
it with the estimate of :mod:`tracebloc.utils.peak_memory` and the margin of
:mod:`tracebloc.training.memory_estimate`:

* the default fits: the batch is raised as far as fits, up to the model file's
  ``max_batch_size`` and the fewest data items any secure environment holds;
  without ``max_batch_size`` it stays;
* it does not: the largest batch that fits, down to ``BATCH_FLOOR``; then, in
  a LoRA task, LoRA on and the batch sized again; otherwise refused;
* a value set with ``batch_size()`` or ``enable_lora()`` is never changed: a
  batch that does not fit is refused, though LoRA may still be turned on
  unless ``enable_lora()`` set it.

A refused plan is a plan error under ``batch_size``, recorded by ``start()``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, cast

from tracebloc.console.logger import say
from tracebloc.training.memory_estimate import (
    WARN_FRACTION,
    memory_fit_warning,
    per_run_limit_bytes,
)
from tracebloc.utils.constants import PYTORCH_FRAMEWORK
from tracebloc.utils.peak_memory import (
    GIB,
    describe_model,
    estimate_peak_memory,
    needed_bytes,
)

#: The smallest batch sizing chooses: the engine never splits a batch below
#: two items, which its BatchNorm layers need in training.
BATCH_FLOOR = 2
#: The setter a refusal is filed under, so a later ``batch_size()`` clears it.
REFUSAL_KEY = "batch_size"

KEPT = "kept"
RAISED = "raised"
LOWERED = "lowered"
LORA_ON = "lora"
REFUSED = "refused"


@dataclass(frozen=True)
class Sizing:
    """What sizing chose and why; ``refusal`` is the message when it refused."""

    batch_size: int
    lora: bool
    outcome: str
    default_batch: int
    limit_bytes: int
    where: str
    refusal: str | None = None

    def note(self) -> str:
        """Why the plan holds these values, for the training plan; "" if kept."""
        limit = f"{self.limit_bytes / GIB:.1f} GiB of {self.where}"
        if self.outcome == RAISED:
            return f"raised from {self.default_batch} to use the {limit} each training gets"
        if self.outcome == LOWERED:
            return f"lowered from {self.default_batch} to fit the {limit} each training gets"
        if self.outcome == LORA_ON:
            return f"LoRA turned on to fit the {limit} each training gets"
        if self.outcome == REFUSED:
            return f"does not fit the {limit} each training gets; start() refuses it"
        return ""

    def batch_note(self) -> str:
        """The training plan's note beside the batch size."""
        return "" if self.outcome == LORA_ON else self.note()

    def lora_note(self) -> str:
        """The training plan's note beside LoRA."""
        return self.note() if self.outcome == LORA_ON else ""


def _largest(lo: int, hi: int, fits: Callable[[int], bool]) -> int | None:
    """The largest batch in ``[lo, hi]`` that fits; the estimate grows with it."""
    if lo > hi or not fits(lo):
        return None
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if fits(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


def size_batch(
    shape: Any,
    *,
    category: str,
    batch_size: int,
    max_batch_size: int | None,
    data_cap: int | None,
    input_size: Any,
    optimizer: Any,
    lora: bool,
    lora_r: Any,
    q_lora: bool,
    batch_explicit: bool,
    lora_explicit: bool,
    limit_bytes: int,
    where: str,
) -> Sizing:
    """The :class:`Sizing` for one plan; see the module docstring for the rules."""
    from tracebloc.training.lora import LORA_CATEGORIES

    def estimate(batch: int, lora_on: bool):
        return estimate_peak_memory(
            shape,
            category=category,
            batch_size=batch,
            input_size=input_size,
            lora_enabled=lora_on,
            lora_r=lora_r,
            q_lora=q_lora,
            optimizer=optimizer,
        )

    def fits(batch: int, lora_on: bool) -> bool:
        return (
            needed_bytes(estimate(batch, lora_on), where) < WARN_FRACTION * limit_bytes
        )

    def chose(batch: int, lora_on: bool, outcome: str) -> Sizing:
        return Sizing(batch, lora_on, outcome, batch_size, limit_bytes, where)

    can_lora = category in LORA_CATEGORIES and not lora and not lora_explicit
    floor = min(BATCH_FLOOR, batch_size)
    if fits(batch_size, lora):
        ceiling = (
            min(c for c in (max_batch_size, data_cap) if c) if max_batch_size else 0
        )
        if batch_explicit or ceiling <= batch_size:
            return chose(batch_size, lora, KEPT)
        # batch_size itself fits, so a batch is always found.
        raised = cast(int, _largest(batch_size, ceiling, lambda b: fits(b, lora)))
        return chose(raised, lora, RAISED if raised > batch_size else KEPT)
    if not batch_explicit:
        lowered = _largest(floor, batch_size - 1, lambda b: fits(b, lora))
        if lowered is not None:
            return chose(lowered, lora, LOWERED)
    if can_lora:
        low = batch_size if batch_explicit else floor
        with_lora = _largest(low, batch_size, lambda b: fits(b, True))
        if with_lora is not None:
            return chose(with_lora, True, LORA_ON)
    refusal = memory_fit_warning(estimate(batch_size, lora), limit_bytes, where)
    return Sizing(
        batch_size, lora, REFUSED, batch_size, limit_bytes, where, refusal=refusal
    )


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def fewest_items(data_per_edge: Any) -> int | None:
    """The fewest data items any secure environment holds, when every one says."""
    if not isinstance(data_per_edge, dict) or not data_per_edge:
        return None
    counts: list[Any] = list(cast("dict[Any, Any]", data_per_edge).values())
    return min(counts) if all(_is_count(c) for c in counts) else None


def _whole(value: Any) -> int | None:
    return value if _is_count(value) else None


def size_plan(facade: Any) -> Sizing | None:
    """Size ``facade``'s plan and apply what is chosen; ``None`` when unsized.

    Unsized: not PyTorch, a model the estimate cannot read, a batch that is not
    a whole number, or a link answer that names no memory. Never raises.
    """
    try:
        return _size_plan(facade)
    except Exception:  # noqa: BLE001 - the estimate walks the user's model; sizing never stops a link
        return None


def _size_plan(facade: Any) -> Sizing | None:
    if str(facade._framework) != str(PYTORCH_FRAMEWORK):
        return None
    limit = per_run_limit_bytes(facade._resources)
    lora = facade._lora
    # Sized again from the model file's values, so a later size is never
    # taken from an earlier one; a value the user set is the one sized.
    batch, lora_on = facade._batch_size, lora._lora_enable
    if not facade._batch_explicit:
        batch = getattr(facade, "default_dict", {}).get("batch_size", batch)
    if not facade._lora_explicit:
        lora_on = getattr(lora, "_default_enable", lora_on)
    batch = _whole(batch)
    if not limit or batch is None:
        return None
    shape = describe_model(facade._model)
    if shape is None:
        return None
    sizing = size_batch(
        shape,
        category=str(facade._category),
        batch_size=batch,
        max_batch_size=_whole(getattr(facade, "_max_batch_size", None)),
        data_cap=fewest_items(facade._data_per_edge),
        input_size=facade._shape_cfg._data_shape,
        optimizer=facade._plan._optimizer,
        lora=bool(lora_on),
        lora_r=lora._lora_r,
        q_lora=bool(lora._q_lora),
        batch_explicit=facade._batch_explicit,
        lora_explicit=facade._lora_explicit,
        limit_bytes=limit[0],
        where=limit[1],
    )
    facade._batch_size = sizing.batch_size
    facade._plan._batch_size = sizing.batch_size
    lora._lora_enable = sizing.lora
    return sizing


def announce(sizing: Sizing | None, *, changed: bool = False) -> str | None:
    """The line printed for a plan sizing changed or refused, else ``None``.

    ``changed``: the plan held other values before, so a kept model-file batch
    is said too (``start()`` sizing again where linking had raised it).
    """
    if sizing is None or (sizing.outcome == KEPT and not changed):
        return None
    if sizing.outcome == KEPT:
        lora = "on" if sizing.lora else "off"
        limit = f"{sizing.limit_bytes / GIB:.1f} GiB of {sizing.where}"
        return (
            f"Batch size {sizing.batch_size}, LoRA {lora}: the model file's values, "
            f"which fit the {limit} each training gets."
        )
    if sizing.outcome == REFUSED:
        return f"{sizing.refusal} start() refuses this plan until it fits."
    if sizing.outcome == LORA_ON:
        return f"LoRA is on and the batch size is {sizing.batch_size}: {sizing.note()}."
    return f"Batch size {sizing.batch_size}: {sizing.note()}."


def fit_at_start(facade: Any) -> None:
    """Size the plan again as ``start()`` sends it, and file a refusal.

    The plan may have changed since linking (sequence length, optimizer, LoRA).
    A refusal this function filed before is withdrawn first, so a plan that
    fits now starts; one that still does not is filed again under
    ``REFUSAL_KEY``, which keeps ``start()`` from submitting it.
    """
    filed = getattr(facade, "_memory_refusal", None)
    text = cast("dict[str, Any]", vars(facade)).get("_error_text", {})
    if filed and text.get(REFUSAL_KEY) == filed:
        facade._remove_error_method(REFUSAL_KEY)
    facade._memory_refusal = None
    before = (facade._batch_size, facade._lora._lora_enable)
    sizing = size_plan(facade)
    facade._sizing = sizing
    if sizing is None:
        return
    if sizing.outcome == REFUSED:
        if REFUSAL_KEY in facade._error_method:
            # batch_size()'s own refusal is filed: it already stops start(),
            # and filing over it would let the next start() withdraw it.
            say(sizing.refusal, "\n", level=logging.ERROR)
            return
        facade._memory_refusal = sizing.refusal
        facade._print_error(REFUSAL_KEY, sizing.refusal)
    elif (sizing.batch_size, sizing.lora) != before:
        say(announce(sizing, changed=True), "\n", level=logging.WARNING)


def describing(facade: Any) -> Sizing | None:
    """The sizing that still explains the plan's batch and LoRA, else ``None``.

    A value set with ``batch_size()`` or ``enable_lora()`` after sizing is the
    user's, so no sizing reason is shown beside it.
    """
    sizing = cast("dict[str, Any]", vars(facade)).get("_sizing")
    if sizing is None or (facade._batch_size, bool(facade._lora._lora_enable)) != (
        sizing.batch_size,
        sizing.lora,
    ):
        return None
    if sizing.outcome in (RAISED, LOWERED) and facade._batch_explicit:
        return None
    if sizing.outcome == LORA_ON and facade._lora_explicit:
        return None
    return sizing
