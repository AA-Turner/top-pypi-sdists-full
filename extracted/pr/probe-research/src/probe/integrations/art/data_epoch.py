"""The pass over its data an ART batch was drawn in (`data_epoch`, episodes C1): `DatasetBatch.epoch` when the
script draws through `art.utils.iterate_dataset` (`iterate_dataset.py:11-94` at `OpenPipe/ART@414acc5`); none when
ART's loop is the script's own."""

from __future__ import annotations

import gc
import sys
import threading
import types
import weakref
from typing import Any

#: Where `iterate_dataset` and `DatasetBatch` live; `import art` loads it (`art/__init__.py:75`, `utils/__init__.py:4`).
DATASET_MODULE = "art.utils.iterate_dataset"
#: Marks the batch class Probe put in the module, so a second `start` leaves it.
_MARK = "__probe_data_epoch__"
#: Guards the watchers and their batches: a batch may be built on any thread while a run starts or stops.
_LOCK = threading.Lock()
#: The runs watching now: each batch built is noted into every one.
_WATCHING: weakref.WeakSet[DrawnEpochs] = weakref.WeakSet()


class DrawnEpochs:
    """One run's newest batch, (`DatasetBatch.step`, epoch), drawn by one open iterator while this run alone watched.
    A batch built while another run watches too, or by a second iterator, makes the run's epochs unknown from then
    on, and an iterator that ended trains nothing more (a val walk, `list(iterate_dataset(...))`): a run misses an
    epoch, never reads another run's or another loop's."""

    def __init__(self) -> None:
        self._newest: tuple[int, int] | None = None
        self._iterator: weakref.ref | None = None
        self._is_unknown = False

    def get_newest(self, step: int | None) -> int | None:
        """The newest batch's epoch when its `step` is ``step`` (the model's step it is about to train at; a skipped
        batch or an extra train call leaves them apart: none), while the iterator that drew it is still open."""
        with _LOCK:
            iterator = self._iterator() if self._iterator is not None else None
            if self._is_unknown or self._newest is None or iterator is None or iterator.gi_frame is None:
                return None
            newest_step, epoch = self._newest
            return epoch if step is not None and newest_step == step else None

    def start(self) -> None:
        """Watch from now on: batches built before this run started are not its own."""
        _swap_batch_class()
        with _LOCK:
            self._newest, self._iterator, self._is_unknown = None, None, False
            _WATCHING.add(self)

    def stop(self) -> None:
        with _LOCK:
            _WATCHING.discard(self)
            self._newest, self._iterator = None, None

    def _note(self, frame: Any, batch_iterator: _BatchIterator, step: Any, epoch: Any, *, is_shared: bool) -> None:
        """Under `_LOCK`. ``frame``: the frame that built the batch; ``batch_iterator`` finds its generator, once:
        an unknown run looks nothing up again."""
        if self._is_unknown:
            return
        if is_shared:
            self._is_unknown = True
        elif self._iterator is None:
            generator = batch_iterator.find()
            self._iterator = weakref.ref(generator) if generator is not None else None
            self._is_unknown = generator is None
        else:
            owner = self._iterator()
            self._is_unknown = owner is None or owner.gi_frame is not frame
        if self._is_unknown:
            self._newest = None
            return
        self._newest = (step, epoch) if _is_count(step) and _is_count(epoch) else None


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


class _BatchIterator:
    """The generator a batch's frame belongs to, looked up once a run first needs it (`gc`, once per iterator)."""

    def __init__(self, frame: Any) -> None:
        self._frame = frame
        self._found: Any = ...

    def find(self) -> types.GeneratorType | None:
        if self._found is ...:
            frame = self._frame
            self._found = next((ref for ref in gc.get_referrers(frame)
                                if isinstance(ref, types.GeneratorType) and ref.gi_frame is frame), None)
        return self._found


def _note_batch(batch: Any, frame: Any) -> None:
    batch_iterator = _BatchIterator(frame)
    with _LOCK:
        watchers = list(_WATCHING)
        for drawn in watchers:
            drawn._note(frame, batch_iterator, getattr(batch, "step", None), getattr(batch, "epoch", None),
                        is_shared=len(watchers) > 1)


def _swap_batch_class() -> None:
    """Once per process: the module's `DatasetBatch` name points at a subclass that notes each batch as it is built.
    `iterate_dataset` looks the name up at each yield (`:84-86`), so a script that imported it before `track()` is
    watched too; ART's class itself is untouched and `isinstance` still holds."""
    module = sys.modules.get(DATASET_MODULE)
    batch_class = getattr(module, "DatasetBatch", None)
    if not isinstance(batch_class, type) or getattr(batch_class, _MARK, False):
        return

    class NotedBatch(batch_class):  # type: ignore[valid-type,misc]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            try:
                _note_batch(self, sys._getframe(1))  # the caller: the iterator drawing it
            except Exception:  # noqa: BLE001 -- never let the epoch break the script's draw
                pass

    NotedBatch.__name__, NotedBatch.__qualname__ = batch_class.__name__, batch_class.__qualname__
    NotedBatch.__module__ = batch_class.__module__
    setattr(NotedBatch, _MARK, True)
    module.DatasetBatch = NotedBatch
