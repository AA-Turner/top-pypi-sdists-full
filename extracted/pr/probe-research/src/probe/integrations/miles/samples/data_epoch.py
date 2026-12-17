"""Each train prompt's pass over Miles' dataset (`data_epoch`, episodes C1), stamped on its samples when the data source
draws it (`RolloutDataSource.get_samples`, upstream `bb18e6ab7811` `rollout/data_source.py:104-132`)."""

from __future__ import annotations

import weakref
from collections.abc import Mapping
from typing import Any, NamedTuple

#: The pass a train sample's prompt was drawn in, in its metadata: it rides every copy Miles makes of the sample.
DATA_EPOCH_KEY = "probe_data_epoch"


class DrawStart(NamedTuple):
    """Where a draw starts: the data source's pass (`epoch_id`), its offset in that pass and the dataset's length."""

    epoch: int
    offset: int
    size: int


#: The process's train data source (Miles' rollout manager makes one): an eval reads the pass it is in.
_SOURCE: weakref.ref | None = None


def save_data_source(source: Any) -> None:
    """Remember ``source`` as the process's train data source (`read_current_epoch`)."""
    global _SOURCE
    try:
        _SOURCE = weakref.ref(source)
    except TypeError:  # a source that takes no weak reference: no eval epoch, never a broken draw
        _SOURCE = None


def read_current_epoch() -> int | None:
    """The pass the train data source is in now (`epoch_id`): what an eval at this checkpoint carries (plan C1); None
    with no source that reads a dataset. Never raises: it runs inside Miles' eval logging."""
    source = _SOURCE() if _SOURCE is not None else None
    start = read_draw_start(source) if source is not None else None
    return start.epoch if start is not None else None


def read_draw_start(source: Any) -> DrawStart | None:
    """``source``'s position before a draw; None when it reads no dataset (`--disable-rollout-global-dataset`) or
    holds no counters Probe knows. Never raises: it runs inside Miles' draw."""
    epoch, offset = getattr(source, "epoch_id", None), getattr(source, "sample_offset", None)
    if not _is_count(epoch) or not _is_count(offset):
        return None
    try:
        size = len(source.dataset) if getattr(source, "dataset", None) is not None else 0
    except Exception:  # noqa: BLE001 -- a dataset with no length: no epoch, never a broken draw
        return None
    return DrawStart(epoch, offset, size) if _is_count(size) and size > 0 else None


def stamp_data_epochs(groups: Any, start: DrawStart | None) -> None:
    """Per prompt, not per batch: a draw that wraps the dataset holds the old pass's tail (`samples[offset:]`) and the
    next pass's head, and Miles wraps at most once a draw (`data_source.py:108-118`), so prompts past the tail are in
    `epoch + 1`. Each group's copies share it."""
    if start is None:
        return
    tail = max(start.size - start.offset, 0)  # an offset past the end (a draw over the dataset's length) leaves none
    for position, group in enumerate(groups or ()):
        epoch = start.epoch if position < tail else start.epoch + 1
        for sample in group if isinstance(group, list) else (group,):
            metadata = getattr(sample, "metadata", None)
            if isinstance(metadata, dict):
                metadata[DATA_EPOCH_KEY] = epoch


def read_data_epoch(metadata: Mapping) -> int | None:
    """The pass stamped on a sample (`stamp_data_epochs`), or None (drawn elsewhere, or Probe was off then)."""
    epoch = metadata.get(DATA_EPOCH_KEY)
    return epoch if _is_count(epoch) else None


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0
