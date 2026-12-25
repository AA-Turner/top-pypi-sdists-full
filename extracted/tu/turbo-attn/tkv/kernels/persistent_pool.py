# SPDX-License-Identifier: Apache-2.0
"Pool routing for persistent device-state allocations."

from __future__ import annotations

import weakref
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Any

#: The engine's pool for tkv's PERSISTENT device state, as a context-manager
#: factory, or None (allocate wherever the caller's allocation is routed).
_PERSISTENT_POOL: Callable[[], AbstractContextManager[Any]] | None = None


def set_persistent_pool(
    factory: Callable[[], AbstractContextManager[Any]] | None,
) -> Callable[[], AbstractContextManager[Any]] | None:
    "Set the factory for persistent allocations; return the previous factory."
    global _PERSISTENT_POOL
    prev, _PERSISTENT_POOL = _PERSISTENT_POOL, factory
    return prev


@contextmanager
def persistent_pool() -> Iterator[None]:
    "Route allocations through the configured persistent pool, except during CUDA graph capture."
    factory = _PERSISTENT_POOL
    if factory is None:
        yield
        return
    import torch

    if torch.cuda.is_available() and torch.cuda.is_current_stream_capturing():
        yield
        return
    with factory():
        yield


@dataclass
class _PlannedCast:
    cache: dict
    key: Any
    token: Any
    shape: tuple[int, ...]
    dtype: Any
    device: Any
    fill: Callable[[Any], None] | None


#: Casts collected inside :func:`cast_slab`, or None outside one.
_COLLECT: list[_PlannedCast] | None = None

#: Byte alignment of every view carved from a cast slab.
_SLAB_ALIGN = 512


def persistent_cast(
    cache: dict,
    key: Any,
    build: Callable[[], Any] | None = None,
    *,
    shape: tuple[int, ...] | None = None,
    dtype: Any = None,
    device: Any = None,
    fill: Callable[[Any], None] | None = None,
) -> Any:
    """Cache a persistent cast. Inside ``cast_slab``, defer filling the output until the block exits.

    Supply ``shape``, ``dtype``, ``device`` and ``fill(out)`` to write directly into the slab.
    Use ``build`` for casts that cannot fill a preallocated view.
    """
    import torch

    capturing = torch.cuda.is_available() and torch.cuda.is_current_stream_capturing()
    collecting = _COLLECT is not None and not capturing

    if fill is not None:
        if shape is None or dtype is None or device is None:
            raise TypeError("persistent_cast with fill= requires shape=, dtype=, and device=")
        dev = torch.device(device)
        shp = tuple(int(d) for d in shape)
        if collecting:
            token = torch.empty(shp, dtype=dtype, device="meta")
            _COLLECT.append(_PlannedCast(cache, key, token, shp, dtype, dev, fill))
            cache[key] = token
            return token
        if capturing:
            t = torch.empty(shp, dtype=dtype, device=dev)
        else:
            with persistent_pool():
                t = torch.empty(shp, dtype=dtype, device=dev)
        fill(t)
        cache[key] = t
        return t

    if build is None:
        raise TypeError("persistent_cast requires either build or fill=")
    if collecting:
        t = build()
        _COLLECT.append(_PlannedCast(cache, key, t, tuple(t.shape), t.dtype, t.device, None))
    else:
        with persistent_pool():
            t = build()
    cache[key] = t
    return t


@contextmanager
def cast_slab() -> Iterator[None]:
    """Group casts into one allocation per device on exit. Nested blocks share the outer slab."""
    global _COLLECT
    if _COLLECT is not None:
        yield
        return
    _COLLECT = []
    ok = False
    try:
        yield
        ok = True
    finally:
        pending, _COLLECT = _COLLECT, None
        if ok:
            _carve(pending)
        else:
            for item in pending:
                if item.fill is not None and item.cache.get(item.key) is item.token:
                    item.cache.pop(item.key, None)


def _carve(pending: list[_PlannedCast]) -> None:
    """Allocate one slab per device and fill (or copy) each still-cached cast into its view."""

    spans: dict[Any, list[tuple[_PlannedCast, int, int]]] = {}
    ends: dict[Any, int] = {}
    for item in pending:
        if item.cache.get(item.key) is not item.token:
            continue  # replaced since
        if item.fill is None and not item.token.is_contiguous():
            continue  # legacy build with a layout a byte view cannot carry
        start = ends.get(item.device, 0)
        n = item.token.numel() * item.token.element_size()
        spans.setdefault(item.device, []).append((item, start, n))
        ends[item.device] = start + -(-n // _SLAB_ALIGN) * _SLAB_ALIGN
    for device, items in spans.items():
        slab = _slab(device, ends[device])
        views = []
        for item, start, n in items:
            view = slab.narrow(0, start, n).view(item.dtype).view(item.shape)
            if item.fill is not None:
                item.fill(view)
            else:
                view.copy_(item.token)
            item.cache[item.key] = view
            views.append(weakref.ref(view))
        _SLABS[(str(device), ends[device])] = (slab, views)


#: ``{(device, bytes): (slab, weakrefs to its views)}``: each slab kept after its casts die.
_SLABS: dict[tuple[str, int], tuple[Any, list[Any]]] = {}


def _slab(device: Any, nbytes: int) -> Any:
    """A slab of ``nbytes`` on ``device``: a kept one no live view uses, else a new one.

    An engine that rebuilds its cores re-primes the same casts; held across the rebuild, the
    earlier slab serves them again rather than being freed into a hole the next allocation
    splits and the new slab cannot fit back into.
    """
    import torch

    held = _SLABS.get((str(device), nbytes))
    if held is not None and all(ref() is None for ref in held[1]):
        return held[0]
    with persistent_pool():
        return torch.empty(nbytes, dtype=torch.uint8, device=device)
