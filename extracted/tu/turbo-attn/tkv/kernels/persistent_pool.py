# SPDX-License-Identifier: Apache-2.0
"Pool routing for persistent device-state allocations."

from __future__ import annotations

import weakref
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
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


#: Casts built inside :func:`cast_slab`, as ``(cache, key, tensor)``, or None outside one.
_COLLECT: list[tuple[dict, Any, Any]] | None = None

#: Byte alignment of every view carved from a cast slab.
_SLAB_ALIGN = 512


def persistent_cast(cache: dict, key: Any, build: Callable[[], Any]) -> Any:
    """``cache[key] = build()``: built in the persistent pool, or, inside :func:`cast_slab`,
    where the caller routes it, and carved into that slab when the block exits."""
    import torch

    collecting = _COLLECT is not None and not (
        torch.cuda.is_available() and torch.cuda.is_current_stream_capturing()
    )
    if collecting:
        t = build()
        _COLLECT.append((cache, key, t))
    else:
        with persistent_pool():
            t = build()
    cache[key] = t
    return t


@contextmanager
def cast_slab() -> Iterator[None]:
    """Carve every :func:`persistent_cast` built inside into ONE persistent allocation per device.

    A per-layer cast of a few MiB allocated on its own takes a 20 MiB segment of the engine's
    pool, and the last one of a run stays part-empty for the process. Re-entrant: an inner
    block joins the outer one.
    """
    global _COLLECT
    if _COLLECT is not None:
        yield
        return
    _COLLECT = []
    try:
        yield
    finally:
        pending, _COLLECT = _COLLECT, None
        _carve(pending)


def _carve(pending: list[tuple[dict, Any, Any]]) -> None:
    """Copy each still-cached ``pending`` cast into a view of one slab per device."""

    spans: dict[Any, list[tuple[dict, Any, Any, int, int]]] = {}
    ends: dict[Any, int] = {}
    for cache, key, t in pending:
        if cache.get(key) is not t or not t.is_contiguous():
            continue  # replaced since, or a layout a byte view cannot carry
        start = ends.get(t.device, 0)
        n = t.numel() * t.element_size()
        spans.setdefault(t.device, []).append((cache, key, t, start, n))
        ends[t.device] = start + -(-n // _SLAB_ALIGN) * _SLAB_ALIGN
    for device, items in spans.items():
        slab = _slab(device, ends[device])
        views = []
        for cache, key, t, start, n in items:
            view = slab.narrow(0, start, n).view(t.dtype).view(t.shape)
            view.copy_(t)
            cache[key] = view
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
